"""
Strict Pydantic v2 schema for GripC0re visual specifications (`grip_graphics` v1.0).
Unknown fields, malformed relationships, duplicate IDs, and unsupported types
raise clear validation errors instead of rendering misleading diagrams.
"""

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

SCHEMA_VERSION = "1.0"

SUPPORTED_VISUAL_TYPES = (
    "flowchart",
    "block_diagram",
    "architecture",
    "sequence",
    "timeline",
    "comparison",
    "bar_chart",
)

VisualTone = Literal["neutral", "friction", "bridge", "deep_dive", "opportunity"]


class VisualNode(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(min_length=1, max_length=48)
    label: str = Field(min_length=1, max_length=64)
    sublabel: str = Field(default="", max_length=64)
    tone: VisualTone = "neutral"
    group: str = Field(default="", max_length=48)


class VisualEdge(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    from_id: str = Field(min_length=1, max_length=48, alias="from")
    to_id: str = Field(min_length=1, max_length=48, alias="to")
    label: str = Field(default="", max_length=48)
    dashed: bool = False
    bidirectional: bool = False
    tone: VisualTone = "neutral"


class ArchitectureLayer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=48)
    tone: VisualTone = "neutral"
    items: list[str] = Field(min_length=1, max_length=6)


class SequenceMessage(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    from_actor: str = Field(min_length=1, max_length=40, alias="from")
    to_actor: str = Field(min_length=1, max_length=40, alias="to")
    label: str = Field(min_length=1, max_length=64)
    dashed: bool = False
    tone: VisualTone = "neutral"


class TimelineEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    marker: str = Field(min_length=1, max_length=24)
    title: str = Field(min_length=1, max_length=48)
    detail: str = Field(default="", max_length=80)
    tone: VisualTone = "neutral"


class ComparisonRow(BaseModel):
    model_config = ConfigDict(extra="forbid")
    criterion: str = Field(min_length=1, max_length=40)
    left: str = Field(min_length=1, max_length=72)
    right: str = Field(min_length=1, max_length=72)
    advantage: Literal["left", "right", "tie", "tradeoff"] = "tradeoff"


class ChartBar(BaseModel):
    model_config = ConfigDict(extra="forbid")
    label: str = Field(min_length=1, max_length=32)
    value: float = Field(ge=0)
    tone: VisualTone = "neutral"
    annotation: str = Field(default="", max_length=32)


class VisualSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"] = SCHEMA_VERSION
    visual_type: Literal[
        "flowchart",
        "block_diagram",
        "architecture",
        "sequence",
        "timeline",
        "comparison",
        "bar_chart",
    ]
    title: str = Field(min_length=3, max_length=120)
    description: str = Field(min_length=5, max_length=320)
    direction: Literal["LR", "TB"] = "LR"
    caption: str = Field(default="", max_length=200)
    unit: str = Field(default="", max_length=24)

    # Type-specific structured payloads
    nodes: list[VisualNode] = Field(default_factory=list, max_length=12)
    edges: list[VisualEdge] = Field(default_factory=list, max_length=20)
    layers: list[ArchitectureLayer] = Field(default_factory=list, max_length=6)
    actors: list[str] = Field(default_factory=list, max_length=6)
    messages: list[SequenceMessage] = Field(default_factory=list, max_length=12)
    events: list[TimelineEvent] = Field(default_factory=list, max_length=8)
    columns: list[str] = Field(default_factory=list, max_length=2)
    rows: list[ComparisonRow] = Field(default_factory=list, max_length=8)
    bars: list[ChartBar] = Field(default_factory=list, max_length=10)
    source_note: str = Field(default="", max_length=180)

    @model_validator(mode="after")
    def _validate_structure(self) -> "VisualSpec":
        vt = self.visual_type

        if vt in ("flowchart", "block_diagram"):
            if len(self.nodes) < 2:
                raise ValueError(f"'{vt}' requires at least 2 nodes.")
            ids = [n.id for n in self.nodes]
            if len(ids) != len(set(ids)):
                raise ValueError("Node IDs must be unique.")
            id_set = set(ids)
            for edge in self.edges:
                if edge.from_id not in id_set or edge.to_id not in id_set:
                    raise ValueError(f"Edge references unknown node ID ('{edge.from_id}' -> '{edge.to_id}').")

        elif vt == "architecture":
            if len(self.layers) < 2:
                raise ValueError("'architecture' requires at least 2 layers.")

        elif vt == "sequence":
            if len(self.actors) < 2:
                raise ValueError("'sequence' requires at least 2 actors.")
            if len(self.actors) != len(set(self.actors)):
                raise ValueError("Sequence actor names must be unique.")
            if not self.messages:
                raise ValueError("'sequence' requires at least 1 message.")
            actor_set = set(self.actors)
            for msg in self.messages:
                if msg.from_actor not in actor_set or msg.to_actor not in actor_set:
                    raise ValueError(f"Message references unknown actor ('{msg.from_actor}' -> '{msg.to_actor}').")

        elif vt == "timeline":
            if len(self.events) < 2:
                raise ValueError("'timeline' requires at least 2 events.")

        elif vt == "comparison":
            if len(self.columns) != 2:
                raise ValueError("'comparison' requires exactly 2 column headers.")
            if not self.rows:
                raise ValueError("'comparison' requires at least 1 comparison row.")

        elif vt == "bar_chart":
            if len(self.bars) < 2:
                raise ValueError("'bar_chart' requires at least 2 bars.")
            if all(b.value == 0 for b in self.bars):
                raise ValueError("'bar_chart' requires at least one non-zero value.")

        return self


def validate_spec(raw: dict) -> VisualSpec:
    """Validate a raw dictionary into a typed VisualSpec."""
    return VisualSpec.model_validate(raw)
