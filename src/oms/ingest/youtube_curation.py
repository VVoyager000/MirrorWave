from __future__ import annotations

import hashlib
import json
import re
import shutil
import tempfile
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable

import httpx

from oms.core.config import Settings, assert_writable_path
from oms.core.db import StudioDB
from oms.core.hardware import find_ffmpeg_binary
from oms.core.paths import EpisodePaths
from oms.core.tracks import get_track_spec, load_tracks_for_settings
from oms.core.user_config import load_user_config
from oms.ingest.md_ingestor import (
    DATE_PREFIX_RE,
    download_youtube_thumbs,
    normalize_topic_key,
    parse_markdown_intake,
)

_TRAD_TO_SIMP = str.maketrans("積飯張雲後創業掃說觀談湯飛鵬財經視訊頻檔", "积饭张云后创业扫说观谈汤飞鹏财经视频频档")
_AUTO_DUB_EXCLUSIONS = {"ar-orig", "bn-orig", "hi-orig", "id-orig", "pt-orig", "es-orig", "fr-orig", "ru-orig"}
VTT_TS_RE = re.compile(r"(\d{2}):(\d{2}):(\d{2})[.,](\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})[.,](\d{3})")
VTT_TAG_RE = re.compile(r"<[^>]+>")


class YouTubeRateLimitError(RuntimeError):
    """HTTP 429 rate-limit exception: stop immediately with zero fail-count penalty."""


def normalize_channel(name: str) -> str:
    return re.sub(r"\s+", "", (name or "").translate(_TRAD_TO_SIMP)).casefold()


def is_exempt_cover_channel(channel: str, settings: Settings) -> bool:
    ucfg = load_user_config(settings)
    exempt = {normalize_channel(c) for c in ((ucfg.get("curation") or {}).get("exempt_cover_channels") or [])}
    return normalize_channel(channel) in exempt


def is_source_swap_channel(channel: str, settings: Settings) -> bool:
    ucfg = load_user_config(settings)
    swaps = {normalize_channel(c) for c in ((ucfg.get("curation") or {}).get("source_swap_channels") or [])}
    return normalize_channel(channel) in swaps


def compute_viral_weight(scores: dict[str, float], filename: str, settings: Settings, today: date | None = None) -> float:
    ucfg = load_user_config(settings)
    wf = (ucfg.get("curation") or {}).get("weight_formula") or {}
    m_ov = float(wf.get("overall_multiplier", 4.0))
    m_hy = float(wf.get("hype_multiplier", 3.0))
    m_dom = float(wf.get("domain_multiplier", 2.0))

    overall = min(10.0, max(0.0, float(scores.get("overall_value_score", 0.0))))
    hype = min(10.0, max(0.0, float(scores.get("hype_score", 0.0))))
    dom = min(
        10.0,
        max(
            0.0,
            float(scores.get("investor_score", 0.0)),
            float(scores.get("tech_trend_score", 0.0)),
            float(scores.get("architect_score", 0.0)),
        ),
    )
    ref = today or date.today()
    fresh = 2.0
    dm = DATE_PREFIX_RE.search(filename)
    if dm:
        try:
            delta = (ref - datetime.strptime(dm.group(1), "%Y-%m-%d").date()).days
            fresh = 10.0 if delta <= 0 else (7.0 if delta == 1 else (4.0 if delta == 2 else 2.0))
        except ValueError:
            pass
    return round(overall * m_ov + hype * m_hy + dom * m_dom + fresh, 1)


@dataclass
class CurationCandidate:
    candidate_id: str
    md_path: str
    filename: str
    title: str
    channel: str
    source_url: str
    video_id: str
    track_id: str
    track_label: str
    viral_weight: float
    duration_seconds: int
    key_highlight: str
    exempt_cover: bool
    needs_source_swap: bool
    scores: dict[str, float] = field(default_factory=dict)
    status: str = "CANDIDATE"
    reason: str = ""
    rank: int = 0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class CurationIndexStore:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.index_dir = assert_writable_path(settings.curation_index_dir, settings.data_root)
        self.index_dir.mkdir(parents=True, exist_ok=True)
        self.processed_path = self.index_dir / "processed-index.json"
        self.excluded_path = self.index_dir / "excluded.json"

    def load_index(self) -> dict[str, Any]:
        if self.processed_path.exists():
            try:
                data = json.loads(self.processed_path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    data.setdefault("items", [])
                    data.setdefault("channel_failures", {})
                    data.setdefault("permanently_excluded_channels", [])
                    return data
            except Exception:
                pass
        return {"version": "1.0", "items": [], "channel_failures": {}, "permanently_excluded_channels": []}

    def save_index(self, data: dict[str, Any]) -> None:
        assert_writable_path(self.processed_path, self.settings.data_root)
        self.processed_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def find_entry(self, data: dict[str, Any], *, md_id: str, video_id: str) -> dict[str, Any] | None:
        for item in data.get("items", []):
            if (md_id and item.get("md_id") == md_id) or (video_id and item.get("video_id") == video_id):
                return item
        return None

    def upsert_entry(self, entry: dict[str, Any]) -> dict[str, Any]:
        data = self.load_index()
        ex = self.find_entry(data, md_id=str(entry.get("md_id") or ""), video_id=str(entry.get("video_id") or ""))
        if ex:
            ex.update(entry)
            out = ex
        else:
            data["items"].append(entry)
            out = entry
        self.save_index(data)
        return out

    def record_failure(
        self,
        *,
        md_id: str,
        video_id: str,
        title: str,
        channel: str,
        reason: str,
        is_rate_limit_429: bool = False,
    ) -> dict[str, Any]:
        data = self.load_index()
        entry = self.find_entry(data, md_id=md_id, video_id=video_id)
        today_s = date.today().isoformat()
        if not entry:
            entry = {"md_id": md_id, "video_id": video_id, "title": title, "channel": channel, "status": "pending_retry", "fail_count": 0, "last_fail_date": ""}
            data["items"].append(entry)
        entry["fail_reason"] = reason
        if is_rate_limit_429:
            entry["status"] = "pending_retry"
        else:
            if entry.get("last_fail_date") != today_s:
                entry["fail_count"] = int(entry.get("fail_count") or 0) + 1
                entry["last_fail_date"] = today_s
                nch = normalize_channel(channel)
                if nch:
                    cf = data.setdefault("channel_failures", {})
                    cf[nch] = int(cf.get(nch) or 0) + 1
                    if cf[nch] >= 3 and nch not in data["permanently_excluded_channels"]:
                        data["permanently_excluded_channels"].append(nch)
            entry["status"] = "removed_failed" if int(entry.get("fail_count") or 0) >= 3 else "pending_retry"
        self.save_index(data)
        return entry


def scan_youtube_candidates(
    *,
    settings: Settings,
    db: StudioDB,
    scan_dirs: list[Path] | None = None,
) -> dict[str, Any]:
    dirs = scan_dirs if scan_dirs is not None else settings.parsed_scan_dirs
    store = CurationIndexStore(settings)
    idx_data = store.load_index()
    perm_excl = set(idx_data.get("permanently_excluded_channels") or [])
    track_order = list(load_tracks_for_settings(settings).keys())

    existing_refs = " ".join(str(e.get("source_refs_json") or "") for e in db.list_episodes(limit=1000))
    raw_cands: list[CurationCandidate] = []
    pending_retry: list[CurationCandidate] = []
    skipped = 0

    for d in dirs:
        if not d.exists() or not d.is_dir():
            continue
        for md in sorted(d.glob("*.md")):
            try:
                meta = parse_markdown_intake(md, settings)
            except Exception:
                continue
            vid = meta.youtube_ids[0] if meta.youtube_ids else ""
            cid = hashlib.sha256((vid or md.name).encode("utf-8")).hexdigest()[:12]
            spec = get_track_spec(settings, meta.domain_profile)
            cand = CurationCandidate(
                candidate_id=cid,
                md_path=str(md),
                filename=md.name,
                title=meta.title,
                channel=meta.channel or "Unknown",
                source_url=meta.source_url or (f"https://www.youtube.com/watch?v={vid}" if vid else ""),
                video_id=vid,
                track_id=spec.track_id,
                track_label=spec.label,
                viral_weight=compute_viral_weight(meta.scores, md.name, settings),
                duration_seconds=meta.duration_seconds,
                key_highlight=meta.key_highlight,
                exempt_cover=is_exempt_cover_channel(meta.channel, settings),
                needs_source_swap=is_source_swap_channel(meta.channel, settings),
                scores=meta.scores,
            )
            if normalize_channel(cand.channel) in perm_excl or meta.already_processed_in_notes or (vid and vid in existing_refs):
                skipped += 1
                continue
            ent = store.find_entry(idx_data, md_id=cid, video_id=vid)
            if ent:
                if ent.get("status") == "pending_retry":
                    cand.status = "PENDING_RETRY"
                    cand.reason = str(ent.get("fail_reason") or "retry")
                    pending_retry.append(cand)
                else:
                    skipped += 1
                continue
            raw_cands.append(cand)

    # Deduplicate same topic keeping highest weight
    seen_topics: set[str] = set()
    deduped: list[CurationCandidate] = []
    for c in sorted(raw_cands, key=lambda x: x.viral_weight, reverse=True):
        nk = normalize_topic_key(c.title) or c.video_id or c.candidate_id
        if nk in seen_topics:
            skipped += 1
            continue
        seen_topics.add(nk)
        deduped.append(c)

    rank_map = {tid: i for i, tid in enumerate(track_order)}
    deduped.sort(key=lambda c: (rank_map.get(c.track_id, 99), -c.viral_weight, c.filename))
    for i, c in enumerate(deduped, start=1):
        c.rank = i

    grouped: dict[str, list[dict[str, Any]]] = {}
    for tid in track_order:
        items = [c.to_dict() for c in deduped if c.track_id == tid]
        if items:
            grouped[tid] = items

    return {
        "scan_dirs": [str(d) for d in dirs],
        "candidates": [c.to_dict() for c in deduped],
        "grouped_by_track": grouped,
        "pending_retry": [c.to_dict() for c in pending_retry],
        "counts": {"candidates": len(deduped), "pending_retry": len(pending_retry), "skipped": skipped},
    }


def _pick_subtitle_track(info: dict[str, Any]) -> tuple[str, str, str] | None:
    orig = str(info.get("language") or "en").strip().lower()
    base = orig.split("-")[0]

    def _vtt_url(fmts: list[dict[str, Any]]) -> str:
        for ext in ("vtt", "srv3", "ttml"):
            for f in fmts:
                if f.get("ext") == ext and f.get("url"):
                    return str(f["url"])
        return ""

    manual = info.get("subtitles") or {}
    for k in (orig, base, *manual.keys()):
        if k in manual and k.lower().startswith(base):
            u = _vtt_url(manual[k])
            if u:
                return ("manual", k, u)

    auto = info.get("automatic_captions") or {}
    for k in (f"{base}-orig", orig, base):
        if k in auto and k.lower() not in _AUTO_DUB_EXCLUSIONS:
            u = _vtt_url(auto[k])
            if u:
                return ("auto", k, u)
    return None


def parse_vtt_to_cues(vtt_text: str) -> list[dict[str, Any]]:
    cues: list[dict[str, Any]] = []
    lines = vtt_text.splitlines()
    i, last = 0, ""
    while i < len(lines):
        m = VTT_TS_RE.search(lines[i])
        if not m:
            i += 1
            continue
        sh, sm, ss, sms, eh, em, es, ems = [int(x) for x in m.groups()]
        start = sh * 3600 + sm * 60 + ss + sms / 1000.0
        end = eh * 3600 + em * 60 + es + ems / 1000.0
        i += 1
        buf: list[str] = []
        while i < len(lines) and lines[i].strip():
            clean = VTT_TAG_RE.sub("", lines[i]).strip().replace("&amp;", "&").replace("&nbsp;", " ")
            if clean and clean not in buf:
                buf.append(clean)
            i += 1
        txt = " ".join(buf).strip()
        if not txt or txt == last:
            continue
        if last and txt.startswith(last):
            txt = txt[len(last):].strip()
        if not txt:
            continue
        last = txt
        tot = max(0, int(start))
        h, r = divmod(tot, 3600)
        mm, s = divmod(r, 60)
        cues.append({"start_sec": round(start, 3), "end_sec": round(end, 3), "timestamp": f"{h:02d}:{mm:02d}:{s:02d}", "text": txt})
    return cues


def hydrate_episode_youtube_assets(
    *,
    episode_id: str,
    settings: Settings,
    db: StudioDB,
    download_video: bool = True,
    fetch_subtitles: bool = True,
    generate_cover: bool = True,
    progress_cb: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    import yt_dlp

    ep = db.get_episode(episode_id)
    if not ep:
        raise KeyError(f"Episode not found: {episode_id}")
    ep_dir = assert_writable_path(Path(ep["workspace_dir"]), settings.data_root)
    ep_paths = EpisodePaths(ep_dir).ensure_all(settings.data_root)
    intake_f = ep_paths.raw_dir / "intake_meta.json"
    intake = json.loads(intake_f.read_text(encoding="utf-8")) if intake_f.exists() else {}

    yt_ids = list(intake.get("youtube_ids") or [])
    url = str(intake.get("source_url") or "")
    if not url and yt_ids:
        url = f"https://www.youtube.com/watch?v={yt_ids[0]}"
    vid = yt_ids[0] if yt_ids else ""
    channel = str(intake.get("channel") or "")
    track_id = str(ep.get("domain_profile") or "tech_ai")

    sub_res: dict[str, Any] = {"status": "SKIPPED"}
    vid_res: dict[str, Any] = {"status": "SKIPPED"}
    info: dict[str, Any] = {}

    if url and ("youtube.com" in url or "youtu.be" in url):
        try:
            with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "skip_download": True, "nocheckcertificate": True}) as ydl:
                info = dict(ydl.extract_info(url, download=False) or {})
        except Exception as exc:
            if "429" in str(exc) or "Too Many Requests" in str(exc):
                raise YouTubeRateLimitError(str(exc)) from exc
            raise

        if fetch_subtitles:
            if progress_cb:
                progress_cb("抓取原声带时间轴字幕...")
            picked = _pick_subtitle_track(info)
            if picked:
                ttype, lang, sub_url = picked
                with httpx.Client(timeout=25.0, follow_redirects=True, verify=False) as client:
                    r = client.get(sub_url)
                    if r.status_code == 429:
                        raise YouTubeRateLimitError("HTTP 429 downloading subtitles")
                    r.raise_for_status()
                    cues = parse_vtt_to_cues(r.text)
                (ep_paths.raw_dir / "source_subtitles.vtt").write_text(r.text, encoding="utf-8")
                ep_paths.source_subtitles_json.write_text(
                    json.dumps({"url": url, "track_type": ttype, "lang": lang, "cues": cues}, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                sub_res = {"status": "OK", "lang": lang, "cue_count": len(cues)}
            else:
                sub_res = {"status": "NO_SUBTITLES"}

        if download_video:
            if progress_cb:
                progress_cb("下载 1080p 原视频与缩略图...")
            if vid:
                download_youtube_thumbs([vid], ep_paths.raw_dir, settings.data_root)
            if not ep_paths.source_video_path.exists():
                ffmpeg = find_ffmpeg_binary()
                with tempfile.TemporaryDirectory(prefix="oms_yt_") as td:
                    ydl_opts = {
                        "quiet": True,
                        "no_warnings": True,
                        "nocheckcertificate": True,
                        "ffmpeg_location": str(Path(ffmpeg).parent) if ffmpeg else None,
                        "format": "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080]",
                        "merge_output_format": "mp4",
                        "outtmpl": str(Path(td) / "source_video.%(ext)s"),
                    }
                    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                        ydl.download([url])
                    dl = sorted(Path(td).glob("source_video.*"), key=lambda p: p.stat().st_size, reverse=True)
                    if dl:
                        shutil.move(str(dl[0]), str(ep_paths.source_video_path))
            if ep_paths.source_video_path.exists():
                vid_res = {"status": "DOWNLOADED", "video_path": str(ep_paths.source_video_path)}

    cov_res: dict[str, Any] = {"status": "SKIPPED"}
    if generate_cover:
        if is_exempt_cover_channel(channel, settings):
            cov_res = {"status": "EXEMPT_CHANNEL"}
        else:
            from oms.cover.generator import generate_standard_cover_for_episode

            cov_res = generate_standard_cover_for_episode(
                episode_id=episode_id,
                title=str(ep.get("title") or ""),
                description=str(info.get("description") or intake.get("key_highlight") or "")[:1000],
                track_id=track_id,
                ep_paths=ep_paths,
                settings=settings,
                source_stem=episode_id,
            )

    return {"episode_id": episode_id, "subtitles": sub_res, "video": vid_res, "cover": cov_res}
