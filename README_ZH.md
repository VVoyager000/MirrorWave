# 🌊 MirrorWave (`M/W`) · 镜像双屏 AI 视频工厂

**面向严肃创作者的代码级双屏 Spatial 3D 视频生产系统 —— 6 套一键防雷同风格模板 · 6 项发布前硬拦截 QA 总闸门 · 硬件三档自适应 · 插件化扩展。**

> **`M` 与 `W` 上下镜像倒置**：象征「上屏结构化认知 × 下屏一手原声现场」的镜像双屏美学，将高熵原始信息转化为低熵高密度的视觉作品。

[English](./README.md) | [简体中文](./README_ZH.md) | [第三方许可声明](./THIRD_PARTY_LICENSES.md) | [贡献与插件指南](./CONTRIBUTING.md)

---

## 核心特色

1. **6 套差异化一键模板市场（彻底防止创作者视频“撞脸”）**
   在工作台或命令行一键切换整套视觉皮肤、字幕条样式、封面底色与文案口吻，并支持吸色器二次微调：
   - **瑞士纸媒杂志风（亮色）** `swiss_editorial_paper`：暖象牙纸白亮底 + 墨黑强排版 + 朱红点缀
   - **华尔街金融终端琥珀风** `bloomberg_amber_terminal`：碳黑交易桌 + 琥珀橙 + 量化青绿
   - **北欧冷钢科技研报风** `nordic_slate_blue`：深灰蓝 + 冰川青蓝 + 架构师复盘口吻
   - **纪录片胶片暖棕风** `documentary_warm_film`：复古暗棕 + 胶片暖金 + 沉浸叙事
   - **翡翠清透极简风** `emerald_clean_minimal`：深松墨绿 + 薄荷绿极简锚点
   - **工业工程蓝图风** `monochrome_ink_blueprint`：普鲁士蓝图 + 纯白工程线框 + 亮青标注
2. **单次选片确认自动驾驶 + 发布前 6 项强拦截 QA 总闸门**
   脚本 Linter、零劈词字幕、`48kHz/-14 LUFS` 混音、3 帧非黑屏画质抽检、OpenCV YuNet 3:4 封面校验、短标题风控——全绿自动放行，红灯硬拦截。
3. **三档硬件自适应 + 3 分钟零门槛体验**
   有 RTX 自动走 `h264_nvenc` 与外置可选 GPT-SoVITS GPU 包，核显轻薄本自动降级 `libx264 + 免费 Edge-TTS`；无缝支持 **Gemini / Vertex AI / OpenAI / DeepSeek / 本地 Ollama**。
4. **程序与用户数据彻底分离 + 脱敏配置包迁移**
   Windows 桌面安装程序 `MirrorWave-v1.0-Setup.exe` 支持覆盖升级零丢失，一键导出 `mirrorwave_profile.zip` 时自动剥离全部 API Key 与 Cookie。

---

## 3 分钟快速体验

```powershell
uv venv && uv pip install -e .
mw doctor                                 # 硬件分档体检
mw templates                              # 查看 6 套一键防雷同模板
mw apply-template swiss_editorial_paper   # 一键切换亮色纸媒杂志风
mw quickstart                             # 0 密钥 0 显存跑出完整双屏成片 + 6 项 QA 全绿
mw workbench                              # 启动 http://127.0.0.1:18100 模板市场与定制中心
```
