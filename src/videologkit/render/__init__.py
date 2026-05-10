"""第五阶段：渲染输出（双版本）。"""
from .douyin_version import render_douyin
from .full_version import render_full

__all__ = ["render_full", "render_douyin"]
