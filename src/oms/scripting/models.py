from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ModulePlan(BaseModel):
    module_index: int = Field(ge=1, le=8)
    title: str = Field(min_length=2, max_length=40)
    narrative_goal: str
    target_chars: list[int] = Field(default_factory=lambda: [180, 260])
    recommended_visual: Literal[
        "SpatialModalCascade",
        "SpatialProtocolChip",
        "SpatialParadigmDuel",
        "EditorialDataBenchmark",
    ] = "SpatialModalCascade"


class NarrativePlan(BaseModel):
    core_thesis: str
    hook_angle: str
    modules: list[ModulePlan] = Field(min_length=3, max_length=6)


class ModuleScript(BaseModel):
    module_index: int = Field(ge=1, le=8)
    title: str
    tts_text: str = Field(min_length=30)
    key_quote: str = ""


class WriterOutput(BaseModel):
    hook_pattern: str = ""
    metaphors_used: list[str] = Field(default_factory=list)
    closing_pattern: str = ""
    modules: list[ModuleScript] = Field(min_length=3, max_length=6)


class ModalItem(BaseModel):
    action: str
    amount: str


class CascadePayload(BaseModel):
    right_meta: str = "PRESSURE STACK"
    card_prefix: str = "SIGNAL"
    pipeline_status: str = "SYSTEM BOTTLENECK · PRESSURE BUILDING"
    queue_badge: str = "OVERLOAD"
    btn_left: str = "Legacy Friction"
    btn_right: str = "Bottleneck"
    modals: list[ModalItem] = Field(default_factory=list)
    metric_label: str = "KEY METRIC"
    metric_status: str = "HIGH IMPACT"
    metric_value: str = "85"
    metric_unit: str = "%"
    metric_desc: str = ""
    bar_label: str = "Pressure Index"
    bar_pct: int = Field(default=88, ge=10, le=100)
    diagnosis_title: str = ""
    diagnosis_desc: str = ""


class MetricKV(BaseModel):
    k: str
    v: str


class ProtocolPayload(BaseModel):
    right_meta: str = "ARCHITECTURE"
    legacy_arc_label: str = "× LEGACY PATH (BYPASSED)"
    left_tag: str = "01 // INPUT"
    left_title: str = ""
    left_desc: str = ""
    left_status: str = "STATUS · ACTIVE"
    center_tag: str = "02 // CORE ENGINE"
    center_badge: str = "LOCKED ✓"
    center_title: str = ""
    center_hash: str = "VERIFIED MECHANISM"
    rules: list[str] = Field(default_factory=list)
    right_tag: str = "03 // OUTPUT"
    right_title: str = ""
    right_desc: str = ""
    ticket_pair: str = "OUTCOME"
    ticket_status: str = "VERIFIED ✓"
    ticket_value: str = ""
    bottom_metrics: list[MetricKV] = Field(default_factory=list)


class DuelPayload(BaseModel):
    right_meta: str = "COMPARISON"
    old_tag: str = "SIDE A · LEGACY"
    old_badge: str = "× CONSTRAINED"
    old_title: str = ""
    old_desc: str = ""
    old_steps: list[str] = Field(default_factory=list)
    old_bullets: list[str] = Field(default_factory=list)
    new_tag: str = "SIDE B · NEW PARADIGM"
    new_badge: str = "BREAKTHROUGH ✓"
    new_title: str = ""
    new_desc: str = ""
    new_flow_start: str = ""
    new_flow_end: str = ""
    new_bullets: list[str] = Field(default_factory=list)


class BenchmarkPoint(BaseModel):
    label: str
    pct: int = Field(ge=5, le=100)
    display: str


class BenchmarkPayload(BaseModel):
    right_meta: str = "BENCHMARK"
    chart_title: str = ""
    chart_legend: str = "● KEY TREND"
    points: list[BenchmarkPoint] = Field(default_factory=list)
    kpi_eyebrow: str = "HEADLINE METRIC"
    kpi_delta: str = "KEY SHIFT"
    kpi_value: str = "92%"
    kpi_desc: str = ""
    principle_eyebrow: str = "CORE INSIGHT"
    principle_title: str = ""
    principle_lines: list[str] = Field(default_factory=list)


class VisualCardSpec(BaseModel):
    module_index: int
    component: Literal[
        "SpatialModalCascade",
        "SpatialProtocolChip",
        "SpatialParadigmDuel",
        "EditorialDataBenchmark",
    ]
    eyebrow: str
    main_title: str
    anchor_points: list[str] = Field(min_length=2, max_length=4)
    cascade: CascadePayload | None = None
    protocol: ProtocolPayload | None = None
    duel: DuelPayload | None = None
    benchmark: BenchmarkPayload | None = None


class HighlightClipSuggestion(BaseModel):
    source_start_sec: float = Field(ge=0.0)
    source_end_sec: float = Field(gt=0.0)
    speaker_name: str = "Speaker"
    english_quote: str
    chinese_translation: str
    after_module_index: int = Field(default=1, ge=1, le=6)


class PublishMetadata(BaseModel):
    short_title: str = Field(max_length=20)
    youtube_titles: list[str] = Field(default_factory=list)
    summary: str = ""
    tags: list[str] = Field(default_factory=list)


class DirectorPackage(BaseModel):
    visual_cards: list[VisualCardSpec]
    highlights: list[HighlightClipSuggestion] = Field(default_factory=list)
    metadata: PublishMetadata
