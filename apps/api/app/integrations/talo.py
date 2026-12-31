"""Bank transfers through Talo: each payment gets its own CVU and alias.

https://docs.talo.com.ar/transfers/payments-api
Field names follow the answers of the sandbox, which differ from some of the examples there.
"""

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum
from functools import lru_cache
from typing import Any

import httpx2

from app.core.settings import get_settings

TIMEOUT_SECONDS = 10
CENTS = 100


class TaloStatus(StrEnum):
    PENDING = "PENDING"
    SUCCESS = "SUCCESS"
    OVERPAID = "OVERPAID"
    UNDERPAID = "UNDERPAID"
    EXPIRED = "EXPIRED"


class TaloRefundStatus(StrEnum):
    PENDING = "PENDING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"


class TaloError(Exception):
    """Talo could not be reached, refused the call or answered something unexpected."""


@dataclass(frozen=True)
class TaloRefund:
    id: str
    status: TaloRefundStatus
    amount_cents: int


@dataclass(frozen=True)
class TaloPayment:
    id: str
    external_id: str
    status: TaloStatus
    price_cents: int
    currency: str
    cvu: str
    alias: str
    received_cents: int
    refunds: tuple[TaloRefund, ...] = ()


def _cents(amount: object) -> int:
    return int(Decimal(str(amount)) * CENTS)


def parse_payment(body: str) -> TaloPayment:
    try:
        data: dict[str, Any] = json.loads(body, parse_float=Decimal)["data"]
        quote = data["quotes"][0]
        paid = (data.get("transaction_fields") or {}).get("total_paid") or {}
        return TaloPayment(
            id=data["id"],
            external_id=data["external_id"],
            status=TaloStatus(data["payment_status"]),
            price_cents=_cents(data["price"]["amount"]),
            currency=data["price"]["currency"],
            cvu=quote["address"],
            alias=quote["alias"],
            received_cents=_cents(paid.get("amount", 0)),
            refunds=tuple(
                TaloRefund(
                    id=refund["refund_id"],
                    status=TaloRefundStatus(refund["refund_status"]),
                    amount_cents=_cents(refund["amount"]),
                )
                for refund in data.get("refunds") or []
            ),
        )
    except (KeyError, IndexError, TypeError, ValueError, ArithmeticError) as error:
        raise TaloError("Unexpected answer") from error


class TaloClient:
    def __init__(
        self,
        base_url: str,
        user_id: str,
        client_id: str,
        client_secret: str,
        *,
        transport: httpx2.BaseTransport | None = None,
    ) -> None:
        self._user_id = user_id
        self._credentials = {"client_id": client_id, "client_secret": client_secret}
        self._http = httpx2.Client(
            base_url=base_url.rstrip("/"), timeout=TIMEOUT_SECONDS, transport=transport
        )
        self._token = ""

    def _send(self, method: str, path: str, body: object = None) -> str:
        """The token expires without telling when, so a refused call asks for a new one."""
        try:
            for attempt in (1, 2):
                if not self._token:
                    answer = self._http.post(
                        f"/users/{self._user_id}/tokens", json=self._credentials
                    )
                    answer.raise_for_status()
                    self._token = answer.json()["data"]["token"]
                response = self._http.request(
                    method, path, json=body, headers={"Authorization": f"Bearer {self._token}"}
                )
                if attempt == 1 and response.status_code in (401, 403):
                    self._token = ""
                    continue
                break
            response.raise_for_status()
        except (httpx2.HTTPError, KeyError, ValueError) as error:
            # Only the kind of failure: an address or a body could carry identifiers.
            raise TaloError(type(error).__name__) from error
        return str(response.text)

    def create_payment(
        self, *, external_id: str, amount_cents: int, motive: str, webhook_url: str = ""
    ) -> TaloPayment:
        """Asking again with the same external_id returns the payment that already exists."""
        body: dict[str, Any] = {
            "price": {"amount": amount_cents / CENTS, "currency": "ARS"},
            "payment_options": ["transfer"],
            "external_id": external_id,
            "motive": motive,
        }
        if webhook_url:
            body["webhook_url"] = webhook_url
        return parse_payment(self._send("POST", "/payments/", body))

    def set_expiration(self, payment_id: str, expires_at: datetime) -> None:
        moment = expires_at.astimezone(UTC).isoformat(timespec="milliseconds")
        self._send(
            "PUT",
            f"/payments/{payment_id}/expiration",
            {"expiration_timestamp": moment.replace("+00:00", "Z")},
        )

    def refund(self, payment_id: str) -> None:
        """
        Sends back everything that was received. Talo takes no idempotency key: ask for
        the payment first, and after a failure, to see whether it was taken.
        https://docs.talo.com.ar/transfers/refunds
        """
        self._send("POST", f"/payments/{payment_id}/refunds", {"refund_type": "FULL"})

    def get_payment(self, payment_id: str) -> TaloPayment:
        return parse_payment(self._send("GET", f"/payments/{payment_id}"))


@lru_cache
def get_talo_client() -> TaloClient | None:
    """None while the credentials are not configured: the store then takes no orders."""
    settings = get_settings()
    secret = settings.talo_client_secret.get_secret_value()
    values = (settings.talo_api_base_url, settings.talo_user_id, settings.talo_client_id, secret)
    if not all(values):
        return None
    return TaloClient(*values)
