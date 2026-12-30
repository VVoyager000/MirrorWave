from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from oms.core.config import Settings, assert_writable_path
from oms.core.db import StudioDB
from oms.core.paths import PLATFORM_OUTBOX_NAMES, EpisodePaths
from oms.core.user_config import load_user_config
from oms.publisher.adapters import discover_adapters
from oms.publisher.core import (
    COMMITTED_PUBLISH_MODES,
    RiskGuard,
    check_triple_dedup,
    compute_video_fingerprint,
    next_available_slot,
)
from oms.qa.gatekeeper import run_pre_publish_qa_audit


class PublishOrchestrator:
    """
    统一多平台发布调度器（内置发布前 6 项 QA 总闸门硬拦截 + 动态外部插件路由）。
    """

    def __init__(self, settings: Settings, db: StudioDB) -> None:
        self.settings = settings
        self.db = db
        self.risk_guard = RiskGuard(daily_max=6, hard_daily_ceiling=20)
        self.profile_root = assert_writable_path(settings.profiles_dir, settings.data_root)
        self.profile_root.mkdir(parents=True, exist_ok=True)
        self.adapters = discover_adapters(settings)

    def _count_today_committed(self, platform: str, now: datetime) -> int:
        today = now.strftime("%Y-%m-%d")
        return sum(
            1
            for r in self.db.list_publish_records(platform=platform)
            if r.get("publish_mode") in COMMITTED_PUBLISH_MODES and str(r.get("updated_at", "")).startswith(today)
        )

    def _occupied_slots(self, platform: str) -> set[str]:
        return {
            str(r["scheduled_at"])
            for r in self.db.list_publish_records(platform=platform)
            if r.get("publish_mode") in COMMITTED_PUBLISH_MODES and r.get("scheduled_at")
        }

    def publish_episode(
        self,
        *,
        episode_id: str,
        platforms: list[str],
        mode: str = "DRY_RUN",
        execute_live_plugin: bool = False,
        require_qa_pass: bool | None = None,
        ignore_hours: bool = False,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        if mode not in ("DRY_RUN", "DRAFT_ONLY", "SCHEDULED", "LIVE_UPLOAD"):
            raise ValueError(f"Unsupported publish mode: {mode}")

        ep = self.db.get_episode(episode_id)
        if not ep:
            raise KeyError(f"Episode not found: {episode_id}")
        ep_dir = assert_writable_path(Path(ep["workspace_dir"]), self.settings.data_root)
        ep_paths = EpisodePaths(ep_dir).ensure_all(self.settings.data_root)

        ucfg = load_user_config(self.settings)
        enforce_qa = (
            bool((ucfg.get("automation") or {}).get("require_qa_gate_pass", True))
            if require_qa_pass is None
            else require_qa_pass
        )

        # 发布前 6 项硬拦截总闸门（非 DRY_RUN 强制要求 QA 全绿！）
        qa_report_dict: dict[str, Any] | None = None
        if enforce_qa and mode != "DRY_RUN":
            qa_report = run_pre_publish_qa_audit(episode_id=episode_id, settings=self.settings, db=self.db)
            qa_report_dict = qa_report.to_dict()
            if not qa_report.passed:
                return {
                    "episode_id": episode_id,
                    "mode": mode,
                    "status": "BLOCKED_QA_AUDIT",
                    "reason": f"发布前自动审核总闸门拦停：未通过项 {qa_report.failed_checks}",
                    "qa_audit": qa_report_dict,
                    "results": [
                        {
                            "platform": p,
                            "status": "BLOCKED_QA_AUDIT",
                            "failed_checks": qa_report.failed_checks,
                        }
                        for p in platforms
                    ],
                }

        cur_now = now or datetime.now()
        results: list[dict[str, Any]] = []

        for plat in platforms:
            adapter = self.adapters.get(plat)
            if not adapter:
                results.append({"platform": plat, "status": "ERROR", "reason": f"Unknown adapter: {plat}"})
                continue

            today_cnt = self._count_today_committed(plat, cur_now)
            risk = self.risk_guard.check_pre_flight(
                published_today=today_cnt,
                now=cur_now,
                ignore_hours=ignore_hours,
                dry_run=(mode == "DRY_RUN"),
            )
            if not risk.allowed:
                results.append({"platform": plat, "status": "BLOCKED_RISK", "exit_code": risk.exit_code, "reason": risk.reason})
                continue

            slot = next_available_slot(
                occupied_slots=self._occupied_slots(plat),
                now=cur_now,
                slot_hours=adapter.slot_hours,
                max_schedule_days=int(adapter._platform_options().get("max_schedule_days", 30)),
            )
            try:
                pkg = adapter.build_package(
                    episode=ep,
                    ep_dir=ep_dir,
                    profile_root=self.profile_root,
                    slot=slot,
                    mode=mode,
                )
            except FileNotFoundError as exc:
                results.append({"platform": plat, "status": "MISSING_ASSET", "reason": str(exc)})
                continue

            fp = compute_video_fingerprint(Path(pkg.video_path))
            dedup = check_triple_dedup(
                db=self.db,
                episode_id=episode_id,
                topic_key=ep["topic_key"],
                platform=plat,
                video_fingerprint=fp,
            )
            if dedup.is_duplicate:
                results.append({"platform": plat, "status": "SKIPPED_DUPLICATE", "reason": dedup.reason, "video_fingerprint": fp})
                continue

            pkg_dict = pkg.to_dict()
            pkg_dict["video_fingerprint"] = fp
            pkg_dict["slot_reason"] = slot.reason
            pkg_json = json.dumps(pkg_dict, ensure_ascii=False, indent=2)

            pkg_file = assert_writable_path(ep_paths.publish_dir / f"{plat}_package.json", self.settings.data_root)
            pkg_file.write_text(pkg_json, encoding="utf-8")

            outbox_sub = PLATFORM_OUTBOX_NAMES.get(plat)
            if outbox_sub:
                outbox_pkg = assert_writable_path(
                    self.settings.publish_layer_dir / outbox_sub / f"{episode_id}_{plat}_package.json",
                    self.settings.data_root,
                )
                outbox_pkg.parent.mkdir(parents=True, exist_ok=True)
                outbox_pkg.write_text(pkg_json, encoding="utf-8")

            delivery_res = {"executed": False, "status": "PACKAGE_ONLY"}
            if execute_live_plugin and mode != "DRY_RUN":
                delivery_res = adapter.execute_delivery(pkg, mode=mode)

            recorded_mode = (
                "DRY_RUN"
                if mode == "DRY_RUN"
                else ("DRAFT_ONLY" if pkg.delivery_action == "SAVE_DRAFT" else "SCHEDULED")
            )
            rec = self.db.upsert_publish_record(
                episode_id=episode_id,
                platform=plat,
                video_fingerprint=fp,
                scheduled_at=pkg.scheduled_at,
                publish_mode=recorded_mode,
                remote_object_id=delivery_res.get("remote_object_id") or f"oms_{recorded_mode.lower()}_{plat}_{episode_id}",
            )
            results.append(
                {
                    "platform": plat,
                    "adapter": adapter.display_name,
                    "external_plugin": adapter.is_external_plugin,
                    "status": "OK",
                    "publish_mode": recorded_mode,
                    "delivery_action": pkg.delivery_action,
                    "scheduled_at": pkg.scheduled_at,
                    "video_fingerprint": fp,
                    "package_path": str(pkg_file),
                    "delivery": delivery_res,
                    "record_id": rec["id"],
                }
            )

        return {"episode_id": episode_id, "mode": mode, "status": "OK", "qa_audit": qa_report_dict, "results": results}
