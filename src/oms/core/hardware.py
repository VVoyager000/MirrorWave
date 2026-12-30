from __future__ import annotations

import json
import os
import platform
import shutil
import socket
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from oms.core.config import APP_ROOT, RESERVED_EXTERNAL_PORTS, Settings, assert_writable_path


@dataclass
class HardwareProfile:
    os_name: str
    cpu_cores: int
    ram_gb: float
    free_disk_gb: float
    gpu_name: str = ""
    gpu_vram_mb: int = 0
    cuda_driver: str = ""
    nvenc_available: bool = False
    ffmpeg_path: str = ""
    node_path: str = ""
    gptsovits_detected_dir: str = ""
    gptsovits_online: bool = False
    tier: str = "B"  # S (RTX >=12GB) | A (NVIDIA 6-11GB) | B (CPU / iGPU)
    recommended_encoder: str = "libx264"
    recommended_concurrency: int = 2
    recommended_tts_provider: str = "edge_tts"
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def find_ffmpeg_binary() -> str:
    """优先使用打包内置便携 FFmpeg，其次探测系统 PATH。"""
    bundled = APP_ROOT / "runtime" / "ffmpeg" / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg")
    if bundled.exists():
        return str(bundled)
    found = shutil.which("ffmpeg")
    return found or ""


def find_node_binary() -> str:
    bundled = APP_ROOT / "runtime" / "node" / ("node.exe" if os.name == "nt" else "node")
    if bundled.exists():
        return str(bundled)
    return shutil.which("node") or ""


def _detect_ram_gb() -> float:
    try:
        if os.name == "nt":
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
                return round(stat.ullTotalPhys / (1024**3), 1)
    except Exception:
        pass
    return 16.0


def _detect_nvidia_gpu() -> tuple[str, int, str]:
    try:
        res = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=4,
        )
        if res.returncode == 0 and res.stdout.strip():
            parts = [p.strip() for p in res.stdout.strip().splitlines()[0].split(",")]
            if len(parts) >= 3:
                return parts[0], int(float(parts[1])), parts[2]
    except Exception:
        pass
    return "", 0, ""


def _detect_nvenc(ffmpeg_bin: str) -> bool:
    if not ffmpeg_bin:
        return False
    try:
        res = subprocess.run([ffmpeg_bin, "-hide_banner", "-encoders"], capture_output=True, text=True, timeout=5)
        return "h264_nvenc" in (res.stdout or "")
    except Exception:
        return False


def _probe_gptsovits_online(url: str) -> bool:
    import httpx

    try:
        with httpx.Client(timeout=0.5, trust_env=False) as client:
            r = client.get(url.rstrip("/") + "/")
            return r.status_code < 500
    except Exception:
        return False


def find_available_port(preferred: int = 18100) -> int:
    for port in range(preferred, preferred + 50):
        if port in RESERVED_EXTERNAL_PORTS:
            continue
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    return preferred


def probe_hardware(
    settings: Settings,
    *,
    simulate_no_gpu: bool = False,
    save_report: bool = True,
) -> HardwareProfile:
    """
    自动探测外部硬件支撑条件并分档（Tier S / A / B）：
    - Tier S: NVIDIA >= 12GB VRAM + NVENC -> h264_nvenc + concurrency=8 + 支持本地 GPT-SoVITS
    - Tier A: NVIDIA 6-11GB VRAM + NVENC -> h264_nvenc + concurrency=4 + 推荐 Edge-TTS / 云端 TTS
    - Tier B: 无独显 / 无 NVENC -> 自动平滑降级 libx264 CPU 编码 + concurrency=2 + 免费 Edge-TTS
    """
    cpu_cores = os.cpu_count() or 4
    ram_gb = _detect_ram_gb()
    check_path = settings.data_root if settings.data_root.exists() else Path.cwd()
    free_gb = round(shutil.disk_usage(check_path).free / (1024**3), 1)
    ffmpeg_bin = find_ffmpeg_binary()
    node_bin = find_node_binary()

    if simulate_no_gpu:
        gpu_name, gpu_vram, driver = "", 0, ""
        nvenc = False
    else:
        gpu_name, gpu_vram, driver = _detect_nvidia_gpu()
        nvenc = bool(gpu_name) and _detect_nvenc(ffmpeg_bin)

    gptsovits_online = False if simulate_no_gpu else _probe_gptsovits_online(settings.gptsovits_url)
    gptsovits_dir = settings.gptsovits_install_dir if (settings.gptsovits_install_dir and Path(settings.gptsovits_install_dir).exists()) else ""

    warnings: list[str] = []
    if free_gb < 15.0:
        warnings.append(f"剩余磁盘空间仅 {free_gb} GB，建议预留 ≥ 20 GB 用于 1080p 视频渲染缓存")
    if not ffmpeg_bin:
        warnings.append("未检测到 FFmpeg，请安装便携运行时包或将 ffmpeg 加入 PATH")
    if not node_bin:
        warnings.append("未检测到 Node.js，Remotion Spatial 3D 渲染需要 Node.js 18+")

    if nvenc and gpu_vram >= 12000:
        tier = "S"
        enc = "h264_nvenc"
        conc = min(8, max(4, cpu_cores // 2))
        rec_tts = "local_gptsovits" if (gptsovits_online or gptsovits_dir) else "edge_tts"
    elif nvenc and gpu_vram >= 6000:
        tier = "A"
        enc = "h264_nvenc"
        conc = min(4, max(2, cpu_cores // 3))
        rec_tts = "edge_tts"
    else:
        tier = "B"
        enc = "libx264"
        conc = min(4, max(2, cpu_cores // 4))
        rec_tts = "edge_tts"

    prof = HardwareProfile(
        os_name=f"{platform.system()} {platform.release()}",
        cpu_cores=cpu_cores,
        ram_gb=ram_gb,
        free_disk_gb=free_gb,
        gpu_name=gpu_name,
        gpu_vram_mb=gpu_vram,
        cuda_driver=driver,
        nvenc_available=nvenc,
        ffmpeg_path=ffmpeg_bin,
        node_path=node_bin,
        gptsovits_detected_dir=gptsovits_dir,
        gptsovits_online=gptsovits_online,
        tier=tier,
        recommended_encoder=enc,
        recommended_concurrency=conc,
        recommended_tts_provider=rec_tts,
        warnings=warnings,
    )

    if save_report:
        try:
            target = assert_writable_path(settings.system_layer_dir / "hardware_profile.json", settings.data_root)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(prof.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass
    return prof
