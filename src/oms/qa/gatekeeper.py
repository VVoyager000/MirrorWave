from __future__ import annotations

import json
import subprocess
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import Image

from oms.audio.bus import measure_integrated_lufs, probe_media_info
from oms.core.config import Settings, assert_writable_path
from oms.core.db import StudioDB, compute_stage_hash
from oms.core.hardware import find_ffmpeg_binary
from oms.core.paths import EpisodePaths
from oms.core.user_config import load_user_config
from oms.cover.generator import run_check_cover_yunet
from oms.ingest.youtube_curation import is_exempt_cover_channel
from oms.publisher.core import RISK_KEYWORDS, compute_video_fingerprint, sanitize_short_title
from oms.scripting.linter import lint_modules
from oms.subtitles.segmenter import audit_srt_split_words


@dataclass
class QACheckItem:
    check_id: str
    label: str
    passed: bool
    status: str  # PASS | FAIL | SKIPPED_EXEMPT
    detail: str
    metrics: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class QAAuditReport:
    episode_id: str
    passed: bool
    checked_at: str
    video_path: str
    video_fingerprint: str
    passed_count: int
    total_count: int
    failed_checks: list[str]
    checks: list[QACheckItem]

    def to_dict(self) -> dict[str, Any]:
        return {
            "episode_id": self.episode_id,
            "passed": self.passed,
            "checked_at": self.checked_at,
            "video_path": self.video_path,
            "video_fingerprint": self.video_fingerprint,
            "passed_count": self.passed_count,
            "total_count": self.total_count,
            "failed_checks": self.failed_checks,
            "checks": [c.to_dict() for c in self.checks],
        }


def _check_non_black_frames(video_path: Path, qa_dir: Path, data_root: Path, duration_sec: float) -> tuple[bool, dict[str, Any]]:
    """自动抽取 10% / 50% / 85% 三帧检验亮度与标准差，拦截黑屏、白屏或渲染损坏。"""
    ffmpeg = find_ffmpeg_binary()
    if not ffmpeg:
        return False, {"error": "ffmpeg missing"}
    import numpy as np

    points = [max(0.2, duration_sec * r) for r in (0.10, 0.50, 0.85)]
    frame_stats: list[dict[str, Any]] = []
    all_ok = True
    for idx, ts in enumerate(points, start=1):
        out_jpg = assert_writable_path(qa_dir / f"audit_frame_{idx:02d}.jpg", data_root)
        cmd = [
            ffmpeg,
            "-y",
            "-loglevel",
            "error",
            "-ss",
            f"{ts:.2f}",
            "-i",
            str(video_path),
            "-frames:v",
            "1",
            str(out_jpg),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not out_jpg.exists():
            all_ok = False
            frame_stats.append({"frame": idx, "ts": round(ts, 2), "ok": False, "error": "extract_failed"})
            continue
        arr = np.asarray(Image.open(out_jpg).convert("L"), dtype=np.float32)
        mean_luma = float(arr.mean())
        std_luma = float(arr.std())
        ok = (mean_luma >= 8.0) and (std_luma >= 5.0)
        if not ok:
            all_ok = False
        frame_stats.append(
            {
                "frame": idx,
                "ts": round(ts, 2),
                "mean_luma": round(mean_luma, 2),
                "std_luma": round(std_luma, 2),
                "ok": ok,
                "path": str(out_jpg),
            }
        )
    return all_ok, {"frames": frame_stats}


def run_pre_publish_qa_audit(
    *,
    episode_id: str,
    settings: Settings,
    db: StudioDB,
    preferred_video: Path | None = None,
) -> QAAuditReport:
    """
    发布前 6 项硬拦截自动审核总闸门（PrePublishQAGatekeeper）：
    1. 脚本 Code Linter（score >= min_linter_score 且 hard_violations == 0）
    2. 字幕零劈词校验（audit_srt_split_words == 0）
    3. 广播级音频校验（48000 Hz Stereo + LUFS 在 [-17.5, -11.5] 内）
    4. 成片技术指标与 3 帧非黑屏抽帧校验（分辨率、码率、亮度方差）
    5. 标准封面真 YuNet check_cover.py 校验（免图频道自动豁免）
    6. 短标题合规（<=14字无标点）与风控敏感词熔断
    """
    ep = db.get_episode(episode_id)
    if not ep:
        raise KeyError(f"Episode not found: {episode_id}")
    ep_dir = assert_writable_path(Path(ep["workspace_dir"]), settings.data_root)
    ep_paths = EpisodePaths(ep_dir).ensure_all(settings.data_root)

    ucfg = load_user_config(settings)
    th = ucfg.get("qa_thresholds") or {}
    min_linter = float(th.get("min_linter_score", 80.0))
    max_hard = int(th.get("max_hard_violations", 0))
    max_splits = int(th.get("max_subtitle_splits", 0))
    min_bitrate_kbps = float(th.get("min_video_bitrate_kbps", 1200.0))
    min_lufs = float(th.get("min_lufs", -17.5))
    max_lufs = float(th.get("max_lufs", -11.5))
    require_cover_pass = bool(th.get("require_cover_yunet_pass", True))

    checks: list[QACheckItem] = []

    # 1. Script Code Linter
    modules: list[dict[str, Any]] = []
    for cand in (ep_paths.script_dir / "edited_modules.json", ep_paths.script_dir / "draft_modules.json"):
        if cand.exists():
            modules = json.loads(cand.read_text(encoding="utf-8")).get("modules") or []
            break
    if modules:
        _, lr = lint_modules(modules, settings, auto_fix=False)
        ok_script = (lr.score >= min_linter) and (lr.hard_violations <= max_hard)
        checks.append(
            QACheckItem(
                check_id="script_linter",
                label="脚本质量 Linter",
                passed=ok_script,
                status="PASS" if ok_script else "FAIL",
                detail=f"得分 {lr.score}/100（要求 ≥{min_linter}），硬违规 {lr.hard_violations} 处",
                metrics=lr.to_dict(),
            )
        )
    else:
        checks.append(
            QACheckItem("script_linter", "脚本质量 Linter", False, "FAIL", "缺少脚本文件（draft/edited_modules.json）")
        )

    # 2. Subtitle Zero-Split Check
    srts = sorted(ep_paths.audio_sub_dir.glob("*.srt"))
    if srts:
        srt_text = srts[0].read_text(encoding="utf-8", errors="ignore")
        splits = audit_srt_split_words(srt_text)
        ok_sub = len(splits) <= max_splits
        checks.append(
            QACheckItem(
                check_id="subtitle_zero_split",
                label="零劈词语义字幕",
                passed=ok_sub,
                status="PASS" if ok_sub else "FAIL",
                detail=f"检测到 {len(splits)} 处劈词（红线 ≤{max_splits}）",
                metrics={"srt_file": srts[0].name, "split_count": len(splits), "splits": splits[:5]},
            )
        )
    else:
        checks.append(QACheckItem("subtitle_zero_split", "零劈词语义字幕", False, "FAIL", "缺少字幕文件 (.srt)"))

    # Locate video file
    video_path = preferred_video
    if not video_path:
        mp4s = [p for p in sorted(ep_paths.exports_dir.glob("*.mp4")) if "preview_15s" not in p.name]
        if mp4s:
            vert = [p for p in mp4s if "vertical" in p.name.lower()]
            video_path = vert[0] if vert else mp4s[0]

    video_fp = ""
    if video_path and video_path.exists():
        video_fp = compute_video_fingerprint(video_path)
        info = probe_media_info(video_path)
        streams = info.get("streams") or []
        v_stream = next((s for s in streams if s.get("codec_type") == "video"), {})
        a_stream = next((s for s in streams if s.get("codec_type") == "audio"), {})
        fmt = info.get("format") or {}

        # 3. Audio Broadcast Check
        sr = int(a_stream.get("sample_rate") or 0)
        ch = int(a_stream.get("channels") or 0)
        lufs = measure_integrated_lufs(video_path)
        ok_audio = (sr == 48000) and (ch == 2) and (min_lufs <= lufs <= max_lufs)
        checks.append(
            QACheckItem(
                check_id="audio_broadcast",
                label="48kHz 广播级音频",
                passed=ok_audio,
                status="PASS" if ok_audio else "FAIL",
                detail=f"{sr}Hz / {ch}ch / {lufs:.1f} LUFS（要求 48000Hz Stereo 且 [{min_lufs}, {max_lufs}] LUFS）",
                metrics={"sample_rate": sr, "channels": ch, "integrated_lufs": lufs},
            )
        )

        # 4. Video Technical & Non-Black Frame Check
        w = int(v_stream.get("width") or 0)
        h = int(v_stream.get("height") or 0)
        dur = float(fmt.get("duration") or 0.0)
        bitrate_kbps = round(float(fmt.get("bit_rate") or 0.0) / 1000.0, 1)
        frames_ok, frame_metrics = _check_non_black_frames(video_path, ep_paths.qa_dir, settings.data_root, dur)
        valid_res = (w, h) in ((1080, 1920), (1920, 1080))
        ok_video = valid_res and (bitrate_kbps >= min_bitrate_kbps) and (dur >= 3.0) and frames_ok
        checks.append(
            QACheckItem(
                check_id="video_visual_qa",
                label="成片码率与非黑屏抽帧",
                passed=ok_video,
                status="PASS" if ok_video else "FAIL",
                detail=f"{w}x{h} | {bitrate_kbps} kbps | {dur:.1f}s | 3帧抽检={'通过' if frames_ok else '异常'}",
                metrics={"width": w, "height": h, "bitrate_kbps": bitrate_kbps, "duration_sec": round(dur, 2), **frame_metrics},
            )
        )
    else:
        checks.append(QACheckItem("audio_broadcast", "48kHz 广播级音频", False, "FAIL", "未找到可审计的成片 MP4"))
        checks.append(QACheckItem("video_visual_qa", "成片码率与非黑屏抽帧", False, "FAIL", "未找到可审计的成片 MP4"))

    # 5. Cover YuNet Check
    intake_f = ep_paths.raw_dir / "intake_meta.json"
    intake = json.loads(intake_f.read_text(encoding="utf-8")) if intake_f.exists() else {}
    channel = str(intake.get("channel") or "")
    if is_exempt_cover_channel(channel, settings) or not require_cover_pass:
        checks.append(
            QACheckItem("cover_yunet", "标准封面 YuNet 校验", True, "SKIPPED_EXEMPT", f"免图频道或已豁免 ({channel or 'config'})")
        )
    else:
        covs = [p for p in sorted(ep_paths.covers_dir.glob("*.jpg")) if "preview" not in p.name.lower()]
        if covs:
            roles_f = ep_paths.covers_dir / "roles.json"
            rep = run_check_cover_yunet(covs[0], roles_path=(roles_f if roles_f.exists() else None), mode="short")
            ok_cov = bool(rep.get("pass"))
            checks.append(
                QACheckItem(
                    check_id="cover_yunet",
                    label="标准封面 YuNet 校验",
                    passed=ok_cov,
                    status="PASS" if ok_cov else "FAIL",
                    detail="3:4 安全区与防变形全项通过" if ok_cov else f"未通过: {'; '.join(rep.get('fails') or [])}",
                    metrics=rep.get("metrics") or {},
                )
            )
        else:
            checks.append(QACheckItem("cover_yunet", "标准封面 YuNet 校验", False, "FAIL", "4-成品与封面/封面 下缺少标准封面底图"))

    # 6. Risk & Short Title Metadata Check
    title = str(ep.get("title") or "")
    short_t = sanitize_short_title(title, max_len=14)
    hit_risk = [kw for kw in RISK_KEYWORDS if kw in title]
    ok_meta = bool(short_t) and len(short_t) <= 14 and not hit_risk
    checks.append(
        QACheckItem(
            check_id="metadata_risk",
            label="短标题与风控词校验",
            passed=ok_meta,
            status="PASS" if ok_meta else "FAIL",
            detail=f"短标题「{short_t}」({len(short_t)}字)，命中风控词 {len(hit_risk)} 个",
            metrics={"short_title": short_t, "risk_hits": hit_risk},
        )
    )

    passed_all = all(c.passed for c in checks)
    failed_ids = [c.check_id for c in checks if not c.passed]
    report = QAAuditReport(
        episode_id=episode_id,
        passed=passed_all,
        checked_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        video_path=str(video_path) if video_path else "",
        video_fingerprint=video_fp,
        passed_count=sum(1 for c in checks if c.passed),
        total_count=len(checks),
        failed_checks=failed_ids,
        checks=checks,
    )

    audit_path = assert_writable_path(ep_paths.qa_audit_path, settings.data_root)
    audit_path.write_text(json.dumps(report.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")

    db.record_stage_completion(
        episode_id,
        "QA_PASSED_READY" if passed_all else "QA_BLOCKED_REVIEW",
        compute_stage_hash(report.to_dict()),
        qa_status="PASS" if passed_all else "BLOCKED",
    )
    return report
