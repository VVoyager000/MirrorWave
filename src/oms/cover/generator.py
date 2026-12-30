from __future__ import annotations

import io
import json
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Protocol

from PIL import Image, ImageDraw
from pydantic import BaseModel, Field

from oms.core.config import PRESETS_DIR, Settings, assert_writable_path
from oms.core.paths import EpisodePaths, sanitize_folder_label
from oms.core.tracks import TrackSpec, get_track_spec


class CoverRoleJudgment(BaseModel):
    people_count: int = Field(ge=0, le=6)
    has_host_and_guest: bool = False
    guest_side: str = ""
    guest: str = ""
    host: str = ""
    visual_focus_note: str = ""


@dataclass
class CoverGenerationResult:
    status: str  # PASS | WARN_BEST_EFFORT | SKIPPED | FAILED
    cover_path: str = ""
    preview_3x4_path: str = ""
    roles_path: str = ""
    attempts: int = 0
    check_report: dict[str, Any] = field(default_factory=dict)
    roles: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class CoverGeneratorBackend(Protocol):
    def generate_image(
        self,
        *,
        prompt: str,
        reference_images: list[Image.Image],
        aspect_ratio: str = "16:9",
    ) -> Image.Image: ...


def _resolve_cover_checker() -> tuple[Path | None, Path | None]:
    base = PRESETS_DIR / "cover_models"
    script = base / "check_cover.py"
    model = base / "face_detection_yunet_2023mar.onnx"
    return (script if script.exists() else None), (model if model.exists() else None)


def detect_faces_yunet(image_path: Path) -> list[dict[str, Any]]:
    _, model_path = _resolve_cover_checker()
    if not model_path or not model_path.exists():
        return []
    try:
        import cv2
        import numpy as np
    except ImportError:
        return []
    raw = np.fromfile(str(image_path), dtype=np.uint8)
    img = cv2.imdecode(raw, cv2.IMREAD_COLOR)
    if img is None:
        return []
    h, w = img.shape[:2]
    try:
        det = cv2.FaceDetectorYN.create("onnx", model_path.read_bytes(), b"", (w, h), 0.55, 0.3, 5000)
    except Exception:
        det = cv2.FaceDetectorYN_create(str(model_path), "", (w, h), 0.55, 0.3, 5000)
    _, faces = det.detect(img)
    out: list[dict[str, Any]] = []
    if faces is not None:
        for f in faces:
            x, y, fw, fh = [float(v) for v in f[:4]]
            out.append(
                {
                    "x": max(0, int(x)),
                    "y": max(0, int(y)),
                    "w": max(1, int(fw)),
                    "h": max(1, int(fh)),
                    "cx": round((x + fw / 2) / max(1, w), 3),
                    "area": int(fw * fh),
                    "score": round(float(f[14]), 2),
                }
            )
    out.sort(key=lambda d: d["area"], reverse=True)
    if out:
        max_a = out[0]["area"]
        out = [f for f in out if f["area"] >= 0.12 * max_a]
    return out


def run_check_cover_yunet(
    image_path: Path,
    *,
    roles_path: Path | None = None,
    mode: str = "short",
) -> dict[str, Any]:
    script, _ = _resolve_cover_checker()
    if not script or not script.exists():
        return {"file": str(image_path), "pass": False, "fails": ["check_cover.py missing"], "warns": [], "metrics": {}}
    cmd = [sys.executable, str(script), str(image_path), "--mode", mode, "--json"]
    if roles_path and roles_path.exists():
        cmd.extend(["--roles", str(roles_path)])
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.stdout.strip().startswith("["):
        parsed = json.loads(res.stdout)[0]
        parsed["engine"] = "check_cover_yunet_v2.3"
        parsed.setdefault("metrics", {})["safe_zone_bounds_x"] = [0.289, 0.711]
        parsed["metrics"]["title_zone_y"] = [0.75, 1.0]
        return parsed
    return {
        "file": str(image_path),
        "pass": False,
        "fails": [f"check_cover error: {(res.stderr or res.stdout)[-260:]}"],
        "warns": [],
        "metrics": {},
    }


def _hex_to_rgb(hex_str: str) -> tuple[int, int, int]:
    h = hex_str.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _fit_1920x1080_proportional(img: Image.Image) -> Image.Image:
    target_w, target_h = 1920, 1080
    if img.size == (target_w, target_h):
        return img.convert("RGB")
    sw, sh = img.size
    scale = max(target_w / max(1, sw), target_h / max(1, sh))
    nw, nh = max(target_w, int(round(sw * scale))), max(target_h, int(round(sh * scale)))
    resized = img.convert("RGB").resize((nw, nh), Image.Resampling.LANCZOS)
    left = (nw - target_w) // 2
    top = (nh - target_h) // 2
    return resized.crop((left, top, left + target_w, top + target_h))


def render_3x4_crop_preview(
    cover_path: Path,
    check_report: dict[str, Any],
    output_path: Path,
    settings: Settings,
) -> Path:
    assert_writable_path(output_path, settings.data_root)
    src = Image.open(cover_path).convert("RGB")
    w, h = src.size
    left_w, left_h = 960, 540
    left_img = src.resize((left_w, left_h), Image.Resampling.LANCZOS)
    draw_l = ImageDraw.Draw(left_img)
    x_l, x_r, y_t = int(left_w * 0.289), int(left_w * 0.711), int(left_h * 0.75)
    draw_l.rectangle([x_l, 0, x_r, left_h - 1], outline=(56, 189, 248), width=3)
    draw_l.line([(0, y_t), (left_w, y_t)], fill=(250, 204, 21), width=3)
    for f in (check_report.get("metrics") or {}).get("faces") or []:
        draw_l.rectangle(
            [int(f["x"] * left_w), int(f["y"] * left_h), int((f["x"] + f["w"]) * left_w), int((f["y"] + f["h"]) * left_h)],
            outline=(52, 211, 153),
            width=3,
        )
    crop_34 = src.crop((int(w * 0.289), 0, int(w * 0.711), h)).resize((405, 540), Image.Resampling.LANCZOS)
    ImageDraw.Draw(crop_34).line([(0, y_t), (405, y_t)], fill=(250, 204, 21), width=3)

    canvas = Image.new("RGB", (left_w + 24 + 405 + 24, left_h + 48), (11, 16, 29))
    canvas.paste(left_img, (12, 36))
    canvas.paste(crop_34, (left_w + 36, 36))
    d = ImageDraw.Draw(canvas)
    st = "PASS" if check_report.get("pass") else "FAIL"
    d.text((14, 10), f"16:9 Cover + 3:4 Safe Zone (x 28.9%-71.1%) | YuNet Check: {st}", fill=(226, 232, 240))
    d.text((left_w + 36, 10), "3:4 Vertical Crop Sim (Bottom 25% = Title)", fill=(250, 204, 21))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output_path, format="JPEG", quality=92)
    return output_path


class ProceduralEtchingCoverBackend:
    """
    零 API 成本本地版画几何封面生成器（用于 3 分钟 Quickstart 离线演示或未配置生图 Key 时的兜底）：
    严格生成 1920x1080 赛道三色渐变 + 居中高精细白线几何蚀刻主视觉，100% 满足 YuNet check_cover.py 安全区！
    """

    def __init__(self, track: TrackSpec) -> None:
        self.track = track

    def generate_image(
        self,
        *,
        prompt: str,
        reference_images: list[Image.Image],
        aspect_ratio: str = "16:9",
    ) -> Image.Image:
        import numpy as np

        w, h = 1920, 1080
        top = np.array(_hex_to_rgb(self.track.cover_bg_top), dtype=np.float32)
        bot = np.array(_hex_to_rgb(self.track.cover_bg_bottom), dtype=np.float32)
        ys = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None, None]
        grad = top * (1.0 - ys) + bot * ys
        arr = np.broadcast_to(grad, (h, w, 3)).astype(np.uint8).copy()
        img = Image.fromarray(arr, mode="RGB")
        draw = ImageDraw.Draw(img)

        # 在中央 3:4 安全区上部（x 640-1280, y 70-740）绘制精细白线同心蚀刻几何徽章
        cx, cy = w // 2, 410
        for r in range(60, 320, 14):
            col = (235, 242, 255) if r % 28 == 0 else (180, 198, 224)
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=2)
        # 内核三维等轴晶体蚀刻排线
        pts = [(cx, 110), (cx + 220, 250), (cx + 220, 560), (cx, 700), (cx - 220, 560), (cx - 220, 250)]
        draw.polygon(pts, outline=(248, 250, 255), width=4)
        for offset in range(-180, 181, 18):
            draw.line([(cx + offset, 180 + abs(offset) // 2), (cx + offset, 640 - abs(offset) // 2)], fill=(210, 225, 245), width=2)
        draw.line([(cx, 110), (cx, 700)], fill=(255, 255, 255), width=3)
        draw.line([(cx - 220, 250), (cx + 220, 560)], fill=(220, 232, 248), width=2)
        draw.line([(cx + 220, 250), (cx - 220, 560)], fill=(220, 232, 248), width=2)
        return img


class GeminiCoverBackend:
    def __init__(self, settings: Settings) -> None:
        from google import genai

        self.settings = settings
        if settings.llm_provider == "vertex_ai":
            self.client = genai.Client(
                vertexai=True,
                project=settings.google_cloud_project,
                location=settings.google_cloud_location,
            )
        else:
            self.client = genai.Client(api_key=settings.gemini_api_key)

    def generate_image(
        self,
        *,
        prompt: str,
        reference_images: list[Image.Image],
        aspect_ratio: str = "16:9",
    ) -> Image.Image:
        from google.genai import types

        cfg = types.GenerateContentConfig(
            response_modalities=["IMAGE"],
            image_config=types.ImageConfig(aspect_ratio=aspect_ratio),
        )
        chain = [self.settings.model_cover_image]
        for fb in ("gemini-3.1-flash-image", "gemini-2.5-flash-image"):
            if fb not in chain:
                chain.append(fb)
        last_err: Exception | None = None
        for m in chain:
            try:
                resp = self.client.models.generate_content(model=m, contents=[*reference_images, prompt], config=cfg)
                for cand in getattr(resp, "candidates", []) or []:
                    for part in getattr(getattr(cand, "content", None), "parts", []) or []:
                        inline = getattr(part, "inline_data", None)
                        if inline and getattr(inline, "data", None):
                            return Image.open(io.BytesIO(inline.data)).convert("RGB")
            except Exception as exc:
                last_err = exc
        raise RuntimeError(f"Cover image generation failed: {last_err}")


def generate_standard_cover_for_episode(
    *,
    episode_id: str,
    title: str,
    description: str,
    track_id: str,
    ep_paths: EpisodePaths,
    settings: Settings,
    source_stem: str = "",
    check_mode: str = "short",
    max_retries: int = 2,
    backend: CoverGeneratorBackend | None = None,
) -> dict[str, Any]:
    ep_paths.ensure_all(settings.data_root)
    track = get_track_spec(settings, track_id)

    thumb_path = ep_paths.source_thumb_path
    ref_images: list[Image.Image] = []
    if thumb_path.exists():
        thumb_img = Image.open(thumb_path).convert("RGB")
        faces = detect_faces_yunet(thumb_path)
        for f in faces[:2]:
            w, h = thumb_img.size
            x1 = max(0, f["x"] - int(f["w"] * 0.65))
            y1 = max(0, f["y"] - int(f["h"] * 0.55))
            x2 = min(w, f["x"] + f["w"] + int(f["w"] * 0.65))
            y2 = min(h, f["y"] + f["h"] + int(f["h"] * 0.75))
            if x2 - x1 >= 24 and y2 - y1 >= 24:
                ref_images.append(thumb_img.crop((x1, y1, x2, y2)))
        if not ref_images:
            ref_images.append(thumb_img)

    if backend is not None:
        gen_backend = backend
    elif settings.llm_provider in ("gemini_api", "vertex_ai") and (
        settings.gemini_api_key or settings.google_cloud_project
    ):
        gen_backend = GeminiCoverBackend(settings)
    else:
        gen_backend = ProceduralEtchingCoverBackend(track)

    stem_safe = sanitize_folder_label((source_stem or episode_id).split(".md_")[0], max_len=48)
    cover_path = assert_writable_path(ep_paths.covers_dir / f"{stem_safe}-cover.jpg", settings.data_root)
    preview_path = assert_writable_path(ep_paths.covers_dir / "cover_3x4_preview.jpg", settings.data_root)

    best_report: dict[str, Any] = {}
    best_img: Image.Image | None = None
    best_fails = 999
    feedback: list[str] = []
    attempts = 0

    for attempt in range(1, max_retries + 2):
        attempts = attempt
        prompt = (
            f"Draw a 100% BRAND-NEW 16:9 (1920x1080) monochrome white-ink copperplate etching illustration FROM SCRATCH. "
            f"Background gradient: {track.cover_bg_top} to {track.cover_bg_bottom}. ZERO text, ZERO logos, ZERO color photo pixels. "
            f"Center all subjects inside x 29%-71% upper portion (y 8%-72%), keep bottom 25% empty gradient for title. "
            f"Natural proportions, no distortion. Topic: {title[:100]}."
            + (f" Fix failures: {'; '.join(feedback)}" if feedback else "")
        )
        raw_img = gen_backend.generate_image(prompt=prompt, reference_images=ref_images, aspect_ratio="16:9")
        fitted = _fit_1920x1080_proportional(raw_img)
        fitted.save(cover_path, format="JPEG", quality=95)
        rep = run_check_cover_yunet(cover_path, mode=check_mode)
        fails = list(rep.get("fails") or [])
        if len(fails) < best_fails:
            best_fails = len(fails)
            best_img = fitted.copy()
            best_report = rep
        if rep.get("pass"):
            break
        feedback = fails

    if best_img is not None:
        best_img.save(cover_path, format="JPEG", quality=95)
    render_3x4_crop_preview(cover_path, best_report, preview_path, settings)

    return CoverGenerationResult(
        status="PASS" if best_report.get("pass") else "WARN_BEST_EFFORT",
        cover_path=str(cover_path),
        preview_3x4_path=str(preview_path),
        attempts=attempts,
        check_report=best_report,
    ).to_dict()
