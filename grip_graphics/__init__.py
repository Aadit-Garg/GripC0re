"""
grip_graphics — Deterministic, schema-validated internal SVG graphics engine for GripC0re.

Pipeline:
  STRICT CONTENT -> STRUCTURED VISUAL SPEC (JSON) -> VALIDATION -> SVG RENDERER -> ACCESSIBLE SVG
"""

from .renderer import RENDERER_VERSION, render_svg
from .schema import SCHEMA_VERSION, SUPPORTED_VISUAL_TYPES, VisualSpec, validate_spec
from .templates import VISUAL_TEMPLATES, list_templates

__all__ = [
    "SCHEMA_VERSION",
    "RENDERER_VERSION",
    "SUPPORTED_VISUAL_TYPES",
    "VISUAL_TEMPLATES",
    "VisualSpec",
    "validate_spec",
    "render_svg",
    "list_templates",
]
