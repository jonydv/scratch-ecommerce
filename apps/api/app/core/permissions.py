"""Roles, what each one allows, and the check every staff service starts with.

Roles come from docs/plan/07-auth-and-permissions.md. A role gets more permissions
when the module it works on is built.
"""

from dataclasses import dataclass
from enum import StrEnum
from http import HTTPStatus
from uuid import UUID

from app.core.errors import AppError, ErrorCode


class Role(StrEnum):
    """Staff roles. Every account is a customer, so that one is not stored."""

    SUPPORT = "support"
    WAREHOUSE = "warehouse"
    CATALOG_MANAGER = "catalog_manager"
    STORE_MANAGER = "store_manager"
    FINANCE = "finance"
    ADMIN = "admin"


class Permission(StrEnum):
    ACCESS_BACKOFFICE = "access_backoffice"
    MANAGE_USERS = "manage_users"
    VIEW_AUDIT = "view_audit"
    EDIT_CATALOG = "edit_catalog"
    ADJUST_STOCK = "adjust_stock"
    MANAGE_WAITING_LIST = "manage_waiting_list"
    MANAGE_SHIPPING = "manage_shipping"
    EDIT_CONTENT = "edit_content"
    VIEW_ORDERS = "view_orders"
    MANAGE_ORDERS = "manage_orders"
    # Neither of these two shows what was charged.
    PREPARE_ORDERS = "prepare_orders"
    DELIVER_ORDERS = "deliver_orders"
    # Only the admin, until there is a limit for others.
    REFUND_ORDERS = "refund_orders"


_BACKOFFICE = frozenset({Permission.ACCESS_BACKOFFICE})

ROLE_PERMISSIONS: dict[Role, frozenset[Permission]] = {
    **{role: _BACKOFFICE for role in Role},
    Role.SUPPORT: _BACKOFFICE | {Permission.VIEW_ORDERS},
    Role.FINANCE: _BACKOFFICE | {Permission.VIEW_ORDERS, Permission.MANAGE_ORDERS},
    Role.CATALOG_MANAGER: _BACKOFFICE | {Permission.EDIT_CATALOG},
    Role.WAREHOUSE: _BACKOFFICE
    | {
        Permission.ADJUST_STOCK,
        Permission.PREPARE_ORDERS,
        Permission.DELIVER_ORDERS,
    },
    Role.STORE_MANAGER: _BACKOFFICE
    | {
        Permission.EDIT_CATALOG,
        Permission.ADJUST_STOCK,
        Permission.MANAGE_SHIPPING,
        Permission.EDIT_CONTENT,
        Permission.VIEW_ORDERS,
        Permission.MANAGE_ORDERS,
        Permission.PREPARE_ORDERS,
        Permission.DELIVER_ORDERS,
    },
    Role.ADMIN: frozenset(Permission),
}


@dataclass(frozen=True)
class Actor:
    """The staff member behind a request."""

    user_id: UUID
    roles: frozenset[Role]

    @property
    def permissions(self) -> frozenset[Permission]:
        return frozenset(p for role in self.roles for p in ROLE_PERMISSIONS[role])


def forbidden() -> AppError:
    return AppError(ErrorCode.FORBIDDEN, "Not allowed", HTTPStatus.FORBIDDEN)


def require(actor: Actor, permission: Permission) -> None:
    if permission not in actor.permissions:
        raise forbidden()
