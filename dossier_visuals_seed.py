"""
Technically accurate, schema-validated `grip_graphics` visual specifications
for GripC0re's 6 core engineering dossiers. No fabricated benchmark values.
"""

from sqlmodel import Session, select

from grip_graphics import validate_spec
from models import DossierVisual, EngineeringProblem

DOSSIER_VISUALS_SEED: dict[str, list[dict]] = {
    "sensorless-foc-low-speed": [
        {
            "placement": "how_it_works",
            "spec": {
                "schema_version": "1.0",
                "visual_type": "block_diagram",
                "direction": "LR",
                "title": "Sensorless FOC Low-Speed Transition Architecture",
                "description": "How controller firmware transitions between standstill HFI estimation and medium/high-speed flux observation.",
                "nodes": [
                    {"id": "sense", "label": "Phase Currents", "sublabel": "Inline Shunts + ADC", "tone": "neutral"},
                    {"id": "hfi", "label": "HFI Saliency", "sublabel": "0 RPM / low speed", "tone": "opportunity"},
                    {"id": "flux", "label": "Flux Observer", "sublabel": "mid / high speed", "tone": "bridge"},
                    {"id": "foc", "label": "Clarke / Park FOC", "sublabel": "Id / Iq PI Loop", "tone": "deep_dive"},
                ],
                "edges": [
                    {"from": "sense", "to": "hfi", "label": "carrier resp"},
                    {"from": "hfi", "to": "flux", "label": "handoff", "dashed": True, "tone": "friction"},
                    {"from": "flux", "to": "foc", "label": "rotor θ"},
                ],
                "caption": "Handoff between standstill HFI and back-EMF/flux tracking is the primary low-speed failure boundary.",
            },
        },
        {
            "placement": "technical_insight",
            "spec": {
                "schema_version": "1.0",
                "visual_type": "comparison",
                "title": "Open-Loop + Flux Observer vs High-Frequency Injection",
                "description": "Engineering trade-offs between standard flux observers and HFI at low RPM.",
                "columns": ["Flux Observer + Ramp", "High-Frequency Injection"],
                "rows": [
                    {"criterion": "Standstill torque", "left": "Blind open-loop startup", "right": "Closed-loop via saliency", "advantage": "right"},
                    {"criterion": "Motor compatibility", "left": "Broad (low saliency OK)", "right": "Requires magnetic saliency", "advantage": "left"},
                    {"criterion": "Acoustic noise", "left": "Quiet above handoff", "right": "Audible carrier whine", "advantage": "left"},
                    {"criterion": "Compute / ADC load", "left": "Lower CPU demand", "right": "Strict PWM/ADC timing", "advantage": "left"},
                ],
            },
        },
    ],
    "tinyml-sram-interpreter-overhead": [
        {
            "placement": "how_it_works",
            "spec": {
                "schema_version": "1.0",
                "visual_type": "architecture",
                "title": "MCU Memory Layers: Interpreter vs AOT Compiler",
                "description": "Separation between Flash model weights, static SRAM tensor arena, and bare-metal runtime.",
                "layers": [
                    {"name": "Application Layer", "tone": "opportunity", "items": ["Sensor Sampling", "Inference Trigger", "Control Action"]},
                    {"name": "Inference Execution", "tone": "friction", "items": ["Tensor Arena / Scratchpad", "Op Dispatch OR Static C"]},
                    {"name": "Target Memory (SRAM / Flash)", "tone": "deep_dive", "items": ["INT8 Weights (Flash)", "Peak Activations (SRAM)", "Call Stack"]},
                ],
                "caption": "INT8 shrinks Flash weights, while peak activation buffers and runtime state still govern SRAM limits.",
            },
        },
    ],
    "lora-aloha-collision-scaling": [
        {
            "placement": "how_it_works",
            "spec": {
                "schema_version": "1.0",
                "visual_type": "comparison",
                "title": "Pure-ALOHA vs Slotted-ALOHA LoRaWAN Trade-Offs",
                "description": "Key MAC-layer differences affecting dense LPWAN reliability and node energy.",
                "columns": ["Pure-ALOHA (Default)", "Slotted-ALOHA Overlay"],
                "rows": [
                    {"criterion": "Node synchronization", "left": "None required", "right": "Periodic beacons + guard band", "advantage": "left"},
                    {"criterion": "Collision window", "left": "Full partial-overlap risk", "right": "Aligned slot boundaries", "advantage": "right"},
                    {"criterion": "Crystal drift sensitivity", "left": "Minimal impact", "right": "Expands guard bands over temp", "advantage": "left"},
                    {"criterion": "Dense-cell scaling", "left": "Degrades early at high SF", "right": "Higher goodput potential", "advantage": "right"},
                ],
                "source_note": "Synthesized from arXiv:1811.01886 and arXiv:1902.09468.",
            },
        },
    ],
    "code-to-pcb-autorouting-gap": [
        {
            "placement": "how_it_works",
            "spec": {
                "schema_version": "1.0",
                "visual_type": "flowchart",
                "direction": "LR",
                "title": "Code-to-PCB Compilation & Validation Boundary",
                "description": "Where declarative hardware DSLs excel versus where manual layout review remains necessary.",
                "nodes": [
                    {"id": "dsl", "label": "Hardware Code", "sublabel": ".ato / TypeScript", "tone": "bridge"},
                    {"id": "net", "label": "Netlist & Rules", "sublabel": "ERC / Constraints", "tone": "deep_dive"},
                    {"id": "route", "label": "Physical Routing", "sublabel": "KiCad / Autorouter", "tone": "friction"},
                    {"id": "fab", "label": "Manufacturable PCB", "sublabel": "EMI + Thermal Check", "tone": "opportunity"},
                ],
                "edges": [
                    {"from": "dsl", "to": "net", "label": "compile"},
                    {"from": "net", "to": "route", "label": "constraints"},
                    {"from": "route", "to": "fab", "label": "manual signoff", "dashed": True},
                ],
            },
        },
    ],
    "open-logic-analyzer-decoding-limits": [
        {
            "placement": "how_it_works",
            "spec": {
                "schema_version": "1.0",
                "visual_type": "sequence",
                "title": "sigrok Streaming Capture & Decoder Pipeline",
                "description": "Message flow showing where human annotations diverge from machine-readable output.",
                "actors": ["USB Analyzer", "libsigrokdecode", "PulseView / CLI"],
                "messages": [
                    {"from": "USB Analyzer", "to": "libsigrokdecode", "label": "raw sample chunks", "tone": "neutral"},
                    {"from": "libsigrokdecode", "to": "libsigrokdecode", "label": "Python API v3 decode", "tone": "friction"},
                    {"from": "libsigrokdecode", "to": "PulseView / CLI", "label": "OUTPUT_ANN (UI text)", "dashed": True, "tone": "deep_dive"},
                    {"from": "libsigrokdecode", "to": "PulseView / CLI", "label": "OUTPUT_BINARY (scripts)", "tone": "bridge"},
                ],
                "caption": "Use OUTPUT_BINARY or OUTPUT_PYTHON for automated HIL assertions instead of scraping OUTPUT_ANN text.",
            },
        },
    ],
    "observable-bare-metal-debug-and-open-fpga": [
        {
            "placement": "how_it_works",
            "spec": {
                "schema_version": "1.0",
                "visual_type": "timeline",
                "title": "Open Bare-Metal Observability & FPGA Iteration Loop",
                "description": "Stages of low-overhead deferred logging and vendor-neutral FPGA builds.",
                "events": [
                    {"marker": "1. RTL / Code", "title": "Rust + Verilog", "detail": "Headless Git-tracked source", "tone": "neutral"},
                    {"marker": "2. Build", "title": "Yosys + nextpnr", "detail": "Open synthesis & timing P&R", "tone": "deep_dive"},
                    {"marker": "3. Instrument", "title": "RTT + defmt", "detail": "Indexed RAM ring frames", "tone": "bridge"},
                    {"marker": "4. Correlate", "title": "Unified Trace", "detail": "Open cross-domain frontier", "tone": "opportunity"},
                ],
            },
        },
    ],
}


def seed_dossier_visuals(session: Session) -> int:
    problems = {p.slug: p for p in session.exec(select(EngineeringProblem)).all()}
    existing_prob_ids = {v.problem_id for v in session.exec(select(DossierVisual)).all()}
    added = 0
    for slug, visuals in DOSSIER_VISUALS_SEED.items():
        prob = problems.get(slug)
        if not prob or prob.id in existing_prob_ids:
            continue
        for idx, item in enumerate(visuals):
            validated = validate_spec(item["spec"])
            session.add(
                DossierVisual(
                    problem_id=prob.id,
                    placement=item["placement"],
                    spec_json=validated.model_dump(by_alias=True),
                    order_index=idx,
                )
            )
            added += 1
    session.commit()
    return added
