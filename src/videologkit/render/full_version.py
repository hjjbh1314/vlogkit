"""完整版渲染：切片 → 拼接 → 合 BGM → 淡入淡出。"""
from __future__ import annotations

from pathlib import Path

from videologkit.config import Config
from videologkit.types import Timeline

from . import ffmpeg_ops as ff


def render_full(
    timeline: Timeline,
    bgm_path: Path,
    out_path: Path,
) -> Path:
    """从 timeline 渲染完整版（带 BGM）到 out_path。"""
    tmp = Config.temp_dir() / f"full_{out_path.stem}"
    tmp.mkdir(parents=True, exist_ok=True)

    clip_paths: list[Path] = []
    for i, clip in enumerate(timeline.clips):
        clip_out = tmp / f"clip_{i:03d}.mp4"
        ff.cut_clip(
            source=clip.shot.source_path,
            start=clip.src_start,
            duration=clip.duration,
            out_path=clip_out,
            silent=True,
        )
        clip_paths.append(clip_out)

    if not clip_paths:
        raise RuntimeError("时间线为空，无法渲染")

    joined = tmp / "joined.mp4"
    ff.concat_clips(clip_paths, joined)
    ff.mix_with_bgm(
        silent_video=joined,
        bgm=bgm_path,
        duration=timeline.total_duration,
        out_path=out_path,
    )
    return out_path
