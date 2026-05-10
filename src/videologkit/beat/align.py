"""把时间线上的切点对齐到 BGM 的节拍上。"""
from __future__ import annotations

import numpy as np

from videologkit.types import Timeline


def _nearest(beats: np.ndarray, target: float) -> float:
    if len(beats) == 0:
        return target
    idx = int(np.argmin(np.abs(beats - target)))
    return float(beats[idx])


def align_to_beats(
    timeline: Timeline,
    beat_times: np.ndarray,
    tolerance: float = 0.4,
    min_clip: float = 1.2,
    max_clip: float = 7.0,
) -> Timeline:
    """对每段调整其 duration，使切点尽量落在 beat 上。

    策略：
    - 累加每段终点 t = sum(prev) + clip.duration
    - 找最近 beat，差值 ≤ tolerance 就吸附；否则保留原 duration
    - 限制每段时长在 [min_clip, max_clip] 内
    """
    if beat_times is None or len(beat_times) == 0:
        return timeline

    cursor = 0.0
    for clip in timeline.clips:
        target_end = cursor + clip.duration
        snapped = _nearest(beat_times, target_end)
        if abs(snapped - target_end) <= tolerance:
            new_dur = snapped - cursor
            new_dur = max(min_clip, min(max_clip, new_dur))
            clip.duration = new_dur
        cursor += clip.duration
    return timeline
