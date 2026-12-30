<div align="center">

<a href="https://github.com/VVoyager000/MirrorWave">
  <img src="./docs/assets/hero_banner.png" alt="MirrorWave — 镜像双屏 Spatial 3D AI 视频工厂" width="100%" />
</a>

<br />
<br />

<h3>面向严肃创作者的代码级双屏 Spatial 3D 视频生产系统</h3>

<p>
  <strong><code>M ↔ W</code>（上下镜像倒置）</strong>—— 将高熵原始演讲与硬核技术内容，转化为低熵高密度的双屏视觉作品：<br />
  上/右屏 Spatial 3D 结构化认知舞台 × 下/左屏一手原声演讲现场。
</p>

<p>
  <a href="https://github.com/VVoyager000/MirrorWave/releases/latest">
    <img src="https://img.shields.io/badge/下载-Windows_一键安装包_v1.0.0-0EA5E9?style=for-the-badge&logo=windows&logoColor=white" alt="下载 Windows 安装包" />
  </a>
  <a href="./LICENSE">
    <img src="https://img.shields.io/badge/开源协议-Apache_2.0-10B981?style=for-the-badge" alt="Apache 2.0 协议" />
  </a>
  <a href="https://python.org">
    <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+" />
  </a>
  <a href="./README.md">
    <img src="https://img.shields.io/badge/Docs-English-F59E0B?style=for-the-badge" alt="English README" />
  </a>
</p>

<p>
  <a href="#-6-套防雷同一键模板市场">6 套防雷同模板</a> ·
  <a href="#-真实本地工作台与-66-发布前-qa-总闸门">工作台实景 &amp; QA 闸门</a> ·
  <a href="#-单次选片自动驾驶与硬件三档自适应">系统架构</a> ·
  <a href="#-3-分钟零门槛快速上手">3 分钟体验</a> ·
  <a href="./THIRD_PARTY_LICENSES.md">第三方许可</a> ·
  <a href="./CONTRIBUTING.md">插件与贡献</a>
</p>

</div>

---

## 🎨 6 套防雷同一键模板市场

市面上的 AI 视频工具往往让所有创作者的视频长得一模一样。**MirrorWave** 内置 **6 套视觉基因与叙事口吻完全迥异的一键模板**（包含亮色瑞士纸媒杂志风），并支持吸色器二次微调与脱敏配置包 `mirrorwave_profile.zip` 分享迁移。

<div align="center">
  <img src="./docs/assets/templates_gallery.png" alt="MirrorWave 6 套一键防雷同视觉模板全景" width="100%" />
</div>

> 一键切换同步热生效：Remotion Spatial 3D 舞台皮肤、FFmpeg 渲染配色、零劈词字幕条、版画封面底色与 LLM Writer 叙事口吻（`mw apply-template <模板ID>` 或在本地工作台一键点选）。

---

## 🖥️ 真实本地工作台与 6/6 发布前 QA 总闸门

完全本地运行（`http://127.0.0.1:18100`），无云端绑定。每一条成片在允许调用任何发布插件前，必须通过 **6 项确定性代码硬核质检**——全绿放行，任意一项红灯强制阻断。

<div align="center">
  <img src="./docs/assets/workbench_showcase.png" alt="MirrorWave 本地工作台与 6/6 QA 闸门真实截图" width="100%" />
</div>

### 为什么不是又一个“AI 拼接营销号工具”？

| 对比维度 | 传统 AI 拼接视频工具 | 🌊 MirrorWave (`M/W`) |
| :--- | :--- | :--- |
| **频道辨识度** | 千篇一律的单套暗黑模板，极易撞脸 | **6 套差异化防雷同风格**（亮色纸媒 → 工程蓝图）+ 自由吸色定制 |
| **画面结构** | 随机素材空镜堆砌，信息密度低 | **镜像双屏结构**：上/右屏 Spatial 3D 提炼卡 × 下/左屏 1080p 一手现场 |
| **字幕断句** | 按字数硬切，频繁“劈词”显得廉价 | **`jieba` 动态规划零劈词语义切分**，代码硬校验 `0` 处劈词 |
| **音频质感** | 单声道干播电子音，3 分钟即听觉疲劳 | **48 kHz 立体声 `-14 LUFS`** 广播级母带总线 + BGM 闪避 + 切卡音效 |
| **质量门禁** | 盲发上线，发完才发现黑屏/糊字/错位 | **6 项发布前 QA 硬拦截总闸门**（任意红灯返回 `BLOCKED_QA_AUDIT`） |
| **封面合规** | 手机端 3:4 裁切切脸、底部标题遮挡 | **OpenCV YuNet** 人脸/构图校验 + 自动生成 3:4 手机安全区预览图 |
| **硬件门槛** | 强绑定昂贵云端额度或顶级显卡 | **硬件三档自动适配**（`NVENC` 独显 → CPU `libx264` + 免费 `Edge-TTS` + Ollama） |

---

## ⚡ 单次选片自动驾驶与硬件三档自适应

创作者只需在每日选片台**点选一次确认选题**，后续从 `yt-dlp` 拉取 1080p 原片与原声字幕、多模型撰稿审校、零劈词字幕、混音压制、YuNet 封面校验到 6 项 QA 过闸存草稿，全链路自动闭环。

<div align="center">
  <img src="./docs/assets/architecture_pipeline.png" alt="MirrorWave 单次确认自动驾驶与 6 项 QA 架构图" width="100%" />
</div>

---

## 🚀 3 分钟零门槛快速上手

### 方式一 · Windows 桌面一键安装包（推荐创作者）

1. 前往 [**GitHub Releases**](https://github.com/VVoyager000/MirrorWave/releases/latest) 下载 **`MirrorWave-v1.0-Setup.exe`**（已内置便携版 FFmpeg 与 YuNet 模型，附 `SHA256SUMS.txt` 校验）。
2. 安装并启动托盘程序，浏览器自动打开 `http://127.0.0.1:18100`。
3. 点击右上角 **`⚡ 3分钟零门槛 Demo 体验`**，**无需任何 API Key、无需独显**，3 分钟内跑出完整双屏成片 + `6/6 QA PASS` 体检报告。

> 程序本体与用户数据工厂（`0-1-2-3-4-5-9` 与 `user_config.yaml`）彻底物理分离，后续覆盖升级永不丢失你的赛道配置、历史期次与自定义提示词。

### 方式二 · 开发者命令行启动（`uv` / Python 3.11+）

```powershell
git clone https://github.com/VVoyager000/MirrorWave.git
cd MirrorWave
uv venv && uv pip install -e .

mw doctor                                 # 硬件 Tier S/A/B 自动分档体检
mw templates                              # 查看 6 套一键防雷同模板
mw apply-template swiss_editorial_paper   # 一键切换亮色瑞士纸媒杂志风
mw quickstart                             # 0 密钥 0 显存跑出完整双屏成片 + 6/6 QA 全绿
mw workbench                              # 启动 http://127.0.0.1:18100 本地工作台
```

---

<details>
<summary><strong>🔌 多大模型协议、语音引擎与外部插件生态</strong></summary>

<br />

- **统一多 LLM 协议**：无缝切换 **Google AI Studio (Gemini)**、**Google Cloud Vertex AI**、**OpenAI / DeepSeek / OpenRouter** 兼容接口以及 **本地 Ollama** 零费用离线推理。
- **多 TTS 语音后端**：默认内置零显存免费 **Edge-TTS**，可选挂载本地独立 GPU **GPT-SoVITS** (`:10087`)、**FishAudio** 或 **ElevenLabs**。
- **解耦式外部发布插件**：核心仓库保持纯净零账号风险；通过 `OMS_PLUGIN_DIRS` 动态挂载第三方平台存草稿插件（如独立 Playwright 自动化插件），无需改动主仓一行代码。
- **脱敏配置包迁移**：在工作台一键导出 `mirrorwave_profile.zip` 分享你的视觉皮肤、自定义赛道与提示词，系统自动剥离全部 API Key、Token 与 Cookie。

</details>

<details>
<summary><strong>📂 程序与用户数据彻底分离目录结构（<code>0-1-2-3-4-5-9</code>）</strong></summary>

<br />

```text
MirrorWave_Data/                 # 独立用户数据工厂（程序升级永不覆盖）
├── 0-原料层/                     # 每日 YouTube 雷达待选池与自动归档
├── 1-生产层/                     # 按赛道分车间（TechAI / Finance / Arch / Outdoor / 自定义赛道）
├── 2-成品库/                     # 通过 QA 的 9:16 竖屏 & 16:9 横屏成片 + 3:4 标准封面
├── 3-发布区/                     # 发布交付包与各平台草稿回执
├── 4-系统层/                     # user_config.yaml、hardware_profile.json、自定义提示词
└── 9-归档区/                     # 历史完结期次归档
```

</details>

---

## 📄 开源许可与合规声明

- 主仓库核心代码采用 [**Apache-2.0**](./LICENSE) 协议开源。
- Remotion（Source-Available，个人及 ≤3 人团队免费）、FFmpeg（LGPL 外置二进制调用）、OpenCV YuNet（Apache-2.0）与 yt-dlp（Unlicense）的详细合规边界请见 [**THIRD_PARTY_LICENSES.md**](./THIRD_PARTY_LICENSES.md)。
- 安全规范与插件开发指南请见 [**SECURITY.md**](./SECURITY.md) 与 [**CONTRIBUTING.md**](./CONTRIBUTING.md)。

<div align="center">
  <br />
  <sub>为严肃知识创作者打造的工程级视频工作台 · 如果 MirrorWave 给你带来了启发，欢迎点一颗 ⭐ Star！</sub>
</div>
