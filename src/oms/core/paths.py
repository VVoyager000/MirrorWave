from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from oms.core.config import assert_writable_path

EP_SUB_RAW = "0-原始素材"
EP_SUB_SCRIPT = "1-脚本与审稿"
EP_SUB_AUDIO_SUB = "2-配音与字幕"
EP_SUB_VISUAL_IR = "3-视觉与时间轴"
EP_SUB_EXPORTS = "4-成品与封面"
EP_SUB_PUBLISH = "5-多平台发布"
EP_SUB_QA = "9-质检抽帧"

PLATFORM_OUTBOX_NAMES = {
    "channels": "01-Channels",
    "douyin": "02-Douyin",
    "youtube": "03-YouTube",
    "bilibili": "04-Bilibili",
}


def sanitize_folder_label(text: str, max_len: int = 28) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|\r\n]+', "", text).strip()
    cleaned = re.sub(r"\s+", "_", cleaned)
    return cleaned[:max_len].strip("_") or "untitled"


def build_episode_folder_name(episode_id: str, title: str = "") -> str:
    m = re.search(r"(\d{4})(\d{2})(\d{2})", episode_id)
    if m:
        date_str = f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    else:
        date_str = datetime.now().strftime("%Y-%m-%d")
    label = sanitize_folder_label(title or episode_id, max_len=26)
    return f"{date_str}-{label}__{episode_id}"


@dataclass(frozen=True)
class EpisodePaths:
    """Unified 7-compartment episode directory contract."""

    root: Path

    @property
    def raw_dir(self) -> Path:
        return self.root / EP_SUB_RAW

    @property
    def source_video_path(self) -> Path:
        return self.raw_dir / "source_video.mp4"

    @property
    def source_thumb_path(self) -> Path:
        return self.raw_dir / "yt_thumb_orig.jpg"

    @property
    def source_subtitles_json(self) -> Path:
        return self.raw_dir / "source_subtitles.json"

    @property
    def script_dir(self) -> Path:
        return self.root / EP_SUB_SCRIPT

    @property
    def audio_sub_dir(self) -> Path:
        return self.root / EP_SUB_AUDIO_SUB

    @property
    def visual_ir_dir(self) -> Path:
        return self.root / EP_SUB_VISUAL_IR

    @property
    def exports_dir(self) -> Path:
        return self.root / EP_SUB_EXPORTS

    @property
    def covers_dir(self) -> Path:
        return self.exports_dir / "封面"

    @property
    def publish_dir(self) -> Path:
        return self.root / EP_SUB_PUBLISH

    @property
    def qa_dir(self) -> Path:
        return self.root / EP_SUB_QA

    @property
    def timeline_ir_path(self) -> Path:
        return self.visual_ir_dir / "timeline.ir.json"

    @property
    def qa_audit_path(self) -> Path:
        return self.publish_dir / "pre_publish_audit.json"

    def ensure_all(self, data_root: Path | None = None) -> "EpisodePaths":
        for d in (
            self.root,
            self.raw_dir,
            self.script_dir,
            self.audio_sub_dir,
            self.visual_ir_dir,
            self.exports_dir,
            self.covers_dir,
            self.publish_dir,
            self.qa_dir,
        ):
            assert_writable_path(d, data_root)
            d.mkdir(parents=True, exist_ok=True)
        return self
