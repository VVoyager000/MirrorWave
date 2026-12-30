<div align="center">

<a href="https://github.com/VVoyager000/MirrorWave">
  <img src="./docs/assets/hero_banner.png" alt="MirrorWave — Code-First Dual-Screen Spatial 3D Video Studio" width="100%" />
</a>

<br />
<br />

<h3>Code-First Dual-Screen Spatial 3D Video Production Studio</h3>

<p>
  <strong><code>M ↔ W</code> (Vertical Mirror Inversion)</strong> — Turning high-entropy keynotes &amp; technical talks into structured dual-screen visual clarity:<br />
  Top/Right Spatial 3D knowledge stage mirrored with Bottom/Left live keynote footage.
</p>

<p>
  <a href="https://github.com/VVoyager000/MirrorWave/releases/latest">
    <img src="https://img.shields.io/badge/Download-Windows_Installer_v1.0.0-0EA5E9?style=for-the-badge&logo=windows&logoColor=white" alt="Download Windows Installer" />
  </a>
  <a href="./LICENSE">
    <img src="https://img.shields.io/badge/License-Apache_2.0-10B981?style=for-the-badge" alt="Apache 2.0 License" />
  </a>
  <a href="https://python.org">
    <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+" />
  </a>
  <a href="./README_ZH.md">
    <img src="https://img.shields.io/badge/文档-简体中文-F59E0B?style=for-the-badge" alt="简体中文文档" />
  </a>
</p>

<p>
  <a href="#-6-anti-clone-one-click-templates">Templates</a> ·
  <a href="#-live-local-workbench--66-qa-gatekeeper">Workbench &amp; QA</a> ·
  <a href="#-architecture--hardware-adaptation">Architecture</a> ·
  <a href="#-3-minute-zero-cost-quickstart">Quickstart</a> ·
  <a href="./THIRD_PARTY_LICENSES.md">Third-Party Licenses</a> ·
  <a href="./CONTRIBUTING.md">Contributing</a>
</p>

</div>

---

## 🎨 6 Anti-Clone One-Click Templates

Most AI video tools make every creator's channel look identical. **MirrorWave** ships with **6 radically distinct visual + narrative templates** (including a bright daylight Swiss paper theme) plus custom color pickers and secret-free `mirrorwave_profile.zip` sharing.

<div align="center">
  <img src="./docs/assets/templates_gallery.png" alt="MirrorWave 6 Anti-Clone Studio Templates" width="100%" />
</div>

> Switch Remotion Spatial 3D skin, FFmpeg palette, subtitle bar, monochrome etching cover palette, and LLM writer persona in **one click** (`mw apply-template <id>` or inside the local Workbench).

---

## 🖥️ Live Local Workbench & 6/6 QA Gatekeeper

Run everything locally at `http://127.0.0.1:18100` with zero cloud lock-in. Every episode must pass **6 deterministic code audits** before any publisher plugin is permitted to upload drafts.

<div align="center">
  <img src="./docs/assets/workbench_showcase.png" alt="MirrorWave Live Local Workbench Screenshots" width="100%" />
</div>

### Why MirrorWave vs. Generic AI Video Generators?

| Dimension | Generic AI Video Slop Tools | 🌊 MirrorWave (`M/W`) |
| :--- | :--- | :--- |
| **Visual Identity** | Single generic dark template — every channel looks cloned | **6 radically distinct anti-clone templates** (daylight paper → blueprint) + custom color pickers |
| **Visual Layout** | Random stock B-roll pasted over text | **Dual-Screen Mirror**: Top/Right Spatial 3D stage × Bottom/Left synced 1080p keynote footage |
| **Subtitle Quality** | Fixed-char breaks splitting words mid-phrase | **`jieba` DP zero-split semantic segmentation** (hard-audited to `0` splits) |
| **Audio Mastering** | Flat dry mono TTS, fatiguing over 3+ minutes | **48 kHz Stereo `-14 LUFS`** broadcast bus + BGM ducking + transition SFX |
| **Quality Control** | Blind upload, discover broken frames after publishing | **6-Point Pre-Publish QA Hard Gatekeeper** (red check = `BLOCKED_QA_AUDIT`) |
| **Cover Validation** | Cropped faces or blocked titles on mobile 3:4 feeds | **OpenCV YuNet** face/safe-zone validator + automated 3:4 crop preview |
| **Hardware & Cost** | Requires expensive SaaS credits or high-end GPU | **Tier S / A / B auto-adaptation** (`NVENC` → CPU `libx264` + free `Edge-TTS` + Ollama) |

---

## ⚡ Architecture & Hardware Adaptation

Human clicks **once** on the daily YouTube curation board; deterministic code handles download, scripting, zero-split subtitles, audio mastering, Spatial 3D rendering, YuNet cover validation, and 6-point QA gating.

<div align="center">
  <img src="./docs/assets/architecture_pipeline.png" alt="MirrorWave Single-Confirmation Autopilot & 6-Point QA Architecture" width="100%" />
</div>

---

## 🚀 3-Minute Zero-Cost Quickstart

### Option A · Windows Desktop Installer (Recommended for Creators)

1. Download **`MirrorWave-v1.0-Setup.exe`** from [**GitHub Releases**](https://github.com/VVoyager000/MirrorWave/releases/latest) *(SHA256 verified, portable FFmpeg & YuNet bundled)*.
2. Launch **MirrorWave** from Start Menu / Tray — your browser opens `http://127.0.0.1:18100`.
3. Click **`⚡ 3-Min Zero-Cost Demo`** to render a complete dual-screen video + `6/6 QA PASS` with **0 API keys and 0 GPU required**.

> Program binaries and your `0-1-2-3-4-5-9` Data Factory + `user_config.yaml` are strictly separated — future upgrades never overwrite your data, custom tracks, or prompts.

### Option B · Developer CLI (`uv` / Python 3.11+)

```bash
git clone https://github.com/VVoyager000/MirrorWave.git
cd MirrorWave
uv venv && uv pip install -e .

mw doctor                                 # Hardware Tier S/A/B & environment self-check
mw templates                              # List all 6 anti-clone templates
mw apply-template swiss_editorial_paper   # One-click switch to daylight Swiss Editorial skin
mw quickstart                             # 0 API keys, 0 GPU -> full dual-screen video + 6/6 QA PASS
mw workbench                              # Launch local UI at http://127.0.0.1:18100
```

---

<details>
<summary><strong>🔌 Supported Multi-LLM, TTS &amp; Pluggable Publisher Ecosystem</strong></summary>

<br />

- **Unified LLM Protocol**: Google AI Studio (**Gemini**), **Google Cloud Vertex AI**, **OpenAI / DeepSeek / OpenRouter** compatible endpoints, and **Local Ollama** (100% offline).
- **TTS Engines**: Built-in zero-cost **Edge-TTS** (default), optional external GPU **GPT-SoVITS** (`:10087`), **FishAudio**, and **ElevenLabs**.
- **Modular Publisher Bus**: Core ships with clean export packs + YouTube metadata adapter; third-party platform adapters (e.g., Playwright draft uploaders) mount dynamically via `OMS_PLUGIN_DIRS` without modifying core code.
- **Secret-Free Profile Migration**: Export `mirrorwave_profile.zip` from the Workbench to share your custom visual palette, tracks, and prompts — all API keys, tokens, and cookies are automatically stripped.

</details>

<details>
<summary><strong>📂 Clean Program vs. Data Factory Separation (<code>0-1-2-3-4-5-9</code>)</strong></summary>

<br />

```text
MirrorWave_Data/                 # Your persistent user data root (untouched by app upgrades)
├── 0-原料层/                     # Daily YouTube radar pool & auto-archived picks
├── 1-生产层/                     # Per-track workshops (TechAI, Finance, Arch, Outdoor, Custom...)
├── 2-成品库/                     # Final verified 9:16 & 16:9 dual-screen renders + 3:4 covers
├── 3-发布区/                     # QA-approved publish bundles & platform draft receipts
├── 4-系统层/                     # user_config.yaml, hardware_profile.json, custom prompts
└── 9-归档区/                     # Clean historical archive
```

</details>

---

## 📄 License & Compliance

- Core codebase is licensed under [**Apache-2.0**](./LICENSE).
- See [**THIRD_PARTY_LICENSES.md**](./THIRD_PARTY_LICENSES.md) for Remotion (Source-Available, free for individuals & teams ≤3), FFmpeg (LGPL external binary), OpenCV YuNet (Apache-2.0), and yt-dlp (Unlicense) notices.
- See [**SECURITY.md**](./SECURITY.md) and [**CONTRIBUTING.md**](./CONTRIBUTING.md) for plugin authoring and security practices.

<div align="center">
  <br />
  <sub>Built with craft for serious knowledge creators · Star ⭐ if MirrorWave sparks ideas for your studio!</sub>
</div>
