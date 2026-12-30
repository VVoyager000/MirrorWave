from __future__ import annotations

import shutil
from datetime import date
from pathlib import Path
from typing import Any, Callable

from oms.audio.tts_backends import TTSBackend
from oms.core.config import Settings, assert_writable_path
from oms.core.db import StudioDB
from oms.core.user_config import load_user_config
from oms.ingest.md_ingestor import ingest_markdown_file, parse_markdown_intake
from oms.ingest.youtube_curation import (
    CurationIndexStore,
    YouTubeRateLimitError,
    hydrate_episode_youtube_assets,
)
from oms.pipeline.e2e_runner import run_episode_scripting, run_episode_tts_and_render
from oms.publisher.service import PublishOrchestrator
from oms.qa.gatekeeper import run_pre_publish_qa_audit
from oms.scripting.llm_client import StructuredLLMClient, is_llm_configured


def run_single_episode_autopilot(
    *,
    episode_id: str,
    settings: Settings,
    db: StudioDB,
    hydrate_youtube: bool = True,
    auto_publish: bool = True,
    publish_platforms: list[str] | None = None,
    llm_client: StructuredLLMClient | None = None,
    tts_backend: TTSBackend | None = None,
    progress_cb: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    """
    单次确认自动驾驶一条龙（Single-Confirmation Autopilot）：
    1. 拉片/原声字幕/三色版画封面 (M1 + M4B)
    2. 三阶段脚本大脑 + Linter 定向重写 (M2)
    3. 语音合成 + 48kHz 混音 + 双屏渲染 (M3 + M4A)
    4. 6 项硬拦截发布前 QA 总闸门 (PrePublishQAGatekeeper)
    5. 全绿自动投递发布队列；任何红灯自动拦停输出故障单！
    """
    ucfg = load_user_config(settings)
    auto_cfg = ucfg.get("automation") or {}
    mode = str(auto_cfg.get("mode") or "autopilot")
    pub_mode = str(auto_cfg.get("default_publish_mode") or "DRAFT_ONLY")

    out: dict[str, Any] = {"episode_id": episode_id, "mode": mode}

    if hydrate_youtube:
        if progress_cb:
            progress_cb("[1/5] 拉取原视频、原声字幕并生成标准版画封面...")
        out["hydrate"] = hydrate_episode_youtube_assets(
            episode_id=episode_id,
            settings=settings,
            db=db,
            progress_cb=progress_cb,
        )

    if llm_client is not None or is_llm_configured(settings):
        if progress_cb:
            progress_cb("[2/5] 运行三阶段脚本大脑与 Code Linter 质检重写...")
        out["scripting"] = run_episode_scripting(
            episode_id=episode_id,
            settings=settings,
            db=db,
            llm_client=llm_client,
        )
    else:
        out["scripting"] = {"status": "SKIPPED_NO_LLM_KEY"}

    if mode == "gate2_review":
        out["status"] = "PAUSED_AT_GATE2"
        return out

    if progress_cb:
        progress_cb("[3/5] 语音合成、零劈词字幕与双屏视频渲染...")
    out["render"] = run_episode_tts_and_render(
        episode_id=episode_id,
        settings=settings,
        db=db,
        tts_backend=tts_backend,
    )

    if progress_cb:
        progress_cb("[4/5] 运行发布前 6 项强拦截 QA 审核总闸门...")
    qa = run_pre_publish_qa_audit(episode_id=episode_id, settings=settings, db=db)
    out["qa_audit"] = qa.to_dict()

    if not qa.passed:
        out["status"] = "BLOCKED_BY_QA_GATE"
        return out

    if auto_publish:
        if progress_cb:
            progress_cb("[5/5] QA 全绿通过，进入多平台发布调度队列...")
        orch = PublishOrchestrator(settings, db)
        out["publish"] = orch.publish_episode(
            episode_id=episode_id,
            platforms=publish_platforms or ["channels", "youtube"],
            mode=pub_mode,
            require_qa_pass=True,
            ignore_hours=True,
        )

    out["status"] = "AUTOPILOT_COMPLETED"
    return out


def confirm_curation_and_autopilot(
    *,
    selected_md_paths: list[str],
    unselected_md_paths: list[str],
    settings: Settings,
    db: StudioDB,
    run_full_autopilot: bool = True,
    progress_cb: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    """选片台确认按钮唯一入口：选中即全自动到底，未选记入排除名单不再重推。"""
    store = CurationIndexStore(settings)
    processed: list[dict[str, Any]] = []
    failed: list[dict[str, Any]] = []

    for idx, raw_p in enumerate(selected_md_paths, start=1):
        md = Path(raw_p)
        if not md.exists():
            failed.append({"md_path": raw_p, "error": "file not found"})
            continue
        meta = parse_markdown_intake(md, settings)
        vid = meta.youtube_ids[0] if meta.youtube_ids else ""
        cid = f"{vid or md.name}"[:16]
        if progress_cb:
            progress_cb(f"[{idx}/{len(selected_md_paths)}] 自动处理：{meta.title[:28]}")
        try:
            ing = ingest_markdown_file(md_path=md, db=db, settings=settings, download_thumbs=True)
            ep_id = ing["episode_id"]
            if run_full_autopilot:
                res = run_single_episode_autopilot(
                    episode_id=ep_id,
                    settings=settings,
                    db=db,
                    progress_cb=progress_cb,
                )
            else:
                res = hydrate_episode_youtube_assets(
                    episode_id=ep_id, settings=settings, db=db, progress_cb=progress_cb
                )
            # 若来源位于自身 0-原料层，自动归档以保持 0-原料层纯待处理
            try:
                md.resolve().relative_to(settings.raw_layer_dir.resolve())
                arc = assert_writable_path(settings.archive_layer_dir / "processed_md", settings.data_root)
                arc.mkdir(parents=True, exist_ok=True)
                shutil.move(str(md), str(arc / md.name))
            except ValueError:
                pass
            store.upsert_entry({"md_id": cid, "video_id": vid, "episode_id": ep_id, "title": meta.title, "status": "processed", "processed_date": date.today().isoformat()})
            processed.append(res)
        except YouTubeRateLimitError as exc:
            store.record_failure(md_id=cid, video_id=vid, title=meta.title, channel=meta.channel, reason=str(exc), is_rate_limit_429=True)
            failed.append({"md_path": raw_p, "error": str(exc), "rate_limited": True})
            break
        except Exception as exc:
            store.record_failure(md_id=cid, video_id=vid, title=meta.title, channel=meta.channel, reason=str(exc)[:260], is_rate_limit_429=False)
            failed.append({"md_path": raw_p, "error": str(exc)[:260]})

    excluded_cnt = 0
    for raw_u in unselected_md_paths:
        up = Path(raw_u)
        if not up.exists():
            continue
        meta = parse_markdown_intake(up, settings)
        vid = meta.youtube_ids[0] if meta.youtube_ids else ""
        store.upsert_entry({"md_id": (vid or up.name)[:16], "video_id": vid, "title": meta.title, "status": "excluded_unselected", "processed_date": date.today().isoformat()})
        excluded_cnt += 1

    return {"processed": processed, "failed": failed, "excluded_count": excluded_cnt}
