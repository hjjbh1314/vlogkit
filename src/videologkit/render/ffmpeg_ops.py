"""ffmpeg 命令封装：切片、统一规格、拼接、合 BGM、加淡入淡出。"""
from __future__ import annotations

import subprocess
from pathlib import Path

# 输出统一规格
OUT_W = 1280
OUT_H = 720
OUT_FPS = 30


def _run(cmd: list[str]) -> None:
    """执行 ffmpeg 命令，输出失败则抛 RuntimeError。"""
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(
            f"ffmpeg 失败: {' '.join(cmd[:6])}...\nstderr: {result.stderr[-500:]}"
        )


def cut_clip(
    source: Path,
    start: float,
    duration: float,
    out_path: Path,
    silent: bool = True,
    width: int = OUT_W,
    height: int = OUT_H,
    fps: int = OUT_FPS,
    crf: int = 20,
) -> Path:
    """从源视频切出一段，统一到 1280x720/30fps/yuv420p。

    silent=True 去掉音频（用于无 BGM 的中间产物或抖音版）。
    """
    out_path.parent.mkdir(parents=True, exist_ok=True)
    vf = (
        f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,"
        f"fps={fps},setsar=1"
    )
    cmd = [
        "ffmpeg",
        "-ss", f"{start:.3f}",
        "-i", str(source),
        "-t", f"{duration:.3f}",
        "-vf", vf,
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", str(crf),
        "-pix_fmt", "yuv420p",
    ]
    if silent:
        cmd.append("-an")
    cmd.extend(["-y", str(out_path), "-loglevel", "error"])
    _run(cmd)
    return out_path


def concat_clips(clip_paths: list[Path], out_path: Path) -> Path:
    """用 concat demuxer 拼接（前提：clip 规格一致）。"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    list_file = out_path.parent / f".{out_path.stem}_list.txt"
    list_file.write_text(
        "\n".join(f"file '{p.resolve()}'" for p in clip_paths) + "\n"
    )
    cmd = [
        "ffmpeg",
        "-f", "concat",
        "-safe", "0",
        "-i", str(list_file),
        "-c", "copy",
        "-y", str(out_path),
        "-loglevel", "error",
    ]
    try:
        _run(cmd)
    finally:
        list_file.unlink(missing_ok=True)
    return out_path


def mix_with_bgm(
    silent_video: Path,
    bgm: Path,
    duration: float,
    out_path: Path,
    fade_in: float = 0.5,
    fade_out: float = 1.5,
    bgm_volume: float = 0.9,
) -> Path:
    """给静音视频加 BGM，加首尾淡入淡出。"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fade_out_start = max(0.0, duration - fade_out)
    audio_filter = (
        f"[1:a]atrim=0:{duration:.3f},asetpts=PTS-STARTPTS,"
        f"afade=t=in:st=0:d={fade_in},"
        f"afade=t=out:st={fade_out_start:.3f}:d={fade_out},"
        f"volume={bgm_volume}[a]"
    )
    video_filter = (
        f"[0:v]fade=t=in:st=0:d={fade_in},"
        f"fade=t=out:st={fade_out_start:.3f}:d={fade_out}[v]"
    )
    cmd = [
        "ffmpeg",
        "-i", str(silent_video),
        "-i", str(bgm),
        "-filter_complex", f"{video_filter};{audio_filter}",
        "-map", "[v]",
        "-map", "[a]",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "+faststart",
        "-shortest",
        "-y", str(out_path),
        "-loglevel", "error",
    ]
    _run(cmd)
    return out_path


def add_video_fades(silent_video: Path, duration: float, out_path: Path,
                    fade_in: float = 0.5, fade_out: float = 1.0) -> Path:
    """给静音视频加首尾淡入淡出（用于抖音版）。"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fade_out_start = max(0.0, duration - fade_out)
    cmd = [
        "ffmpeg",
        "-i", str(silent_video),
        "-vf", f"fade=t=in:st=0:d={fade_in},fade=t=out:st={fade_out_start:.3f}:d={fade_out}",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-an",
        "-movflags", "+faststart",
        "-y", str(out_path),
        "-loglevel", "error",
    ]
    _run(cmd)
    return out_path
