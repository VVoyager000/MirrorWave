from __future__ import annotations

import importlib.util
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from oms.core.config import Settings
from oms.core.paths import EpisodePaths
from oms.publisher.core import SlotDecision, sanitize_short_title


@dataclass
class PublishPackage:
    platform: str
    episode_id: str
    video_path: str
    cover_path: str
    title: str
    short_title: str
    description: str
    tags: list[str] = field(default_factory=list)
    scheduled_at: str | None = None
    delivery_action: str = "DRY_RUN"
    profile_dir: str = ""
    extra_options: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _format_mmss(ms: int) -> str:
    sec = max(0, int(round(ms / 1000.0)))
    return f"{sec // 60:02d}:{sec % 60:02d}"


def _build_chapters(ir_data: dict[str, Any] | None) -> str:
    if not ir_data:
        return ""
    scenes = ir_data.get("scenes") or []
    if not scenes:
        return ""
    return "\n".join(["Chapters:"] + [f"{_format_mmss(int(s.get('start_ms', 0)))} {s.get('main_title', '')}" for s in scenes])


def _select_video(ep_dir: Path, prefer: str) -> Path | None:
    ep_paths = EpisodePaths(ep_dir)
    if not ep_paths.exports_dir.exists():
        return None
    mp4s = [p for p in sorted(ep_paths.exports_dir.glob("*.mp4")) if "preview_15s" not in p.name]
    if not mp4s:
        return None
    for p in mp4s:
        if prefer in p.name.lower():
            return p
    return mp4s[0]


def _select_cover(ep_dir: Path) -> Path | None:
    ep_paths = EpisodePaths(ep_dir)
    if ep_paths.covers_dir.exists():
        imgs = [p for p in sorted(ep_paths.covers_dir.iterdir()) if p.suffix.lower() in (".jpg", ".jpeg", ".png") and "preview" not in p.name.lower()]
        if imgs:
            return imgs[0]
    return None


class PlatformAdapter:
    """开放平台适配器协议：社区或独立外部插件只需继承并实现 execute_delivery() 即可热插拔挂载。"""

    platform: str = "base"
    display_name: str = "Base Adapter"
    prefer_layout: str = "vertical"
    slot_hours: tuple[int, ...] = (5, 17)
    is_external_plugin: bool = False
    supports_live_upload: bool = False

    def build_package(
        self,
        *,
        episode: dict[str, Any],
        ep_dir: Path,
        profile_root: Path,
        slot: SlotDecision,
        mode: str,
    ) -> PublishPackage:
        video = _select_video(ep_dir, self.prefer_layout)
        if not video:
            raise FileNotFoundError(f"Episode {episode['episode_id']} has no rendered MP4 in 4-成品与封面")
        cover = _select_cover(ep_dir)
        ep_paths = EpisodePaths(ep_dir)
        ir_data = json.loads(ep_paths.timeline_ir_path.read_text(encoding="utf-8")) if ep_paths.timeline_ir_path.exists() else None

        title = str(episode.get("title") or episode["episode_id"])
        stance = str(episode.get("human_stance") or "").strip()
        chapters = _build_chapters(ir_data)
        desc = "\n\n".join(p for p in (stance, chapters) if p) or title

        if mode == "DRY_RUN":
            action, sched = "DRY_RUN", slot.scheduled_at
        elif mode == "DRAFT_ONLY":
            action, sched = "SAVE_DRAFT", None
        else:
            action, sched = slot.delivery_action, slot.scheduled_at

        return PublishPackage(
            platform=self.platform,
            episode_id=episode["episode_id"],
            video_path=str(video),
            cover_path=str(cover) if cover else "",
            title=title,
            short_title=sanitize_short_title(title, max_len=14),
            description=desc,
            tags=["AI", "Tech", "DeepDive"],
            scheduled_at=sched,
            delivery_action=action,
            profile_dir=str(profile_root / self.platform),
            extra_options=self._platform_options(),
        )

    def _platform_options(self) -> dict[str, Any]:
        return {}

    def execute_delivery(self, package: PublishPackage, *, mode: str) -> dict[str, Any]:
        """核心开源仓默认输出标准交付包 JSON；官方 API 或外部插件可覆写为真实上传逻辑。"""
        return {
            "executed": False,
            "status": "PACKAGE_EXPORTED",
            "detail": f"{self.platform} 标准交付包已生成（如需真实上传请挂载对应平台插件）",
        }


class WeChatChannelsPackageAdapter(PlatformAdapter):
    platform = "channels"
    display_name = "WeChat Channels (Package)"
    prefer_layout = "vertical"
    slot_hours = (5, 17)

    def _platform_options(self) -> dict[str, Any]:
        return {
            "cover_mode": "tile_flat",
            "location": "不显示位置",
            "declare_original": True,
            "annotation": "个人观点，仅供参考",
            "max_schedule_days": 30,
        }


class DouyinPackageAdapter(PlatformAdapter):
    platform = "douyin"
    display_name = "Douyin (Package)"
    prefer_layout = "vertical"
    slot_hours = (5, 17)

    def _platform_options(self) -> dict[str, Any]:
        return {"cover_ratio": "3:4", "max_schedule_days": 14}


class YouTubeOfficialAdapter(PlatformAdapter):
    platform = "youtube"
    display_name = "YouTube (Official API Ready)"
    prefer_layout = "landscape"
    slot_hours = (18,)

    def _platform_options(self) -> dict[str, Any]:
        return {"privacy_status": "private", "category_id": "28", "auto_chapters": True}


class BilibiliPackageAdapter(PlatformAdapter):
    platform = "bilibili"
    display_name = "Bilibili (Package)"
    prefer_layout = "landscape"
    slot_hours = (18,)

    def _platform_options(self) -> dict[str, Any]:
        return {"tid": 188, "copyright": 1, "draft_box": True}


def discover_adapters(settings: Settings) -> dict[str, PlatformAdapter]:
    """加载内置核心适配器 + 自动发现外部独立插件目录中的 plugin.py（零侵入热插拔）。"""
    registry: dict[str, PlatformAdapter] = {
        "channels": WeChatChannelsPackageAdapter(),
        "douyin": DouyinPackageAdapter(),
        "youtube": YouTubeOfficialAdapter(),
        "bilibili": BilibiliPackageAdapter(),
    }

    for pdir in settings.parsed_plugin_dirs:
        if not pdir.exists() or not pdir.is_dir():
            continue
        candidates = list(pdir.glob("*/plugin.py"))
        if (pdir / "plugin.py").exists():
            candidates.append(pdir / "plugin.py")
        for plugin_file in candidates:
            try:
                spec = importlib.util.spec_from_file_location(f"oms_ext_{plugin_file.parent.name}", str(plugin_file))
                if not spec or not spec.loader:
                    continue
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                factory = getattr(mod, "register_adapters", None)
                if callable(factory):
                    ext_adapters = factory(settings)
                    for adapter in ext_adapters:
                        adapter.is_external_plugin = True
                        registry[adapter.platform] = adapter
            except Exception:
                continue
    return registry
