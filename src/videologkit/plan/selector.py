"""片段评分 + 选片：从所有打标镜头里按主题预算选出时间线。"""
from __future__ import annotations

from rich.console import Console
from rich.table import Table

from videologkit.types import Shot, Timeline, TimelineClip

from .narrative import TRAVEL_VLOG_TEMPLATE, THEME_ORDER, ThemeBudget

console = Console()

MIN_CLIP_SECONDS = 1.5
MAX_CLIP_SECONDS = 6.0
FALLBACK_THEME = "exploration"  # 当某主题没素材时，挪用谁的预算


def overall_score(shot: Shot) -> float:
    """综合评分：画质 + 主题置信度。"""
    return 0.6 * shot.quality_score + 0.4 * shot.theme_confidence


def select_clips(
    shots: list[Shot],
    target_duration: float,
    template: list[ThemeBudget] | None = None,
) -> Timeline:
    """按模板选片。返回 Timeline，但每段 duration 是"目标时长"，未对齐节拍。

    步骤：
      1. 按 theme 分组，组内按 overall_score 降序
      2. 按模板分配时长预算，每个主题挑顶尖镜头填到预算上限
      3. 没填满的预算丢给 fallback 主题继续
    """
    template = template or TRAVEL_VLOG_TEMPLATE
    timeline = Timeline()

    grouped: dict[str, list[Shot]] = {}
    for s in shots:
        grouped.setdefault(s.theme or "other", []).append(s)
    for v in grouped.values():
        v.sort(key=lambda s: -overall_score(s))

    used_ids: set[int] = set()

    def take_for(theme: str, budget_sec: float) -> float:
        used = 0.0
        for shot in grouped.get(theme, []):
            if id(shot) in used_ids:
                continue
            if used >= budget_sec:
                break
            need = budget_sec - used
            use_dur = min(shot.duration, need, MAX_CLIP_SECONDS)
            if use_dur < MIN_CLIP_SECONDS:
                continue
            timeline.clips.append(
                TimelineClip(shot=shot, duration=use_dur, sub_start=0.0, theme=theme)
            )
            used_ids.add(id(shot))
            used += use_dur
        return used

    # 第一轮：每主题填自己的预算
    leftover = 0.0
    for budget in template:
        bsec = target_duration * budget.ratio
        actually = take_for(budget.theme, bsec)
        leftover += bsec - actually

    # 第二轮：剩余预算丢给 fallback 主题或全局画质前列
    if leftover >= MIN_CLIP_SECONDS:
        # 先尝试 fallback 主题
        used_in_fallback = take_for(FALLBACK_THEME, leftover)
        leftover -= used_in_fallback

    # 第三轮：仍有空缺，从所有未用镜头里画质最高的补
    if leftover >= MIN_CLIP_SECONDS:
        candidates = sorted(
            [s for s in shots if id(s) not in used_ids],
            key=lambda s: -overall_score(s),
        )
        for shot in candidates:
            if leftover < MIN_CLIP_SECONDS:
                break
            use_dur = min(shot.duration, leftover, MAX_CLIP_SECONDS)
            if use_dur < MIN_CLIP_SECONDS:
                continue
            timeline.clips.append(
                TimelineClip(
                    shot=shot,
                    duration=use_dur,
                    sub_start=0.0,
                    theme=shot.theme or FALLBACK_THEME,
                )
            )
            used_ids.add(id(shot))
            leftover -= use_dur

    # 按叙事顺序排序时间线
    theme_index = {t: i for i, t in enumerate(THEME_ORDER)}
    timeline.clips.sort(key=lambda c: (theme_index.get(c.theme, 999),))

    return timeline


def print_timeline(timeline: Timeline, concept: str | None = None) -> None:
    if concept:
        console.print(f"[bold magenta]叙事概念：[/]{concept}")
    table = Table(title=f"时间线（共 {timeline.total_duration:.1f}s）")
    table.add_column("#", style="dim")
    table.add_column("角色", style="cyan")
    table.add_column("时长", style="magenta")
    table.add_column("源", style="yellow")
    table.add_column("内容/理由", style="green")
    for i, c in enumerate(timeline.clips, 1):
        why = getattr(c, "why", None)
        content = why or (c.shot.scene or "-")
        table.add_row(
            str(i),
            c.theme,
            f"{c.duration:.1f}s",
            f"{c.shot.source_path.name[:18]} @{c.shot.start:.1f}",
            content[:48],
        )
    console.print(table)
