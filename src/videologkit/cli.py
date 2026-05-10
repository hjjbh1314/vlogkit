"""videologkit CLI 入口。"""
from __future__ import annotations

from pathlib import Path
from typing import Annotated, Optional

import typer
from rich.console import Console
from rich.table import Table

from videologkit import __version__

app = typer.Typer(
    name="videologkit",
    help="AI 自动剪辑 Vlog —— 国产模型优先，节拍卡点，抖音友好。",
    no_args_is_help=True,
    rich_markup_mode="rich",
)
console = Console()


def _version_callback(value: bool) -> None:
    if value:
        console.print(f"videologkit {__version__}")
        raise typer.Exit()


@app.callback()
def _root(
    version: Annotated[
        Optional[bool],
        typer.Option("--version", "-v", help="显示版本", callback=_version_callback),
    ] = None,
) -> None:
    pass


@app.command()
def edit(
    source_dir: Annotated[Path, typer.Argument(help="素材目录（含若干视频文件）")],
    duration: Annotated[int, typer.Option("--duration", "-d", help="目标时长（秒）")] = 60,
    bgm: Annotated[
        str, typer.Option("--bgm", help="BGM 分类：vlog/cinematic/chinese/citypop/foodie/dynamic/healing")
    ] = "vlog",
    bgm_file: Annotated[
        Optional[Path], typer.Option("--bgm-file", help="指定 BGM 文件（覆盖 --bgm）")
    ] = None,
    output: Annotated[
        Path, typer.Option("--output", "-o", help="输出目录")
    ] = Path("./output"),
    no_face_filter: Annotated[
        bool, typer.Option("--no-face-filter", help="关闭人脸过滤")
    ] = False,
    provider: Annotated[
        str, typer.Option("--provider", help="视觉理解 provider")
    ] = "qwen",
    douyin_only: Annotated[
        bool, typer.Option("--douyin-only", help="仅输出抖音版（静音卡点）")
    ] = False,
    full_only: Annotated[
        bool, typer.Option("--full-only", help="仅输出完整版（带 BGM）")
    ] = False,
) -> None:
    """从素材目录自动剪辑出 Vlog 成片。"""
    from videologkit.analyze import analyze_directory
    from videologkit.beat import align_to_beats, detect_beats
    from videologkit.bgm import get_bgm_for_category
    from videologkit.plan import direct, print_timeline, select_clips
    from videologkit.render import render_douyin, render_full
    from videologkit.understand import annotate_shots

    if not source_dir.is_dir():
        console.print(f"[red]错误[/]：{source_dir} 不是目录")
        raise typer.Exit(1)

    console.rule(f"[bold green]videologkit[/] 处理 [cyan]{source_dir}[/]")

    # 阶段 1：素材分析
    shots, _metas = analyze_directory(
        source_dir, filter_faces=not no_face_filter
    )
    if not shots:
        console.print("[red]没有可用镜头。[/]")
        raise typer.Exit(1)

    # 阶段 2：视觉理解
    console.rule(f"视觉理解（{provider}）")
    shots = annotate_shots(shots, provider_name=provider)

    # 阶段 3：规划时间线 —— LLM 导演优先，规则选片器兜底
    console.rule("时间线规划（LLM 导演）")
    timeline, concept = direct(shots, target_duration=float(duration))
    if timeline is None or not timeline.clips:
        console.print("[yellow]LLM 导演不可用，回退到规则选片器。[/]")
        timeline = select_clips(shots, target_duration=float(duration))
        concept = None
    if not timeline.clips:
        console.print("[red]时间线为空，无法继续渲染。[/]")
        raise typer.Exit(1)
    if concept:
        console.print(f"[bold magenta]叙事概念：[/]{concept}")
    console.print(f"导演选了 {len(timeline.clips)} 段，预计 {timeline.total_duration:.1f}s")

    # 阶段 4：BGM + 节拍 + 卡点对齐
    console.rule("BGM 与节拍卡点")
    if bgm_file:
        bgm_path = bgm_file
        track = None
    else:
        bgm_path, track = get_bgm_for_category(bgm)
        console.print(f"BGM: [cyan]{track.title}[/] · {track.artist}")

    bpm, beat_times = detect_beats(bgm_path)
    console.print(f"节拍：BPM ≈ [yellow]{bpm:.1f}[/]，共 {len(beat_times)} 个 beat")

    timeline = align_to_beats(timeline, beat_times, tolerance=0.4)
    console.print(f"卡点后总时长 [bold green]{timeline.total_duration:.2f}s[/]")
    print_timeline(timeline)

    # 阶段 5：渲染
    console.rule("渲染")
    output.mkdir(parents=True, exist_ok=True)
    base = source_dir.name or "vlog"

    if not full_only:
        douyin_out = output / f"{base}_抖音版.mp4"
        douyin_video, cuts_json, readme = render_douyin(
            timeline, douyin_out, bgm_bpm=bpm
        )
        console.print(f"✅ 抖音版：[cyan]{douyin_video}[/]")
        console.print(f"   切点 JSON：{cuts_json}")
        console.print(f"   使用说明：{readme}")

    if not douyin_only:
        full_out = output / f"{base}_完整版.mp4"
        render_full(timeline, bgm_path=bgm_path, out_path=full_out)
        console.print(f"✅ 完整版：[cyan]{full_out}[/]")
        if track:
            console.print(f"[dim]BGM 署名（合规需要时附在视频简介）：{track.attribution}[/]")

    console.rule("[bold green]完成[/]")


@app.command()
def bgm(
    category: Annotated[
        Optional[str], typer.Option("--category", "-c", help="只列出某一分类")
    ] = None,
) -> None:
    """列出 videologkit 内置的免版权 BGM 曲目。"""
    from videologkit.bgm import CATEGORIES, TRACKS

    table = Table(title=f"BGM 曲库（共 {len(TRACKS)} 首）")
    table.add_column("分类", style="cyan")
    table.add_column("曲名", style="yellow")
    table.add_column("艺术家", style="dim")
    table.add_column("BPM", style="magenta")
    table.add_column("ID（用 --bgm-id）", style="green")
    for t in TRACKS:
        if category and t.category != category:
            continue
        table.add_row(t.category, t.title, t.artist, str(t.bpm), t.id)
    console.print(table)
    console.print(f"\n[dim]分类：{', '.join(CATEGORIES)}[/]")
    console.print(
        '[dim]使用：videologkit edit <dir> --bgm <分类> 或 --bgm-file <自己的mp3>[/]'
    )


# 兼容 `videologkit <dir>` 直接调用
@app.command(hidden=True)
def main() -> None:
    pass


if __name__ == "__main__":
    app()
