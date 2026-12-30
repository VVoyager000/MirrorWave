from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from oms.core.config import Settings, assert_writable_path
from oms.core.db import StudioDB, compute_stage_hash
from oms.core.paths import EpisodePaths
from oms.scripting.linter import LintReport, lint_modules
from oms.scripting.llm_client import StructuredLLMClient, create_llm_client
from oms.scripting.models import DirectorPackage, ModuleScript, NarrativePlan, WriterOutput
from oms.scripting.prompts import load_prompt_text


@dataclass
class ScriptingResult:
    plan: NarrativePlan
    modules: list[ModuleScript]
    director: DirectorPackage
    lint_report: LintReport
    rewritten_modules: list[int]


def _load_style_benchmarks_snippet(settings: Settings, max_chars: int = 1800) -> str:
    if not settings.custom_benchmarks_dir.exists():
        return ""
    chunks: list[str] = []
    for p in sorted(settings.custom_benchmarks_dir.glob("*.md"))[:2]:
        txt = p.read_text(encoding="utf-8", errors="ignore").strip()
        if txt:
            chunks.append(f"### Reference Style ({p.name})\n{txt[: max_chars // 2]}")
    return "\n\n".join(chunks)


class ScriptingPipeline:
    """三阶段脚本大脑：Planner -> Writer (+反重复记忆) -> Code Linter & 定向重写 -> Director。"""

    def __init__(
        self,
        *,
        settings: Settings,
        db: StudioDB,
        llm_client: StructuredLLMClient | None = None,
    ) -> None:
        self.settings = settings
        self.db = db
        self.llm = llm_client or create_llm_client(settings)

    def run(
        self,
        *,
        episode_id: str,
        title: str,
        source_text: str,
        domain_profile: str,
        human_stance: str = "",
        source_subtitles_cues: list[dict[str, Any]] | None = None,
        force: bool = False,
    ) -> ScriptingResult:
        ep = self.db.get_episode(episode_id)
        if not ep:
            raise KeyError(f"Episode not found: {episode_id}")
        ep_dir = assert_writable_path(Path(ep["workspace_dir"]), self.settings.data_root)
        ep_paths = EpisodePaths(ep_dir).ensure_all(self.settings.data_root)
        result_file = ep_paths.script_dir / "scripting_result.json"

        stage_hash = compute_stage_hash(
            {"title": title, "domain_profile": domain_profile, "stance": human_stance, "src_len": len(source_text)}
        )
        if not force and result_file.exists() and self.db.should_skip_stage(episode_id, "PHASE1_SCRIPTING", stage_hash):
            cached = json.loads(result_file.read_text(encoding="utf-8"))
            mods = [ModuleScript.model_validate(m) for m in cached["modules"]]
            _, lr = lint_modules([m.model_dump() for m in mods], self.settings)
            return ScriptingResult(
                plan=NarrativePlan.model_validate(cached["plan"]),
                modules=mods,
                director=DirectorPackage.model_validate(cached["director"]),
                lint_report=lr,
                rewritten_modules=cached.get("rewritten_modules", []),
            )

        # 1) Planner
        plan = self.llm.generate_structured(
            model=self.settings.model_planner,
            system_prompt=load_prompt_text(self.settings, "planner"),
            user_prompt=(
                f"选题标题：{title}\n赛道：{domain_profile}\n创作者立场：{human_stance or '保持犀利客观的工程/商业一线视角'}\n\n"
                f"一手资料正文：\n{source_text[:12000]}"
            ),
            schema=NarrativePlan,
            temperature=self.settings.temp_planner,
        )

        # 2) Writer（注入近 10 期反重复记忆 + 用户自定义文风标杆）
        recent_mem = self.db.recent_expressions(domain_profile, limit=10)
        mem_hint = json.dumps(recent_mem, ensure_ascii=False) if recent_mem else "[]"
        style_ref = _load_style_benchmarks_snippet(self.settings)

        writer_out = self.llm.generate_structured(
            model=self.settings.model_writer,
            system_prompt=load_prompt_text(self.settings, "writer"),
            user_prompt=(
                f"叙事大纲：{plan.model_dump_json(indent=2)}\n\n"
                f"创作者核心立场：{human_stance or plan.core_thesis}\n"
                f"近期已用表达（请避开重复句式与类比）：{mem_hint}\n"
                f"{style_ref}\n\n一手资料摘录：\n{source_text[:10000]}"
            ),
            schema=WriterOutput,
            temperature=self.settings.temp_writer,
        )

        fixed_dicts, lint_rep = lint_modules(
            [m.model_dump() for m in writer_out.modules], self.settings, auto_fix=True
        )
        rewritten: list[int] = []

        # 3) 定向重写未达标模块（最多 1 轮，保证收敛）
        if lint_rep.failed_modules:
            issue_txt = json.dumps([i.to_dict() for i in lint_rep.issues], ensure_ascii=False)
            retry_out = self.llm.generate_structured(
                model=self.settings.model_writer,
                system_prompt=load_prompt_text(self.settings, "writer"),
                user_prompt=(
                    f"以下口播草稿命中了质量红线，请重点重写模块 {lint_rep.failed_modules}，清除所有模板腔并保证内容充实：\n"
                    f"问题清单：{issue_txt}\n\n当前草稿：{json.dumps(fixed_dicts, ensure_ascii=False)}"
                ),
                schema=WriterOutput,
                temperature=0.65,
            )
            fixed_dicts, lint_rep = lint_modules(
                [m.model_dump() for m in retry_out.modules], self.settings, auto_fix=True
            )
            rewritten = list(lint_rep.failed_modules) or [1]

        final_modules = [ModuleScript.model_construct(**m) for m in fixed_dicts]

        # 4) Director（注入原文字幕时间戳用于自动推荐英文原声高光切片）
        cues_snippet = ""
        if source_subtitles_cues:
            cues_snippet = "\n\n原视频带时间轴字幕（挑选 1-2 段 4-6 秒英文原声高光金句）：\n" + json.dumps(
                source_subtitles_cues[:40], ensure_ascii=False
            )

        director = self.llm.generate_structured(
            model=self.settings.model_director,
            system_prompt=load_prompt_text(self.settings, "director"),
            user_prompt=(
                f"选题：{title}\n模块口播文稿：\n{json.dumps(fixed_dicts, ensure_ascii=False, indent=2)}"
                f"{cues_snippet}"
            ),
            schema=DirectorPackage,
            temperature=self.settings.temp_director,
        )

        # 落盘 & 记忆回库
        payload = {
            "episode_id": episode_id,
            "plan": plan.model_dump(),
            "modules": fixed_dicts,
            "director": director.model_dump(),
            "lint": lint_rep.to_dict(),
            "rewritten_modules": rewritten,
        }
        assert_writable_path(result_file, self.settings.data_root)
        result_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

        draft_file = assert_writable_path(ep_paths.script_dir / "draft_modules.json", self.settings.data_root)
        draft_file.write_text(
            json.dumps({"episode_id": episode_id, "modules": fixed_dicts}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        self.db.add_expression_memory(
            episode_id=episode_id,
            domain_profile=domain_profile,
            hook_pattern=writer_out.hook_pattern,
            metaphors=writer_out.metaphors_used,
            closing_pattern=writer_out.closing_pattern,
        )
        self.db.record_stage_completion(
            episode_id,
            "PHASE1_SCRIPTING",
            stage_hash,
            linter_score=lint_rep.score,
        )

        return ScriptingResult(
            plan=plan,
            modules=final_modules,
            director=director,
            lint_report=lint_rep,
            rewritten_modules=rewritten,
        )
