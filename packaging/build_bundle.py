"""
OpenMediaStudio Portable Bundle Builder.

将 OpenMediaStudio 打包成脱离宿主机 Python/FFmpeg 的绿色独立目录：
  dist/OpenMediaStudio/
    ├── OpenMediaStudio.exe       (PyInstaller 编译的原生桌面托盘主程序)
    ├── _internal/                (完整 Python 3.12 + 全部锁定依赖)
    ├── presets/                  (starter_profile.yaml + YuNet ONNX + check_cover.py + Quickstart Demo)
    ├── remotion-studio/          (Spatial 3D Remotion 引擎源码)
    ├── runtime/ffmpeg/           (便携版 ffmpeg.exe + ffprobe.exe + DLL)
    ├── packs/gptsovits_pack.json (外置可选 23.8GB GPU 语音包协议清单)
    ├── LICENSE / THIRD_PARTY_LICENSES.md / README.md / README_ZH.md
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def _copy_ffmpeg_bundle(dst_ffmpeg_dir: Path) -> bool:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return False
    bin_dir = Path(ffmpeg).resolve().parent
    dst_ffmpeg_dir.mkdir(parents=True, exist_ok=True)
    copied = 0
    for f in bin_dir.iterdir():
        if not f.is_file():
            continue
        if f.name.lower() in ("ffmpeg.exe", "ffprobe.exe") or f.suffix.lower() == ".dll":
            shutil.copy2(f, dst_ffmpeg_dir / f.name)
            copied += 1
    return copied >= 2


def build_portable_bundle(out_dir: Path, *, include_optional_plugin: Path | None = None) -> Path:
    out_dir = out_dir.resolve()
    work_dir = out_dir.parent / "_pyinstaller_work"
    spec_dir = out_dir.parent / "_pyinstaller_spec"
    app_dist = out_dir / "MirrorWave"

    if app_dist.exists():
        def _force_rm(func, path, _exc):
            import os, stat
            try:
                os.chmod(path, stat.S_IWRITE)
                func(path)
            except Exception:
                pass
        shutil.rmtree(app_dist, onexc=_force_rm)
    out_dir.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)
    spec_dir.mkdir(parents=True, exist_ok=True)

    launcher_py = REPO_ROOT / "packaging" / "launcher.py"
    static_src = REPO_ROOT / "src" / "oms" / "workbench" / "static"

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onedir",
        "--name",
        "MirrorWave",
        "--distpath",
        str(out_dir),
        "--workpath",
        str(work_dir),
        "--specpath",
        str(spec_dir),
        "--add-data",
        f"{static_src};oms/workbench/static",
        "--collect-submodules",
        "oms",
        "--collect-all",
        "jieba",
        "--collect-all",
        "edge_tts",
        "--collect-all",
        "uvicorn",
        "--collect-all",
        "fastapi",
        "--collect-all",
        "pystray",
        "--hidden-import",
        "uvicorn.logging",
        "--hidden-import",
        "uvicorn.loops.auto",
        "--hidden-import",
        "uvicorn.protocols.http.auto",
        "--hidden-import",
        "uvicorn.lifespan.on",
        str(launcher_py),
    ]
    print("Running PyInstaller:", " ".join(cmd[:10]), "...")
    res = subprocess.run(cmd, cwd=str(REPO_ROOT))
    if res.returncode != 0:
        raise RuntimeError(f"PyInstaller failed with exit code {res.returncode}")

    # Copy presets (including YuNet ONNX & check_cover.py)
    shutil.copytree(REPO_ROOT / "presets", app_dist / "presets", dirs_exist_ok=True)
    shutil.copytree(
        REPO_ROOT / "remotion-studio",
        app_dist / "remotion-studio",
        ignore=shutil.ignore_patterns("node_modules", "out", "build", ".cache"),
        dirs_exist_ok=True,
    )
    shutil.copytree(REPO_ROOT / "packaging" / "packs", app_dist / "packs", dirs_exist_ok=True)

    for doc in ("LICENSE", "THIRD_PARTY_LICENSES.md", "README.md", "README_ZH.md", ".env.example"):
        src = REPO_ROOT / doc
        if src.exists():
            shutil.copy2(src, app_dist / doc)

    # Copy portable FFmpeg runtime
    has_ff = _copy_ffmpeg_bundle(app_dist / "runtime" / "ffmpeg")
    print(f"Bundled portable FFmpeg: {has_ff}")

    # Optional external plugin staging (outside Apache-2.0 source repo)
    if include_optional_plugin and include_optional_plugin.exists():
        dst_plug = app_dist / "optional_plugins" / include_optional_plugin.name
        shutil.copytree(
            include_optional_plugin,
            dst_plug,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
            dirs_exist_ok=True,
        )
        print(f"Staged optional plugin: {dst_plug}")

    print(f"Portable bundle ready at: {app_dist}")
    return app_dist


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, required=True, help="Output dist directory (e.g. F:\\OpenMediaStudio_Sandbox\\dist)")
    ap.add_argument("--optional-plugin", type=Path, default=None, help="Optional external plugin directory to stage for installer")
    args = ap.parse_args()
    build_portable_bundle(args.out_dir, include_optional_plugin=args.optional_plugin)


if __name__ == "__main__":
    main()
