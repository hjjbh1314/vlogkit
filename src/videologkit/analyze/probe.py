"""ffprobe 包装：扫目录 + 读视频元数据。"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from videologkit.types import VideoMeta

VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi"}

# videologkit 自身输出文件的名字片段，避免再次扫到当成素材
_OUTPUT_MARKERS = ("_完整版", "_抖音版", "_v1", "_v2", "_v3", "videologkit_output")


def list_videos(directory: Path) -> list[Path]:
    """列出目录下的视频文件（自动跳过 videologkit 自己的输出和隐藏文件）。"""
    if not directory.exists():
        raise FileNotFoundError(f"目录不存在: {directory}")
    return sorted(
        p for p in directory.iterdir()
        if p.is_file()
        and p.suffix.lower() in VIDEO_EXTS
        and not p.name.startswith(".")
        and not any(m in p.stem for m in _OUTPUT_MARKERS)
    )


def probe(path: Path) -> VideoMeta:
    """ffprobe 抽取视频流元数据。"""
    cmd = [
        "ffprobe",
        "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate:format=duration",
        "-of", "json",
        str(path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    if not data.get("streams"):
        raise ValueError(f"无视频流: {path}")
    stream = data["streams"][0]
    fmt = data["format"]
    fps_num, fps_den = stream["r_frame_rate"].split("/")
    fps = float(fps_num) / float(fps_den) if float(fps_den) else 0.0
    return VideoMeta(
        path=path,
        duration=float(fmt["duration"]),
        width=int(stream["width"]),
        height=int(stream["height"]),
        fps=fps,
    )
