"""
Deterministic, theme-aware SVG renderer for `grip_graphics` v1.0.
- Zero external dependencies.
- All text XML-escaped; accessible <title> and <desc> included.
- Theme-aware via CSS custom properties with safe light fallbacks so SVGs
  remain crisp both inline inside GripC0re and when exported standalone.
- Memoized LRU cache keyed on canonical JSON spec hash.
"""

import hashlib
import json
from functools import lru_cache
from xml.sax.saxutils import escape

from .schema import VisualSpec, validate_spec

RENDERER_VERSION = "1.0.0"

TONE_STROKE = {
    "neutral": "var(--gfx-line-strong, #8B909C)",
    "friction": "var(--c-friction, #D94E3B)",
    "bridge": "var(--c-bridge, #0D9488)",
    "deep_dive": "var(--c-deep-dive, #C4710E)",
    "opportunity": "var(--c-opportunity, #7C3AED)",
}

TONE_FILL = {
    "neutral": "var(--gfx-node-bg, #FFFFFF)",
    "friction": "var(--c-friction-soft, #FDF0ED)",
    "bridge": "var(--c-bridge-soft, #ECFBF9)",
    "deep_dive": "var(--c-deep-dive-soft, #FDF5E8)",
    "opportunity": "var(--c-opportunity-soft, #F3EEFE)",
}


def _esc(val: str) -> str:
    return escape(str(val or ""), {'"': "&quot;", "'": "&apos;"})


def _wrap_text(text: str, max_chars: int = 24) -> list[str]:
    words = str(text or "").split()
    lines, cur = [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > max_chars:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return lines[:2]


def _svg_shell(spec: VisualSpec, width: int, height: int, body: str) -> str:
    uid = hashlib.sha1(spec.model_dump_json(by_alias=True).encode("utf-8")).hexdigest()[:8]
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="100%" role="img" aria-labelledby="t-{uid} d-{uid}" '
        f'class="grip-gfx grip-gfx-{spec.visual_type}" data-renderer="{RENDERER_VERSION}" data-schema="{spec.schema_version}">'
        f'<title id="t-{uid}">{_esc(spec.title)}</title>'
        f'<desc id="d-{uid}">{_esc(spec.description)}</desc>'
        f'<defs>'
        f'<marker id="arr-{uid}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
        f'<path d="M0,1 L9,5 L0,9 z" fill="var(--gfx-ink-2, #4B4D55)"/></marker>'
        f'</defs>'
        f'<rect x="0.75" y="0.75" width="{width - 1.5}" height="{height - 1.5}" rx="12" '
        f'fill="var(--gfx-bg, #FFFFFF)" stroke="var(--gfx-line, rgba(17,17,19,0.1))"/>'
        f'<text x="24" y="30" font-family="var(--font-sans, Inter, sans-serif)" font-size="13.5" font-weight="600" '
        f'fill="var(--gfx-ink, #141416)">{_esc(spec.title)}</text>'
        f'<text x="24" y="47" font-family="var(--font-mono, monospace)" font-size="10" '
        f'fill="var(--gfx-ink-3, #767A85)">{_esc(spec.visual_type.replace("_", " ").upper())} · SPEC v{spec.schema_version}</text>'
        f'{body.replace("__ARR__", f"arr-{uid}")}'
        f'{f"""<text x="24" y="{height - 14}" font-family="var(--font-mono, monospace)" font-size="9.5" fill="var(--gfx-ink-3, #767A85)">{_esc(spec.source_note or spec.caption)}</text>""" if (spec.source_note or spec.caption) else ""}'
        f'</svg>'
    )


def _render_flow_or_block(spec: VisualSpec) -> tuple[int, int, str]:
    n = len(spec.nodes)
    is_tb = spec.direction == "TB"
    pad_top = 74
    pad_side = 32
    node_w = 164 if spec.visual_type == "block_diagram" else 148
    node_h = 64

    if is_tb:
        gap_y = 48
        width = max(560, node_w + pad_side * 2 + 120)
        height = pad_top + n * node_h + (n - 1) * gap_y + 44
        cx = width / 2
        coords = {node.id: (cx, pad_top + i * (node_h + gap_y) + node_h / 2) for i, node in enumerate(spec.nodes)}
    else:
        has_edge_labels = any(bool(e.label) for e in spec.edges)
        gap_x = 96 if has_edge_labels else 52
        width = max(660, pad_side * 2 + n * node_w + (n - 1) * gap_x)
        height = 228 if not (spec.caption or spec.source_note) else 248
        total_w = n * node_w + (n - 1) * gap_x
        start_x = (width - total_w) / 2
        cy = 132
        coords = {node.id: (start_x + i * (node_w + gap_x) + node_w / 2, cy) for i, node in enumerate(spec.nodes)}

    parts = []
    # Draw edges first
    edges = list(spec.edges)
    if not edges and n >= 2:
        # Implicit sequential edge only when author supplied ordered nodes with no custom edges
        from .schema import VisualEdge
        edges = [VisualEdge(**{"from": spec.nodes[i].id, "to": spec.nodes[i + 1].id}) for i in range(n - 1)]

    for edge in edges:
        x1, y1 = coords[edge.from_id]
        x2, y2 = coords[edge.to_id]
        stroke = TONE_STROKE.get(edge.tone, TONE_STROKE["neutral"])
        dash = ' stroke-dasharray="5 4"' if edge.dashed else ""
        marker_start = ' marker-start="url(#__ARR__)"' if edge.bidirectional else ""

        if is_tb:
            sy = y1 + node_h / 2 if y2 > y1 else y1 - node_h / 2
            ey = y2 - node_h / 2 - 2 if y2 > y1 else y2 + node_h / 2 + 2
            parts.append(f'<line x1="{x1:.1f}" y1="{sy:.1f}" x2="{x2:.1f}" y2="{ey:.1f}" stroke="{stroke}" stroke-width="1.6"{dash}{marker_start} marker-end="url(#__ARR__)" class="gfx-edge"/>')
            if edge.label:
                parts.append(f'<text x="{x1 + 10:.1f}" y="{(sy + ey) / 2 + 3:.1f}" font-family="var(--font-mono, monospace)" font-size="9.5" fill="var(--gfx-ink-2, #4B4D55)">{_esc(edge.label)}</text>')
        else:
            sx = x1 + node_w / 2 if x2 > x1 else x1 - node_w / 2
            ex = x2 - node_w / 2 - 2 if x2 > x1 else x2 + node_w / 2 + 2
            # If jumping over intermediate nodes, arch softly above
            same_row = abs(x2 - x1) > (node_w + 80)
            if same_row:
                mid_x = (x1 + x2) / 2
                parts.append(f'<path d="M{x1:.1f},{y1 - node_h / 2:.1f} Q{mid_x:.1f},{y1 - node_h / 2 - 42:.1f} {x2:.1f},{y2 - node_h / 2 - 2:.1f}" fill="none" stroke="{stroke}" stroke-width="1.5"{dash}{marker_start} marker-end="url(#__ARR__)" class="gfx-edge"/>')
                if edge.label:
                    parts.append(f'<text x="{mid_x:.1f}" y="{y1 - node_h / 2 - 26:.1f}" text-anchor="middle" font-family="var(--font-mono, monospace)" font-size="9.5" fill="var(--gfx-ink-2, #4B4D55)">{_esc(edge.label)}</text>')
            else:
                parts.append(f'<line x1="{sx:.1f}" y1="{y1:.1f}" x2="{ex:.1f}" y2="{y2:.1f}" stroke="{stroke}" stroke-width="1.6"{dash}{marker_start} marker-end="url(#__ARR__)" class="gfx-edge"/>')
                if edge.label:
                    parts.append(f'<text x="{(sx + ex) / 2:.1f}" y="{y1 - 9:.1f}" text-anchor="middle" font-family="var(--font-mono, monospace)" font-size="9" fill="var(--gfx-ink-2, #4B4D55)">{_esc(edge.label)}</text>')

    # Draw nodes
    for idx, node in enumerate(spec.nodes):
        cx, cy = coords[node.id]
        stroke = TONE_STROKE.get(node.tone, TONE_STROKE["neutral"])
        fill = TONE_FILL.get(node.tone, TONE_FILL["neutral"])
        rx = "4" if spec.visual_type == "block_diagram" else "9"
        parts.append(
            f'<g class="gfx-node" style="--gfx-i:{idx}">'
            f'<rect x="{cx - node_w / 2:.1f}" y="{cy - node_h / 2:.1f}" width="{node_w}" height="{node_h}" rx="{rx}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
        )
        lines = _wrap_text(node.label, 20)
        if node.sublabel:
            parts.append(f'<text x="{cx:.1f}" y="{cy - 6:.1f}" text-anchor="middle" font-family="var(--font-sans, Inter, sans-serif)" font-size="11.5" font-weight="600" fill="var(--gfx-ink, #141416)">{_esc(lines[0])}</text>')
            parts.append(f'<text x="{cx:.1f}" y="{cy + 12:.1f}" text-anchor="middle" font-family="var(--font-mono, monospace)" font-size="9.5" fill="var(--gfx-ink-3, #767A85)">{_esc(node.sublabel[:24])}</text>')
        elif len(lines) == 2:
            parts.append(f'<text x="{cx:.1f}" y="{cy - 4:.1f}" text-anchor="middle" font-family="var(--font-sans, Inter, sans-serif)" font-size="11.5" font-weight="600" fill="var(--gfx-ink, #141416)">{_esc(lines[0])}</text>')
            parts.append(f'<text x="{cx:.1f}" y="{cy + 11:.1f}" text-anchor="middle" font-family="var(--font-sans, Inter, sans-serif)" font-size="11.5" font-weight="600" fill="var(--gfx-ink, #141416)">{_esc(lines[1])}</text>')
        else:
            parts.append(f'<text x="{cx:.1f}" y="{cy + 4:.1f}" text-anchor="middle" font-family="var(--font-sans, Inter, sans-serif)" font-size="12" font-weight="600" fill="var(--gfx-ink, #141416)">{_esc(node.label[:24])}</text>')
        parts.append('</g>')

    return width, height, "".join(parts)


def _render_architecture(spec: VisualSpec) -> tuple[int, int, str]:
    width = 680
    layer_h = 62
    gap_y = 14
    pad_top = 68
    height = pad_top + len(spec.layers) * layer_h + (len(spec.layers) - 1) * gap_y + 38
    parts = []
    for i, layer in enumerate(spec.layers):
        y = pad_top + i * (layer_h + gap_y)
        stroke = TONE_STROKE.get(layer.tone, TONE_STROKE["neutral"])
        fill = TONE_FILL.get(layer.tone, TONE_FILL["neutral"])
        parts.append(
            f'<g class="gfx-node" style="--gfx-i:{i}">'
            f'<rect x="24" y="{y}" width="{width - 48}" height="{layer_h}" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="1.3"/>'
            f'<text x="38" y="{y + 21}" font-family="var(--font-mono, monospace)" font-size="9.5" font-weight="600" fill="{stroke}">{_esc(layer.name.upper())}</text>'
        )
        m = len(layer.items)
        inner_w = width - 76
        box_gap = 10
        box_w = (inner_w - box_gap * (m - 1)) / m
        for j, item in enumerate(layer.items):
            bx = 38 + j * (box_w + box_gap)
            parts.append(
                f'<rect x="{bx:.1f}" y="{y + 29}" width="{box_w:.1f}" height="24" rx="5" '
                f'fill="var(--gfx-bg, #FFFFFF)" stroke="var(--gfx-line, rgba(17,17,19,0.12))"/>'
                f'<text x="{bx + box_w / 2:.1f}" y="{y + 44.5}" text-anchor="middle" '
                f'font-family="var(--font-sans, Inter, sans-serif)" font-size="10.5" font-weight="500" '
                f'fill="var(--gfx-ink, #141416)">{_esc(item[:22])}</text>'
            )
        parts.append('</g>')
        if i < len(spec.layers) - 1:
            parts.append(f'<line x1="{width / 2}" y1="{y + layer_h}" x2="{width / 2}" y2="{y + layer_h + gap_y}" stroke="var(--gfx-ink-3, #767A85)" stroke-width="1.3" stroke-dasharray="3 2"/>')
    return width, height, "".join(parts)


def _render_sequence(spec: VisualSpec) -> tuple[int, int, str]:
    n = len(spec.actors)
    m = len(spec.messages)
    width = max(660, n * 160 + 80)
    top_y = 70
    row_h = 40
    height = top_y + 48 + m * row_h + 38
    usable = width - 120
    xs = {actor: 60 + (usable * i / max(n - 1, 1)) for i, actor in enumerate(spec.actors)}
    parts = []
    for i, actor in enumerate(spec.actors):
        ax = xs[actor]
        parts.append(
            f'<g class="gfx-node" style="--gfx-i:{i}">'
            f'<rect x="{ax - 58:.1f}" y="{top_y}" width="116" height="30" rx="6" fill="var(--gfx-node-bg, #FFFFFF)" stroke="var(--gfx-line-strong, #8B909C)" stroke-width="1.3"/>'
            f'<text x="{ax:.1f}" y="{top_y + 19}" text-anchor="middle" font-family="var(--font-sans, Inter, sans-serif)" font-size="11" font-weight="600" fill="var(--gfx-ink, #141416)">{_esc(actor[:18])}</text>'
            f'<line x1="{ax:.1f}" y1="{top_y + 30}" x2="{ax:.1f}" y2="{height - 34}" stroke="var(--gfx-line, rgba(17,17,19,0.16))" stroke-dasharray="4 4"/>'
            f'</g>'
        )
    for idx, msg in enumerate(spec.messages):
        y = top_y + 62 + idx * row_h
        x1, x2 = xs[msg.from_actor], xs[msg.to_actor]
        stroke = TONE_STROKE.get(msg.tone, TONE_STROKE["neutral"])
        dash = ' stroke-dasharray="5 4"' if msg.dashed else ""
        if x1 == x2:
            parts.append(f'<path d="M{x1:.1f},{y} h28 v18 h-26" fill="none" stroke="{stroke}" stroke-width="1.5"{dash} marker-end="url(#__ARR__)"/>')
            parts.append(f'<text x="{x1 + 34:.1f}" y="{y + 12}" font-family="var(--font-mono, monospace)" font-size="9.5" fill="var(--gfx-ink, #141416)">{_esc(msg.label)}</text>')
        else:
            parts.append(f'<line x1="{x1:.1f}" y1="{y}" x2="{x2:.1f}" y2="{y}" stroke="{stroke}" stroke-width="1.6"{dash} marker-end="url(#__ARR__)" class="gfx-edge"/>')
            parts.append(f'<text x="{(x1 + x2) / 2:.1f}" y="{y - 7}" text-anchor="middle" font-family="var(--font-mono, monospace)" font-size="9.5" fill="var(--gfx-ink, #141416)">{_esc(msg.label)}</text>')
    return width, height, "".join(parts)


def _render_timeline(spec: VisualSpec) -> tuple[int, int, str]:
    n = len(spec.events)
    width = max(680, n * 155 + 60)
    height = 228
    axis_y = 122
    start_x, end_x = 74, width - 74
    parts = [f'<line x1="{start_x}" y1="{axis_y}" x2="{end_x}" y2="{axis_y}" stroke="var(--gfx-line-strong, #8B909C)" stroke-width="2"/>']
    for i, ev in enumerate(spec.events):
        x = start_x + (end_x - start_x) * (i / max(n - 1, 1))
        stroke = TONE_STROKE.get(ev.tone, TONE_STROKE["deep_dive"])
        parts.append(
            f'<g class="gfx-node" style="--gfx-i:{i}">'
            f'<circle cx="{x:.1f}" cy="{axis_y}" r="6" fill="{stroke}" stroke="var(--gfx-bg, #FFFFFF)" stroke-width="2"/>'
            f'<text x="{x:.1f}" y="{axis_y - 18}" text-anchor="middle" font-family="var(--font-mono, monospace)" font-size="10.5" font-weight="600" fill="{stroke}">{_esc(ev.marker)}</text>'
            f'<text x="{x:.1f}" y="{axis_y + 26}" text-anchor="middle" font-family="var(--font-sans, Inter, sans-serif)" font-size="11.5" font-weight="600" fill="var(--gfx-ink, #141416)">{_esc(ev.title[:22])}</text>'
            f'{"".join(f"""<text x="{x:.1f}" y="{axis_y + 43 + k * 13}" text-anchor="middle" font-family="var(--font-sans, Inter, sans-serif)" font-size="9.5" fill="var(--gfx-ink-3, #767A85)">{_esc(ln)}</text>""" for k, ln in enumerate(_wrap_text(ev.detail, 20)))}'
            f'</g>'
        )
    return width, height, "".join(parts)


def _render_comparison(spec: VisualSpec) -> tuple[int, int, str]:
    width = 680
    row_h = 44
    top_y = 66
    height = top_y + 34 + len(spec.rows) * row_h + 34
    col0, col1, col2 = 24, 194, 434
    parts = [
        f'<rect x="24" y="{top_y}" width="{width - 48}" height="30" rx="6" fill="var(--gfx-surface-muted, #F2F0EB)"/>',
        f'<text x="{col0 + 12}" y="{top_y + 19}" font-family="var(--font-mono, monospace)" font-size="10" font-weight="600" fill="var(--gfx-ink-3, #767A85)">CRITERION</text>',
        f'<text x="{col1 + 12}" y="{top_y + 19}" font-family="var(--font-sans, Inter, sans-serif)" font-size="11.5" font-weight="600" fill="var(--gfx-ink, #141416)">{_esc(spec.columns[0])}</text>',
        f'<text x="{col2 + 12}" y="{top_y + 19}" font-family="var(--font-sans, Inter, sans-serif)" font-size="11.5" font-weight="600" fill="var(--gfx-ink, #141416)">{_esc(spec.columns[1])}</text>',
    ]
    for i, r in enumerate(spec.rows):
        y = top_y + 36 + i * row_h
        left_c = "var(--c-bridge, #0D9488)" if r.advantage == "left" else "var(--gfx-ink-2, #4B4D55)"
        right_c = "var(--c-bridge, #0D9488)" if r.advantage == "right" else "var(--gfx-ink-2, #4B4D55)"
        parts.append(
            f'<g class="gfx-node" style="--gfx-i:{i}">'
            f'<line x1="24" y1="{y + row_h - 4}" x2="{width - 24}" y2="{y + row_h - 4}" stroke="var(--gfx-line, rgba(17,17,19,0.08))"/>'
            f'<text x="{col0 + 12}" y="{y + 22}" font-family="var(--font-mono, monospace)" font-size="10.5" fill="var(--gfx-ink, #141416)">{_esc(r.criterion[:22])}</text>'
            f'<text x="{col1 + 12}" y="{y + 22}" font-family="var(--font-sans, Inter, sans-serif)" font-size="11" font-weight="{"600" if r.advantage == "left" else "400"}" fill="{left_c}">{_esc(r.left[:32])}</text>'
            f'<text x="{col2 + 12}" y="{y + 22}" font-family="var(--font-sans, Inter, sans-serif)" font-size="11" font-weight="{"600" if r.advantage == "right" else "400"}" fill="{right_c}">{_esc(r.right[:32])}</text>'
            f'</g>'
        )
    return width, height, "".join(parts)


def _render_bar_chart(spec: VisualSpec) -> tuple[int, int, str]:
    width = 660
    height = 250
    plot_x, plot_y, plot_w, plot_h = 62, 74, width - 94, 126
    max_val = max(b.value for b in spec.bars)
    parts = []
    for k in range(5):
        gy = plot_y + plot_h - (plot_h * k / 4)
        gv = max_val * k / 4
        parts.append(f'<line x1="{plot_x}" y1="{gy:.1f}" x2="{plot_x + plot_w}" y2="{gy:.1f}" stroke="var(--gfx-line, rgba(17,17,19,0.09))"/>')
        parts.append(f'<text x="{plot_x - 8}" y="{gy + 3:.1f}" text-anchor="end" font-family="var(--font-mono, monospace)" font-size="9" fill="var(--gfx-ink-3, #767A85)">{gv:.0f}</text>')
    n = len(spec.bars)
    slot = plot_w / n
    bar_w = min(68, slot * 0.56)
    for i, b in enumerate(spec.bars):
        bh = (b.value / max_val) * plot_h
        bx = plot_x + slot * i + (slot - bar_w) / 2
        by = plot_y + plot_h - bh
        color = TONE_STROKE.get(b.tone, TONE_STROKE["deep_dive"])
        val_txt = f"{b.value:g}{spec.unit}"
        parts.append(
            f'<g class="gfx-node" style="--gfx-i:{i}">'
            f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" rx="4" fill="{color}" opacity="0.88"/>'
            f'<text x="{bx + bar_w / 2:.1f}" y="{by - 6:.1f}" text-anchor="middle" font-family="var(--font-mono, monospace)" font-size="9.5" font-weight="600" fill="var(--gfx-ink, #141416)">{_esc(b.annotation or val_txt)}</text>'
            f'<text x="{bx + bar_w / 2:.1f}" y="{plot_y + plot_h + 17}" text-anchor="middle" font-family="var(--font-sans, Inter, sans-serif)" font-size="10.5" fill="var(--gfx-ink-2, #4B4D55)">{_esc(b.label[:16])}</text>'
            f'</g>'
        )
    return width, height, "".join(parts)


_DISPATCH = {
    "flowchart": _render_flow_or_block,
    "block_diagram": _render_flow_or_block,
    "architecture": _render_architecture,
    "sequence": _render_sequence,
    "timeline": _render_timeline,
    "comparison": _render_comparison,
    "bar_chart": _render_bar_chart,
}


@lru_cache(maxsize=128)
def _render_cached(canonical_json: str) -> str:
    spec = VisualSpec.model_validate_json(canonical_json)
    w, h, body = _DISPATCH[spec.visual_type](spec)
    return _svg_shell(spec, w, h, body)


def render_svg(raw_or_spec: dict | VisualSpec) -> str:
    """Validate and deterministically render a visual spec dict or VisualSpec into SVG markup."""
    spec = raw_or_spec if isinstance(raw_or_spec, VisualSpec) else validate_spec(raw_or_spec)
    canonical = json.dumps(spec.model_dump(by_alias=True), sort_keys=True, separators=(",", ":"))
    return _render_cached(canonical)
