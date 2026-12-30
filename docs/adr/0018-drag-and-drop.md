# 0018. Drag and drop in the backoffice

Date: 2026-12-30. Status: accepted.

## Decided

- **No library.** Files are dropped on the native input, and rows use the browser's drag and drop.
- **Pictures:** categories and banners use the same drop area as products. A category picture is sent as soon as it is dropped.
- **Category order:** dragged by a handle, shown only with a mouse. "Subir" stays for the keyboard and for touch screens (WCAG 2.5.7).
- The whole order is saved in one call. If categories changed meanwhile, it is refused.

## Not done

Touch dragging, which would need a library, and dragging to order banners or product photos.
