from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from oms.core.db import StudioDB
from oms.ingest.md_ingestor import normalize_topic_key

COMMITTED_PUBLISH_MODES = {"DRAFT_ONLY", "SCHEDULED", "LIVE_UPLOAD"}
RISK_KEYWORDS = ("操作频繁", "账号异常", "安全验证", "滑块验证", "重新登录", "风险提示")
SHORT_TITLE_STRIP_RE = re.compile(r"[^\u4e00-\u9fffA-Za-z0-9\s]+")


def sanitize_short_title(title: str, max_len: int = 14) -> str:
    cleaned = SHORT_TITLE_STRIP_RE.sub(" ", title or "")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if len(cleaned) <= max_len:
        return cleaned
    return cleaned[:max_len].strip()


def compute_video_fingerprint(video_path: Path) -> str:
    size = video_path.stat().st_size
    h = hashlib.sha256()
    with video_path.open("rb") as f:
        h.update(f.read(4 * 1024 * 1024))
    return f"{size}:{h.hexdigest()[:16]}"


@dataclass
class DedupResult:
    is_duplicate: bool
    reason: str = ""
    matched_episode_id: str = ""


def check_triple_dedup(
    *,
    db: StudioDB,
    episode_id: str,
    topic_key: str,
    platform: str,
    video_fingerprint: str,
) -> DedupResult:
    recs = db.list_publish_records(platform=platform)
    norm_topic = normalize_topic_key(topic_key)
    for r in recs:
        if r.get("publish_mode") not in COMMITTED_PUBLISH_MODES:
            continue
        if r["episode_id"] == episode_id:
            return DedupResult(True, f"Episode already published on {platform}", r["episode_id"])
        if r["video_fingerprint"] == video_fingerprint:
            return DedupResult(True, f"Identical video fingerprint on {platform}", r["episode_id"])
        other = db.get_episode(r["episode_id"])
        if other and norm_topic and normalize_topic_key(other.get("topic_key", "")) == norm_topic:
            return DedupResult(True, f"Same normalized topic already published on {platform}", r["episode_id"])
    return DedupResult(False)


@dataclass
class SlotDecision:
    scheduled_at: str | None
    delivery_action: str  # SCHEDULE | SAVE_DRAFT
    reason: str


def next_available_slot(
    *,
    occupied_slots: set[str],
    now: datetime,
    slot_hours: tuple[int, ...] = (5, 17),
    max_schedule_days: int = 30,
) -> SlotDecision:
    cursor = now.replace(minute=0, second=0, microsecond=0)
    limit = now + timedelta(days=max_schedule_days)
    for day_offset in range(0, max_schedule_days + 2):
        day = cursor + timedelta(days=day_offset)
        for hr in sorted(slot_hours):
            cand = day.replace(hour=hr)
            if cand <= now + timedelta(minutes=30):
                continue
            if cand > limit:
                return SlotDecision(None, "SAVE_DRAFT", f"超过 {max_schedule_days} 天排期窗口，自动转存草稿箱")
            s = cand.strftime("%Y-%m-%d %H:%M")
            if s not in occupied_slots:
                return SlotDecision(s, "SCHEDULE", f"分配空闲档期 {s}")
    return SlotDecision(None, "SAVE_DRAFT", "排期已满，自动转存草稿箱")


@dataclass
class RiskCheckResult:
    allowed: bool
    exit_code: int = 0
    reason: str = ""


class RiskGuard:
    def __init__(self, *, daily_max: int = 6, hard_daily_ceiling: int = 20, start_hour: int = 8, end_hour: int = 23) -> None:
        self.daily_max = min(daily_max, hard_daily_ceiling)
        self.hard_daily_ceiling = hard_daily_ceiling
        self.start_hour = start_hour
        self.end_hour = end_hour

    def check_pre_flight(
        self,
        *,
        published_today: int,
        now: datetime,
        ignore_hours: bool = False,
        dry_run: bool = False,
    ) -> RiskCheckResult:
        if dry_run:
            return RiskCheckResult(True, 0, "DRY_RUN allowed")
        if not ignore_hours and not (self.start_hour <= now.hour < self.end_hour):
            return RiskCheckResult(False, 4, f"当前不在安全发布时段 ({self.start_hour:02d}:00-{self.end_hour:02d}:00)")
        if published_today >= self.daily_max:
            return RiskCheckResult(False, 0, f"今日已达发布上限 ({published_today}/{self.daily_max})")
        return RiskCheckResult(True, 0, "OK")
