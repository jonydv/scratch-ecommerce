"""HTTP for the delivery localities."""

from http import HTTPStatus
from uuid import UUID

from fastapi import APIRouter

from app.dependencies import CurrentStaff, Db
from app.modules.shipping import service
from app.modules.shipping.schemas import (
    ClosureIn,
    ClosureOut,
    DeliveryOptionOut,
    LocalityIn,
    LocalityOut,
)

router = APIRouter(tags=["shipping"])


@router.get("/store/delivery-options")
def delivery_options(db: Db) -> list[DeliveryOptionOut]:
    return service.delivery_options(db)


@router.get("/staff/localities")
def list_localities(db: Db, current: CurrentStaff) -> list[LocalityOut]:
    localities = service.list_localities(db, current.actor)
    return [LocalityOut.model_validate(x, from_attributes=True) for x in localities]


@router.put("/staff/localities/{locality_id}", status_code=HTTPStatus.NO_CONTENT)
def update_locality(locality_id: UUID, body: LocalityIn, db: Db, current: CurrentStaff) -> None:
    service.update_locality(db, current.actor, locality_id, body)


@router.get("/staff/delivery-closures")
def list_closures(db: Db, current: CurrentStaff) -> list[ClosureOut]:
    closures = service.list_closures(db, current.actor)
    return [ClosureOut.model_validate(x, from_attributes=True) for x in closures]


@router.post("/staff/delivery-closures", status_code=HTTPStatus.NO_CONTENT)
def add_closure(body: ClosureIn, db: Db, current: CurrentStaff) -> None:
    service.add_closure(db, current.actor, body)


@router.delete("/staff/delivery-closures/{closure_id}", status_code=HTTPStatus.NO_CONTENT)
def remove_closure(closure_id: UUID, db: Db, current: CurrentStaff) -> None:
    service.remove_closure(db, current.actor, closure_id)
