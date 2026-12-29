"""
Ready-to-use structured visual templates for GripC0re authors.
Selecting a template pre-populates valid schema-compliant fields inside the authoring studio.
"""

VISUAL_TEMPLATES = {
    "engineering_process": {
        "name": "Engineering Process",
        "description": "Input → Processing → Output linear or feedback flow.",
        "spec": {
            "schema_version": "1.0",
            "visual_type": "flowchart",
            "direction": "LR",
            "title": "Control Loop Pipeline",
            "description": "Signal flow from sensing through estimation to actuation.",
            "nodes": [
                {"id": "in", "label": "Sensor Input", "sublabel": "ADC / Encoder", "tone": "neutral"},
                {"id": "proc", "label": "Estimator", "sublabel": "Filter / Observer", "tone": "deep_dive"},
                {"id": "out", "label": "Actuation", "sublabel": "PWM / Output", "tone": "bridge"},
            ],
            "edges": [
                {"from": "in", "to": "proc", "label": "samples"},
                {"from": "proc", "to": "out", "label": "command"},
            ],
        },
    },
    "system_architecture": {
        "name": "System Architecture",
        "description": "Layered hardware/software stack from application to silicon.",
        "spec": {
            "schema_version": "1.0",
            "visual_type": "architecture",
            "title": "Embedded Runtime Stack",
            "description": "Layered separation between application code, runtime, and hardware.",
            "layers": [
                {"name": "Application", "tone": "opportunity", "items": ["Control Logic", "Telemetry"]},
                {"name": "Runtime / Middleware", "tone": "bridge", "items": ["Scheduler", "Protocol Stack"]},
                {"name": "Hardware & Silicon", "tone": "deep_dive", "items": ["Timers / PWM", "ADC / DMA"]},
            ],
        },
    },
    "technical_comparison": {
        "name": "Technical Comparison",
        "description": "Side-by-side comparison of Approach A versus Approach B.",
        "spec": {
            "schema_version": "1.0",
            "visual_type": "comparison",
            "title": "Approach A vs Approach B",
            "description": "Structured engineering trade-off matrix.",
            "columns": ["Approach A", "Approach B"],
            "rows": [
                {"criterion": "Memory cost", "left": "Lower static RAM", "right": "Higher runtime arena", "advantage": "left"},
                {"criterion": "Portability", "left": "Target-specific build", "right": "Cross-MCU portable", "advantage": "right"},
                {"criterion": "Latency", "left": "Deterministic", "right": "Moderate dispatch overhead", "advantage": "left"},
            ],
        },
    },
    "research_timeline": {
        "name": "Research Timeline",
        "description": "Historical evolution → current state → future direction.",
        "spec": {
            "schema_version": "1.0",
            "visual_type": "timeline",
            "title": "Method Evolution",
            "description": "Progression from baseline method to open research frontier.",
            "events": [
                {"marker": "Phase 1", "title": "Baseline", "detail": "Initial analytical approach", "tone": "neutral"},
                {"marker": "Phase 2", "title": "Current Practice", "detail": "Field-tested open tooling", "tone": "bridge"},
                {"marker": "Phase 3", "title": "Open Frontier", "detail": "Unresolved scaling question", "tone": "opportunity"},
            ],
        },
    },
    "investigation_flow": {
        "name": "Investigation Sequence",
        "description": "Problem → Hypothesis → Experiment → Verified Result.",
        "spec": {
            "schema_version": "1.0",
            "visual_type": "sequence",
            "title": "Experiment Exchange",
            "description": "Message/measurement sequence between host, probe, and target.",
            "actors": ["Host PC", "Debug Probe", "Target MCU"],
            "messages": [
                {"from": "Host PC", "to": "Debug Probe", "label": "start capture", "tone": "neutral"},
                {"from": "Debug Probe", "to": "Target MCU", "label": "poll RTT ring", "tone": "bridge"},
                {"from": "Target MCU", "to": "Debug Probe", "label": "indexed log frame", "dashed": True, "tone": "deep_dive"},
                {"from": "Debug Probe", "to": "Host PC", "label": "decoded stream", "dashed": True, "tone": "opportunity"},
            ],
        },
    },
    "bar_chart": {
        "name": "Qualitative / Measured Bar Chart",
        "description": "Simple zero-anchored comparison chart (supply only verified measurements).",
        "spec": {
            "schema_version": "1.0",
            "visual_type": "bar_chart",
            "title": "Sample Comparison Chart",
            "description": "Replace with measured bench values and cite the exact source.",
            "unit": " u",
            "bars": [
                {"label": "Baseline", "value": 100, "tone": "neutral"},
                {"label": "Method A", "value": 65, "tone": "bridge"},
                {"label": "Method B", "value": 42, "tone": "deep_dive"},
            ],
            "source_note": "Illustrative template — replace with verified measurements before publishing.",
        },
    },
}


def list_templates() -> list[dict]:
    return [
        {
            "id": key,
            "name": val["name"],
            "description": val["description"],
            "visual_type": val["spec"]["visual_type"],
            "spec": val["spec"],
        }
        for key, val in VISUAL_TEMPLATES.items()
    ]
