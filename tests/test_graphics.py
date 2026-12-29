import unittest

from pydantic import ValidationError

from grip_graphics import (
    SUPPORTED_VISUAL_TYPES,
    list_templates,
    render_svg,
    validate_spec,
)


class GripGraphicsEngineTests(unittest.TestCase):
    def test_all_templates_render_deterministic_accessible_svg(self):
        templates = list_templates()
        self.assertGreaterEqual(len(templates), 6)
        rendered_types = set()

        for tpl in templates:
            svg1 = render_svg(tpl["spec"])
            svg2 = render_svg(tpl["spec"])
            self.assertEqual(svg1, svg2, "Renderer must be deterministic")
            self.assertTrue(svg1.startswith("<svg"))
            self.assertIn("<title", svg1)
            self.assertIn("<desc", svg1)
            self.assertIn('role="img"', svg1)
            rendered_types.add(tpl["visual_type"])

        # Confirm block_diagram works too -> covers all 7 supported visual types!
        block_spec = {
            "schema_version": "1.0",
            "visual_type": "block_diagram",
            "title": "Test Block",
            "description": "Two connected hardware blocks.",
            "nodes": [
                {"id": "a", "label": "MCU", "tone": "bridge"},
                {"id": "b", "label": "Radio", "tone": "deep_dive"},
            ],
            "edges": [{"from": "a", "to": "b", "label": "SPI"}],
        }
        self.assertIn("<svg", render_svg(block_spec))
        rendered_types.add("block_diagram")
        self.assertEqual(rendered_types, set(SUPPORTED_VISUAL_TYPES))

    def test_rejects_malformed_edges_and_unknown_fields(self):
        with self.assertRaises(ValidationError):
            validate_spec({
                "schema_version": "1.0",
                "visual_type": "flowchart",
                "title": "Bad Edge",
                "description": "Edge references nonexistent node.",
                "nodes": [
                    {"id": "a", "label": "A"},
                    {"id": "b", "label": "B"},
                ],
                "edges": [{"from": "a", "to": "missing"}],
            })

        with self.assertRaises(ValidationError):
            validate_spec({
                "schema_version": "1.0",
                "visual_type": "flowchart",
                "title": "Unknown Field",
                "description": "Should reject unexpected key.",
                "nodes": [{"id": "a", "label": "A"}, {"id": "b", "label": "B"}],
                "injected_hack": True,
            })

    def test_xml_escapes_script_payloads(self):
        svg = render_svg({
            "schema_version": "1.0",
            "visual_type": "flowchart",
            "title": "<script>alert(1)</script>",
            "description": "Safety check.",
            "nodes": [
                {"id": "a", "label": "<img onerror=x>"},
                {"id": "b", "label": "Safe"},
            ],
        })
        self.assertNotIn("<script>", svg)
        self.assertNotIn("<img ", svg)
        self.assertIn("&lt;script&gt;", svg)


if __name__ == "__main__":
    unittest.main()
