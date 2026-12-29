# `grip_graphics` Schema Specification (`v1.0`)

`grip_graphics` is GripC0re's standalone, deterministic internal graphics package.

```text
STRICT CONTENT -> VISUAL SPEC (JSON) -> PYDANTIC VALIDATION -> SVG RENDERER -> THEME-AWARE SVG
```

## Versioning
- `SCHEMA_VERSION`: `"1.0"` (strict `extra="forbid"` — unknown keys rejected).
- `RENDERER_VERSION`: `"1.0.0"` (deterministic output cached by canonical JSON SHA key).

## Supported Visual Types
1. `flowchart` — Directed/labeled nodes & edges (`LR` or `TB`).
2. `block_diagram` — Crisp rectangular hardware/system blocks & interfaces.
3. `architecture` — Layered stack diagram (`layers[]` with `items[]`).
4. `sequence` — Lifelines & time-ordered protocol/measurement messages.
5. `timeline` — Horizontal milestone progression.
6. `comparison` — Side-by-side trade-off matrix (`columns[2]` + `rows[]`).
7. `bar_chart` — Zero-anchored quantitative bars (require verified cited data).

## Theme Tokens
Rendered SVGs read GripC0re CSS custom properties (`--gfx-bg`, `--gfx-ink`, `--gfx-ink-2`, `--gfx-ink-3`, `--gfx-line`, `--gfx-line-strong`, `--c-friction`, `--c-bridge`, `--c-deep-dive`, `--c-opportunity`) with light-mode fallbacks so exported SVGs remain sharp standalone.

## Integrity Rules
- Never fabricate quantitative chart values — include `source_note`.
- All edge `from`/`to` IDs and sequence `from`/`to` actor names must exist.
- All user-supplied strings are XML-escaped.
