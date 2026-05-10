"""BGM 目录：22 首按主题分类的免版权曲目（CC-BY 4.0，Kevin MacLeod / incompetech.com）。

调用方式：
- catalog.pick("vlog") → 从该分类下随机挑一首（每次结果不同，避免单调）
- catalog.pick_deterministic("vlog") → 总是同一首（适合调试）

首次使用时自动下载到 ~/.videologkit/bgm/。
"""
from __future__ import annotations

import random
from dataclasses import dataclass


@dataclass(frozen=True)
class BGMTrack:
    id: str
    title: str
    artist: str
    category: str
    url: str
    bpm: int            # 估算值；运行时由 librosa 重测
    license: str
    attribution: str


def _km(title: str, slug: str, category: str, bpm: int) -> BGMTrack:
    """Kevin MacLeod 曲目快捷构造。"""
    safe = title.replace(" ", "%20")
    return BGMTrack(
        id=slug,
        title=title,
        artist="Kevin MacLeod",
        category=category,
        url=f"https://incompetech.com/music/royalty-free/mp3-royaltyfree/{safe}.mp3",
        bpm=bpm,
        license="CC-BY 4.0",
        attribution=f'Music: "{title}" Kevin MacLeod (incompetech.com) — CC BY 4.0',
    )


TRACKS: list[BGMTrack] = [
    # vlog（轻快口哨/钢琴/民谣）
    _km("Carefree", "carefree", "vlog", 95),
    _km("Wholesome", "wholesome", "vlog", 115),
    _km("Daily Beetle", "daily_beetle", "vlog", 120),

    # cinematic（电影感/壮阔）
    _km("Wallpaper", "wallpaper", "cinematic", 85),
    _km("The Builder", "the_builder", "cinematic", 125),
    _km("Inspired", "inspired", "cinematic", 120),

    # foodie（活泼/烟火气）
    _km("Cheery Monday", "cheery_monday", "foodie", 140),
    _km("Sneaky Snitch", "sneaky_snitch", "foodie", 110),
    _km("Bushwick Tarantella", "bushwick_tarantella", "foodie", 155),

    # citypop（City/慵懒/Lo-fi）
    _km("Local Forecast - Elevator", "local_forecast", "citypop", 110),
    _km("Funkorama", "funkorama", "citypop", 110),

    # fun（古怪/欢快）
    _km("Fluffing a Duck", "fluffing_a_duck", "fun", 145),
    _km("Monkeys Spinning Monkeys", "monkeys_spinning_monkeys", "fun", 110),
    _km("Pixelland", "pixelland", "fun", 120),

    # chinese（东方/古风韵味）
    _km("Asian Drums", "asian_drums", "chinese", 110),
    _km("Long Note Three", "long_note_three", "chinese", 80),

    # healing（治愈/留白）
    _km("Easy Lemon", "easy_lemon", "healing", 120),
    _km("Floating Cities", "floating_cities", "healing", 70),
    _km("Heartwarming", "heartwarming", "healing", 80),

    # dynamic（动感/卡点）
    _km("Faceoff", "faceoff", "dynamic", 135),
    _km("Reformat", "reformat", "dynamic", 140),
    _km("Lobby Time", "lobby_time", "dynamic", 135),
]


CATEGORIES: list[str] = sorted({t.category for t in TRACKS})


def pick(category: str, *, seed: int | None = None) -> BGMTrack:
    """从指定分类随机挑一首。找不到分类则退到 vlog。"""
    pool = [t for t in TRACKS if t.category == category]
    if not pool:
        pool = [t for t in TRACKS if t.category == "vlog"]
    rng = random.Random(seed) if seed is not None else random
    return rng.choice(pool)


def pick_deterministic(category: str) -> BGMTrack:
    """总是返回该分类下第一首，便于调试与单测。"""
    pool = [t for t in TRACKS if t.category == category]
    return pool[0] if pool else TRACKS[0]


def by_id(track_id: str) -> BGMTrack | None:
    return next((t for t in TRACKS if t.id == track_id), None)
