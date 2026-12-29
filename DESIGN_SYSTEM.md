# GripC0re — Design System & Motion Language

## Aesthetic Direction
Inspired by **Works in Progress / Stripe Press / Distill.pub** (editorial warmth, reading hierarchy) paired with **Linear / Are.na** (clean surfaces, pill navigation, restrained depth).

- **Default Theme (`paper`):** Warm stone canvas `#F8F7F4`, pure `#FFFFFF` elevated cards, warm tinted highlight `#FBF6ED`, hairline border `rgba(17,17,19,0.085)`. Echoes GripC0re's original `Logo.png` and `Details.png`.
- **Dark Theme (`dark`):** Linear-grade obsidian `#0A0A0B`, surface `#131316`, hairline `rgba(255,255,255,0.085)`.

## Typography
- **Display / Article / Card Titles:** `Newsreader` (optical serif)
- **UI & Body Prose:** `Inter` (`15px`, tight `-0.008em` tracking)
- **Brandmark, IDs, Metrics, Codes:** `JetBrains Mono` (`tabular-nums slashed-zero`)

## Signal Color Semantics
- `Fricti0n` (pain point / limit): Coral (`#D94E3B` light / `#EC6A58` dark)
- `Bridge` (tool / repo / enabler): Teal (`#0D9488` light / `#2DD4BF` dark)
- `Deep Dive` (primary paper / spec): Amber (`#C4710E` light / `#F59E0B` dark)
- `0pportunity` (scoped experiment): Violet (`#7C3AED` light / `#A78BFA` dark)

## Motion Language
- GPU-friendly `transform` and `opacity` only: `viewEnter` (260ms ease), `modalPop` (200ms), card hover elevation (`translateY(-2px)`), animated XP progress bar (`width 700ms cubic-bezier`), subtle GP celebration pulse.
- Full `@media (prefers-reduced-motion: reduce)` disable rule ensures usability and accessibility.
- Never delays essential user actions.
