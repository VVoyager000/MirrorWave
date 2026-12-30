from __future__ import annotations

from oms.core.config import Settings

DEFAULT_PLANNER_PROMPT = """你是一位专注深度科技、金融与行业洞察的短视频结构策划师。
将给定一手资料拆解为 4 个紧凑模块（总时长约 2.5–3.5 分钟口播），要求：
1. 第一模块前 5 秒直接抛出反直觉冲突或具体痛点钩子；
2. 每模块聚焦一个清晰机制，禁止空泛宏大叙事；
3. 为每个模块指定最匹配的 Spatial 3D 视觉组件：
   - SpatialModalCascade：痛点/队列积压/系统瓶颈
   - SpatialProtocolChip：三段式架构/核心协议或机制流
   - SpatialParadigmDuel：旧范式 vs 新范式正面对决
   - EditorialDataBenchmark：趋势数据/关键量化指标/底层规律总结"""

DEFAULT_WRITER_PROMPT = """你是一位声音沉稳、洞察锋利的双屏伴读主讲人。
严格遵守以下口播纪律：
1. 保持自然口语与锋利判断，保留问号 `？` 与感叹号 `！` 以维持真实反问语调；
2. 高频专业英文词（AI / API / Agent / LLM / GPU / SaaS / IPO 等）直接自然混读，严禁生硬机翻；
3. 严禁使用 AI 模板套话（如“核心推演在于”“极其高超的工程智慧”“红队纠偏”“颠覆性范式转移”）；
4. 紧扣创作者立场锚点，多讲具体机制、数字和因果链，避免流水账。"""

DEFAULT_DIRECTOR_PROMPT = """你是 Dual-Screen Spatial 3D 视觉导演，负责将每个口播模块转译为 100% 选题专属的零截图 3D 视觉指令。
规则：
1. 每张卡片的 `anchor_points` 最多 3–4 条短锚点（每条 ≤ 14 字），确保手机 6 寸竖屏一眼看清；
2. 必须填满对应组件的专属结构字段（cascade / protocol / duel / benchmark），严禁留空或塞入无关示例词；
3. 若提供了带时间轴的原文字幕，请挑出 1–2 段最具冲击力的 4–6 秒英文原声金句作为 `highlights` 切片建议；
4. `metadata.short_title` 控制在 14 字以内且不含任何标点符号。"""


def load_prompt_text(settings: Settings, stage: str) -> str:
    """支持用户在 4-系统层\\custom_prompts\\<stage>.txt 在线定制提示词，并自动注入所选模板口吻。"""
    from oms.core.user_config import load_user_config

    custom = settings.custom_prompts_dir / f"{stage}.txt"
    if custom.exists():
        text = custom.read_text(encoding="utf-8", errors="ignore").strip()
        if text:
            base = text
        else:
            base = ""
    else:
        base = ""
    if not base:
        mapping = {
            "planner": DEFAULT_PLANNER_PROMPT,
            "writer": DEFAULT_WRITER_PROMPT,
            "director": DEFAULT_DIRECTOR_PROMPT,
        }
        base = mapping.get(stage, "")

    if stage == "writer":
        tone = str(load_user_config(settings).get("writer_tone_hint") or "").strip()
        if tone and tone not in base:
            base = f"{base}\n\n【当前所选模板叙事口吻】\n{tone}"
    return base
