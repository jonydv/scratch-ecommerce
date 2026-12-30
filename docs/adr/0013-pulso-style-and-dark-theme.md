# 0013. Pulso style and dark theme

- Status: accepted
- Date: 2026-12-30

## Context

The provisional style did not look modern enough. Three directions were prototyped in `docs/design/propuesta.html` and the owner chose "Pulso".

## Decision

- Colours, sizes and fonts of `docs/plan/09-design-system.md` were replaced. A dark theme was added, earlier than the plan expected.
- Each colour is one `light-dark()` value, so the theme is only the `color-scheme` of the root element.
- The theme button and the saved choice are handled by one small inline script, without React.
- Body text is Figtree. Headings use one static cut of Bricolage Grotesque (weight 800, optical size 96), kept in the repository with its licence, because the variable file did not fit the 60 KB font budget.
- Supersedes the font of ADR 0005.

## Consequences

- Visual comparison now takes each story in both themes.
- Category circles show an initial and the home has no banner pictures: both wait for category photos and banners.
- A content security policy, when added, has to allow the inline theme script.
