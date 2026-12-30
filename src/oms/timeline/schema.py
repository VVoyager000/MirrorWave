from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class SubtitleItemIR(BaseModel):
    index: int
    start_ms: int
    end_ms: int
    text: str


class DualScreenScene(BaseModel):
    scene_id: str
    start_ms: int
    end_ms: int
    component: Literal[
        "SpatialModalCascade",
        "SpatialProtocolChip",
        "SpatialParadigmDuel",
        "EditorialDataBenchmark",
    ]
    eyebrow: str
    main_title: str
    visual_payload: dict[str, Any] = Field(default_factory=dict)
    sfx_in: bool = True


class OriginalHighlightIR(BaseModel):
    highlight_id: str
    timeline_insert_ms: int
    duration_ms: int
    source_start_sec: float
    source_end_sec: float
    speaker_name: str
    english_quote: str
    chinese_translation: str


class OutputRenderSpec(BaseModel):
    output_id: str
    layout: Literal["vertical_dual", "landscape_dual"]
    width: int
    height: int
    fps: int = 30
    header_title: str
    header_subtitle: str
    start_ms: int = 0
    end_ms: int = 0


class TimelineIR(BaseModel):
    """Single-IR 唯一视觉/音频契约：解耦上游脚本配音与下游 Remotion / 替代渲染器。"""

    ir_version: str = "2.0"
    episode_id: str
    title: str
    brand_theme: str = "tech_ai"
    speaker_credit: str = "Original Keynote"
    total_duration_ms: int
    audio_sample_rate: int = 48000
    audio_channels: int = 2
    master_audio_path: str
    lecture_video_path: str
    scenes: list[DualScreenScene]
    subtitles: list[SubtitleItemIR]
    original_highlights: list[OriginalHighlightIR] = Field(default_factory=list)
    outputs: list[OutputRenderSpec] = Field(default_factory=list)

    @staticmethod
    def default_dual_outputs(
        *,
        header_title: str,
        header_subtitle: str,
        duration_ms: int,
    ) -> list[OutputRenderSpec]:
        return [
            OutputRenderSpec(
                output_id="vertical_spotlight_3min",
                layout="vertical_dual",
                width=1080,
                height=1920,
                fps=30,
                header_title=header_title,
                header_subtitle=header_subtitle,
                start_ms=0,
                end_ms=duration_ms,
            ),
            OutputRenderSpec(
                output_id="landscape_16x9_dual",
                layout="landscape_dual",
                width=1920,
                height=1080,
                fps=30,
                header_title=header_title,
                header_subtitle=header_subtitle,
                start_ms=0,
                end_ms=duration_ms,
            ),
        ]
