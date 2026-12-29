# 0005. Design system choices

- Status: accepted (provisional until there is a brand)
- Date: 2026-12-29

## Context

`docs/plan/09-design-system.md` sets the tools, tokens and budgets but leaves some details open.

## Decision

- **Font:** Geist, one variable family, downloaded at build time and served by the store.
- **Select:** the native `select`, so phones show their own picker.
- **Pagination:** previous and next only, because the API paginates by cursor.
- **Tailwind defaults:** default colours, text sizes, radii, shadows and breakpoints are removed, so only tokens compile. A test rejects raw values and spacing off the scale.
- **Visual comparison:** screenshots at one phone width, taken by a browser in the Playwright container so that every computer and CI get the same result.

## Consequences

Changing the brand means editing the base values in `tokens.css` and updating the screenshots. The visual comparison needs Docker. Desktop layouts are not compared visually yet.
