"""配置加载：从环境变量 / .env 读取 API key、provider 默认值、缓存目录。"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


class Config:
    DASHSCOPE_API_KEY: str = os.getenv("DASHSCOPE_API_KEY", "")
    DOUBAO_API_KEY: str = os.getenv("DOUBAO_API_KEY", "")
    DOUBAO_BASE_URL: str = os.getenv(
        "DOUBAO_BASE_URL", "https://ark.cn-beijing.volces.com/api/v3"
    )
    PROVIDER: str = os.getenv("VLOGKIT_PROVIDER", "qwen")

    @classmethod
    def cache_dir(cls) -> Path:
        d = Path.home() / ".videologkit"
        d.mkdir(parents=True, exist_ok=True)
        return d

    @classmethod
    def bgm_dir(cls) -> Path:
        d = cls.cache_dir() / "bgm"
        d.mkdir(parents=True, exist_ok=True)
        return d

    @classmethod
    def temp_dir(cls) -> Path:
        d = cls.cache_dir() / "tmp"
        d.mkdir(parents=True, exist_ok=True)
        return d
