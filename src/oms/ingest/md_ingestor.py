from __future__ import annotations

import hashlib
import json
import re
import shutil
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx
import yaml

from oms.core.config import Settings, assert_writable_path
from oms.core.db import StudioDB
from oms.core.paths import EpisodePaths, build_episode_folder_name
from oms.core.tracks import get_track_spec, infer_track_profile

URL_LINE_RE = re.compile(r"^url\s*:?\s*[\"']?(https?://[^\s\"']+)[\"']?", re.IGNORECASE | re.MULTILINE)
TITLE_LINE_RE = re.compile(r"^(?:title\s*:\s*|#\s+)(.+)$", re.IGNORECASE | re.MULTILINE)
YT_ID_RE = re.compile(
    r"(?:https?://)?(?:www\.)?(?:youtube\.com|youtu\.be)/(?:watch\?v=|embed/|v/|shorts/)?([\w-]{11})"
)
DATE_PREFIX_RE = re.compile(r"(\d{4}-\d{2}-\d{2})")
FRONTMATTER_RE = re.compile(r"^---\s*\r?\n(.*?)\r?\n---\s*(?:\r?\n|$)", re.DOTALL)


def normalize_topic_key(text: str) -> str:
    s = re.sub(r"^\d{4}-\d{2}-\d{2}\s*[-_]\s*", "", (text or "").strip())
    s = re.sub(r"[\s\-_.,!?;:'\"()\[\]【】（）《》]+", "", s)
    return s.casefold()


@dataclass
class MarkdownIntakeMeta:
    source_file: str
    title: str
    topic_key: str
    source_url: str = ""
    channel: str = ""
    publish_date: str = ""
    duration_seconds: int = 0
    key_highlight: str = ""
    scores: dict[str, float] = field(default_factory=dict)
    youtube_ids: list[str] = field(default_factory=list)
    domain_profile: str = "tech_ai"
    char_count: int = 0
    already_processed_in_notes: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _parse_frontmatter(raw: str) -> dict[str, Any]:
    m = FRONTMATTER_RE.match(raw)
    if not m:
        return {}
    block = m.group(1)
    try:
        parsed = yaml.safe_load(block)
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        pass
    out: dict[str, Any] = {}
    for line in block.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            out[k.strip()] = v.strip().strip("\"'")
    return out


def _safe_float(val: Any) -> float:
    try:
        return float(val)
    except Exception:
        return 0.0


def _safe_int(val: Any) -> int:
    try:
        return int(float(val))
    except Exception:
        return 0


def parse_markdown_intake(md_path: Path, settings: Settings) -> MarkdownIntakeMeta:
    raw = md_path.read_text(encoding="utf-8", errors="ignore")
    fm = _parse_frontmatter(raw)
    head = "\n".join(raw.splitlines()[:25])

    source_url = str(fm.get("url") or "").strip().strip("\"'")
    if not source_url:
        um = URL_LINE_RE.search(head)
        source_url = um.group(1).strip() if um else ""

    channel = str(fm.get("channel") or "").strip().strip("\"'")
    publish_date = str(fm.get("publish_date") or "").strip().strip("\"'")
    duration_seconds = _safe_int(fm.get("durationSeconds") or fm.get("duration_seconds"))
    key_highlight = str(fm.get("key_highlight") or "").strip().strip("\"'")

    fm_title = str(fm.get("title") or "").strip().strip("\"'")
    tm = TITLE_LINE_RE.search(head)
    clean_stem = re.sub(r"^\d{4}-\d{2}-\d{2}\s*[-_]\s*", "", md_path.stem).split(".md_")[0].strip()
    title = fm_title or (tm.group(1).strip().strip("\"'") if tm else "") or clean_stem or md_path.stem

    yt_ids: list[str] = []
    for text_src in (source_url, raw):
        for m in YT_ID_RE.finditer(text_src or ""):
            if m.group(1) not in yt_ids:
                yt_ids.append(m.group(1))

    scores = {
        "overall_value_score": _safe_float(fm.get("overall_value_score")),
        "hype_score": _safe_float(fm.get("hype_score")),
        "investor_score": _safe_float(fm.get("investor_score")),
        "tech_trend_score": _safe_float(fm.get("tech_trend_score")),
        "architect_score": _safe_float(fm.get("architect_score")),
    }
    tags_text = " ".join(str(fm.get(k) or "") for k in ("tags", "ai_value_tag", "investor_value_tag", "architect_value_tag"))
    domain_profile = infer_track_profile(
        settings,
        f"{title}\n{channel}\n{key_highlight}\n{raw[:2000]}",
        tech_score=scores["tech_trend_score"],
        investor_score=scores["investor_score"],
        architect_score=scores["architect_score"],
        tags_text=tags_text,
    )

    notes_idx = raw.find("我的笔记")
    already_processed = bool(
        notes_idx != -1 and any(tok in raw[notes_idx:] for tok in ("字幕原文", "封面底图", "!["))
    )

    return MarkdownIntakeMeta(
        source_file=str(md_path),
        title=title,
        topic_key=title,
        source_url=source_url,
        channel=channel,
        publish_date=publish_date,
        duration_seconds=duration_seconds,
        key_highlight=key_highlight,
        scores=scores,
        youtube_ids=yt_ids,
        domain_profile=domain_profile,
        char_count=len(raw),
        already_processed_in_notes=already_processed,
    )


def _build_episode_id(md_path: Path, meta: MarkdownIntakeMeta) -> str:
    dm = DATE_PREFIX_RE.search(md_path.name)
    date_part = dm.group(1).replace("-", "") if dm else datetime.now().strftime("%Y%m%d")
    seed = (meta.youtube_ids[0] if meta.youtube_ids else "") or meta.source_url or meta.title or md_path.name
    h = hashlib.sha256(seed.encode("utf-8")).hexdigest()[:6]
    slug = re.sub(r"[^A-Za-z0-9]+", "_", meta.title).strip("_").lower()[:16]
    return f"ep_{date_part}_{slug}_{h}" if slug else f"ep_{date_part}_{h}"


def download_youtube_thumbs(yt_ids: list[str], target_dir: Path, data_root: Path) -> list[str]:
    saved: list[str] = []
    safe_dir = assert_writable_path(target_dir, data_root)
    safe_dir.mkdir(parents=True, exist_ok=True)
    with httpx.Client(timeout=12.0, follow_redirects=True) as client:
        for idx, vid in enumerate(yt_ids, start=1):
            dst = assert_writable_path(
                safe_dir / ("yt_thumb_orig.jpg" if idx == 1 else f"yt_thumb_{idx:02d}_{vid}.jpg"),
                data_root,
            )
            if dst.exists() and dst.stat().st_size > 2000:
                saved.append(str(dst))
                continue
            for q in ("maxresdefault", "sddefault", "hqdefault"):
                try:
                    resp = client.get(f"https://img.youtube.com/vi/{vid}/{q}.jpg")
                    if resp.status_code == 200 and len(resp.content) > 2000:
                        dst.write_bytes(resp.content)
                        saved.append(str(dst))
                        break
                except Exception:
                    continue
    return saved


def ingest_markdown_file(
    *,
    md_path: Path,
    db: StudioDB,
    settings: Settings,
    download_thumbs: bool = False,
    track_override: str | None = None,
) -> dict[str, Any]:
    if not md_path.exists():
        raise FileNotFoundError(f"Markdown file not found: {md_path}")
    meta = parse_markdown_intake(md_path, settings)
    if track_override:
        meta.domain_profile = track_override
    norm_key = normalize_topic_key(meta.topic_key)

    for ep in db.list_episodes(limit=500):
        refs = json.loads(ep.get("source_refs_json") or "[]")
        if meta.source_url and meta.source_url in refs:
            return {"status": "SKIPPED_EXISTS", "episode_id": ep["episode_id"], "meta": meta.to_dict()}
        if norm_key and normalize_topic_key(ep.get("topic_key", "")) == norm_key:
            return {"status": "SKIPPED_EXISTS", "episode_id": ep["episode_id"], "meta": meta.to_dict()}

    episode_id = _build_episode_id(md_path, meta)
    spec = get_track_spec(settings, meta.domain_profile)
    folder_name = build_episode_folder_name(episode_id, meta.title)
    ep_dir = assert_writable_path(settings.production_layer_dir / spec.workshop_folder / folder_name, settings.data_root)
    ep_paths = EpisodePaths(ep_dir).ensure_all(settings.data_root)

    dst_md = assert_writable_path(ep_paths.raw_dir / md_path.name, settings.data_root)
    shutil.copy2(md_path, dst_md)
    thumbs = download_youtube_thumbs(meta.youtube_ids, ep_paths.raw_dir, settings.data_root) if (download_thumbs and meta.youtube_ids) else []

    payload = {**meta.to_dict(), "episode_id": episode_id, "copied_md_path": str(dst_md), "downloaded_thumbs": thumbs}
    (ep_paths.raw_dir / "intake_meta.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    refs = [str(md_path)] + ([meta.source_url] if meta.source_url else [])
    row = db.upsert_episode(
        episode_id=episode_id,
        topic_key=meta.topic_key,
        title=meta.title,
        workspace_dir=ep_dir,
        domain_profile=meta.domain_profile,
        source_refs=refs,
    )
    return {"status": "INGESTED", "episode_id": episode_id, "episode": row, "meta": payload}
