# 🌊 MirrorWave (`M/W`)

**Code-First Dual-Screen Spatial 3D Video Production Studio — 6 One-Click Visual Templates, 6-Point QA Gatekeeper, Hardware-Adaptive Engine & Modular Plugins.**

> **`M` ↔ `W` (Vertical Mirror Inversion)**: Turning high-entropy raw knowledge into structured dual-screen visual clarity — Top/Right Spatial 3D knowledge stage mirrored with Bottom/Left live keynote footage.

[English](./README.md) | [简体中文](./README_ZH.md) | [Third-Party Licenses](./THIRD_PARTY_LICENSES.md) | [Contributing](./CONTRIBUTING.md)

[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](./LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg)](https://python.org)

---

## Key Highlights

1. **6 Radically Distinct One-Click Studio Templates (Anti-Clone Design)**
   Switch visual skin, subtitle bar, cover palette, and writer narrative tone in **one click**—so no two creator channels ever look alike:
   - **`swiss_editorial_paper`** — Warm ivory daylight paper + black grid + vermilion red
   - **`bloomberg_amber_terminal`** — Carbon desk + terminal amber + emerald quantitative telemetry
   - **`nordic_slate_blue`** — Glacier slate navy + ice cyan architectural clarity
   - **`documentary_warm_film`** — Espresso dark film + antique brass gold storytelling
   - **`emerald_clean_minimal`** — Deep pine + mint teal zero-clutter briefs
   - **`monochrome_ink_blueprint`** — Prussian drafting blueprint + crisp white engineering linework
   *(Plus full custom color pickers & secret-free `mirrorwave_profile.zip` export/import!)*
2. **Code-First 6-Point Pre-Publish QA Gatekeeper**
   Every video is audited by deterministic code before publishing is permitted:
   - Anti-template Script Code Linter (`score >= 80`, `0` hard violations)
   - `jieba` DP **zero-split semantic subtitles** (`0` mid-word breaks)
   - Broadcast audio (`48 kHz Stereo`, `-14 LUFS`)
   - Resolution, bitrate & 3-frame non-black visual integrity check
   - Monochrome etching cover validation via **OpenCV YuNet** (3:4 mobile safe zone + anti-distortion)
   - Metadata & risk-keyword circuit breaker
3. **Hardware-Adaptive & 3-Minute Zero-Cost Quickstart**
   - Automatically profiles your machine (`Tier S` RTX NVENC + optional external GPT-SoVITS GPU pack → `Tier B` CPU `libx264` + built-in zero-cost `Edge-TTS`).
   - Unified Multi-LLM protocol: **Gemini (AI Studio)**, **Google Cloud Vertex AI**, **OpenAI / DeepSeek / OpenRouter**, and **Local Ollama**.
4. **Clean Program vs. Data Separation & Windows Installer**
   Download `MirrorWave-v1.0-Setup.exe` from Releases — upgrades never overwrite your `0-1-2-3-4-5-9` Data Factory or `user_config.yaml`.

---

## 3-Minute Zero-Cost Quickstart

```bash
git clone https://github.com/VVoyager000/MirrorWave.git
cd MirrorWave
uv venv && uv pip install -e .

mw doctor                         # Hardware tier & environment self-check
mw templates                      # List all 6 one-click visual templates
mw apply-template swiss_editorial_paper
mw quickstart                     # 0 API keys, 0 GPU -> full dual-screen video + 6/6 QA PASS
mw workbench                      # Open http://127.0.0.1:18100
```

See [THIRD_PARTY_LICENSES.md](./THIRD_PARTY_LICENSES.md) for Remotion, FFmpeg (LGPL), OpenCV YuNet, and yt-dlp license notices.
