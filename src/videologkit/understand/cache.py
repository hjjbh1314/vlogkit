"""标注结果缓存：按文件路径 + 起止时间 + provider 名做 key，避免重复调 API。"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from videologkit.config import Config
from videologkit.types import Shot


def _cache_key(shot: Shot, provider: str) -> str:
    raw = f"{shot.source_path.resolve()}|{shot.start:.3f}|{shot.end:.3f}|{provider}"
    return hashlib.sha1(raw.encode()).hexdigest()[:16]


def _cache_path() -> Path:
    return Config.cache_dir() / "annotations.json"


def load_all() -> dict[str, dict[str, Any]]:
    p = _cache_path()
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text())
    except Exception:
        return {}


def save_all(data: dict[str, dict[str, Any]]) -> None:
    _cache_path().write_text(json.dumps(data, ensure_ascii=False, indent=2))


def get(shot: Shot, provider: str) -> dict[str, Any] | None:
    return load_all().get(_cache_key(shot, provider))


def put(shot: Shot, provider: str, payload: dict[str, Any]) -> None:
    data = load_all()
    data[_cache_key(shot, provider)] = payload
    save_all(data)
