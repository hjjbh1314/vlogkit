"""BGM 目录：按分类列出可用曲目（MVP 每类一首，v0.2 扩到 30+）。

所有曲目均为 CC-BY 4.0（Kevin MacLeod / incompetech.com 等），
首次使用时按需下载到 ~/.vlogkit/bgm/。
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class BGMTrack:
    id: str
    title: str
    artist: str
    category: str
    url: str
    license: str
    attribution: str


# MVP 起步：每分类一首，跑通验证用
TRACKS: list[BGMTrack] = [
    BGMTrack(
        id="carefree",
        title="Carefree",
        artist="Kevin MacLeod",
        category="vlog",
        url="https://incompetech.com/music/royalty-free/mp3-royaltyfree/Carefree.mp3",
        license="CC-BY 4.0",
        attribution='Music: "Carefree" Kevin MacLeod (incompetech.com)',
    ),
    BGMTrack(
        id="cheery_monday",
        title="Cheery Monday",
        artist="Kevin MacLeod",
        category="foodie",
        url="https://incompetech.com/music/royalty-free/mp3-royaltyfree/Cheery%20Monday.mp3",
        license="CC-BY 4.0",
        attribution='Music: "Cheery Monday" Kevin MacLeod (incompetech.com)',
    ),
    BGMTrack(
        id="local_forecast",
        title="Local Forecast - Elevator",
        artist="Kevin MacLeod",
        category="citypop",
        url="https://incompetech.com/music/royalty-free/mp3-royaltyfree/Local%20Forecast%20-%20Elevator.mp3",
        license="CC-BY 4.0",
        attribution='Music: "Local Forecast - Elevator" Kevin MacLeod (incompetech.com)',
    ),
    BGMTrack(
        id="wallpaper",
        title="Wallpaper",
        artist="Kevin MacLeod",
        category="cinematic",
        url="https://incompetech.com/music/royalty-free/mp3-royaltyfree/Wallpaper.mp3",
        license="CC-BY 4.0",
        attribution='Music: "Wallpaper" Kevin MacLeod (incompetech.com)',
    ),
    BGMTrack(
        id="fluffing_a_duck",
        title="Fluffing a Duck",
        artist="Kevin MacLeod",
        category="fun",
        url="https://incompetech.com/music/royalty-free/mp3-royaltyfree/Fluffing%20a%20Duck.mp3",
        license="CC-BY 4.0",
        attribution='Music: "Fluffing a Duck" Kevin MacLeod (incompetech.com)',
    ),
]


CATEGORIES = sorted({t.category for t in TRACKS})


def pick(category: str) -> BGMTrack:
    """按分类挑一首。找不到就退到 vlog。"""
    for t in TRACKS:
        if t.category == category:
            return t
    return TRACKS[0]
