# 0020. Formatted text, and sliding on a phone

- Status: accepted
- Date: 2026-12-30

## Context

Product descriptions, size guides and information pages were plain text. The home showed everything in grids.

## Decisions

- **Format allowed:** paragraphs, two levels of heading, bold, italic, lists and links. No pictures, videos, colours or fonts: they would break the design and the dark theme.
- **Editor:** Tiptap, only in the backoffice.
- **Storage:** HTML, cleaned by the API when it is saved (`app/core/rich_text.py`, with `nh3`). What is not on the list is dropped, so going around the editor changes nothing.
- **Display:** one component, `components/ui/rich-text.tsx`, the only place that shows stored HTML. Anything new that uses it has to be cleaned by the API first.
- **Search and search engines:** products keep a second copy without the format (`description_text`).
- **Banners:** their texts stay plain: a short title and a button.
- **Sliding:** on a phone, the banners and the product rows of the home slide sideways, with the next one showing. On larger screens nothing changes. Nothing advances on its own, and no library is used. This replaces "stacked on a phone" in ADR 0012.

## Later

Tables for size guides, when there are products with sizes.
