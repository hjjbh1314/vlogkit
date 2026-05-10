"""第一阶段：理解素材本身（不调任何 LLM）。"""
from __future__ import annotations

from pathlib import Path

from rich.console import Console
from rich.progress import track

from videologkit.types import Shot, VideoMeta

from .faces import has_face
from .probe import list_videos, probe
from .quality import blur_score, exposure_score, sample_frames, stability_score
from .scenes import detect_shots

console = Console()


def _merge_adjacent_same_source(scenes: list[tuple[float, float]],
                                gap_tolerance: float = 0.15) -> list[tuple[float, float]]:
    """合并 PySceneDetect 在同一视频里产生的相邻片段。

    场景：4.6s 视频被切成 (0, 2.3) + (2.3, 4.6) — 实际是同一连续画面，
    切镜阈值过敏感造成。这里把 |end_i - start_{i+1}| <= gap_tolerance 的合回。
    """
    if not scenes:
        return scenes
    scenes = sorted(scenes, key=lambda s: s[0])
    merged = [scenes[0]]
    for start, end in scenes[1:]:
        prev_start, prev_end = merged[-1]
        if start - prev_end <= gap_tolerance:
            merged[-1] = (prev_start, max(prev_end, end))
        else:
            merged.append((start, end))
    return merged


def analyze_directory(
    directory: Path,
    filter_faces: bool = True,
    min_shot_seconds: float = 1.0,
    sample_frames_per_shot: int = 3,
) -> tuple[list[Shot], list[VideoMeta]]:
    """全流程分析一个素材目录。返回 (镜头列表, 视频文件元数据列表)。"""
    videos = list_videos(directory)
    if not videos:
        raise SystemExit(f"目录 {directory} 中未找到视频文件")

    console.print(f"找到 [cyan]{len(videos)}[/] 个视频，开始分析...")

    metas: list[VideoMeta] = []
    all_shots: list[Shot] = []

    for video_path in track(videos, description="切镜+评分"):
        meta = probe(video_path)
        metas.append(meta)
        scenes = detect_shots(video_path, min_shot_seconds=min_shot_seconds)
        scenes = _merge_adjacent_same_source(scenes)
        for start, end in scenes:
            duration = end - start
            if duration < min_shot_seconds:
                continue
            frames = sample_frames(video_path, start, end, n=sample_frames_per_shot)
            if not frames:
                continue
            shot = Shot(
                source_path=video_path,
                start=start,
                end=end,
                blur=sum(blur_score(f) for f in frames) / len(frames),
                exposure=sum(exposure_score(f) for f in frames) / len(frames),
                stability=stability_score(frames),
                face=has_face(frames),
            )
            all_shots.append(shot)

    if filter_faces:
        before = len(all_shots)
        all_shots = [s for s in all_shots if not s.face]
        if before > len(all_shots):
            console.print(
                f"已过滤 [yellow]{before - len(all_shots)}[/] 个含人脸镜头"
            )

    console.print(f"分析完成：共 [bold green]{len(all_shots)}[/] 个可用镜头")
    return all_shots, metas


__all__ = ["analyze_directory"]
