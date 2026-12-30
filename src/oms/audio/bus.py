from __future__ import annotations

import json
import math
import re
import struct
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from oms.core.config import assert_writable_path
from oms.core.hardware import find_ffmpeg_binary

LUFS_RE = re.compile(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS")


@dataclass
class BroadcastMixResult:
    output_wav: Path
    total_duration_ms: int
    sample_rate: int
    channels: int
    integrated_lufs: float


def ensure_procedural_sfx(sfx_dir: Path, data_root: Path) -> dict[str, Path]:
    """零版权依赖程序化生成细腻切卡音效 (whoosh / tick)。"""
    safe_dir = assert_writable_path(sfx_dir, data_root)
    safe_dir.mkdir(parents=True, exist_ok=True)
    whoosh = safe_dir / "card_whoosh_48k.wav"
    if not whoosh.exists():
        sr = 48000
        dur = 0.22
        n = int(sr * dur)
        buf = bytearray()
        for i in range(n):
            t = i / sr
            env = math.sin(math.pi * t / dur) ** 1.6
            freq = 160.0 + 380.0 * (1.0 - t / dur)
            sample = int(env * 3800 * math.sin(2 * math.pi * freq * t))
            buf.extend(struct.pack("<hh", sample, sample))
        with wave.open(str(whoosh), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(bytes(buf))
    return {"whoosh": whoosh}


def probe_media_info(media_path: Path) -> dict[str, Any]:
    ffmpeg = find_ffmpeg_binary()
    ffprobe = str(Path(ffmpeg).with_name("ffprobe.exe" if ffmpeg.endswith(".exe") else "ffprobe")) if ffmpeg else "ffprobe"
    cmd = [
        ffprobe,
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(media_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not res.stdout.strip():
        return {}
    return json.loads(res.stdout)


def measure_integrated_lufs(media_path: Path) -> float:
    ffmpeg = find_ffmpeg_binary()
    if not ffmpeg:
        return -14.0
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-nostats",
        "-i",
        str(media_path),
        "-af",
        "ebur128=peak=true",
        "-f",
        "null",
        "-",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    matches = LUFS_RE.findall(res.stderr or "")
    if matches:
        return float(matches[-1])
    return -14.0


def mix_broadcast_audio(
    *,
    voiceover_wav: Path,
    output_wav: Path,
    data_root: Path,
    bgm_path: Path | None = None,
    bgm_gain_db: float = -30.0,
    card_switch_times_ms: list[int] | None = None,
    sfx_whoosh_path: Path | None = None,
    target_lufs: float = -14.0,
) -> BroadcastMixResult:
    """48kHz Stereo -14 LUFS 广播级母带混音（支持人声频段 EQ 避让 BGM + 精准切卡 SFX）。"""
    ffmpeg = find_ffmpeg_binary()
    if not ffmpeg:
        raise RuntimeError("FFmpeg 未找到，无法执行广播级混音")

    safe_out = assert_writable_path(output_wav, data_root)
    safe_out.parent.mkdir(parents=True, exist_ok=True)

    inputs = ["-i", str(voiceover_wav)]
    filters = ["[0:a]aformat=sample_rates=48000:channel_layouts=stereo[vo]"]
    mix_labels = ["[vo]"]
    in_idx = 1

    if bgm_path and bgm_path.exists():
        inputs.extend(["-stream_loop", "-1", "-i", str(bgm_path)])
        filters.append(
            f"[{in_idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,"
            f"equalizer=f=2200:t=q:w=1.2:g=-6,volume={bgm_gain_db}dB[bgm]"
        )
        mix_labels.append("[bgm]")
        in_idx += 1

    if sfx_whoosh_path and sfx_whoosh_path.exists() and card_switch_times_ms:
        for ms in card_switch_times_ms[:16]:
            if ms <= 0:
                continue
            inputs.extend(["-i", str(sfx_whoosh_path)])
            lbl = f"sfx{in_idx}"
            filters.append(
                f"[{in_idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,"
                f"volume=-14dB,adelay={ms}|{ms}[{lbl}]"
            )
            mix_labels.append(f"[{lbl}]")
            in_idx += 1

    if len(mix_labels) > 1:
        filters.append(
            f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0,"
            f"loudnorm=I={target_lufs}:TP=-1.5:LRA=7[out]"
        )
    else:
        filters.append(f"[vo]loudnorm=I={target_lufs}:TP=-1.5:LRA=7[out]")

    cmd = [
        ffmpeg,
        "-y",
        "-loglevel",
        "error",
        *inputs,
        "-filter_complex",
        ";".join(filters),
        "-map",
        "[out]",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-c:a",
        "pcm_s16le",
        str(safe_out),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not safe_out.exists():
        raise RuntimeError(f"广播混音失败: {res.stderr[-400:]}")

    with wave.open(str(safe_out), "rb") as wf:
        dur_ms = int(round((wf.getnframes() / float(wf.getframerate() or 48000)) * 1000.0))
        sr = wf.getframerate()
        ch = wf.getnchannels()
    lufs = measure_integrated_lufs(safe_out)
    return BroadcastMixResult(
        output_wav=safe_out,
        total_duration_ms=dur_ms,
        sample_rate=sr,
        channels=ch,
        integrated_lufs=lufs,
    )
