"""BGM 库：按主题分类的免版权 BGM。"""
from .catalog import BGMTrack, CATEGORIES, TRACKS, by_id, pick, pick_deterministic
from .downloader import ensure_track, get_bgm_for_category

__all__ = [
    "BGMTrack",
    "CATEGORIES",
    "TRACKS",
    "by_id",
    "pick",
    "pick_deterministic",
    "ensure_track",
    "get_bgm_for_category",
]
