from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

from oms.core.config import Settings, assert_writable_path
from oms.core.hardware import find_ffmpeg_binary, find_node_binary, probe_hardware
from oms.core.paths import EpisodePaths
from oms.core.user_config import load_user_config
from oms.timeline.schema import OutputRenderSpec, TimelineIR


def _select_video_encoder(settings: Settings) -> tuple[str, int]:
    """根据用户定制覆写与硬件自动分档决定 NVENC / libx264 与并发数。"""
    ucfg = load_user_config(settings)
    hw_cfg = ucfg.get("hardware") or {}
    prof = probe_hardware(settings, save_report=False)

    override_enc = str(hw_cfg.get("override_encoder") or "auto")
    if override_enc in ("h264_nvenc", "libx264"):
        enc = override_enc if (override_enc == "libx264" or prof.nvenc_available) else "libx264"
    else:
        enc = prof.recommended_encoder

    override_conc = int(hw_cfg.get("override_concurrency") or 0)
    conc = override_conc if override_conc > 0 else prof.recommended_concurrency
    return enc, conc


def ensure_ambient_backdrop(ep_paths: EpisodePaths, settings: Settings, duration_sec: float) -> Path:
    """无外部原视频时生成 1280x720 流畅深色渐变呼吸底片（绝不纯黑，保证 3 帧质检合规）。"""
    ffmpeg = find_ffmpeg_binary()
    if not ffmpeg:
        raise RuntimeError("FFmpeg 未找到")
    dst = assert_writable_path(ep_paths.visual_ir_dir / "ambient_lecture_backdrop.mp4", settings.data_root)
    dur = max(2.0, duration_sec)
    # 使用 geq 生成带细腻科技网格光泽的深蓝底片，视觉高级且非纯黑屏
    cmd = [
        ffmpeg,
        "-y",
        "-loglevel",
        "error",
        "-f",
        "lavfi",
        "-i",
        f"color=c=#141E36:s=1280x720:r=30:d={dur:.2f}",
        "-vf",
        "drawgrid=w=80:h=80:t=1:c=#38BDF8@0.22,drawbox=x=40:y=40:w=1200:h=640:color=#7C5CFF@0.28:t=3",
        "-c:v",
        "libx264",
        "-preset",
        "ultrafast",
        "-pix_fmt",
        "yuv420p",
        str(dst),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not dst.exists():
        raise RuntimeError(f"生成兜底底片失败: {res.stderr[-300:]}")
    return dst


class DualScreenCompositor:
    """
    硬件自适应双屏合成器：
    - 有 Remotion 渲染环境时：极速 H.264 JPEG 渲染 Spatial 3D 上/右屏 + FFmpeg (h264_nvenc / libx264) 双屏叠加；
    - 无 Node/Remotion 或纯离线 Quickstart 极速模式下：提供零依赖纯 FFmpeg 高清双屏卡片渲染兜底，确保任何电脑 100% 出片！
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.ffmpeg = find_ffmpeg_binary()
        self.node = find_node_binary()
        if not self.ffmpeg:
            raise RuntimeError("未检测到 FFmpeg，请检查运行环境")

    def _has_ready_remotion(self) -> bool:
        ws = self.settings.remotion_ws_dir
        return bool(self.node and ws.exists() and (ws / "node_modules" / ".bin").exists())

    def _render_remotion_layer(
        self,
        *,
        ir: TimelineIR,
        spec: OutputRenderSpec,
        out_mp4: Path,
        props_path: Path,
        concurrency: int,
    ) -> Path:
        comp_id = "DualScreenVertical" if spec.layout == "vertical_dual" else "DualScreenLandscape"
        props = {
            "ir": ir.model_dump(),
            "outputId": spec.output_id,
        }
        props_path.write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")

        ws = self.settings.remotion_ws_dir
        remotion_cli = ws / "node_modules" / ".bin" / ("remotion.cmd" if os.name == "nt" else "remotion")
        cmd = [
            str(remotion_cli),
            "render",
            "src/index.ts",
            comp_id,
            str(out_mp4),
            f"--props={props_path}",
            "--codec=h264",
            "--image-format=jpeg",
            "--jpeg-quality=92",
            "--crf=17",
            f"--concurrency={concurrency}",
        ]
        res = subprocess.run(cmd, cwd=str(ws), capture_output=True, text=True)
        if res.returncode != 0 or not out_mp4.exists():
            raise RuntimeError(f"Remotion 渲染失败: {(res.stderr or res.stdout)[-500:]}")
        return out_mp4

    def _render_ffmpeg_dual_fallback(
        self,
        *,
        ir: TimelineIR,
        spec: OutputRenderSpec,
        lecture_video: Path,
        master_audio: Path,
        output_mp4: Path,
        encoder: str,
    ) -> Path:
        """零 Node 依赖的高清双屏合成兜底（动态套用当前所选一键模板配色 + 下/左屏实景视频 + 48kHz 音频）。"""
        dur_sec = max(2.0, ir.total_duration_ms / 1000.0)
        vtheme = (load_user_config(self.settings).get("visual_theme") or {})
        bg_c = str(vtheme.get("bg_top") or "#0F172A")
        card_c = str(vtheme.get("card_bg") or "#162238")
        border_c = str(vtheme.get("card_border") or "#38BDF8")
        accent_c = str(vtheme.get("accent_primary") or "#38BDF8")
        sub_c = str(vtheme.get("subtitle_bar_bg") or "#0369A1")

        if spec.layout == "vertical_dual":
            fc = (
                f"color=c={bg_c}:s=1080x1920:r=30:d={dur_sec:.2f},"
                f"drawgrid=w=90:h=90:t=1:c={accent_c}@0.12,"
                f"drawbox=x=48:y=120:w=984:h=640:color={card_c}@0.96:t=fill,"
                f"drawbox=x=48:y=120:w=984:h=640:color={border_c}@0.88:t=4,"
                f"drawbox=x=92:y=170:w=320:h=36:color={accent_c}@0.92:t=fill,"
                f"drawbox=x=92:y=250:w=896:h=120:color={bg_c}@0.85:t=fill,"
                f"drawbox=x=92:y=410:w=896:h=120:color={bg_c}@0.85:t=fill,"
                f"drawbox=x=92:y=570:w=896:h=120:color={bg_c}@0.85:t=fill,"
                f"drawbox=x=80:y=820:w=920:h=86:color={sub_c}@0.95:t=fill[bg];"
                "[0:v]scale=1080:608:force_original_aspect_ratio=increase,crop=1080:608,fps=30[lec];"
                "[bg][lec]overlay=0:980:shortest=1[vout]"
            )
        else:
            fc = (
                f"color=c={bg_c}:s=1920x1080:r=30:d={dur_sec:.2f},"
                f"drawgrid=w=90:h=90:t=1:c={accent_c}@0.12,"
                f"drawbox=x=1010:y=120:w=860:h=840:color={card_c}@0.96:t=fill,"
                f"drawbox=x=1010:y=120:w=860:h=840:color={border_c}@0.88:t=4,"
                f"drawbox=x=1060:y=180:w=360:h=42:color={accent_c}@0.92:t=fill,"
                f"drawbox=x=1060:y=270:w=760:h=160:color={bg_c}@0.85:t=fill,"
                f"drawbox=x=1060:y=470:w=760:h=160:color={bg_c}@0.85:t=fill,"
                f"drawbox=x=1060:y=670:w=760:h=160:color={bg_c}@0.85:t=fill[bg];"
                "[0:v]scale=960:540:force_original_aspect_ratio=increase,crop=960:540,fps=30[lec];"
                "[bg][lec]overlay=30:270:shortest=1[vout]"
            )

        vcodec_args = (
            ["-c:v", "h264_nvenc", "-rc", "cbr", "-preset", "p4", "-b:v", "2800k", "-minrate", "2000k", "-maxrate", "4500k", "-bufsize", "5600k"]
            if encoder == "h264_nvenc"
            else ["-c:v", "libx264", "-preset", "fast", "-b:v", "2600k", "-minrate", "1800k", "-maxrate", "4200k", "-bufsize", "5200k"]
        )
        cmd = [
            self.ffmpeg,
            "-y",
            "-loglevel",
            "error",
            "-stream_loop",
            "-1",
            "-i",
            str(lecture_video),
            "-i",
            str(master_audio),
            "-filter_complex",
            fc,
            "-map",
            "[vout]",
            "-map",
            "1:a",
            "-t",
            f"{dur_sec:.2f}",
            *vcodec_args,
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(output_mp4),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0 or not output_mp4.exists():
            raise RuntimeError(f"FFmpeg 双屏合成失败: {res.stderr[-400:]}")
        return output_mp4

    def render_output(
        self,
        *,
        ir: TimelineIR,
        spec: OutputRenderSpec,
        ep_paths: EpisodePaths,
        use_remotion_if_ready: bool = True,
    ) -> dict[str, Any]:
        encoder, concurrency = _select_video_encoder(self.settings)
        out_mp4 = assert_writable_path(
            ep_paths.exports_dir / f"{ir.episode_id}_{spec.output_id}.mp4",
            self.settings.data_root,
        )
        lecture_path = Path(ir.lecture_video_path)
        audio_path = Path(ir.master_audio_path)

        engine_used = "ffmpeg_dual_native"
        if use_remotion_if_ready and self._has_ready_remotion():
            try:
                stage_mp4 = assert_writable_path(
                    ep_paths.visual_ir_dir / f"{spec.output_id}_remotion_stage.mp4",
                    self.settings.data_root,
                )
                props_json = assert_writable_path(
                    ep_paths.visual_ir_dir / f"{spec.output_id}_props.json",
                    self.settings.data_root,
                )
                self._render_remotion_layer(
                    ir=ir, spec=spec, out_mp4=stage_mp4, props_path=props_json, concurrency=concurrency
                )
                dur_sec = max(2.0, ir.total_duration_ms / 1000.0)
                if spec.layout == "vertical_dual":
                    fc = "[1:v]scale=1080:608:force_original_aspect_ratio=increase,crop=1080:608,fps=30[lec];[0:v][lec]overlay=0:980:shortest=1[vout]"
                else:
                    fc = "[1:v]scale=960:540:force_original_aspect_ratio=increase,crop=960:540,fps=30[lec];[0:v][lec]overlay=30:270:shortest=1[vout]"
                vcodec_args = (
                    ["-c:v", "h264_nvenc", "-preset", "p4", "-b:v", "3200k"]
                    if encoder == "h264_nvenc"
                    else ["-c:v", "libx264", "-preset", "fast", "-b:v", "3000k"]
                )
                cmd = [
                    self.ffmpeg,
                    "-y",
                    "-loglevel",
                    "error",
                    "-i",
                    str(stage_mp4),
                    "-stream_loop",
                    "-1",
                    "-i",
                    str(lecture_path),
                    "-i",
                    str(audio_path),
                    "-filter_complex",
                    fc,
                    "-map",
                    "[vout]",
                    "-map",
                    "2:a",
                    "-t",
                    f"{dur_sec:.2f}",
                    *vcodec_args,
                    "-pix_fmt",
                    "yuv420p",
                    "-c:a",
                    "aac",
                    "-ar",
                    "48000",
                    "-ac",
                    "2",
                    "-b:a",
                    "192k",
                    "-movflags",
                    "+faststart",
                    str(out_mp4),
                ]
                res = subprocess.run(cmd, capture_output=True, text=True)
                if res.returncode == 0 and out_mp4.exists():
                    engine_used = "remotion_spatial_3d"
                else:
                    self._render_ffmpeg_dual_fallback(
                        ir=ir,
                        spec=spec,
                        lecture_video=lecture_path,
                        master_audio=audio_path,
                        output_mp4=out_mp4,
                        encoder=encoder,
                    )
            except Exception:
                self._render_ffmpeg_dual_fallback(
                    ir=ir,
                    spec=spec,
                    lecture_video=lecture_path,
                    master_audio=audio_path,
                    output_mp4=out_mp4,
                    encoder=encoder,
                )
        else:
            self._render_ffmpeg_dual_fallback(
                ir=ir,
                spec=spec,
                lecture_video=lecture_path,
                master_audio=audio_path,
                output_mp4=out_mp4,
                encoder=encoder,
            )

        return {
            "output_id": spec.output_id,
            "layout": spec.layout,
            "path": str(out_mp4),
            "size_mb": round(out_mp4.stat().st_size / (1024 * 1024), 2),
            "encoder": encoder,
            "engine": engine_used,
        }
