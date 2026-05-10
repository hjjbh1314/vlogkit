"""叙事弧模板：决定一支 Vlog 不同主题各占多少时间。"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ThemeBudget:
    theme: str
    ratio: float


# 默认游记 Vlog 模板
TRAVEL_VLOG_TEMPLATE: list[ThemeBudget] = [
    ThemeBudget("opening", 0.10),       # 开场
    ThemeBudget("exploration", 0.30),   # 探索
    ThemeBudget("food", 0.30),          # 美食
    ThemeBudget("fun", 0.10),           # 趣味
    ThemeBudget("closing", 0.20),       # 收尾
]

THEME_ORDER: list[str] = [b.theme for b in TRAVEL_VLOG_TEMPLATE]
