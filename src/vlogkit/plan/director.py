"""LLM 导演：把所有镜头标签整体喂给 Qwen，让它输出叙事脚本。

为什么需要它？算法选片器只能"按主题填预算"，无法理解：
- 4 段相似小火车应该浓缩成 1-2 段最有代表性的
- 雨中古亭的"治愈/留白"应该作为收尾，不是中段填充
- 整片要有起承转合，不是镜头堆砌
"""
from __future__ import annotations

import json
import logging

from openai import OpenAI

from vlogkit.config import Config
from vlogkit.types import Shot, Timeline, TimelineClip

logger = logging.getLogger(__name__)

DIRECTOR_MODEL = "qwen3-max"
DIRECTOR_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"

# 钳制安全阈值
MIN_CLIP_SECONDS = 2.0
MAX_CLIP_SECONDS = 7.0
SAME_SOURCE_DURATION_FOR_REUSE = 15.0  # 源视频时长 > 此值才允许重复使用


SYSTEM_PROMPT = """你是经验丰富的 Vlog 剪辑导演。

剪辑原则（必须遵守）：
1. 故事感：开场点题（地标/抵达），中段展开（探索/美食/趣味），结尾留白（诗意/安静镜头）
2. 节奏多样：避免相邻同主题堆叠（如连续 4 段小火车），相似镜头从中选 1-2 个最有代表性的
3. 不重复：同一 source 视频文件最多用 1 次（除非该源时长 >15s 才可分两段使用）
4. 情绪曲线：渐入热闹，回归安静；诗意/清幽/治愈氛围的镜头优先放结尾
5. 宁缺毋滥：不必用上所有候选镜头

仅输出 JSON，不要任何其他文字。"""


def _shot_summary(idx: int, shot: Shot) -> str:
    parts = [
        f"[{idx}]",
        f"src={shot.source_path.name}",
        f"@{shot.start:.1f}-{shot.end:.1f}s",
        f"d={shot.duration:.1f}s",
    ]
    if shot.scene:
        parts.append(f'scene="{shot.scene}"')
    if shot.theme:
        parts.append(f"theme={shot.theme}")
    if shot.vibe:
        parts.append(f'vibe="{shot.vibe}"')
    if shot.objects:
        parts.append(f'objects={"/".join(shot.objects[:4])}')
    parts.append(f"q={shot.quality_score:.2f}")
    return " | ".join(parts)


def _make_user_prompt(shots: list[Shot], target_duration: float) -> str:
    lines = [
        f"请把下面 {len(shots)} 个候选镜头剪辑成约 {target_duration:.0f} 秒的 Vlog。",
        "",
        "候选镜头：",
    ]
    for i, s in enumerate(shots, 1):
        lines.append(_shot_summary(i, s))
    lines += [
        "",
        "严格按下列 JSON 返回：",
        '{',
        '  "narrative_concept": "本片想讲的故事（一句话）",',
        '  "clips": [',
        '    {"shot_id": <候选镜头编号>, "use_seconds": <2.0-7.0>, "role": "opening|exploration|food|fun|closing", "why": "<选这段+放这位置的理由>"}',
        '  ]',
        '}',
        "",
        "硬约束（违反任何一条都不合格）：",
        f"- 总 use_seconds 之和必须在 [{target_duration - 3:.0f}, {target_duration + 3:.0f}] 之间，不要欠太多",
        f"- 每段 use_seconds 在 [{MIN_CLIP_SECONDS}, {MAX_CLIP_SECONDS}] 之间",
        f"- 同一 src 文件至多 1 次（除非该源 d>{SAME_SOURCE_DURATION_FOR_REUSE}s 可两次）",
        "- 同一 theme 至多 3 段；连续两段不要同主题（多样化节奏）",
        '- 关键约束：role="closing" 的 clip 必须是 clips 数组的【最后一段】，其后不能再放任何镜头',
        '- vibe 含"诗意/清幽/治愈/留白/安静"的镜头要优先用作 closing',
        "- 顺序按叙事顺序排（不必按候选编号顺序）",
    ]
    return "\n".join(lines)


def direct(
    shots: list[Shot],
    target_duration: float,
    model: str = DIRECTOR_MODEL,
) -> tuple[Timeline | None, str]:
    """LLM 全局编排。返回 (timeline, narrative_concept)；失败返回 (None, '')。"""
    if not shots:
        return None, ""
    if not Config.DASHSCOPE_API_KEY:
        return None, ""

    client = OpenAI(api_key=Config.DASHSCOPE_API_KEY, base_url=DIRECTOR_BASE_URL)
    prompt = _make_user_prompt(shots, target_duration)

    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.4,
        )
        text = resp.choices[0].message.content or "{}"
        data = json.loads(text)
    except Exception as e:
        logger.warning("LLM 导演调用失败: %s", e)
        return None, ""

    concept = data.get("narrative_concept", "")
    clips_raw = data.get("clips", [])

    timeline = Timeline()
    used_sources: dict[str, int] = {}

    for c in clips_raw:
        try:
            shot_id = int(c["shot_id"])
            use_sec = float(c["use_seconds"])
            role = c.get("role") or "exploration"
            why = c.get("why", "")
        except (KeyError, ValueError, TypeError):
            continue
        if shot_id < 1 or shot_id > len(shots):
            continue
        shot = shots[shot_id - 1]

        # 去重保险（即使 LLM 没完全遵守）
        src_key = str(shot.source_path)
        used_count = used_sources.get(src_key, 0)
        if used_count >= 2:
            continue
        if used_count == 1 and shot.duration <= SAME_SOURCE_DURATION_FOR_REUSE:
            continue

        use_sec = max(MIN_CLIP_SECONDS, min(MAX_CLIP_SECONDS, min(use_sec, shot.duration)))

        # sub_start：如果是同源重复使用，让第二段从镜头中后段切起
        sub_start = 0.0
        if used_count == 1 and shot.duration > SAME_SOURCE_DURATION_FOR_REUSE:
            sub_start = max(0.0, (shot.duration - use_sec) * 0.6)

        used_sources[src_key] = used_count + 1
        clip = TimelineClip(shot=shot, duration=use_sec, sub_start=sub_start, theme=role)
        # 把 LLM 的解释附在 clip 上（用 setattr 不污染 dataclass）
        setattr(clip, "why", why)
        timeline.clips.append(clip)

    if not timeline.clips:
        return None, concept

    # 后处理 1：把 closing 角色全部挪到末尾
    closing_clips = [c for c in timeline.clips if c.theme == "closing"]
    other_clips = [c for c in timeline.clips if c.theme != "closing"]
    timeline.clips = other_clips + closing_clips

    # 后处理 2：补足时长（主题轮换避免连排同主题）
    if timeline.total_duration < target_duration * 0.92:
        timeline = _fill_gap_with_theme_rotation(timeline, shots, target_duration)

    # 后处理 3：拉长已有 clip（如果还差几秒，与其加镜头不如加长，避免破坏节奏）
    if timeline.total_duration < target_duration - MIN_CLIP_SECONDS:
        gap = target_duration - timeline.total_duration
        # 优先拉长非 closing 的中段
        candidates = [c for c in timeline.clips if c.theme != "closing"]
        candidates.sort(key=lambda c: -(c.shot.duration - c.duration))  # 还能拉长多少
        for clip in candidates:
            if gap < 0.5:
                break
            extra = min(clip.shot.duration - clip.duration, MAX_CLIP_SECONDS - clip.duration, gap)
            if extra <= 0:
                continue
            clip.duration += extra
            gap -= extra

    return timeline, concept


MIN_QUALITY_FOR_FILL = 0.55  # 补足时跳过画质过差的镜头（防糊片入选）


def _fill_gap_with_theme_rotation(
    timeline: Timeline,
    shots: list[Shot],
    target_duration: float,
) -> Timeline:
    """补足时长时按主题轮换插入，避免相邻同主题连排。"""
    used_paths = {str(c.shot.source_path) for c in timeline.clips}
    candidates_by_theme: dict[str, list[Shot]] = {}
    for s in shots:
        if str(s.source_path) in used_paths:
            continue
        if s.quality_score < MIN_QUALITY_FOR_FILL:
            continue
        candidates_by_theme.setdefault(s.theme or "exploration", []).append(s)
    for v in candidates_by_theme.values():
        v.sort(key=lambda x: -x.quality_score)

    closing_idx = next(
        (i for i, c in enumerate(timeline.clips) if c.theme == "closing"),
        len(timeline.clips),
    )
    insert_priority = ["food", "exploration", "fun", "opening"]

    while timeline.total_duration < target_duration - MIN_CLIP_SECONDS:
        last_theme = (
            timeline.clips[closing_idx - 1].theme if closing_idx > 0 else "opening"
        )
        picked: Shot | None = None
        # 优先选与上一段不同的主题
        for theme in insert_priority:
            if theme == last_theme:
                continue
            if candidates_by_theme.get(theme):
                picked = candidates_by_theme[theme].pop(0)
                break
        if picked is None:
            # 全主题都用过或不足，允许同主题但跳过画质极低的
            for theme in insert_priority:
                if candidates_by_theme.get(theme):
                    picked = candidates_by_theme[theme].pop(0)
                    break
        if picked is None:
            break

        gap = target_duration - timeline.total_duration
        use_sec = max(
            MIN_CLIP_SECONDS,
            min(MAX_CLIP_SECONDS, min(picked.duration, gap)),
        )
        new_clip = TimelineClip(
            shot=picked,
            duration=use_sec,
            sub_start=0.0,
            theme=picked.theme or "exploration",
        )
        setattr(new_clip, "why", "（主题轮换补足）")
        timeline.clips.insert(closing_idx, new_clip)
        closing_idx += 1

    return timeline
