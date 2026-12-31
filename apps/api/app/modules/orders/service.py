"""Orders: from the cart to a confirmed sale."""

import hmac
from datetime import datetime, timedelta
from http import HTTPStatus
from uuid import UUID, uuid7

from sqlalchemy import ColumnElement, and_, func, or_, select, true
from sqlalchemy.orm import Session

from app.core.clock import STORE_TIMEZONE, utc_now
from app.core.codes import random_code
from app.core.crypto import keyed_digest
from app.core.errors import AppError, ErrorCode
from app.core.permissions import Actor, Permission, require
from app.core.settings import get_settings
from app.modules.audit import service as audit
from app.modules.cart import service as cart
from app.modules.customers import service as customers
from app.modules.inventory import service as inventory
from app.modules.orders.constants import (
    AWAITING_PAYMENT,
    EXPIRATIONS_PER_SWEEP,
    MAX_DELIVERY_ATTEMPTS,
    MAX_OPEN_ORDERS_PER_EMAIL,
    ON_ROUTE,
    ORDER_PATH,
    PAGE_SIZE,
    PAYMENT_CHECK_INTERVAL,
    ROUTE_LIMIT,
    TRANSFER_PAYMENT_EXPIRATION_HOURS,
    TRANSITIONS,
)
from app.modules.orders.enums import OrderEvent, OrderStatus, OrderView
from app.modules.orders.models import Order, OrderHistory, OrderItem
from app.modules.orders.schemas import (
    CheckoutIn,
    CheckoutOut,
    DeliveredIn,
    OrderFacts,
    OrderHistoryOut,
    OrderItemOut,
    OrderLine,
    OrderOut,
    OwnOrderOut,
    RouteItemOut,
    RouteOrderOut,
    StaffOrderItemOut,
    StaffOrderOut,
    StaffOrderPageOut,
    StaffOrderSummaryOut,
    SuspensionIn,
)
from app.modules.payments import service as payments
from app.modules.payments.enums import PaymentStatus
from app.modules.shipping import service as shipping


def _not_found() -> AppError:
    return AppError(ErrorCode.NOT_FOUND, "Order not found", HTTPStatus.NOT_FOUND)


def _conflict(code: ErrorCode, message: str) -> AppError:
    return AppError(code, message, HTTPStatus.CONFLICT)


def access_token(order_id: UUID) -> str:
    """Rebuilt from the id, so it is never stored: it goes in links sent by email."""
    return keyed_digest(f"order:{order_id.hex}")


def link(order_id: UUID) -> str:
    base = str(get_settings().site_url).rstrip("/")
    return f"{base}{ORDER_PATH}/{order_id}/{access_token(order_id)}"


def _items(db: Session, order_id: UUID) -> list[OrderItem]:
    query = select(OrderItem).where(OrderItem.order_id == order_id).order_by(OrderItem.id)
    return list(db.scalars(query))


def _lines(db: Session, order_id: UUID) -> dict[UUID, int]:
    """Units of each variant: after an exchange two lines can hold the same one."""
    units: dict[UUID, int] = {}
    for item in _items(db, order_id):
        units[item.variant_id] = units.get(item.variant_id, 0) + item.quantity
    return units


def items(db: Session, order_id: UUID) -> list[OrderLine]:
    return [OrderLine.model_validate(i, from_attributes=True) for i in _items(db, order_id)]


def swap_item(  # noqa: PLR0913
    db: Session,
    order_id: UUID,
    item_id: UUID,
    *,
    variant_id: UUID,
    option_values: dict[str, str],
    quantity: int,
) -> UUID:
    """
    Units of a line are now another variant, at the price paid. Answers the variant they
    were. Saved with the caller's transaction, which already holds the lock.
    """
    item = db.get(OrderItem, item_id)
    if item is None or item.order_id != order_id or item.quantity < quantity:
        raise _conflict(ErrorCode.INVALID_STATE, "The order no longer has those units")
    previous = item.variant_id
    if item.quantity == quantity:
        item.variant_id, item.option_values = variant_id, option_values
    else:
        item.quantity -= quantity
        db.add(
            OrderItem(
                order_id=order_id,
                variant_id=variant_id,
                product_name=item.product_name,
                option_values=option_values,
                unit_price_cents=item.unit_price_cents,
                quantity=quantity,
            )
        )
    db.flush()
    return previous


def _record(db: Session, order: Order, *, actor_id: UUID | None = None, reason: str = "") -> None:
    db.add(OrderHistory(order_id=order.id, status=order.status, actor_id=actor_id, reason=reason))


def _move(
    db: Session, order: Order, to: OrderStatus, *, actor_id: UUID | None = None, reason: str = ""
) -> None:
    if to not in TRANSITIONS[OrderStatus(order.status)]:
        raise _conflict(ErrorCode.INVALID_STATE_TRANSITION, "The order cannot change like that")
    order.status = to
    _record(db, order, actor_id=actor_id, reason=reason)


def _pay(db: Session, order: Order, *, actor_id: UUID | None = None, reason: str = "") -> bool:
    """False when the stock is gone: the money is there and a person has to return it."""
    if not inventory.sell(db, order.id, _lines(db, order.id), actor_id):
        return False
    _move(db, order, OrderStatus.PAID, actor_id=actor_id, reason=reason)
    audit.publish(db, OrderEvent.PAID, {"order_id": str(order.id)})
    return True


def sync(db: Session, order_id: UUID, *, min_age: timedelta = PAYMENT_CHECK_INTERVAL) -> None:
    """Asks the provider, confirms what was paid and closes what ran out of time."""
    order = db.get(Order, order_id, with_for_update=True)
    before = payments.get(db, order_id)
    # A cancelled order is still looked at: a transfer can arrive late. One that never
    # got a transfer account is left alone, so that none is created for it.
    cancelled = order is not None and order.status == OrderStatus.CANCELLED
    watched = order is not None and (
        order.status in AWAITING_PAYMENT or (cancelled and bool(before and before.cvu))
    )
    if order is None or not watched:
        db.commit()
        return
    expired_now = order.status == OrderStatus.PENDING_PAYMENT and order.expires_at <= utc_now()
    # One last look before giving up on it.
    status = payments.refresh(
        db, order_id, order.number, min_age=timedelta() if expired_now else min_age
    )
    after = payments.get(db, order_id)
    if before and after and not before.cvu and after.cvu:
        audit.publish(db, OrderEvent.PAYMENT_READY, {"order_id": str(order.id)})
    if cancelled:
        if after and after.received_cents > (before.received_cents if before else 0):
            audit.publish(db, OrderEvent.MONEY_AFTER_CANCELLING, {"order_id": str(order.id)})
    elif status == PaymentStatus.APPROVED:
        _pay(db, order)
    if expired_now and order.status == OrderStatus.PENDING_PAYMENT:
        inventory.release(db, order.id)
        _move(db, order, OrderStatus.EXPIRED)
        audit.publish(db, OrderEvent.EXPIRED, {"order_id": str(order.id)})
    db.commit()


def expire_due(db: Session) -> None:
    query = (
        select(Order.id)
        .where(Order.status == OrderStatus.PENDING_PAYMENT, Order.expires_at <= utc_now())
        .order_by(Order.expires_at)
        .limit(EXPIRATIONS_PER_SWEEP)
    )
    for order_id in list(db.scalars(query)):
        sync(db, order_id)


def _checked_out(order: Order) -> CheckoutOut:
    return CheckoutOut(order_id=order.id, access_token=access_token(order.id))


def place(db: Session, cart_token: str, data: CheckoutIn, user_id: UUID | None) -> CheckoutOut:
    """
    Everything is worked out again here: nothing that came from the browser is charged.
    The order, its reservation and its payment are saved together.
    """
    repeated = select(Order).where(Order.idempotency_key == data.idempotency_key)
    if existing := db.scalar(repeated):
        return _checked_out(existing)
    if not payments.is_available():
        raise _conflict(ErrorCode.PAYMENTS_UNAVAILABLE, "There is no way to pay yet")
    expire_due(db)

    # The same confirmation sent twice at once waits here, and then finds the first order.
    # Held until the commit that saves it.
    db.execute(select(func.pg_advisory_xact_lock(func.hashtext(str(data.idempotency_key)))))
    if existing := db.scalar(repeated):
        db.commit()
        return _checked_out(existing)

    email = data.email.lower()
    open_orders = (
        select(func.count())
        .select_from(Order)
        .where(Order.email == email, Order.status == OrderStatus.PENDING_PAYMENT)
    )
    if (db.scalar(open_orders) or 0) >= MAX_OPEN_ORDERS_PER_EMAIL:
        raise _conflict(ErrorCode.TOO_MANY_OPEN_ORDERS, "Too many orders waiting to be paid")

    contents = cart.view(db, cart_token)
    if not contents.lines:
        raise _conflict(ErrorCode.CART_EMPTY, "The cart is empty")
    if contents.removed or not all(line.available for line in contents.lines):
        raise _conflict(ErrorCode.INSUFFICIENT_STOCK, "Something in the cart is not available")

    option = shipping.delivery_option(db, data.locality_id)
    if option is None or option.fee_cents is None or option.next_date is None:
        raise _conflict(ErrorCode.DELIVERY_UNAVAILABLE, "No delivery to this locality yet")
    free = option.free_from_cents is not None and contents.subtotal_cents >= option.free_from_cents
    shipping_cents = 0 if free else option.fee_cents
    total = contents.subtotal_cents + shipping_cents
    if total != data.expected_total_cents:
        raise _conflict(ErrorCode.PRICE_CHANGED, "The total changed")

    order = Order(
        id=uuid7(),
        number=random_code(),
        idempotency_key=data.idempotency_key,
        status=OrderStatus.PENDING_PAYMENT,
        user_id=user_id,
        email=email,
        full_name=data.full_name,
        phone=data.phone,
        locality_id=option.id,
        locality_name=option.name,
        street=data.street,
        street_number=data.number,
        reference=data.reference,
        latitude=data.latitude,
        longitude=data.longitude,
        available_until=data.available_until,
        delivery_date=option.next_date,
        subtotal_cents=contents.subtotal_cents,
        shipping_cents=shipping_cents,
        total_cents=total,
        currency=payments.CURRENCY,
        expires_at=utc_now() + timedelta(hours=TRANSFER_PAYMENT_EXPIRATION_HOURS),
    )
    db.add(order)
    db.flush()
    for line in contents.lines:
        db.add(
            OrderItem(
                order_id=order.id,
                variant_id=line.variant_id,
                product_name=line.product_name,
                option_values=line.option_values,
                unit_price_cents=line.unit_price_cents,
                quantity=line.quantity,
            )
        )
    lines = {line.variant_id: line.quantity for line in contents.lines}
    inventory.reserve(db, order.id, lines, order.expires_at)
    payments.create(db, order.id, total, order.expires_at)
    _record(db, order)
    if user_id and data.save_address:
        customers.remember_address(db, user_id, data)
    cart.empty(db, cart_token)
    db.commit()

    sync(db, order.id)  # asks for the CVU; a failure is tried again when the order is seen
    return _checked_out(order)


def _items_out(db: Session, order_id: UUID) -> list[OrderItemOut]:
    return [
        OrderItemOut(
            product_name=item.product_name,
            option_values=item.option_values,
            unit_price_cents=item.unit_price_cents,
            quantity=item.quantity,
            total_cents=item.unit_price_cents * item.quantity,
        )
        for item in _items(db, order_id)
    ]


def _out(db: Session, order: Order) -> OrderOut:
    return OrderOut(
        id=order.id,
        number=order.number,
        created_at=order.created_at,
        status=OrderStatus(order.status),
        total_cents=order.total_cents,
        items=_items_out(db, order.id),
        subtotal_cents=order.subtotal_cents,
        shipping_cents=order.shipping_cents,
        delivery_date=order.delivery_date,
        locality_name=order.locality_name,
        payment=payments.get(db, order.id),
    )


def check_access(order_id: UUID, token: str) -> None:
    """For whoever holds the link, with an account or without one."""
    if not hmac.compare_digest(access_token(order_id).encode(), token.encode()):
        raise _not_found()


def view(db: Session, order_id: UUID, token: str) -> OrderOut:
    check_access(order_id, token)
    sync(db, order_id)
    order = db.get(Order, order_id, populate_existing=True)
    if order is None:
        raise _not_found()
    return _out(db, order)


def list_own(db: Session, user_id: UUID) -> list[OwnOrderOut]:
    query = select(Order).where(Order.user_id == user_id).order_by(Order.id.desc())
    return [
        OwnOrderOut(
            id=order.id,
            number=order.number,
            created_at=order.created_at,
            status=OrderStatus(order.status),
            total_cents=order.total_cents,
            access_token=access_token(order.id),
        )
        for order in db.scalars(query.limit(PAGE_SIZE))
    ]


def _cancelled(db: Session) -> list[UUID]:
    return list(db.scalars(select(Order.id).where(Order.status == OrderStatus.CANCELLED)))


def _unsettled(db: Session) -> list[UUID]:
    """Money that confirmed nothing, or that is still held for a cancelled order."""
    return payments.with_unsettled_money(db, cancelled=_cancelled(db))


def _needs_review(order: Order, unsettled: list[UUID]) -> bool:
    return order.status in (*AWAITING_PAYMENT, OrderStatus.CANCELLED) and order.id in unsettled


def _require_to_see(actor: Actor) -> bool:
    """Whether the person may see money. Whoever only prepares sees the rest."""
    money = Permission.VIEW_ORDERS in actor.permissions
    if not money:
        require(actor, Permission.PREPARE_ORDERS)
    return money


def _filtered(view_of: OrderView, unsettled: list[UUID]) -> ColumnElement[bool]:
    problem = or_(
        Order.status == OrderStatus.DELIVERY_FAILED,
        and_(
            Order.status.in_((*AWAITING_PAYMENT, OrderStatus.CANCELLED)),
            Order.id.in_(unsettled),
        ),
    )
    conditions = {
        OrderView.TO_PREPARE: Order.status == OrderStatus.PAID,
        OrderView.READY: Order.status == OrderStatus.PREPARING,
        OrderView.IN_TRANSIT: Order.status == OrderStatus.IN_TRANSIT,
        OrderView.PROBLEM: problem,
        OrderView.ALL: true(),
    }
    return conditions[view_of]


def _summary(order: Order, *, money: bool, needs_review: bool) -> StaffOrderSummaryOut:
    return StaffOrderSummaryOut(
        id=order.id,
        number=order.number,
        created_at=order.created_at,
        status=OrderStatus(order.status),
        full_name=order.full_name,
        locality_name=order.locality_name,
        delivery_date=order.delivery_date,
        total_cents=order.total_cents if money else None,
        needs_review=money and needs_review,
        withdrawn=order.withdrawn_at is not None,
    )


def list_all(
    db: Session,
    actor: Actor,
    *,
    view_of: OrderView = OrderView.ALL,
    q: str = "",
    before: UUID | None = None,
) -> StaffOrderPageOut:
    """Newest first, filtered and searched by number or name, with how many each filter has."""
    money = _require_to_see(actor)
    expire_due(db)
    unsettled = _unsettled(db)
    query = select(Order).where(_filtered(view_of, unsettled))
    if q := q.strip():
        escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        name = func.unaccent(Order.full_name).ilike(func.unaccent(f"%{escaped}%"))
        query = query.where(or_(Order.number == q.upper(), name))
    if before:
        query = query.where(Order.id < before)
    orders = list(db.scalars(query.order_by(Order.id.desc()).limit(PAGE_SIZE + 1)))
    page = orders[:PAGE_SIZE]
    count = select(func.count()).select_from(Order)
    return StaffOrderPageOut(
        items=[_summary(o, money=money, needs_review=_needs_review(o, unsettled)) for o in page],
        next_cursor=page[-1].id if len(orders) > PAGE_SIZE else None,
        counts={v: db.scalar(count.where(_filtered(v, unsettled))) or 0 for v in OrderView},
    )


def _can_retry(db: Session, order: Order) -> bool:
    if order.withdrawn_at:
        return False
    return len(shipping.attempts(db, order.id)) < MAX_DELIVERY_ATTEMPTS


def read(db: Session, actor: Actor, order_id: UUID) -> StaffOrderOut:
    money = _require_to_see(actor)
    sync(db, order_id)
    order = db.get(Order, order_id, populate_existing=True)
    if order is None:
        raise _not_found()
    payment = payments.get(db, order_id)
    history = (
        select(OrderHistory).where(OrderHistory.order_id == order_id).order_by(OrderHistory.id)
    )
    return StaffOrderOut(
        **_summary(
            order, money=money, needs_review=_needs_review(order, _unsettled(db))
        ).model_dump(),
        items=[
            StaffOrderItemOut(
                product_name=item.product_name,
                option_values=item.option_values,
                quantity=item.quantity,
                total_cents=item.unit_price_cents * item.quantity if money else None,
            )
            for item in _items(db, order_id)
        ],
        subtotal_cents=order.subtotal_cents if money else None,
        shipping_cents=order.shipping_cents if money else None,
        payment=payment if money else None,
        email=order.email,
        phone=order.phone,
        street=order.street,
        street_number=order.street_number,
        reference=order.reference,
        latitude=order.latitude,
        longitude=order.longitude,
        available_until=order.available_until,
        history=[
            OrderHistoryOut(
                created_at=entry.created_at,
                status=OrderStatus(entry.status),
                by_staff=entry.actor_id is not None,
                reason=entry.reason,
            )
            for entry in db.scalars(history)
        ],
        # The proof carries a document: only for whoever follows orders.
        attempts=shipping.attempts(db, order_id) if money else [],
        can_retry=_can_retry(db, order),
    )


def confirm(db: Session, actor: Actor, order_id: UUID, reason: str) -> None:
    """A person accepts money that did not confirm the order by itself, saying why."""
    require(actor, Permission.MANAGE_ORDERS)
    sync(db, order_id, min_age=timedelta())
    order = db.get(Order, order_id, with_for_update=True, populate_existing=True)
    if order is None:
        raise _not_found()
    payment = payments.get(db, order_id)
    if order.status not in AWAITING_PAYMENT:
        return
    if payment is None or payment.received_cents == 0:
        raise _conflict(ErrorCode.INVALID_STATE, "No money arrived for this order")
    if not _pay(db, order, actor_id=actor.user_id, reason=reason):
        raise _conflict(ErrorCode.INSUFFICIENT_STOCK, "The stock is gone")
    payments.approve(db, order_id, actor.user_id)
    db.commit()


# What a suspended run moves: it is still in the store.
NOT_GONE_OUT = (OrderStatus.PENDING_PAYMENT, OrderStatus.PAID, OrderStatus.PREPARING)


def suspend_run(db: Session, actor: Actor, data: SuspensionIn) -> None:
    """
    Closes the day and moves what was promised for it to the chosen day, or else to
    the next run, telling each customer. What already left the store is for the courier to report.
    """
    require(actor, Permission.MANAGE_ORDERS)
    if data.day < utc_now().astimezone(STORE_TIMEZONE).date():
        raise _conflict(ErrorCode.INVALID_STATE, "That day is over")
    if data.new_day and not shipping.can_move_to(db, data.day, data.new_day):
        raise _conflict(ErrorCode.INVALID_DELIVERY_DATE, "Orders cannot be moved to that day")
    shipping.close_day(db, actor, data.day, data.note)
    query = (
        select(Order)
        .where(
            Order.delivery_date == data.day,
            Order.status.in_(
                (OrderStatus.PENDING_PAYMENT, OrderStatus.PAID, OrderStatus.PREPARING)
            ),
        )
        .order_by(Order.id)
        .with_for_update()
    )
    for order in db.scalars(query):
        next_date = data.new_day or shipping.date_after(db, order.locality_id, data.day)
        if next_date is None:
            continue
        order.delivery_date = next_date
        _record(db, order, actor_id=actor.user_id, reason=f"Vuelta suspendida: {data.note}")
        audit.publish(db, OrderEvent.RESCHEDULED, {"order_id": str(order.id)})
    db.commit()


def route(db: Session, actor: Actor) -> list[RouteOrderOut]:
    """Soonest first, and together what goes out on the same run."""
    require(actor, Permission.DELIVER_ORDERS)
    # What was withdrawn and already came back waits at the store, not on the route.
    came_back = and_(Order.status == OrderStatus.DELIVERY_FAILED, Order.withdrawn_at.is_not(None))
    query = (
        select(Order)
        .where(Order.status.in_(ON_ROUTE), ~came_back)
        .order_by(Order.delivery_date, Order.id)
    )
    zones = shipping.locality_zones(db)
    orders = list(db.scalars(query.limit(ROUTE_LIMIT)))
    orders.sort(key=lambda o: (o.delivery_date, zones[o.locality_id], o.locality_name))
    return [
        RouteOrderOut(
            id=order.id,
            number=order.number,
            status=OrderStatus(order.status),
            delivery_date=order.delivery_date,
            zone=zones[order.locality_id],
            locality_name=order.locality_name,
            full_name=order.full_name,
            phone=order.phone,
            street=order.street,
            street_number=order.street_number,
            reference=order.reference,
            latitude=order.latitude,
            longitude=order.longitude,
            available_until=order.available_until,
            items=[
                RouteItemOut(
                    product_name=item.product_name,
                    option_values=item.option_values,
                    quantity=item.quantity,
                )
                for item in _items(db, order.id)
            ],
            can_retry=_can_retry(db, order),
            withdrawn=order.withdrawn_at is not None,
        )
        for order in orders
    ]


def _for_step(db: Session, actor: Actor, permission: Permission, order_id: UUID) -> Order:
    """Locked, so the same step is not taken twice."""
    require(actor, permission)
    order = db.get(Order, order_id, with_for_update=True)
    if order is None:
        raise _not_found()
    return order


def prepare(db: Session, actor: Actor, order_id: UUID) -> None:
    """The package is packed and can be taken."""
    order = _for_step(db, actor, Permission.PREPARE_ORDERS, order_id)
    _move(db, order, OrderStatus.PREPARING, actor_id=actor.user_id)
    db.commit()


def _refuse_withdrawn(order: Order) -> None:
    if order.withdrawn_at:
        raise _conflict(ErrorCode.INVALID_STATE_TRANSITION, "The customer withdrew")


def _leave(db: Session, actor: Actor, order: Order) -> None:
    _refuse_withdrawn(order)
    if not _can_retry(db, order):
        raise _conflict(ErrorCode.INVALID_STATE_TRANSITION, "The only retry was already used")
    _move(db, order, OrderStatus.IN_TRANSIT, actor_id=actor.user_id)
    audit.publish(db, OrderEvent.DISPATCHED, {"order_id": str(order.id)})


def dispatch(db: Session, actor: Actor, order_id: UUID) -> None:
    _leave(db, actor, _for_step(db, actor, Permission.DELIVER_ORDERS, order_id))
    db.commit()


def depart(db: Session, actor: Actor, order_ids: list[UUID]) -> None:
    """Everything that is ready leaves at once. What moved meanwhile is left as it is."""
    require(actor, Permission.DELIVER_ORDERS)
    query = (
        select(Order)
        .where(Order.id.in_(order_ids), Order.status == OrderStatus.PREPARING)
        .order_by(Order.id)
        .with_for_update()
    )
    for order in db.scalars(query):
        _leave(db, actor, order)
    db.commit()


def deliver(db: Session, actor: Actor, order_id: UUID, proof: DeliveredIn) -> None:
    order = _for_step(db, actor, Permission.DELIVER_ORDERS, order_id)
    _refuse_withdrawn(order)
    _move(db, order, OrderStatus.DELIVERED, actor_id=actor.user_id)
    shipping.record_attempt(
        db,
        order_id,
        actor.user_id,
        receiver_name=proof.receiver_name,
        receiver_document=proof.receiver_document,
    )
    audit.publish(db, OrderEvent.DELIVERED, {"order_id": str(order.id)})
    db.commit()


def fail_delivery(db: Session, actor: Actor, order_id: UUID, reason: str) -> None:
    """A new date is set at once, for the one retry there is."""
    order = _for_step(db, actor, Permission.DELIVER_ORDERS, order_id)
    _move(db, order, OrderStatus.DELIVERY_FAILED, actor_id=actor.user_id, reason=reason)
    shipping.record_attempt(db, order_id, actor.user_id)
    if not order.withdrawn_at:  # otherwise nothing is tried again, nor announced
        option = shipping.delivery_option(db, order.locality_id)
        if option and option.next_date:
            order.delivery_date = option.next_date
        audit.publish(db, OrderEvent.DELIVERY_FAILED, {"order_id": str(order.id)})
    db.commit()


def give_up(db: Session, actor: Actor, order_id: UUID, reason: str) -> None:
    """The goods are back after failed deliveries. Stock and money are settled by hand."""
    order = _for_step(db, actor, Permission.DELIVER_ORDERS, order_id)
    _refuse_withdrawn(order)  # its procedure inspects the goods and returns the money
    _move(db, order, OrderStatus.RETURNED, actor_id=actor.user_id, reason=reason)
    db.commit()


def find(db: Session, number: str, email: str) -> UUID | None:
    """By what the customer has at hand. Both have to match."""
    query = select(Order.id).where(
        Order.number == number.upper().lstrip("#"), Order.email == email.lower()
    )
    return db.scalar(query)


def _facts(order: Order) -> OrderFacts:
    return OrderFacts.model_validate(order, from_attributes=True)


def facts(db: Session, order_id: UUID) -> OrderFacts:
    return _facts(db.get_one(Order, order_id))


def lock(db: Session, order_id: UUID) -> OrderFacts:
    """Held until the caller commits, so nothing moves the order meanwhile."""
    order = db.get(Order, order_id, with_for_update=True, populate_existing=True)
    if order is None:
        raise _not_found()
    return _facts(order)


def delivered_at(db: Session, order_id: UUID) -> datetime | None:
    query = select(OrderHistory.created_at).where(
        OrderHistory.order_id == order_id, OrderHistory.status == OrderStatus.DELIVERED
    )
    return db.scalar(query)


def withdraw(db: Session, order_id: UUID, procedure: str) -> bool:
    """
    The customer takes the purchase back. What has not left is cancelled at once; what
    is out or was delivered is only marked. True when there is nothing to give back.
    Saved with the caller's transaction, which already holds the lock.
    """
    order = db.get_one(Order, order_id)
    order.withdrawn_at = utc_now()
    status = OrderStatus(order.status)
    reason = f"Arrepentimiento {procedure}"
    if status in AWAITING_PAYMENT:
        inventory.release(db, order.id)
        _move(db, order, OrderStatus.CANCELLED, reason=reason)
        payment = payments.get(db, order.id)
        return not (payment and payment.received_cents)
    if status in (OrderStatus.PAID, OrderStatus.PREPARING):
        inventory.put_back(db, _lines(db, order.id), None)
        _move(db, order, OrderStatus.CANCELLED, reason=reason)
    return False


def receive_back(db: Session, order_id: UUID, actor_id: UUID, *, restock: bool) -> None:
    """The goods of a return are in the store again. Saved with the caller's transaction."""
    order = db.get_one(Order, order_id)
    if order.status != OrderStatus.RETURNED:
        _move(db, order, OrderStatus.RETURNED, actor_id=actor_id)
    if restock:
        inventory.put_back(db, _lines(db, order.id), actor_id)


def notified(db: Session, provider_payment_id: str) -> None:
    """A notice only says to look. It is queued so the provider gets its answer at once."""
    order_id = payments.order_of(db, provider_payment_id)
    if order_id:
        audit.publish(db, OrderEvent.PAYMENT_NOTIFIED, {"order_id": str(order_id)})
        db.commit()


def _handle_notice(db: Session, event: audit.Event) -> None:
    sync(db, UUID(event.payload["order_id"]), min_age=timedelta())


def register_handlers() -> None:
    audit.subscribe(OrderEvent.PAYMENT_NOTIFIED, _handle_notice)


def email_facts(db: Session, order_id: UUID) -> tuple[OrderOut, str, str, UUID | None]:
    """What an email about an order says, with the recipient and their name."""
    order = db.get_one(Order, order_id)
    return _out(db, order), order.email, order.full_name, order.user_id
