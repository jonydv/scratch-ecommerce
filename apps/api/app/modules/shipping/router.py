"""HTTP for the delivery localities."""

from http import HTTPStatus
from uuid import UUID

from fastapi import APIRouter

from app.dependencies import CurrentStaff, Db
from app.modules.shipping import service
from app.modules.shipping.schemas import DeliveryOptionOut, LocalityIn, LocalityOut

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
