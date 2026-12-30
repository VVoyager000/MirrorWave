# Third-Party Licenses & Compliance Notices

OpenMediaStudio core source code (`src/oms/`, `packaging/`, `presets/`) is licensed under the **Apache License 2.0**.

When building or redistributing packaged binaries, users and organizations must respect the licenses of optional or bundled third-party components:

1. **Remotion** (`remotion-studio/`):
   - Licensed under the **Remotion License** (Source-Available).
   - Free for individuals and organizations with up to 3 employees. Commercial organizations with 4+ employees require a Remotion Company License (see https://remotion.dev/license).
   - OpenMediaStudio decouples rendering via `timeline.ir.json` (`TimelineIR`) and includes a built-in FFmpeg dual-screen fallback so users can render without Remotion or plug in MIT-licensed alternatives.
2. **FFmpeg**:
   - Invoked strictly as an external standalone command-line binary (not statically linked).
   - Packaged installers should bundle an **LGPL-2.1+** build of FFmpeg or download FFmpeg separately during installation with source attribution (https://ffmpeg.org/legal.html).
3. **OpenCV & YuNet Face Detection Model** (`presets/cover_models/face_detection_yunet_2023mar.onnx`):
   - Apache-2.0 / MIT (OpenCV Zoo: https://github.com/opencv/opencv_zoo).
4. **yt-dlp**:
   - Unlicense (Public Domain). Users are solely responsible for complying with copyright law and platform Terms of Service.
5. **External Platform Plugins & Optional GPU Packs**:
   - Heavy GPU voice-cloning packs (e.g., GPT-SoVITS) and unofficial browser automation plugins are NOT bundled in the Apache-2.0 core repository and are governed by their own separate licenses and disclaimers.
