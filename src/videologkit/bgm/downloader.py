"""BGM 按需下载到 ~/.videologkit/bgm/。"""
from __future__ import annotations

from pathlib import Path

import httpx
from rich.console import Console

from videologkit.config import Config

from .catalog import BGMTrack, pick

console = Console()


def _local_path(track: BGMTrack) -> Path:
    return Config.bgm_dir() / f"{track.id}.mp3"


def ensure_track(track: BGMTrack) -> Path:
    """若本地缺则下载。返回本地路径。"""
    p = _local_path(track)
    if p.exists() and p.stat().st_size > 1024:
        return p
    console.print(f"[dim]首次下载 BGM: {track.title} ({track.artist})[/]")
    with httpx.stream("GET", track.url, follow_redirects=True, timeout=60.0) as resp:
        resp.raise_for_status()
        with p.open("wb") as f:
            for chunk in resp.iter_bytes():
                f.write(chunk)
    return p


def get_bgm_for_category(category: str) -> tuple[Path, BGMTrack]:
    track = pick(category)
    path = ensure_track(track)
    return path, track
