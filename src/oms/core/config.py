from __future__ import annotations

import os
import sys
import tempfile
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def _resolve_app_root() -> Path:
    """支持源码态运行与 PyInstaller 打包态（sys.frozen）自动定位程序根目录。"""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[3]


APP_ROOT = _resolve_app_root()
PRESETS_DIR = APP_ROOT / "presets"

# Strict allowlist + optional runtime denylist via OMS_EXTRA_FORBIDDEN_PATHS
# (Zero hardcoded local personal paths in the open-source repository.)
def _get_forbidden_prefixes() -> tuple[Path, ...]:
    extra = [p.strip() for p in os.environ.get("OMS_EXTRA_FORBIDDEN_PATHS", "").split(";") if p.strip()]
    return tuple(Path(p) for p in extra)


RESERVED_EXTERNAL_PORTS = {5678, 8000, 8001, 8188, 3000, 3001, 3030, 5432, 6333, 7997, 9880, 18000, 13000, 13001}


def _default_data_root() -> Path:
    env_val = os.environ.get("OMS_DATA_ROOT", "").strip()
    if env_val:
        return Path(env_val)
    return Path.home() / "OpenMediaStudio_Data"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=APP_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    data_root: Path = Field(default_factory=_default_data_root, alias="OMS_DATA_ROOT")
    db_path: Path | None = Field(default=None, alias="OMS_DB_PATH")
    workbench_port: int = Field(default=18100, alias="OMS_WORKBENCH_PORT")
    remotion_port: int = Field(default=13100, alias="OMS_REMOTION_PORT")

    # 多 LLM 提供商统一配置：gemini_api | vertex_ai | openai_compatible | ollama
    llm_provider: str = Field(default="gemini_api", alias="OMS_LLM_PROVIDER")
    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    google_cloud_project: str = Field(default="", alias="GOOGLE_CLOUD_PROJECT")
    google_cloud_location: str = Field(default="us-central1", alias="GOOGLE_CLOUD_LOCATION")
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    openai_base_url: str = Field(default="https://api.openai.com/v1", alias="OPENAI_BASE_URL")
    openai_model: str = Field(default="gpt-4o-mini", alias="OMS_OPENAI_MODEL")

    model_planner: str = Field(default="gemini-2.5-pro", alias="OMS_MODEL_PLANNER")
    temp_planner: float = Field(default=0.2, alias="OMS_TEMP_PLANNER")
    model_writer: str = Field(default="gemini-2.5-pro", alias="OMS_MODEL_WRITER")
    temp_writer: float = Field(default=0.72, alias="OMS_TEMP_WRITER")
    model_director: str = Field(default="gemini-2.5-flash", alias="OMS_MODEL_DIRECTOR")
    temp_director: float = Field(default=0.2, alias="OMS_TEMP_DIRECTOR")
    model_cover_image: str = Field(default="gemini-3-pro-image", alias="OMS_MODEL_COVER_IMAGE")

    # 多 TTS 提供商统一配置：edge_tts (零门槛默认) | local_gptsovits | cloud_fishaudio | cloud_elevenlabs
    tts_provider: str = Field(default="edge_tts", alias="OMS_TTS_PROVIDER")
    edge_voice: str = Field(default="zh-CN-YunxiNeural", alias="OMS_EDGE_VOICE")
    edge_rate: str = Field(default="+8%", alias="OMS_EDGE_RATE")
    gptsovits_url: str = Field(default="http://127.0.0.1:10087", alias="OMS_GPTSOVITS_URL")
    gptsovits_ref_audio_path: str = Field(default="", alias="OMS_GPTSOVITS_REF_AUDIO")
    gptsovits_prompt_text: str = Field(default="", alias="OMS_GPTSOVITS_PROMPT_TEXT")
    gptsovits_speed_factor: float = Field(default=1.1, alias="OMS_GPTSOVITS_SPEED")
    gptsovits_install_dir: str = Field(default="", alias="OMS_GPTSOVITS_DIR")
    cloud_tts_api_key: str = Field(default="", alias="OMS_CLOUD_TTS_API_KEY")
    cloud_tts_voice_id: str = Field(default="", alias="OMS_CLOUD_TTS_VOICE_ID")

    curation_scan_dirs: str = Field(default="", alias="OMS_CURATION_SCAN_DIRS")
    plugin_dirs: str = Field(default="", alias="OMS_PLUGIN_DIRS")

    @property
    def resolved_db_path(self) -> Path:
        if self.db_path is not None:
            try:
                self.db_path.resolve().relative_to(self.data_root.resolve())
                return self.db_path
            except ValueError:
                pass
        return self.data_layer_dir / "studio.db"

    @property
    def resolved_tts_lock_path(self) -> Path:
        return self.runtime_dir / "locks" / "gpu_tts.lock"

    # --- 人类友好 0-1-2-3-4-5-9 数据工厂目录树 ---

    @property
    def raw_layer_dir(self) -> Path:
        return self.data_root / "0-原料层"

    @property
    def youtube_pending_dir(self) -> Path:
        return self.raw_layer_dir / "01-YouTube待选池"

    @property
    def production_layer_dir(self) -> Path:
        return self.data_root / "1-生产层"

    @property
    def common_assets_dir(self) -> Path:
        return self.production_layer_dir / "0-通用素材"

    @property
    def visual_lab_dir(self) -> Path:
        return self.production_layer_dir / "9-视觉实验室"

    @property
    def publish_layer_dir(self) -> Path:
        return self.data_root / "2-发布层"

    @property
    def data_layer_dir(self) -> Path:
        return self.data_root / "3-数据层"

    @property
    def curation_index_dir(self) -> Path:
        return self.data_layer_dir / "03-选片与排除索引"

    @property
    def system_layer_dir(self) -> Path:
        return self.data_root / "4-系统层"

    @property
    def user_config_path(self) -> Path:
        return self.system_layer_dir / "user_config.yaml"

    @property
    def custom_prompts_dir(self) -> Path:
        return self.system_layer_dir / "custom_prompts"

    @property
    def custom_benchmarks_dir(self) -> Path:
        return self.system_layer_dir / "style_benchmarks"

    @property
    def ops_layer_dir(self) -> Path:
        return self.data_root / "5-运营层"

    @property
    def archive_layer_dir(self) -> Path:
        return self.data_root / "9-归档层"

    # --- 隔离机器底盘 ---

    @property
    def runtime_dir(self) -> Path:
        return self.data_root / "_runtime"

    @property
    def profiles_dir(self) -> Path:
        return self.runtime_dir / "profiles"

    @property
    def plugins_dir(self) -> Path:
        return self.runtime_dir / "plugins"

    @property
    def logs_dir(self) -> Path:
        return self.runtime_dir / "logs"

    @property
    def remotion_ws_dir(self) -> Path:
        bundled = APP_ROOT / "runtime" / "remotion_workspace"
        if bundled.exists():
            return bundled
        local_ws = self.runtime_dir / "remotion_workspace"
        if local_ws.exists():
            return local_ws
        return APP_ROOT / "remotion-studio"

    @property
    def parsed_scan_dirs(self) -> list[Path]:
        out: list[Path] = [self.youtube_pending_dir]
        for raw in (self.curation_scan_dirs or "").replace("\n", ";").split(";"):
            val = raw.strip()
            if val:
                p = Path(val)
                if p not in out:
                    out.append(p)
        return out

    @property
    def parsed_plugin_dirs(self) -> list[Path]:
        out: list[Path] = [self.plugins_dir]
        bundled_plugins = APP_ROOT / "plugins"
        if bundled_plugins.exists():
            out.append(bundled_plugins)
        for raw in (self.plugin_dirs or "").replace("\n", ";").split(";"):
            val = raw.strip()
            if val:
                p = Path(val)
                if p not in out:
                    out.append(p)
        return out

    def ensure_data_dirs(self) -> None:
        from oms.core.tracks import load_tracks_for_settings

        tracks = load_tracks_for_settings(self)
        dirs: list[Path] = [
            self.data_root,
            self.raw_layer_dir,
            self.youtube_pending_dir,
            self.production_layer_dir,
            self.common_assets_dir / "00-Global" / "SFX",
            self.common_assets_dir / "00-Global" / "BGM",
            self.visual_lab_dir,
            self.publish_layer_dir / "01-Channels",
            self.publish_layer_dir / "02-Douyin",
            self.publish_layer_dir / "03-YouTube",
            self.publish_layer_dir / "04-Bilibili",
            self.data_layer_dir / "01-EditDiffs",
            self.data_layer_dir / "02-Telemetry",
            self.curation_index_dir,
            self.system_layer_dir,
            self.custom_prompts_dir,
            self.custom_benchmarks_dir,
            self.ops_layer_dir,
            self.archive_layer_dir,
            self.runtime_dir,
            self.profiles_dir,
            self.plugins_dir,
            self.logs_dir,
            self.resolved_tts_lock_path.parent,
        ]
        for spec in tracks.values():
            dirs.append(self.raw_layer_dir / spec.inbox_folder)
            dirs.append(self.production_layer_dir / spec.workshop_folder)
            dirs.append(self.common_assets_dir / spec.asset_folder / "LOGO")
            dirs.append(self.common_assets_dir / spec.asset_folder / "IntroOutro")
            dirs.append(self.common_assets_dir / spec.asset_folder / "BGM")

        for d in dirs:
            assert_writable_path(d, self.data_root)
            d.mkdir(parents=True, exist_ok=True)


def assert_writable_path(target: Path, data_root: Path | None = None) -> Path:
    """Strict write-isolation guard: permits writes only inside APP_ROOT, data_root, or system tempdir."""
    resolved = target.resolve()
    for forbidden in _get_forbidden_prefixes():
        try:
            resolved.relative_to(forbidden.resolve())
            raise PermissionError(
                f"Isolation Guard Blocked: OpenMediaStudio refuses to write to protected path -> {resolved}"
            )
        except ValueError:
            pass

    allowed_roots = [APP_ROOT.resolve(), Path(tempfile.gettempdir()).resolve()]
    if data_root is not None:
        allowed_roots.append(data_root.resolve())
    else:
        allowed_roots.append(_default_data_root().resolve())

    for root in allowed_roots:
        try:
            resolved.relative_to(root)
            return resolved
        except ValueError:
            continue

    raise PermissionError(
        f"Isolation Guard Blocked: target path outside OpenMediaStudio data_root -> {resolved}"
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


def load_preset_yaml(filename: str) -> dict[str, Any]:
    path = PRESETS_DIR / filename
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}
