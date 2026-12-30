from __future__ import annotations

import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from oms.audio.tts_backends import SyntheticToneBackend
from oms.core.config import APP_ROOT, Settings, assert_writable_path
from oms.core.db import StudioDB
from oms.core.hardware import probe_hardware
from oms.core.paths import EpisodePaths
from oms.core.tracks import load_tracks_for_settings
from oms.core.user_config import (
    export_sanitized_profile_zip,
    import_sanitized_profile_zip,
    save_user_config,
)
from oms.pipeline.e2e_runner import run_quickstart_demo
from oms.publisher.adapters import discover_adapters
from oms.publisher.service import PublishOrchestrator
from oms.subtitles.segmenter import audit_srt_split_words, format_srt, segment_chinese_text
from oms.workbench.app import create_workbench_app


def test_open_source_repo_sanitization_zero_private_leaks() -> None:
    """硬门禁：开源主仓不得包含任何宿主私有路径、API Key 或私有中文品牌硬编码。"""
    forbidden_tokens = [
        "ULTRA-W",
        "AI_Factory_V2",
        "D:\\AI\\青年",
        "AIzaSy",
        "熵思录",
        "光影向量",
        "堆金積玉",
    ]
    checked = 0
    for ext in ("*.py", "*.yaml", "*.yml", "*.md", "*.html", "*.toml", "*.iss"):
        for f in APP_ROOT.rglob(ext):
            if any(part in f.parts for part in (".git", "node_modules", "__pycache__", "tests")):
                continue
            txt = f.read_text(encoding="utf-8", errors="ignore")
            checked += 1
            for tok in forbidden_tokens:
                assert tok not in txt, f"Private token '{tok}' leaked in {f}"
    assert checked >= 15


def test_strict_isolation_guard_blocks_external_paths(tmp_path: Path) -> None:
    with pytest.raises(PermissionError):
        assert_writable_path(Path(r"F:\AI_Factory_V2\should_never_write.txt"), tmp_path)
    with pytest.raises(PermissionError):
        assert_writable_path(Path(r"F:\AI_Factory\blocked.txt"), tmp_path)
    ok = assert_writable_path(tmp_path / "safe_file.txt", tmp_path)
    assert ok == (tmp_path / "safe_file.txt").resolve()


def test_hardware_profiler_real_and_simulated_cpu_fallback(tmp_path: Path) -> None:
    settings = Settings(OMS_DATA_ROOT=tmp_path)
    settings.ensure_data_dirs()

    hw_real = probe_hardware(settings, simulate_no_gpu=False, save_report=True)
    assert hw_real.tier in ("S", "A", "B")
    assert (settings.system_layer_dir / "hardware_profile.json").exists()

    hw_cpu = probe_hardware(settings, simulate_no_gpu=True, save_report=False)
    assert hw_cpu.tier == "B"
    assert hw_cpu.recommended_encoder == "libx264"
    assert hw_cpu.recommended_tts_provider == "edge_tts"


def test_custom_track_and_sanitized_profile_zip_roundtrip(tmp_path: Path) -> None:
    src_root = tmp_path / "host_a"
    dst_root = tmp_path / "host_b"
    s1 = Settings(OMS_DATA_ROOT=src_root)
    s1.ensure_data_dirs()

    tracks = [t.to_dict() for t in load_tracks_for_settings(s1).values()]
    tracks.append(
        {
            "track_id": "ai_coding",
            "label": "AI Coding",
            "workshop_folder": "6-AICoding_Workshop",
            "inbox_folder": "07-AICoding_Pending",
            "asset_folder": "06-AICoding",
            "cover_palette_name": "Cyber Indigo",
            "cover_bg_top": "#121A3A",
            "cover_bg_bottom": "#060812",
            "brand_hint": "AI Coding",
            "keywords": ["cursor", "coding", "python"],
        }
    )
    # 故意混入敏感键，验证 save & export 均彻底脱敏
    save_user_config(
        s1,
        {
            "setup_completed": True,
            "tracks": tracks,
            "gemini_api_key": "SHOULD_BE_STRIPPED_KEY",
            "nested": {"token": "SHOULD_NOT_LEAK"},
        },
    )
    assert (src_root / "1-生产层" / "6-AICoding_Workshop").exists()

    raw_zip = export_sanitized_profile_zip(s1)
    with zipfile.ZipFile(tmp_path / "out.zip", "w") as _:
        pass
    (tmp_path / "profile.zip").write_bytes(raw_zip)
    with zipfile.ZipFile(tmp_path / "profile.zip", "r") as zf:
        yaml_txt = zf.read("user_config.yaml").decode("utf-8")
        assert "SHOULD_BE_STRIPPED_KEY" not in yaml_txt
        assert "SHOULD_NOT_LEAK" not in yaml_txt
        assert "ai_coding" in yaml_txt

    s2 = Settings(OMS_DATA_ROOT=dst_root)
    s2.ensure_data_dirs()
    imp = import_sanitized_profile_zip(s2, raw_zip)
    assert imp["status"] == "IMPORTED"
    assert "ai_coding" in load_tracks_for_settings(s2)
    assert (dst_root / "1-生产层" / "6-AICoding_Workshop").exists()


def test_quickstart_e2e_6_point_qa_pass_and_hard_block(tmp_path: Path) -> None:
    settings = Settings(OMS_DATA_ROOT=tmp_path, OMS_TTS_PROVIDER="synthetic_offline")
    settings.ensure_data_dirs()
    db = StudioDB(settings.resolved_db_path, settings.data_root)

    res = run_quickstart_demo(
        settings=settings,
        db=db,
        tts_backend=SyntheticToneBackend(settings),
        use_remotion_if_ready=False,
    )
    ep_id = res["episode_id"]
    qa = res["qa_audit"]
    assert qa["passed"] is True, f"Expected 6/6 QA PASS, got failed={qa['failed_checks']} checks={qa['checks']}"
    assert qa["passed_count"] == 6

    # 1) QA 全绿时发布器正常放行
    orch = PublishOrchestrator(settings, db)
    pub_ok = orch.publish_episode(episode_id=ep_id, platforms=["youtube"], mode="DRAFT_ONLY", ignore_hours=True)
    assert pub_ok["status"] == "OK"
    assert pub_ok["results"][0]["status"] == "OK"

    # 2) 人为破坏字幕制造劈词，验证发布器强制红灯硬拦截 BLOCKED_QA_AUDIT
    ep = db.get_episode(ep_id)
    assert ep is not None
    ep_paths = EpisodePaths(Path(ep["workspace_dir"]))
    srt_file = next(ep_paths.audio_sub_dir.glob("*.srt"))
    srt_file.write_text(
        "1\n00:00:00,000 --> 00:00:02,000\n客户授权了什么控\n\n2\n00:00:02,000 --> 00:00:04,000\n制他们的资金流向\n",
        encoding="utf-8",
    )
    pub_blocked = orch.publish_episode(episode_id=ep_id, platforms=["channels"], mode="DRAFT_ONLY", ignore_hours=True)
    assert pub_blocked["status"] == "BLOCKED_QA_AUDIT"
    assert "subtitle_zero_split" in pub_blocked["qa_audit"]["failed_checks"]


def test_zero_split_subtitle_segmenter() -> None:
    sample = "客户授权了什么控制他们的资金流向？因为端到端的人工智能系统需要清晰边界。"
    lines = segment_chinese_text(sample, max_chars=14)
    srt = format_srt(
        [type("Cue", (), {"index": i + 1, "start_ms": i * 1000, "end_ms": (i + 1) * 1000, "text": t})() for i, t in enumerate(lines)]
    )
    assert audit_srt_split_words(srt) == []


def test_external_channels_plugin_mount_and_workbench_api(tmp_path: Path) -> None:
    ext_plugin_dir = APP_ROOT.parent / "OpenMediaStudio_Plugins"
    settings = Settings(OMS_DATA_ROOT=tmp_path, OMS_PLUGIN_DIRS=str(ext_plugin_dir))
    settings.ensure_data_dirs()

    adapters = discover_adapters(settings)
    assert "channels" in adapters
    assert adapters["channels"].is_external_plugin is True
    assert adapters["channels"].supports_live_upload is True

    app = create_workbench_app(settings)
    client = TestClient(app)
    r_h = client.get("/api/health")
    assert r_h.status_code == 200
    body = r_h.json()
    assert body["status"] == "ok"
    assert any(p["platform"] == "channels" and p["external"] for p in body["plugins"])

    r_exp = client.get("/api/config/profile-export")
    assert r_exp.status_code == 200
    assert r_exp.headers["content-type"] == "application/zip"


def test_six_anti_clone_templates_and_one_click_apply(tmp_path: Path) -> None:
    """验证 6 套防雷同模板完整可用、绝不含创作者私域暗黑紫主色，并支持 API 一键切换热生效。"""
    from oms.core.templates import list_studio_templates
    from oms.scripting.prompts import load_prompt_text

    tpls = list_studio_templates()
    assert len(tpls) == 6
    ids = {t["template_id"] for t in tpls}
    assert {
        "swiss_editorial_paper",
        "bloomberg_amber_terminal",
        "nordic_slate_blue",
        "documentary_warm_film",
        "emerald_clean_minimal",
        "monochrome_ink_blueprint",
    }.issubset(ids)

    # 确认公版 Remotion themes.ts 与 6 套模板彻底剥离私域暗黑紫
    themes_ts = (APP_ROOT / "remotion-studio" / "src" / "themes.ts").read_text(encoding="utf-8")
    assert "#A882FF" not in themes_ts
    assert "91, 63, 217" not in themes_ts

    settings = Settings(OMS_DATA_ROOT=tmp_path)
    settings.ensure_data_dirs()
    app = create_workbench_app(settings)
    client = TestClient(app)

    r_list = client.get("/api/templates")
    assert r_list.status_code == 200
    assert len(r_list.json()["templates"]) == 6

    r_apply = client.post("/api/templates/swiss_editorial_paper/apply")
    assert r_apply.status_code == 200
    body = r_apply.json()
    assert body["template_id"] == "swiss_editorial_paper"
    assert body["config"]["visual_theme"]["bg_top"] == "#F6F3EC"
    assert "经济学人" in load_prompt_text(settings, "writer")

