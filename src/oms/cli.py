from __future__ import annotations

from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from oms import __version__
from oms.core.config import get_settings
from oms.core.db import StudioDB
from oms.core.hardware import find_available_port, probe_hardware
from oms.core.templates import apply_studio_template, list_studio_templates
from oms.core.user_config import export_sanitized_profile_zip
from oms.pipeline.e2e_runner import run_quickstart_demo
from oms.publisher.adapters import discover_adapters
from oms.qa.gatekeeper import run_pre_publish_qa_audit
from oms.scripting.llm_client import is_llm_configured

app = typer.Typer(help="MirrorWave (M/W) — Dual-Screen Spatial 3D Video Studio CLI")
console = Console()


@app.command("doctor")
def doctor(simulate_no_gpu: bool = typer.Option(False, help="Simulate CPU-only host")) -> None:
    """运行硬件分档体检与隔离环境自检。"""
    settings = get_settings()
    settings.ensure_data_dirs()
    hw = probe_hardware(settings, simulate_no_gpu=simulate_no_gpu, save_report=not simulate_no_gpu)
    adapters = discover_adapters(settings)

    table = Table(title=f"MirrorWave v{__version__} · Environment & Hardware Doctor")
    table.add_column("Check", style="cyan")
    table.add_column("Status", style="green")
    table.add_column("Detail")
    table.add_row("Data Factory Root", "OK", str(settings.data_root))
    table.add_row("Hardware Tier", f"TIER {hw.tier}", f"GPU={hw.gpu_name or 'CPU Only'} ({hw.gpu_vram_mb} MB) | RAM={hw.ram_gb} GB | FreeDisk={hw.free_disk_gb} GB")
    table.add_row("Video Encoder", hw.recommended_encoder, f"NVENC={hw.nvenc_available} | Concurrency={hw.recommended_concurrency}")
    table.add_row("FFmpeg / Node", "OK" if hw.ffmpeg_path else "MISSING", f"ffmpeg={hw.ffmpeg_path} | node={hw.node_path}")
    table.add_row("LLM Provider", "READY" if is_llm_configured(settings) else "NEED_KEY", settings.llm_provider)
    table.add_row("TTS Provider", settings.tts_provider, f"Recommended={hw.recommended_tts_provider}")
    table.add_row("Loaded Adapters", str(len(adapters)), ", ".join(f"{k}{'(ext)' if v.is_external_plugin else ''}" for k, v in adapters.items()))
    console.print(table)


@app.command("workbench")
def workbench(
    host: str = typer.Option("127.0.0.1"),
    port: int = typer.Option(18100),
) -> None:
    """启动 OpenMediaStudio 可视化工作台与定制中心。"""
    import uvicorn

    from oms.workbench.app import create_workbench_app

    settings = get_settings()
    settings.ensure_data_dirs()
    chosen_port = find_available_port(port)
    console.print(f"[bold green]MirrorWave Workbench[/bold green] -> http://{host}:{chosen_port} (Data: {settings.data_root})")
    uvicorn.run(create_workbench_app(settings), host=host, port=chosen_port, log_level="info")


@app.command("quickstart")
def quickstart(
    offline_synth: bool = typer.Option(False, help="Use offline synthetic audio instead of online Edge-TTS"),
) -> None:
    """运行 3 分钟零成本开源 Quickstart Demo（出片 + 封面 + 6项QA总闸门全绿）。"""
    from oms.audio.tts_backends import SyntheticToneBackend

    settings = get_settings()
    settings.ensure_data_dirs()
    db = StudioDB(settings.resolved_db_path, settings.data_root)
    backend = SyntheticToneBackend(settings) if offline_synth else None
    res = run_quickstart_demo(settings=settings, db=db, tts_backend=backend)
    console.print_json(data=res)


@app.command("qa-audit")
def qa_audit(episode_id: str = typer.Option(..., help="Episode ID")) -> None:
    """运行发布前 6 项硬拦截 QA 总闸门。"""
    settings = get_settings()
    db = StudioDB(settings.resolved_db_path, settings.data_root)
    rep = run_pre_publish_qa_audit(episode_id=episode_id, settings=settings, db=db)
    console.print_json(data=rep.to_dict())
    if not rep.passed:
        raise typer.Exit(code=1)


@app.command("templates")
def list_templates_cmd() -> None:
    """列出全部 6 套防雷同一键视觉与口吻模板。"""
    t = Table(title="MirrorWave · One-Click Studio Templates")
    t.add_column("ID", style="cyan")
    t.add_column("Name", style="green")
    t.add_column("Mode")
    t.add_column("Accent")
    for item in list_studio_templates():
        vt = item.get("visual_theme") or {}
        t.add_row(str(item["template_id"]), str(item.get("name_zh") or item["name"]), str(item.get("mode")), str(vt.get("accent_primary", "")))
    console.print(t)


@app.command("apply-template")
def apply_template_cmd(template_id: str = typer.Argument(..., help="Template ID, e.g. swiss_editorial_paper")) -> None:
    """一键切换视觉皮肤、字幕样式与口吻模板。"""
    settings = get_settings()
    settings.ensure_data_dirs()
    res = apply_studio_template(settings, template_id)
    console.print(f"[green]Applied template:[/green] {res['template_id']} ({res['template'].get('name_zh')})")


@app.command("export-profile")
def export_profile(output: Path = typer.Option(..., help="Output sanitized profile.zip path")) -> None:
    """导出脱敏个人配置包（强制剥离所有 API Key 与 Cookie）。"""
    settings = get_settings()
    settings.ensure_data_dirs()
    export_sanitized_profile_zip(settings, output_zip=output)
    console.print(f"[green]Exported sanitized profile -> {output}[/green]")
