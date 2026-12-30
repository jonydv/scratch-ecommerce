from enum import StrEnum


class PageSlug(StrEnum):
    """The information pages of docs/plan/04-catalog-and-content.md. Their addresses are fixed."""

    ABOUT = "quienes-somos"
    SHIPPING = "envios"
    RETURNS = "cambios-y-devoluciones"
    FAQ = "preguntas-frecuentes"
    CONTACT = "contacto"
    TERMS = "terminos"
    PRIVACY = "privacidad"


class ContentAction(StrEnum):
    PAGE_CHANGED = "page.changed"
    NOTICE_CHANGED = "notice.changed"
    BANNER_ADDED = "banner.added"
    BANNER_CHANGED = "banner.changed"
    BANNER_REMOVED = "banner.removed"


class BannerSize(StrEnum):
    WIDE = "wide"
    NARROW = "narrow"
