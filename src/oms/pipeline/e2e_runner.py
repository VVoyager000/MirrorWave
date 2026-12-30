from __future__ import annotations

import json
import threading
import traceback
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from oms.audio.bus import ensure_procedural_sfx, mix_broadcast_audio
from oms.audio.tts_backends import ModuleTiming, TTSBackend, synthesize_modules_to_voiceover
from oms.core.config import PRESETS_DIR, Settings, assert_writable_path
from oms.core.db import StudioDB, compute_stage_hash
from oms.core.paths import EpisodePaths
from oms.core.user_config import load_user_config
from oms.cover.generator import ProceduralEtchingCoverBackend, generate_standard_cover_for_episode
from oms.ingest.md_ingestor import ingest_markdown_file
from oms.qa.gatekeeper import run_pre_publish_qa_audit
from oms.render.compositor import DualScreenCompositor, ensure_ambient_backdrop
from oms.scripting.engine import ScriptingPipeline
from oms.scripting.llm_client import StructuredLLMClient
from oms.timeline.schema import DualScreenScene, SubtitleItemIR, TimelineIR

SPATIAL_CYCLE = (
    "SpatialModalCascade",
    "SpatialProtocolChip",
    "SpatialParadigmDuel",
    "EditorialDataBenchmark",
)


@dataclass
class PipelineJob:
    job_id: str
    episode_id: str
    kind: str
    status: str = "RUNNING"
    started_at: str = ""
    finished_at: str = ""
    progress: str = ""
    result: dict[str, Any] | None = None
    error: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class PipelineJobManager:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._jobs: dict[str, PipelineJob] = {}
        self._seq = 0

    def submit(self, *, episode_id: str, kind: str, fn: Callable[[Callable[[str], None]], dict[str, Any]]) -> dict[str, Any]:
        with self._lock:
            self._seq += 1
            jid = f"job_{self._seq:04d}_{kind}"
            job = PipelineJob(
                job_id=jid,
                episode_id=episode_id,
                kind=kind,
                status="RUNNING",
                started_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                progress="正在初始化任务...",
            )
            self._jobs[jid] = job

        def _update(msg: str) -> None:
            with self._lock:
                job.progress = msg

        def _worker() -> None:
            try:
                res = fn(_update)
                with self._lock:
                    job.status = "DONE"
                    job.result = res
                    job.progress = "任务完成"
                    job.finished_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            except Exception as exc:
                with self._lock:
                    job.status = "FAILED"
                    job.error = f"{exc}\n{traceback.format_exc()[-600:]}"
                    job.finished_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        threading.Thread(target=_worker, daemon=True).start()
        return job.to_dict()

    def list_for_episode(self, episode_id: str) -> list[dict[str, Any]]:
        with self._lock:
            items = [j.to_dict() for j in self._jobs.values() if j.episode_id == episode_id]
        items.sort(key=lambda x: x["job_id"], reverse=True)
        return items


def _build_scenes(modules: list[dict[str, Any]], timings: list[ModuleTiming], director_cards: list[dict[str, Any]]) -> list[DualScreenScene]:
    tmap = {t.module_index: t for t in timings}
    cmap = {int(c.get("module_index", i + 1)): c for i, c in enumerate(director_cards or [])}
    scenes: list[DualScreenScene] = []
    for pos, mod in enumerate(modules):
        m_idx = int(mod.get("module_index", pos + 1))
        tm = tmap.get(m_idx)
        if not tm or tm.end_ms <= tm.start_ms:
            continue
        card = cmap.get(m_idx, {})
        comp = card.get("component") if card.get("component") in SPATIAL_CYCLE else SPATIAL_CYCLE[pos % len(SPATIAL_CYCLE)]
        title = str(card.get("main_title") or mod.get("title") or f"Section {pos + 1}")[:30]
        eyebrow = str(card.get("eyebrow") or f"0{pos + 1} · {comp.replace('Spatial', '').upper()[:14]}")[:32]
        scenes.append(
            DualScreenScene(
                scene_id=f"sc_{pos + 1:02d}_{comp.lower()}",
                start_ms=tm.start_ms,
                end_ms=tm.end_ms,
                component=comp,  # type: ignore[arg-type]
                eyebrow=eyebrow,
                main_title=title,
                visual_payload=card.get("cascade") or card.get("protocol") or card.get("duel") or card.get("benchmark") or {},
                sfx_in=(pos > 0),
            )
        )
    return scenes


def run_episode_scripting(
    *,
    episode_id: str,
    settings: Settings,
    db: StudioDB,
    llm_client: StructuredLLMClient | None = None,
    force: bool = False,
) -> dict[str, Any]:
    ep = db.get_episode(episode_id)
    if not ep:
        raise KeyError(f"Episode not found: {episode_id}")
    ep_dir = assert_writable_path(Path(ep["workspace_dir"]), settings.data_root)
    ep_paths = EpisodePaths(ep_dir).ensure_all(settings.data_root)
    mds = sorted(ep_paths.raw_dir.glob("*.md"))
    if not mds:
        raise FileNotFoundError("期次缺少 0-原始素材/*.md")
    source_text = mds[0].read_text(encoding="utf-8", errors="ignore")
    cues = None
    if ep_paths.source_subtitles_json.exists():
        cues = json.loads(ep_paths.source_subtitles_json.read_text(encoding="utf-8")).get("cues")

    pipeline = ScriptingPipeline(settings=settings, db=db, llm_client=llm_client)
    res = pipeline.run(
        episode_id=episode_id,
        title=ep["title"],
        source_text=source_text,
        domain_profile=ep["domain_profile"],
        human_stance=ep.get("human_stance", ""),
        source_subtitles_cues=cues,
        force=force,
    )
    return {
        "episode_id": episode_id,
        "module_count": len(res.modules),
        "linter_score": res.lint_report.score,
        "rewritten_modules": res.rewritten_modules,
    }


def run_episode_tts_and_render(
    *,
    episode_id: str,
    settings: Settings,
    db: StudioDB,
    tts_backend: TTSBackend | None = None,
    layouts: list[str] | None = None,
    use_remotion_if_ready: bool = True,
) -> dict[str, Any]:
    ep = db.get_episode(episode_id)
    if not ep:
        raise KeyError(f"Episode not found: {episode_id}")
    ep_dir = assert_writable_path(Path(ep["workspace_dir"]), settings.data_root)
    ep_paths = EpisodePaths(ep_dir).ensure_all(settings.data_root)

    modules: list[dict[str, Any]] = []
    for cand in (ep_paths.script_dir / "edited_modules.json", ep_paths.script_dir / "draft_modules.json"):
        if cand.exists():
            modules = json.loads(cand.read_text(encoding="utf-8")).get("modules") or []
            break
    if not modules:
        raise ValueError("期次尚无可用脚本模块")

    synth = synthesize_modules_to_voiceover(
        modules=modules,
        output_dir=ep_paths.audio_sub_dir,
        settings=settings,
        tts_backend=tts_backend,
    )

    sfx = ensure_procedural_sfx(settings.common_assets_dir / "00-Global" / "SFX", settings.data_root)
    master_wav = assert_writable_path(ep_paths.audio_sub_dir / "master_48k.wav", settings.data_root)
    bgm_candidates = sorted((settings.common_assets_dir / "00-Global" / "BGM").glob("*.mp3"))
    mix_res = mix_broadcast_audio(
        voiceover_wav=synth.voiceover_wav_path,
        output_wav=master_wav,
        data_root=settings.data_root,
        bgm_path=bgm_candidates[0] if bgm_candidates else None,
        card_switch_times_ms=[t.start_ms for t in synth.module_timings[1:]],
        sfx_whoosh_path=sfx["whoosh"],
        target_lufs=-14.0,
    )

    director_cards: list[dict[str, Any]] = []
    sr_file = ep_paths.script_dir / "scripting_result.json"
    if sr_file.exists():
        director_cards = (json.loads(sr_file.read_text(encoding="utf-8")).get("director") or {}).get("visual_cards") or []

    lecture_path = ep_paths.source_video_path
    if not lecture_path.exists():
        lecture_path = ensure_ambient_backdrop(ep_paths, settings, mix_res.total_duration_ms / 1000.0)

    scenes = _build_scenes(modules, synth.module_timings, director_cards)
    outputs = TimelineIR.default_dual_outputs(
        header_title=ep["title"][:24],
        header_subtitle=(ep.get("human_stance") or "Structured Dual-Screen Commentary")[:36],
        duration_ms=mix_res.total_duration_ms,
    )
    target_layouts = layouts or (load_user_config(settings).get("automation") or {}).get("render_layouts") or ["vertical"]
    selected_outputs = [
        o
        for o in outputs
        if ("vertical" in target_layouts and o.layout == "vertical_dual")
        or ("landscape" in target_layouts and o.layout == "landscape_dual")
    ] or [outputs[0]]

    ir = TimelineIR(
        episode_id=episode_id,
        title=ep["title"],
        brand_theme=ep.get("domain_profile", "tech_ai"),
        total_duration_ms=mix_res.total_duration_ms,
        master_audio_path=str(mix_res.output_wav),
        lecture_video_path=str(lecture_path),
        scenes=scenes,
        subtitles=[
            SubtitleItemIR(index=s.index, start_ms=s.start_ms, end_ms=s.end_ms, text=s.text)
            for s in synth.subtitles
        ],
        outputs=selected_outputs,
    )
    ep_paths.timeline_ir_path.write_text(ir.model_dump_json(indent=2), encoding="utf-8")

    compositor = DualScreenCompositor(settings)
    rendered = [
        compositor.render_output(ir=ir, spec=o, ep_paths=ep_paths, use_remotion_if_ready=use_remotion_if_ready)
        for o in selected_outputs
    ]

    db.record_stage_completion(
        episode_id,
        "PHASE2_RENDERED",
        compute_stage_hash({"outputs": [r["path"] for r in rendered], "lufs": mix_res.integrated_lufs}),
    )
    return {
        "episode_id": episode_id,
        "tts_provider": synth.provider,
        "total_duration_ms": mix_res.total_duration_ms,
        "integrated_lufs": mix_res.integrated_lufs,
        "rendered_outputs": rendered,
    }


def run_quickstart_demo(
    *,
    settings: Settings,
    db: StudioDB,
    tts_backend: TTSBackend | None = None,
    use_remotion_if_ready: bool = False,
) -> dict[str, Any]:
    """
    3 分钟零成本开源 Quickstart 体验（0 外部密钥、0 显存可跑）：
    内置无版权示例讲稿 -> 零劈词脚本 -> Edge-TTS / 本地语音 -> 48kHz -14 LUFS 混音
    -> 双屏渲染 -> 本地白线蚀刻几何封面 (真 YuNet PASS) -> 6 项发布前 QA 总闸门全绿通过！
    """
    demo_md = PRESETS_DIR / "quickstart_demo.md"
    ing = ingest_markdown_file(md_path=demo_md, db=db, settings=settings)
    ep_id = ing["episode_id"]
    ep = db.get_episode(ep_id)
    assert ep is not None
    ep_paths = EpisodePaths(Path(ep["workspace_dir"])).ensure_all(settings.data_root)

    # 写入零模板腔高质量演示脚本（免 LLM Key 也能体验完整配音+渲染+6项QA闭环）
    demo_modules = [
        {
            "module_index": 1,
            "title": "为什么弹窗审批正在拖垮 AI Agent",
            "tts_text": "为什么每做一步都弹窗让你点批准，反而会彻底毁掉 AI Agent 的安全性？当系统每天只触发三次审批时，你会认真核对；但当它每小时弹出三百次请求时，人类必然陷入疲劳，最后盲目点击同意。",
        },
        {
            "module_index": 2,
            "title": "用事前不可变协议取代事中人工 babysitting",
            "tts_text": "真正的工程破局点，是把人工把关从运行时的反复弹窗，前移到事前签署的不可变能力协议。你只需一次性锁死资金上限、允许调用的 API 域名以及异常熔断阈值，执行层就能零摩擦自动运行。",
        },
        {
            "module_index": 3,
            "title": "代码级质检闸门让自动化产线可信赖",
            "tts_text": "从脚本去模板化校验、零劈词语义字幕，到 48kHz 广播级混音和 YuNet 封面安全区检测，每一项红线都由确定性代码守门。只有六项全绿的作品，才被允许放行进入发布队列。",
        },
    ]
    (ep_paths.script_dir / "draft_modules.json").write_text(
        json.dumps({"episode_id": ep_id, "modules": demo_modules}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    from oms.core.tracks import get_track_spec

    track = get_track_spec(settings, ep["domain_profile"])
    cover_res = generate_standard_cover_for_episode(
        episode_id=ep_id,
        title=ep["title"],
        description="Protocol-first AI Agent architecture",
        track_id=ep["domain_profile"],
        ep_paths=ep_paths,
        settings=settings,
        backend=ProceduralEtchingCoverBackend(track),
    )
    render_res = run_episode_tts_and_render(
        episode_id=ep_id,
        settings=settings,
        db=db,
        tts_backend=tts_backend,
        layouts=["vertical"],
        use_remotion_if_ready=use_remotion_if_ready,
    )
    qa_report = run_pre_publish_qa_audit(episode_id=ep_id, settings=settings, db=db)

    return {
        "episode_id": ep_id,
        "cover": cover_res,
        "render": render_res,
        "qa_audit": qa_report.to_dict(),
    }
