"""第二阶段：视觉理解 —— 给每个镜头打语义标签。"""
from __future__ import annotations

from rich.console import Console
from rich.progress import track

from videologkit.types import Shot

from . import cache as _cache
from .base import VisualProvider, get_provider

console = Console()


def annotate_shots(
    shots: list[Shot],
    provider_name: str = "qwen",
    n_frames: int = 8,
    use_cache: bool = True,
) -> list[Shot]:
    """对每个 shot 调用 Provider 打标，结果原地填到 shot 上。"""
    if not shots:
        return shots

    provider: VisualProvider = get_provider(provider_name)
    cache_hits = 0
    api_calls = 0

    for shot in track(shots, description=f"{provider_name} 视觉理解"):
        data = _cache.get(shot, provider_name) if use_cache else None
        if data is None:
            data = provider.annotate(shot, n_frames=n_frames)
            api_calls += 1
            if data and use_cache:
                _cache.put(shot, provider_name, data)
        else:
            cache_hits += 1

        # 把 LLM 返回字段填到 shot
        if data:
            shot.scene = data.get("scene") or shot.scene
            objs = data.get("objects")
            if isinstance(objs, list):
                shot.objects = [str(o) for o in objs]
            shot.place = data.get("place") or shot.place
            shot.vibe = data.get("vibe") or shot.vibe
            theme = data.get("theme")
            if theme in {"opening", "exploration", "food", "fun", "closing", "other"}:
                shot.theme = theme
            try:
                shot.theme_confidence = float(data.get("theme_confidence", 0.0))
            except (TypeError, ValueError):
                shot.theme_confidence = 0.0

    if cache_hits:
        console.print(f"[dim]缓存命中 {cache_hits} / API 调用 {api_calls}[/]")
    return shots


__all__ = ["annotate_shots", "VisualProvider", "get_provider"]
