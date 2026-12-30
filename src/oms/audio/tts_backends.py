from __future__ import annotations

import asyncio
import math
import re
import struct
import subprocess
import wave
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Protocol

import httpx

from oms.core.config import Settings, assert_writable_path
from oms.core.gpu_lock import file_mutex_lock
from oms.core.hardware import find_ffmpeg_binary
from oms.core.user_config import load_user_config
from oms.subtitles.segmenter import SubtitleCue, format_srt, segment_chinese_text

SENTENCE_SPLIT_RE = re.compile(r"(?<=[。！？!?；;])")


@dataclass
class ModuleTiming:
    module_index: int
    title: str
    start_ms: int
    end_ms: int
    sentence_count: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class SynthesisBundleResult:
    voiceover_wav_path: Path
    srt_path: Path
    total_duration_ms: int
    module_timings: list[ModuleTiming]
    subtitles: list[SubtitleCue]
    provider: str


class TTSBackend(Protocol):
    provider_name: str

    def is_available(self) -> bool: ...

    def synthesize_sentence(self, text: str, output_wav: Path) -> float: ...


def prepare_tts_text(text: str, settings: Settings) -> str:
    """保留问号/感叹号自然语调，同时按用户定制词典做可读性纠偏。"""
    ucfg = load_user_config(settings)
    pron = ucfg.get("pronunciation") or {}
    out = text.strip()
    for bad, good in (pron.get("awkward_translations_to_fix") or {}).items():
        out = out.replace(str(bad), str(good))
    for term, spoken in (pron.get("tts_pronunciation_hints") or {}).items():
        out = re.sub(rf"\b{re.escape(str(term))}\b", str(spoken), out)
    return out


def _convert_to_pcm_wav(src: Path, dst_wav: Path, sample_rate: int = 48000) -> float:
    ffmpeg = find_ffmpeg_binary()
    if not ffmpeg:
        raise RuntimeError("未检测到 FFmpeg，无法转换语音格式")
    cmd = [
        ffmpeg,
        "-y",
        "-loglevel",
        "error",
        "-i",
        str(src),
        "-ar",
        str(sample_rate),
        "-ac",
        "1",
        "-c:a",
        "pcm_s16le",
        str(dst_wav),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not dst_wav.exists():
        raise RuntimeError(f"FFmpeg 音频转码失败: {res.stderr[-300:]}")
    with wave.open(str(dst_wav), "rb") as wf:
        return wf.getnframes() / float(wf.getframerate() or sample_rate)


def _write_silence_wav(dst_wav: Path, duration_sec: float = 0.6, sample_rate: int = 48000) -> float:
    nframes = max(1, int(sample_rate * duration_sec))
    with wave.open(str(dst_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(b"\x00\x00" * nframes)
    return nframes / float(sample_rate)


class EdgeTTSBackend:
    """
    零成本、0 显存、免 API Key 的默认开源语音后端（基于 Microsoft Edge Neural TTS）。
    确保任意普通笔记本电脑安装完软件即可 3 分钟跑通全流程！
    """

    provider_name = "edge_tts"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.voice = settings.edge_voice or "zh-CN-YunxiNeural"
        self.rate = settings.edge_rate or "+8%"

    def is_available(self) -> bool:
        try:
            import edge_tts  # noqa: F401
            return True
        except ImportError:
            return False

    def synthesize_sentence(self, text: str, output_wav: Path) -> float:
        import edge_tts

        safe_wav = assert_writable_path(output_wav, self.settings.data_root)
        safe_wav.parent.mkdir(parents=True, exist_ok=True)
        tmp_mp3 = safe_wav.with_suffix(".edge.mp3")

        async def _run() -> None:
            comm = edge_tts.Communicate(text, voice=self.voice, rate=self.rate)
            await comm.save(str(tmp_mp3))

        asyncio.run(_run())
        dur = _convert_to_pcm_wav(tmp_mp3, safe_wav)
        tmp_mp3.unlink(missing_ok=True)
        return dur


class GptSovitsBackend:
    """外置可选本地 GPU 语音克隆后端（带跨进程 GPU 互斥锁与直连本机代理绕过）。"""

    provider_name = "local_gptsovits"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.base_url = settings.gptsovits_url.rstrip("/")

    def is_available(self) -> bool:
        try:
            with httpx.Client(timeout=0.6, trust_env=False) as client:
                r = client.get(f"{self.base_url}/")
                return r.status_code < 500
        except Exception:
            return False

    def synthesize_sentence(self, text: str, output_wav: Path) -> float:
        safe_wav = assert_writable_path(output_wav, self.settings.data_root)
        safe_wav.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "text": text,
            "text_lang": "zh",
            "ref_audio_path": self.settings.gptsovits_ref_audio_path,
            "prompt_lang": "zh",
            "prompt_text": self.settings.gptsovits_prompt_text,
            "speed_factor": self.settings.gptsovits_speed_factor,
            "media_type": "wav",
            "streaming_mode": False,
        }
        raw_wav = safe_wav.with_suffix(".raw.wav")
        with file_mutex_lock(self.settings.resolved_tts_lock_path, data_root=self.settings.data_root):
            with httpx.Client(timeout=120.0, trust_env=False) as client:
                resp = client.post(f"{self.base_url}/tts", json=payload)
                resp.raise_for_status()
                raw_wav.write_bytes(resp.content)
        dur = _convert_to_pcm_wav(raw_wav, safe_wav)
        raw_wav.unlink(missing_ok=True)
        return dur


class CloudTTSBackend:
    """云端高质量语音适配槽（FishAudio / ElevenLabs）。"""

    provider_name = "cloud_tts"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.provider_name = settings.tts_provider

    def is_available(self) -> bool:
        return bool(self.settings.cloud_tts_api_key and self.settings.cloud_tts_voice_id)

    def synthesize_sentence(self, text: str, output_wav: Path) -> float:
        safe_wav = assert_writable_path(output_wav, self.settings.data_root)
        safe_wav.parent.mkdir(parents=True, exist_ok=True)
        tmp_mp3 = safe_wav.with_suffix(".cloud.mp3")
        if self.settings.tts_provider == "cloud_elevenlabs":
            url = f"https://api.elevenlabs.io/v1/text-to-speech/{self.settings.cloud_tts_voice_id}"
            headers = {"xi-api-key": self.settings.cloud_tts_api_key, "Accept": "audio/mpeg"}
            body = {"text": text, "model_id": "eleven_multilingual_v2"}
        else:
            url = "https://api.fish.audio/v1/tts"
            headers = {"Authorization": f"Bearer {self.settings.cloud_tts_api_key}"}
            body = {"text": text, "reference_id": self.settings.cloud_tts_voice_id, "format": "mp3"}
        with httpx.Client(timeout=60.0) as client:
            resp = client.post(url, headers=headers, json=body)
            resp.raise_for_status()
            tmp_mp3.write_bytes(resp.content)
        dur = _convert_to_pcm_wav(tmp_mp3, safe_wav)
        tmp_mp3.unlink(missing_ok=True)
        return dur


class SyntheticToneBackend:
    """离线测试与无网环境兜底语音生成器（纯本地合成清晰温和人声频段提示音，用于 CI/离线演练）。"""

    provider_name = "synthetic_offline"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def is_available(self) -> bool:
        return True

    def synthesize_sentence(self, text: str, output_wav: Path) -> float:
        safe_wav = assert_writable_path(output_wav, self.settings.data_root)
        safe_wav.parent.mkdir(parents=True, exist_ok=True)
        sr = 48000
        dur = max(1.2, min(6.0, len(text) * 0.14))
        n = int(sr * dur)
        frames = bytearray()
        for i in range(n):
            t = i / sr
            env = min(1.0, t / 0.08, max(0.0, (dur - t) / 0.08))
            val = int(env * 5200 * (0.65 * math.sin(2 * math.pi * 220 * t) + 0.35 * math.sin(2 * math.pi * 330 * t)))
            frames.extend(struct.pack("<h", max(-32767, min(32767, val))))
        with wave.open(str(safe_wav), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(bytes(frames))
        return dur


def create_tts_backend(settings: Settings) -> TTSBackend:
    p = (settings.tts_provider or "edge_tts").strip().lower()
    if p == "local_gptsovits":
        g = GptSovitsBackend(settings)
        if g.is_available() and settings.gptsovits_ref_audio_path:
            return g
        return EdgeTTSBackend(settings)
    if p in ("cloud_fishaudio", "cloud_elevenlabs"):
        c = CloudTTSBackend(settings)
        if c.is_available():
            return c
        return EdgeTTSBackend(settings)
    if p == "synthetic_offline":
        return SyntheticToneBackend(settings)
    return EdgeTTSBackend(settings)


def synthesize_modules_to_voiceover(
    *,
    modules: list[dict[str, Any]],
    output_dir: Path,
    settings: Settings,
    tts_backend: TTSBackend | None = None,
    sentence_gap_ms: int = 160,
    module_gap_ms: int = 360,
) -> SynthesisBundleResult:
    """逐句合成精确时长干声 + 自动生成零劈词语义字幕与模块毫秒级锚点。"""
    safe_dir = assert_writable_path(output_dir, settings.data_root)
    safe_dir.mkdir(parents=True, exist_ok=True)
    clips_dir = safe_dir / "tts_clips"
    clips_dir.mkdir(parents=True, exist_ok=True)

    backend = tts_backend or create_tts_backend(settings)
    sr = 48000
    pcm_chunks: list[bytes] = []
    subtitles: list[SubtitleCue] = []
    timings: list[ModuleTiming] = []
    cursor_ms = 0
    clip_idx = 0
    sub_idx = 0

    def _append_silence(ms: int) -> None:
        nonlocal cursor_ms
        if ms <= 0:
            return
        nframes = int(sr * (ms / 1000.0))
        pcm_chunks.append(b"\x00\x00" * nframes)
        cursor_ms += int(round(nframes * 1000.0 / sr))

    for m_pos, mod in enumerate(modules):
        m_idx = int(mod.get("module_index", m_pos + 1))
        m_title = str(mod.get("title") or f"Section {m_idx}")
        raw_text = str(mod.get("tts_text") or "").strip()
        if not raw_text:
            continue
        sentences = [s.strip() for s in SENTENCE_SPLIT_RE.split(raw_text) if s.strip()]
        mod_start = cursor_ms

        for s_pos, sent in enumerate(sentences):
            clip_idx += 1
            spoken = prepare_tts_text(sent, settings)
            clip_wav = clips_dir / f"m{m_idx:02d}_s{clip_idx:03d}.wav"
            dur_sec = backend.synthesize_sentence(spoken, clip_wav)
            with wave.open(str(clip_wav), "rb") as wf:
                raw_pcm = wf.readframes(wf.getnframes())
            sent_start = cursor_ms
            dur_ms = max(200, int(round(dur_sec * 1000.0)))
            pcm_chunks.append(raw_pcm)
            cursor_ms += dur_ms

            # 零劈词语义切分当前句，按字符权重分配精确毫秒区间
            seg_lines = segment_chinese_text(sent, max_chars=16) or [sent]
            weights = [max(1, len(seg)) for seg in seg_lines]
            w_sum = sum(weights)
            seg_cursor = sent_start
            for k, line_text in enumerate(seg_lines):
                sub_idx += 1
                if k == len(seg_lines) - 1:
                    seg_end = cursor_ms
                else:
                    seg_end = seg_cursor + max(180, int(round(dur_ms * weights[k] / w_sum)))
                subtitles.append(
                    SubtitleCue(index=sub_idx, start_ms=seg_cursor, end_ms=seg_end, text=line_text)
                )
                seg_cursor = seg_end

            if s_pos < len(sentences) - 1:
                _append_silence(sentence_gap_ms)

        timings.append(
            ModuleTiming(
                module_index=m_idx,
                title=m_title,
                start_ms=mod_start,
                end_ms=cursor_ms,
                sentence_count=len(sentences),
            )
        )
        if m_pos < len(modules) - 1:
            _append_silence(module_gap_ms)

    vo_wav = assert_writable_path(safe_dir / "voiceover_48k.wav", settings.data_root)
    with wave.open(str(vo_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(b"".join(pcm_chunks))

    srt_path = assert_writable_path(safe_dir / "zero_split_subtitles.srt", settings.data_root)
    srt_path.write_text(format_srt(subtitles), encoding="utf-8")

    return SynthesisBundleResult(
        voiceover_wav_path=vo_wav,
        srt_path=srt_path,
        total_duration_ms=cursor_ms,
        module_timings=timings,
        subtitles=subtitles,
        provider=backend.provider_name,
    )
