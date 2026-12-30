from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import Any

from oms.core.config import Settings
from oms.core.user_config import load_user_config

INSTRUCTION_LEAK_RE = re.compile(
    r"(?:作为\s*AI|根据你的提示|以下是(?:为您|为你)生成的|\[模块\d+\]|TODO|FIXME)",
    re.IGNORECASE,
)


@dataclass
class LintIssue:
    module_index: int
    severity: str  # hard | soft
    rule: str
    detail: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class LintReport:
    score: float
    hard_violations: int
    soft_violations: int
    issues: list[LintIssue] = field(default_factory=list)
    failed_modules: list[int] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "score": self.score,
            "hard_violations": self.hard_violations,
            "soft_violations": self.soft_violations,
            "issues": [i.to_dict() for i in self.issues],
            "failed_modules": self.failed_modules,
        }


def lint_modules(
    modules: list[dict[str, Any]],
    settings: Settings,
    *,
    auto_fix: bool = False,
) -> tuple[list[dict[str, Any]], LintReport]:
    """确定性反模板腔 Code Linter：自动替换生硬翻译，精准打分并锁定需要定向重写的模块。"""
    ucfg = load_user_config(settings)
    pron = ucfg.get("pronunciation") or {}
    awkward_map: dict[str, str] = pron.get("awkward_translations_to_fix") or {}
    banned_phrases: list[str] = pron.get("banned_template_phrases") or []

    fixed_modules: list[dict[str, Any]] = []
    issues: list[LintIssue] = []
    failed_set: set[int] = set()

    for pos, raw in enumerate(modules, start=1):
        mod = dict(raw)
        m_idx = int(mod.get("module_index", pos))
        text = str(mod.get("tts_text") or "").strip()

        for bad, good in awkward_map.items():
            if bad in text:
                if auto_fix:
                    text = text.replace(bad, good)
                else:
                    issues.append(LintIssue(m_idx, "soft", "awkward_translation", f"建议将「{bad}」改为「{good}」"))

        if INSTRUCTION_LEAK_RE.search(text):
            issues.append(LintIssue(m_idx, "hard", "instruction_leak", "检测到 AI 指令痕迹或占位符"))
            failed_set.add(m_idx)

        for phrase in banned_phrases:
            if phrase and phrase in text:
                issues.append(LintIssue(m_idx, "hard", "banned_template", f"命中禁用模板腔：「{phrase}」"))
                failed_set.add(m_idx)

        if len(text) < 40:
            issues.append(LintIssue(m_idx, "hard", "too_short", f"口播文本过短（{len(text)} 字 < 40）"))
            failed_set.add(m_idx)
        elif len(text) > 520:
            issues.append(LintIssue(m_idx, "soft", "too_long", f"单模块偏长（{len(text)} 字），建议拆精"))

        mod["tts_text"] = text
        fixed_modules.append(mod)

    hard = sum(1 for i in issues if i.severity == "hard")
    soft = sum(1 for i in issues if i.severity == "soft")
    score = max(0.0, round(100.0 - hard * 18.0 - soft * 5.0, 1))
    return fixed_modules, LintReport(
        score=score,
        hard_violations=hard,
        soft_violations=soft,
        issues=issues,
        failed_modules=sorted(failed_set),
    )
