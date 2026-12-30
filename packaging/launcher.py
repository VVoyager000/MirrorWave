r"""
MirrorWave Native Windows Desktop Tray Launcher (MirrorWave.exe).

- Zero CLI required: double-click to start Workbench + System Tray icon
- Auto-wires bundled portable runtime\ffmpeg & runtime\node into PATH
- Persists user-chosen Data Factory root in %LOCALAPPDATA%\MirrorWave\launcher_state.json
- Supports `--headless-smoke` for automated CI / installer end-to-end verification
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path
from typing import Any

import httpx
import uvicorn
from PIL import Image, ImageDraw

from oms import __version__
from oms.core.config import APP_ROOT, Settings
from oms.core.hardware import find_available_port, probe_hardware
from oms.workbench.app import create_workbench_app


def _state_file_path() -> Path:
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "MirrorWave"
    base.mkdir(parents=True, exist_ok=True)
    return base / "launcher_state.json"


def load_saved_data_root() -> Path:
    sf = _state_file_path()
    if sf.exists():
        try:
            data = json.loads(sf.read_text(encoding="utf-8"))
            val = str(data.get("data_root") or "").strip()
            if val:
                return Path(val)
        except Exception:
            pass
    return Path.home() / "MirrorWave_Data"


def save_data_root(data_root: Path) -> None:
    sf = _state_file_path()
    sf.write_text(json.dumps({"data_root": str(data_root)}, ensure_ascii=False, indent=2), encoding="utf-8")


def _inject_bundled_runtime_paths() -> None:
    extra_bins: list[str] = []
    for rel in ("runtime/ffmpeg", "runtime/node"):
        p = APP_ROOT / rel
        if p.exists():
            extra_bins.append(str(p))
    if extra_bins:
        os.environ["PATH"] = os.pathsep.join(extra_bins) + os.pathsep + os.environ.get("PATH", "")


def _build_tray_icon() -> Image.Image:
    """绘制 MirrorWave 标志性 M/W 上下镜像几何托盘图标（青蓝+翡翠，绝不撞暗黑紫）。"""
    img = Image.new("RGBA", (64, 64), (8, 13, 22, 255))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([4, 4, 60, 60], radius=14, fill=(15, 23, 42, 255), outline=(14, 165, 233, 255), width=4)
    # Upper M wave (cyan) + lower mirrored W wave (emerald)
    d.line([(14, 28), (22, 14), (32, 26), (42, 14), (50, 28)], fill=(56, 189, 248, 255), width=4)
    d.line([(14, 36), (22, 50), (32, 38), (42, 50), (50, 36)], fill=(16, 185, 129, 255), width=4)
    return img


def main() -> int:
    parser = argparse.ArgumentParser(description="OpenMediaStudio Desktop Launcher")
    parser.add_argument("--data-root", type=str, default="", help="Override Data Factory root directory")
    parser.add_argument("--port", type=int, default=18100, help="Preferred workbench port")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open browser window")
    parser.add_argument("--headless-smoke", action="store_true", help="Start, verify /api/health, then exit cleanly")
    args = parser.parse_args()

    _inject_bundled_runtime_paths()
    data_root = Path(args.data_root) if args.data_root.strip() else load_saved_data_root()
    if args.data_root.strip() and not args.headless_smoke:
        save_data_root(data_root)

    os.environ["OMS_DATA_ROOT"] = str(data_root)
    settings = Settings(OMS_DATA_ROOT=data_root)
    settings.ensure_data_dirs()
    hw = probe_hardware(settings, save_report=True)
    port = find_available_port(args.port)
    url = f"http://127.0.0.1:{port}"

    app = create_workbench_app(settings)
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    srv_thread = threading.Thread(target=server.run, daemon=True)
    srv_thread.start()

    # Wait until local server is responsive
    health_payload: dict[str, Any] | None = None
    for _ in range(40):
        try:
            r = httpx.get(f"{url}/api/health", timeout=3.0, trust_env=False)
            if r.status_code == 200:
                health_payload = r.json()
                break
        except Exception:
            time.sleep(0.3)

    if args.headless_smoke:
        server.should_exit = True
        srv_thread.join(timeout=5.0)
        if not health_payload or health_payload.get("status") != "ok":
            print("SMOKE_FAILED: health endpoint did not respond")
            return 1
        print(
            json.dumps(
                {
                    "smoke": "PASS",
                    "version": __version__,
                    "url": url,
                    "data_root": str(data_root),
                    "hardware_tier": hw.tier,
                    "encoder": hw.recommended_encoder,
                    "ffmpeg": hw.ffmpeg_path,
                    "plugins": health_payload.get("plugins", []),
                },
                ensure_ascii=False,
            )
        )
        return 0

    if not args.no_browser:
        webbrowser.open(url)

    try:
        import pystray

        def _open_ui(icon: Any, item: Any) -> None:
            webbrowser.open(url)

        def _open_data(icon: Any, item: Any) -> None:
            if os.name == "nt":
                subprocess.Popen(["explorer", str(data_root)])

        def _quit(icon: Any, item: Any) -> None:
            server.should_exit = True
            icon.stop()

        icon = pystray.Icon(
            "MirrorWave",
            _build_tray_icon(),
            f"MirrorWave v{__version__} ({url})",
            menu=pystray.Menu(
                pystray.MenuItem(f"打开工作台 ({url})", _open_ui, default=True),
                pystray.MenuItem("打开数据工厂目录", _open_data),
                pystray.MenuItem("安全退出", _quit),
            ),
        )
        icon.run()
    except Exception:
        # 无托盘环境回退阻塞等待
        while srv_thread.is_alive():
            time.sleep(1.0)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
