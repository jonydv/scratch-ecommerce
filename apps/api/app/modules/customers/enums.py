from enum import StrEnum


class CustomerAction(StrEnum):
    WAITING_LIST_REMOVED = "waiting_list.removed"
    ADDRESS_ADDED = "address.added"
    ADDRESS_REMOVED = "address.removed"
