"""Internal graphics engine (`grip_graphics`) template and live preview routes."""

from fastapi import APIRouter, HTTPException

import config
from grip_graphics import RENDERER_VERSION, SCHEMA_VERSION, list_templates, render_svg, validate_spec
from schemas import GraphicsPreviewRequest

router = APIRouter(tags=["graphics"])


@router.get("/api/graphics/templates")
def graphics_templates():
    return {
        "schema_version": SCHEMA_VERSION,
        "renderer_version": RENDERER_VERSION,
        "templates": list_templates(),
        "word_limits": {
            "target_min": config.DOSSIER_WORD_TARGET_MIN,
            "target_max": config.DOSSIER_WORD_TARGET_MAX,
            "hard_max": config.DOSSIER_WORD_HARD_MAX,
            "summary_max": config.DOSSIER_SUMMARY_MAX_WORDS,
        },
    }


@router.post("/api/graphics/preview")
def graphics_preview(payload: GraphicsPreviewRequest):
    try:
        spec = validate_spec(payload.spec)
        svg = render_svg(spec)
        return {
            "valid": True,
            "schema_version": spec.schema_version,
            "renderer_version": RENDERER_VERSION,
            "visual_type": spec.visual_type,
            "svg": svg,
        }
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Invalid visual specification: {exc}") from exc
