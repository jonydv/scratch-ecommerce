from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.modules.payments.enums import PaymentStatus


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    status: PaymentStatus
    amount_cents: int
    received_cents: int
    # Empty until the provider answered.
    cvu: str
    alias: str
    expires_at: datetime


class TaloNotice(BaseModel):
    """Only says that something changed: what did is asked to Talo."""

    payment_id: str = Field(alias="paymentId", max_length=300)


class RefundOut(BaseModel):
    """How a refund sent through the provider is going."""

    status: PaymentStatus
    amount_cents: int
    reference: str
