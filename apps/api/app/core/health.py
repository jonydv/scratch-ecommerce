"""Liveness check. Public and free of data, so platforms can call it without a credential."""

from fastapi import APIRouter
from pydantic import BaseModel

HEALTH_PATH = "/healthz"

router = APIRouter()


class Health(BaseModel):
    status: str = "ok"


@router.get(HEALTH_PATH)
def read_health() -> Health:
    # Does not touch the database: frequent checks would keep it awake and use its quota.
    return Health()
