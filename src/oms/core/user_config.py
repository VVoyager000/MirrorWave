from __future__ import annotations

import copy
import io
import json
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

from oms.core.config import Settings, assert_writable_path, load_preset_yaml

# 导出 profile.zip 时强制剔除任何敏感凭据键，防止 API Key / Cookie 泄露
SENSITIVE_KEYS = {
    "gemini_api_key",
    "openai_api_key",
    "cloud_tts_api_key",
    "api_key",
    "token",
    "secret",
    "password",
    "cookie",
    "credentials",
}


def _strip_secrets(obj: Any) -> Any:
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            kl = str(k).lower()
            if any(sk in kl for sk in SENSITIVE_KEYS):
                continue
            out[k] = _strip_secrets(v)
        return out
    if isinstance(obj, list):
        return [_strip_secrets(i) for i in obj]
    return obj


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = copy.deepcopy(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(merged.get(k), dict):
            merged[k] = _deep_merge(merged[k], v)
        else:
            merged[k] = copy.deepcopy(v)
    return merged


def load_user_config(settings: Settings) -> dict[str, Any]:
    """加载用户自定义配置（user_config.yaml 覆盖 starter_profile.yaml，软件升级永不丢失）。"""
    starter = load_preset_yaml("starter_profile.yaml")
    pron = load_preset_yaml("pronunciation_map.yaml")
    starter.setdefault("pronunciation", pron)
    if settings.user_config_path.exists():
        try:
            saved = yaml.safe_load(settings.user_config_path.read_text(encoding="utf-8")) or {}
            if isinstance(saved, dict):
                return _deep_merge(starter, saved)
        except Exception:
            pass
    return starter


def save_user_config(settings: Settings, updates: dict[str, Any], *, replace: bool = False) -> dict[str, Any]:
    """持久化用户可视化定制配置（自动脱敏 + 自动建新赛道目录）。"""
    clean_updates = _strip_secrets(updates)
    merged = clean_updates if replace else _deep_merge(load_user_config(settings), clean_updates)
    target = assert_writable_path(settings.user_config_path, settings.data_root)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(yaml.safe_dump(merged, allow_unicode=True, sort_keys=False), encoding="utf-8")
    # 立即确保新自定义赛道对应的原料待选池、车间、素材库就绪
    settings.ensure_data_dirs()
    return merged


def export_sanitized_profile_zip(settings: Settings, output_zip: Path | None = None) -> bytes:
    """
    一键导出脱敏个人配置包（profile.zip）：
    包含 user_config.yaml、custom_prompts/*.txt、style_benchmarks/*.md、manifest.json，
    强制剔除所有 .env / API Key / 浏览器 Cookie / 大视频文件。
    """
    cfg = _strip_secrets(load_user_config(settings))
    manifest = {
        "format": "OpenMediaStudio-Profile",
        "version": "1.0",
        "exported_at": datetime.now().isoformat(timespec="seconds"),
        "sanitized": True,
        "track_count": len(cfg.get("tracks") or []),
    }

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        zf.writestr("user_config.yaml", yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False))
        if settings.custom_prompts_dir.exists():
            for p in sorted(settings.custom_prompts_dir.glob("*.txt")):
                zf.write(p, arcname=f"custom_prompts/{p.name}")
        if settings.custom_benchmarks_dir.exists():
            for p in sorted(settings.custom_benchmarks_dir.glob("*.md")):
                zf.write(p, arcname=f"style_benchmarks/{p.name}")

    raw_bytes = buf.getvalue()
    if output_zip is not None:
        safe_out = assert_writable_path(output_zip, settings.data_root)
        safe_out.parent.mkdir(parents=True, exist_ok=True)
        safe_out.write_bytes(raw_bytes)
    return raw_bytes


def import_sanitized_profile_zip(settings: Settings, zip_bytes: bytes) -> dict[str, Any]:
    """一键导入脱敏配置包并自动初始化全部赛道车间。"""
    imported_files: list[str] = []
    with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
        names = zf.namelist()
        if "user_config.yaml" not in names:
            raise ValueError("无效配置包：缺少 user_config.yaml")
        raw_cfg = yaml.safe_load(zf.read("user_config.yaml").decode("utf-8")) or {}
        save_user_config(settings, raw_cfg, replace=True)
        imported_files.append("user_config.yaml")

        for name in names:
            if ".." in name or name.startswith("/") or name.startswith("\\"):
                continue
            if name.startswith("custom_prompts/") and name.endswith(".txt"):
                dst = assert_writable_path(settings.custom_prompts_dir / Path(name).name, settings.data_root)
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(zf.read(name))
                imported_files.append(name)
            elif name.startswith("style_benchmarks/") and name.endswith(".md"):
                dst = assert_writable_path(settings.custom_benchmarks_dir / Path(name).name, settings.data_root)
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(zf.read(name))
                imported_files.append(name)

    return {
        "status": "IMPORTED",
        "imported_files": imported_files,
        "config": load_user_config(settings),
    }
