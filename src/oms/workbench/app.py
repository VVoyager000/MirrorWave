from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, Response
from pydantic import BaseModel, Field

from oms import __version__
from oms.audio.tts_backends import create_tts_backend
from oms.core.config import Settings, assert_writable_path, get_settings
from oms.core.db import StudioDB
from oms.core.hardware import probe_hardware
from oms.core.paths import EpisodePaths
from oms.core.templates import apply_studio_template, list_studio_templates
from oms.core.tracks import load_tracks_for_settings
from oms.core.user_config import (
    export_sanitized_profile_zip,
    import_sanitized_profile_zip,
    load_user_config,
    save_user_config,
)
from oms.ingest.youtube_curation import scan_youtube_candidates
from oms.pipeline.autopilot import confirm_curation_and_autopilot, run_single_episode_autopilot
from oms.pipeline.e2e_runner import PipelineJobManager, run_quickstart_demo
from oms.publisher.adapters import discover_adapters
from oms.publisher.service import PublishOrchestrator
from oms.qa.gatekeeper import run_pre_publish_qa_audit
from oms.scripting.llm_client import is_llm_configured
from oms.scripting.prompts import load_prompt_text

STATIC_DIR = Path(__file__).resolve().parent / "static"


class EnvUpdateRequest(BaseModel):
    llm_provider: str = Field(default="gemini_api", pattern="^(gemini_api|vertex_ai|openai_compatible|ollama)$")
    gemini_api_key: str = ""
    google_cloud_project: str = ""
    google_cloud_location: str = "us-central1"
    openai_api_key: str = ""
    openai_base_url: str = ""
    openai_model: str = ""
    model_cover_image: str = ""
    tts_provider: str = Field(default="edge_tts", pattern="^(edge_tts|local_gptsovits|cloud_fishaudio|cloud_elevenlabs|synthetic_offline)$")
    edge_voice: str = ""
    gptsovits_url: str = ""
    gptsovits_ref_audio_path: str = ""
    gptsovits_prompt_text: str = ""
    cloud_tts_api_key: str = ""
    cloud_tts_voice_id: str = ""


class ConfigUpdateRequest(BaseModel):
    updates: dict[str, Any]
    replace: bool = False


class PromptUpdateRequest(BaseModel):
    text: str


class CurationScanRequest(BaseModel):
    scan_dirs: list[str] = Field(default_factory=list)


class CurationConfirmRequest(BaseModel):
    selected_md_paths: list[str] = Field(default_factory=list)
    unselected_md_paths: list[str] = Field(default_factory=list)
    run_full_autopilot: bool = True


class PublishRequest(BaseModel):
    platforms: list[str] = Field(default_factory=lambda: ["channels", "youtube"])
    mode: str = "DRAFT_ONLY"
    execute_live_plugin: bool = False
    require_qa_pass: bool = True
    ignore_hours: bool = False


def create_workbench_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or get_settings()
    cfg.ensure_data_dirs()
    db = StudioDB(cfg.resolved_db_path, cfg.data_root)
    job_mgr = PipelineJobManager()
    cached_hw: dict[str, Any] = {"profile": probe_hardware(cfg, save_report=False)}

    app = FastAPI(title="MirrorWave · Dual-Screen Video Studio", version=__version__)

    @app.get("/", response_class=HTMLResponse)
    def index_page() -> HTMLResponse:
        html_file = STATIC_DIR / "index.html"
        if not html_file.exists():
            raise HTTPException(status_code=500, detail="Workbench UI missing")
        return HTMLResponse(html_file.read_text(encoding="utf-8"))

    @app.get("/api/health")
    def api_health() -> dict[str, Any]:
        hw = cached_hw["profile"]
        ucfg = load_user_config(cfg)
        adapters = discover_adapters(cfg)
        tts = create_tts_backend(cfg)
        return {
            "status": "ok",
            "version": __version__,
            "data_root": str(cfg.data_root),
            "db_path": str(cfg.resolved_db_path),
            "setup_completed": bool(ucfg.get("setup_completed", False)),
            "llm_provider": cfg.llm_provider,
            "llm_ready": is_llm_configured(cfg),
            "tts_provider": tts.provider_name,
            "tts_available": tts.is_available(),
            "hardware": hw.to_dict(),
            "plugins": [
                {
                    "platform": k,
                    "display_name": v.display_name,
                    "external": v.is_external_plugin,
                    "live_upload": v.supports_live_upload,
                }
                for k, v in adapters.items()
            ],
        }

    @app.get("/api/hardware")
    def api_hardware(simulate_no_gpu: bool = False) -> dict[str, Any]:
        prof = probe_hardware(cfg, simulate_no_gpu=simulate_no_gpu, save_report=not simulate_no_gpu)
        if not simulate_no_gpu:
            cached_hw["profile"] = prof
        return prof.to_dict()

    @app.get("/api/templates")
    def api_list_templates() -> dict[str, Any]:
        ucfg = load_user_config(cfg)
        return {
            "active_template": ucfg.get("active_template", "nordic_slate_blue"),
            "templates": list_studio_templates(),
        }

    @app.post("/api/templates/{template_id}/apply")
    def api_apply_template(template_id: str) -> dict[str, Any]:
        try:
            return apply_studio_template(cfg, template_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/api/config")
    def api_get_config() -> dict[str, Any]:
        return {
            "config": load_user_config(cfg),
            "tracks": [t.to_dict() for t in load_tracks_for_settings(cfg).values()],
            "prompts": {
                "planner": load_prompt_text(cfg, "planner"),
                "writer": load_prompt_text(cfg, "writer"),
                "director": load_prompt_text(cfg, "director"),
            },
            "providers": {
                "llm_provider": cfg.llm_provider,
                "openai_base_url": cfg.openai_base_url,
                "openai_model": cfg.openai_model,
                "model_cover_image": cfg.model_cover_image,
                "tts_provider": cfg.tts_provider,
                "edge_voice": cfg.edge_voice,
                "gptsovits_url": cfg.gptsovits_url,
            },
        }

    @app.post("/api/config")
    def api_save_config(req: ConfigUpdateRequest) -> dict[str, Any]:
        saved = save_user_config(cfg, req.updates, replace=req.replace)
        return {"status": "saved", "config": saved}

    @app.post("/api/config/prompts/{stage}")
    def api_save_prompt(stage: str, req: PromptUpdateRequest) -> dict[str, Any]:
        if stage not in ("planner", "writer", "director"):
            raise HTTPException(status_code=400, detail="stage must be planner, writer, or director")
        dst = assert_writable_path(cfg.custom_prompts_dir / f"{stage}.txt", cfg.data_root)
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(req.text.strip() + "\n", encoding="utf-8")
        return {"status": "saved", "stage": stage, "path": str(dst)}

    @app.post("/api/config/env")
    def api_save_env(req: EnvUpdateRequest) -> dict[str, Any]:
        """安全更新本地凭据 .env（绝不回显明文密钥）并立即进程内热生效。"""
        env_path = assert_writable_path(cfg.system_layer_dir / ".env", cfg.data_root)
        lines = env_path.read_text(encoding="utf-8").splitlines() if env_path.exists() else []
        updates: dict[str, str] = {
            "OMS_LLM_PROVIDER": req.llm_provider,
            "OMS_TTS_PROVIDER": req.tts_provider,
        }
        opt_map = {
            "GEMINI_API_KEY": req.gemini_api_key,
            "GOOGLE_CLOUD_PROJECT": req.google_cloud_project,
            "GOOGLE_CLOUD_LOCATION": req.google_cloud_location,
            "OPENAI_API_KEY": req.openai_api_key,
            "OPENAI_BASE_URL": req.openai_base_url,
            "OMS_OPENAI_MODEL": req.openai_model,
            "OMS_MODEL_COVER_IMAGE": req.model_cover_image,
            "OMS_EDGE_VOICE": req.edge_voice,
            "OMS_GPTSOVITS_URL": req.gptsovits_url,
            "OMS_GPTSOVITS_REF_AUDIO": req.gptsovits_ref_audio_path,
            "OMS_GPTSOVITS_PROMPT_TEXT": req.gptsovits_prompt_text,
            "OMS_CLOUD_TTS_API_KEY": req.cloud_tts_api_key,
            "OMS_CLOUD_TTS_VOICE_ID": req.cloud_tts_voice_id,
        }
        for k, v in opt_map.items():
            if v.strip():
                updates[k] = v.strip()

        seen: set[str] = set()
        out_lines: list[str] = []
        for ln in lines:
            matched = next((k for k in updates if ln.startswith(f"{k}=")), None)
            if matched:
                out_lines.append(f"{matched}={updates[matched]}")
                seen.add(matched)
            else:
                out_lines.append(ln)
        for k, v in updates.items():
            if k not in seen:
                out_lines.append(f"{k}={v}")
        env_path.parent.mkdir(parents=True, exist_ok=True)
        env_path.write_text("\n".join(out_lines) + "\n", encoding="utf-8")

        cfg.llm_provider = req.llm_provider
        cfg.tts_provider = req.tts_provider
        if req.gemini_api_key.strip():
            cfg.gemini_api_key = req.gemini_api_key.strip()
        if req.google_cloud_project.strip():
            cfg.google_cloud_project = req.google_cloud_project.strip()
        if req.openai_api_key.strip():
            cfg.openai_api_key = req.openai_api_key.strip()
        if req.openai_base_url.strip():
            cfg.openai_base_url = req.openai_base_url.strip()
        if req.openai_model.strip():
            cfg.openai_model = req.openai_model.strip()
        if req.model_cover_image.strip():
            cfg.model_cover_image = req.model_cover_image.strip()
        if req.edge_voice.strip():
            cfg.edge_voice = req.edge_voice.strip()
        if req.gptsovits_url.strip():
            cfg.gptsovits_url = req.gptsovits_url.strip()
        if req.gptsovits_ref_audio_path.strip():
            cfg.gptsovits_ref_audio_path = req.gptsovits_ref_audio_path.strip()

        return {"status": "saved", "llm_provider": cfg.llm_provider, "llm_ready": is_llm_configured(cfg), "tts_provider": cfg.tts_provider}

    @app.get("/api/config/profile-export")
    def api_export_profile() -> Response:
        raw = export_sanitized_profile_zip(cfg)
        return Response(
            content=raw,
            media_type="application/zip",
            headers={"Content-Disposition": 'attachment; filename="mirrorwave_profile.zip"'},
        )

    @app.post("/api/config/profile-import")
    async def api_import_profile(file: UploadFile = File(...)) -> dict[str, Any]:
        try:
            data = await file.read()
            return import_sanitized_profile_zip(cfg, data)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/quickstart/run")
    def api_quickstart_run() -> dict[str, Any]:
        job = job_mgr.submit(
            episode_id="__quickstart__",
            kind="quickstart_demo",
            fn=lambda _cb: run_quickstart_demo(settings=cfg, db=db),
        )
        return {"job": job}

    @app.get("/api/jobs/{episode_id}")
    def api_jobs(episode_id: str) -> dict[str, Any]:
        return {"jobs": job_mgr.list_for_episode(episode_id)}

    @app.post("/api/curation/scan")
    def api_curation_scan(req: CurationScanRequest) -> dict[str, Any]:
        dirs = [Path(d.strip()) for d in req.scan_dirs if d.strip()] or None
        return scan_youtube_candidates(settings=cfg, db=db, scan_dirs=dirs)

    @app.post("/api/curation/confirm")
    def api_curation_confirm(req: CurationConfirmRequest) -> dict[str, Any]:
        if not req.selected_md_paths and not req.unselected_md_paths:
            raise HTTPException(status_code=400, detail="请至少勾选一篇信源")
        job = job_mgr.submit(
            episode_id="__curation__",
            kind="curation_autopilot",
            fn=lambda cb: confirm_curation_and_autopilot(
                selected_md_paths=req.selected_md_paths,
                unselected_md_paths=req.unselected_md_paths,
                settings=cfg,
                db=db,
                run_full_autopilot=req.run_full_autopilot,
                progress_cb=cb,
            ),
        )
        return {"job": job}

    @app.get("/api/episodes")
    def api_list_episodes() -> dict[str, Any]:
        return {"episodes": db.list_episodes(limit=100)}

    @app.get("/api/episodes/{episode_id}")
    def api_episode_detail(episode_id: str) -> dict[str, Any]:
        ep = db.get_episode(episode_id)
        if not ep:
            raise HTTPException(status_code=404, detail="Episode not found")
        ep_dir = Path(ep["workspace_dir"])
        ep_paths = EpisodePaths(ep_dir)
        qa_audit = json.loads(ep_paths.qa_audit_path.read_text(encoding="utf-8")) if ep_paths.qa_audit_path.exists() else None
        exports = []
        if ep_paths.exports_dir.exists():
            for mp4 in sorted(ep_paths.exports_dir.glob("*.mp4")):
                rel = mp4.relative_to(ep_dir).as_posix()
                exports.append({"name": mp4.name, "size_mb": round(mp4.stat().st_size / (1024 * 1024), 2), "url": f"/api/episodes/{episode_id}/media/{rel}"})
        covers = []
        if ep_paths.covers_dir.exists():
            for img in sorted(ep_paths.covers_dir.iterdir()):
                if img.suffix.lower() in (".jpg", ".jpeg", ".png"):
                    rel = img.relative_to(ep_dir).as_posix()
                    covers.append({"name": img.name, "url": f"/api/episodes/{episode_id}/media/{rel}"})
        return {
            "episode": ep,
            "qa_audit": qa_audit,
            "exports": exports,
            "covers": covers,
            "publish_records": db.list_publish_records(episode_id=episode_id),
        }

    @app.get("/api/episodes/{episode_id}/media/{rel_path:path}")
    def api_media(episode_id: str, rel_path: str) -> FileResponse:
        ep = db.get_episode(episode_id)
        if not ep:
            raise HTTPException(status_code=404, detail="Episode not found")
        ep_dir = Path(ep["workspace_dir"]).resolve()
        target = (ep_dir / rel_path).resolve()
        try:
            target.relative_to(ep_dir)
        except ValueError as exc:
            raise HTTPException(status_code=403, detail="Forbidden") from exc
        if not target.exists():
            raise HTTPException(status_code=404, detail="File not found")
        return FileResponse(target)

    @app.post("/api/episodes/{episode_id}/autopilot")
    def api_episode_autopilot(episode_id: str) -> dict[str, Any]:
        if not db.get_episode(episode_id):
            raise HTTPException(status_code=404, detail="Episode not found")
        job = job_mgr.submit(
            episode_id=episode_id,
            kind="episode_autopilot",
            fn=lambda cb: run_single_episode_autopilot(episode_id=episode_id, settings=cfg, db=db, progress_cb=cb),
        )
        return {"job": job}

    @app.post("/api/episodes/{episode_id}/qa-audit")
    def api_qa_audit(episode_id: str) -> dict[str, Any]:
        try:
            rep = run_pre_publish_qa_audit(episode_id=episode_id, settings=cfg, db=db)
            return rep.to_dict()
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/episodes/{episode_id}/publish")
    def api_publish(episode_id: str, req: PublishRequest) -> dict[str, Any]:
        orch = PublishOrchestrator(cfg, db)
        try:
            return orch.publish_episode(
                episode_id=episode_id,
                platforms=req.platforms,
                mode=req.mode,
                execute_live_plugin=req.execute_live_plugin,
                require_qa_pass=req.require_qa_pass,
                ignore_hours=req.ignore_hours,
            )
        except (KeyError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/plugins/channels/login")
    def api_channels_login() -> dict[str, Any]:
        adapters = discover_adapters(cfg)
        ch = adapters.get("channels")
        login_fn = getattr(ch, "login_interactive", None)
        if not callable(login_fn):
            raise HTTPException(status_code=400, detail="未挂载微信视频号 Playwright 插件，请先将其放入 _runtime/plugins/")
        job = job_mgr.submit(episode_id="__plugin_channels__", kind="channels_qr_login", fn=lambda _cb: login_fn())
        return {"job": job}

    return app
