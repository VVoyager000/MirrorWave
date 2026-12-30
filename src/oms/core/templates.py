from __future__ import annotations

from typing import Any

import yaml

from oms.core.config import PRESETS_DIR, Settings
from oms.core.user_config import load_user_config, save_user_config


def list_studio_templates() -> list[dict[str, Any]]:
    """加载 presets/templates/*.yaml 中的全部差异化公版一键模板。"""
    tdir = PRESETS_DIR / "templates"
    if not tdir.exists():
        return []
    out: list[dict[str, Any]] = []
    for f in sorted(tdir.glob("*.yaml")):
        try:
            data = yaml.safe_load(f.read_text(encoding="utf-8"))
            if isinstance(data, dict) and data.get("template_id"):
                out.append(data)
        except Exception:
            continue
    return out


def get_studio_template(template_id: str) -> dict[str, Any] | None:
    for item in list_studio_templates():
        if item.get("template_id") == template_id:
            return item
    return None


def apply_studio_template(settings: Settings, template_id: str) -> dict[str, Any]:
    """
    一键套用差异化视觉与口吻模板：
    同步更新 user_config.yaml 中的 active_template、visual_theme（驱动 Remotion 与 FFmpeg 渲染器）、
    以及 writer_tone_hint（驱动脚本风格），避免与他人的成片风格雷同。
    """
    tpl = get_studio_template(template_id)
    if not tpl:
        raise KeyError(f"Template not found: {template_id}")

    ucfg = load_user_config(settings)
    updates = {
        "active_template": template_id,
        "visual_theme": tpl.get("visual_theme") or {},
        "writer_tone_hint": str(tpl.get("writer_tone_hint") or ""),
        "default_cover_palette": tpl.get("cover_palette") or {},
    }
    saved = save_user_config(settings, updates)
    return {
        "status": "APPLIED",
        "template_id": template_id,
        "template": tpl,
        "config": saved,
        "previous_template": ucfg.get("active_template", ""),
    }
