"""PySceneDetect 包装：把一段长视频切成若干"原子镜头"。"""
from __future__ import annotations

from pathlib import Path

from scenedetect import ContentDetector, detect

from .probe import probe


def detect_shots(
    video_path: Path,
    min_shot_seconds: float = 1.0,
    threshold: float = 27.0,
) -> list[tuple[float, float]]:
    """返回 [(start_s, end_s), ...]。无内部切镜则返回单段（整段视频）。

    threshold 越低越敏感（默认 27 适合一般 vlog）。
    min_shot_seconds 过滤过短片段（运镜抖动易误判）。
    """
    meta = probe(video_path)
    min_frames = max(1, int(min_shot_seconds * meta.fps))
    detector = ContentDetector(threshold=threshold, min_scene_len=min_frames)
    scenes = detect(str(video_path), detector)
    if not scenes:
        return [(0.0, meta.duration)]
    return [(s.get_seconds(), e.get_seconds()) for s, e in scenes]
