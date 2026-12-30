from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from oms.core.config import Settings, load_preset_yaml


@dataclass(frozen=True)
class TrackSpec:
    track_id: str
    label: str
    workshop_folder: str
    inbox_folder: str
    asset_folder: str
    cover_palette_name: str
    cover_bg_top: str
    cover_bg_bottom: str
    brand_hint: str
    keywords: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["keywords"] = list(self.keywords)
        return d


def _parse_track_list(raw_tracks: list[dict[str, Any]]) -> dict[str, TrackSpec]:
    out: dict[str, TrackSpec] = {}
    for item in raw_tracks:
        tid = str(item.get("track_id") or "").strip()
        if not tid:
            continue
        out[tid] = TrackSpec(
            track_id=tid,
            label=str(item.get("label") or tid),
            workshop_folder=str(item.get("workshop_folder") or f"workshop_{tid}"),
            inbox_folder=str(item.get("inbox_folder") or f"pending_{tid}"),
            asset_folder=str(item.get("asset_folder") or tid),
            cover_palette_name=str(item.get("cover_palette_name") or "Editorial Charcoal"),
            cover_bg_top=str(item.get("cover_bg_top") or "#202020"),
            cover_bg_bottom=str(item.get("cover_bg_bottom") or "#101010"),
            brand_hint=str(item.get("brand_hint") or tid),
            keywords=tuple(str(k).lower() for k in (item.get("keywords") or []) if str(k).strip()),
        )
    return out


def load_tracks_for_settings(settings: Settings) -> dict[str, TrackSpec]:
    """动态加载用户定制的赛道列表（优先读 user_config.yaml，缺省回退 starter_profile.yaml）。"""
    import yaml

    if settings.user_config_path.exists():
        try:
            ucfg = yaml.safe_load(settings.user_config_path.read_text(encoding="utf-8")) or {}
            if isinstance(ucfg.get("tracks"), list) and ucfg["tracks"]:
                parsed = _parse_track_list(ucfg["tracks"])
                if parsed:
                    return parsed
        except Exception:
            pass
    starter = load_preset_yaml("starter_profile.yaml")
    parsed = _parse_track_list(starter.get("tracks") or [])
    if parsed:
        return parsed
    return _parse_track_list(
        [
            {
                "track_id": "tech_ai",
                "label": "Tech & AI",
                "workshop_folder": "1-TechAI_Workshop",
                "inbox_folder": "02-TechAI_Pending",
                "asset_folder": "01-TechAI",
                "cover_palette_name": "Deep Navy",
                "cover_bg_top": "#0A1F44",
                "cover_bg_bottom": "#061228",
                "brand_hint": "Tech & AI",
                "keywords": ["ai", "tech"],
            }
        ]
    )


def get_track_spec(settings: Settings, domain_profile: str | None) -> TrackSpec:
    tracks = load_tracks_for_settings(settings)
    key = (domain_profile or "").strip().lower()
    if key in tracks:
        return tracks[key]
    for spec in tracks.values():
        if key and key in spec.label.lower():
            return spec
    return next(iter(tracks.values()))


def infer_track_profile(
    settings: Settings,
    text: str,
    *,
    tech_score: float = 0.0,
    investor_score: float = 0.0,
    architect_score: float = 0.0,
    tags_text: str = "",
) -> str:
    tracks = load_tracks_for_settings(settings)
    combined = f"{tags_text}\n{text}".lower()
    scores: dict[str, float] = {}
    for tid, spec in tracks.items():
        hits = sum(1.0 for kw in spec.keywords if kw in combined)
        if tid == "tech_ai":
            hits += tech_score * 0.25
        elif tid == "finance_macro":
            hits += investor_score * 0.25
        elif tid == "architecture":
            hits += architect_score * 0.35
        scores[tid] = hits

    best_tid = max(scores, key=lambda k: scores[k])
    if scores[best_tid] <= 0.0:
        return "cognition" if "cognition" in tracks else next(iter(tracks.keys()))
    return best_tid
