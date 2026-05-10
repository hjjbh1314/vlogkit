"""视觉理解 Provider 抽象。"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from videologkit.types import Shot


class VisualProvider(ABC):
    """统一接口：给一个 Shot 打语义标签。"""

    name: str = "base"

    @abstractmethod
    def annotate(self, shot: Shot, n_frames: int = 8) -> dict[str, Any]:
        """返回字段：scene / objects / place / vibe / theme / theme_confidence。

        网络/解析失败时返回 {} 而非抛异常，让 pipeline 优雅降级。
        """


def get_provider(name: str = "qwen") -> VisualProvider:
    """根据名称获取 Provider 实例。"""
    if name == "qwen":
        from .qwen import QwenVLProvider

        return QwenVLProvider()
    if name == "doubao":
        raise NotImplementedError("豆包 provider 将在 v0.2 加入")
    if name == "local":
        raise NotImplementedError("本地 MiniCPM-V 将在 v0.2 加入")
    raise ValueError(f"未知 provider: {name}")
