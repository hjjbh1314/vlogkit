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

from videologkit.config import Config
from videologkit.types import Shot, Timeline, TimelineClip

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
2. 一次给足：你必须输出能填满目标时长的完整脚本，不要"宁缺毋滥"。如果候选镜头有限，
   宁可同主题用 2-3 段不同视角（如近景+远景+局部特写）也不要让总时长不足。
3. 节奏多样：相邻两段不要同主题（如"豆腐→鸟→豆腐"是错的）；同主题如果要重复出现，
   中间必须夹其他主题。
4. 不重复：同一 source 视频文件最多用 1 次（除非该源时长 >15s 才可分两段使用）。
5. 情绪曲线：渐入热闹，回归安静；诗意/清幽/治愈氛围的镜头放最后做 closing。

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
    # 估算一下用户素材的"密度"：候选总时长够不够支撑目标
    candidate_total = sum(s.duration for s in shots)
    n_recommended = max(8, min(12, int(target_duration / 5.5)))

    lines = [
        f"请把下面 {len(shots)} 个候选镜头剪辑成约 {target_duration:.0f} 秒的 Vlog。",
        f"候选总时长 {candidate_total:.0f}s，建议输出 {n_recommended} 段左右。",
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
        f"- ★ 总 use_seconds 之和必须在 [{target_duration - 2:.0f}, {target_duration + 2:.0f}] 之间。",
        f"  如果候选时长充足，请给足 {n_recommended} 段左右，不要只给 4-5 段就敷衍。",
        f"- 每段 use_seconds 在 [{MIN_CLIP_SECONDS}, {MAX_CLIP_SECONDS}] 之间",
        f"- 同一 src 文件至多 1 次（除非该源 d>{SAME_SOURCE_DURATION_FOR_REUSE}s 可两次）",
        "- ★ 同一 theme 最多用 2 段（即使候选很多）。如果候选里 5 个都是小火车/美食，",
        "  你只能从中挑出 2 个最有代表性的（如近景+远景，或动态+静态），其他舍弃。",
        "  内容相似度 > 70% 的镜头视为重复，必须舍弃，不要让观众觉得'又来一遍'。",
        "- ★ 相邻两段绝对不要同主题（如 food→fun→food 错；food→exploration→food 对）",
        '- ★ role="closing" 必须是 clips 数组的【最后一段】，其后不能再放任何镜头',
        '- vibe 含"诗意/清幽/治愈/留白/安静"的镜头优先用作 closing',
        "- 故事顺序：opening → 中段交替穿插 exploration/food/fun → closing",
        "",
        f"如果候选有限（同主题只有 2 个可用），宁可总时长 < {target_duration:.0f}s 也别让镜头重复堆叠。",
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

    parsed = _build_timeline_from_data(data, shots)
    if parsed is None:
        return None, data.get("narrative_concept", "")
    timeline, concept = parsed

    # 后处理 1：把 closing 角色挪到末尾
    timeline = _move_closing_to_end(timeline)

    # 后处理 2：硬性约束 —— 每主题最多 2 段（保 LLM 没遵守也防止堆叠）
    timeline = _cap_per_theme(timeline, max_per_theme=2)

    # 后处理 3：偏离目标超过 5s 时让 LLM 重做一次（带反馈）
    if abs(timeline.total_duration - target_duration) > 5:
        retried = _retry_with_feedback(
            client, model, shots, target_duration, timeline.total_duration
        )
        if retried is not None:
            timeline, concept = retried
            timeline = _move_closing_to_end(timeline)
            timeline = _cap_per_theme(timeline, max_per_theme=2)

    # 后处理 3：还差几秒就拉长已有 clip（不加新镜头，避免破坏 LLM 选的叙事）
    if timeline.total_duration < target_duration - 1.0:
        _stretch_clips_to_fill(timeline, target_duration)

    return timeline, concept


def _move_closing_to_end(timeline: Timeline) -> Timeline:
    closing = [c for c in timeline.clips if c.theme == "closing"]
    other = [c for c in timeline.clips if c.theme != "closing"]
    timeline.clips = other + closing
    return timeline


def _cap_per_theme(timeline: Timeline, max_per_theme: int = 2) -> Timeline:
    """硬性约束：每主题最多 max_per_theme 段。同主题超额时，按画质留最高的几个。"""
    counts: dict[str, int] = {}
    # 给同主题镜头按画质排序，留前 max_per_theme 个
    by_theme: dict[str, list[TimelineClip]] = {}
    for c in timeline.clips:
        by_theme.setdefault(c.theme, []).append(c)
    keep_set: set[int] = set()
    for theme, clips in by_theme.items():
        clips_sorted = sorted(clips, key=lambda c: -c.shot.quality_score)
        for c in clips_sorted[:max_per_theme]:
            keep_set.add(id(c))
    timeline.clips = [c for c in timeline.clips if id(c) in keep_set]
    return timeline


def _stretch_clips_to_fill(timeline: Timeline, target_duration: float) -> None:
    """优先拉长非 closing 的中段，避免破坏节奏。"""
    gap = target_duration - timeline.total_duration
    candidates = [c for c in timeline.clips if c.theme != "closing"]
    candidates.sort(key=lambda c: -(c.shot.duration - c.duration))
    for clip in candidates:
        if gap < 0.3:
            break
        extra = min(
            clip.shot.duration - clip.duration,
            MAX_CLIP_SECONDS - clip.duration,
            gap,
        )
        if extra <= 0:
            continue
        clip.duration += extra
        gap -= extra


def _retry_with_feedback(
    client: OpenAI,
    model: str,
    shots: list[Shot],
    target_duration: float,
    actual_duration: float,
) -> tuple[Timeline, str] | None:
    """LLM 第一次给的总时长偏离目标 > 5s，带反馈让它重做一次。"""
    direction = "太短" if actual_duration < target_duration else "太长"
    feedback = (
        f"\n\n⚠️ 你上一次的脚本总时长 {actual_duration:.1f}s，{direction}（目标 {target_duration:.0f}s）。"
        f"请重做：**这次必须凑齐 {target_duration:.0f}s** 且严格遵循「相邻不同主题」。"
        f"如素材有限，可同主题用不同视角的多段，但中间必须夹其他主题。"
    )
    prompt = _make_user_prompt(shots, target_duration) + feedback
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.5,
        )
        text = resp.choices[0].message.content or "{}"
        data = json.loads(text)
    except Exception as e:
        logger.warning("LLM 重试失败: %s", e)
        return None

    return _build_timeline_from_data(data, shots)


def _build_timeline_from_data(
    data: dict, shots: list[Shot]
) -> tuple[Timeline, str] | None:
    """复用 LLM 输出 → Timeline 的解析逻辑（避免代码重复）。"""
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
        src_key = str(shot.source_path)
        used_count = used_sources.get(src_key, 0)
        if used_count >= 2:
            continue
        if used_count == 1 and shot.duration <= SAME_SOURCE_DURATION_FOR_REUSE:
            continue
        use_sec = max(MIN_CLIP_SECONDS, min(MAX_CLIP_SECONDS, min(use_sec, shot.duration)))
        sub_start = 0.0
        if used_count == 1 and shot.duration > SAME_SOURCE_DURATION_FOR_REUSE:
            sub_start = max(0.0, (shot.duration - use_sec) * 0.6)
        used_sources[src_key] = used_count + 1
        clip = TimelineClip(shot=shot, duration=use_sec, sub_start=sub_start, theme=role)
        setattr(clip, "why", why)
        timeline.clips.append(clip)

    if not timeline.clips:
        return None
    return timeline, concept
