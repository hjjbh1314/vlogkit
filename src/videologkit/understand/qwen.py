"""通义 Qwen3-VL（阿里云百炼）通过 OpenAI 兼容接口调用。"""
from __future__ import annotations

import base64
import json
import logging
from typing import Any

import cv2
from openai import OpenAI

from videologkit.config import Config
from videologkit.types import Shot

from .base import VisualProvider

logger = logging.getLogger(__name__)

QWEN_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
QWEN_MODEL = "qwen3-vl-plus"

SYSTEM_PROMPT = "你是专业的视频剪辑助手。请严格按要求返回 JSON，不要任何额外说明文字。"

USER_PROMPT = """以下是同一段 Vlog 镜头的若干帧画面。请综合这些帧判断这段镜头的内容，并归类。

请严格按下列 JSON 结构返回（值用中文）：
{
  "scene": "20 字以内的场景短描述",
  "objects": ["主要物体或主体，3-6 个"],
  "place": "地点/景点名（不确定填空字符串）",
  "vibe": "氛围词，如 热闹/烟火气/治愈/震撼，多个用顿号",
  "theme": "opening | exploration | food | fun | closing | other 中的一个",
  "theme_confidence": 0.0 到 1.0 的小数
}

theme 判断标准：
- opening: 地标、城市天际线、远景全景（适合做开场）
- exploration: 街景、景点游览、交通工具、人文场景（主体内容）
- food: 美食特写、摊位、烹饪过程、餐厅
- fun: 萌物、宠物、趣味意外、惊喜瞬间
- closing: 黄昏、夜景、安静的收尾画面
- other: 其他不好分类的"""


def _sample_frames(shot: Shot, n: int = 8, max_side: int = 640) -> list[Any]:
    """在镜头时间区间内均匀抽 n 帧，并下采样到 max_side。"""
    cap = cv2.VideoCapture(str(shot.source_path))
    frames = []
    if shot.duration <= 0 or n <= 0:
        cap.release()
        return frames
    if n == 1:
        times = [shot.start + shot.duration / 2]
    else:
        times = [shot.start + shot.duration * i / (n - 1) for i in range(n)]
    for t in times:
        cap.set(cv2.CAP_PROP_POS_MSEC, max(0, t) * 1000)
        ok, frame = cap.read()
        if not ok or frame is None:
            continue
        h, w = frame.shape[:2]
        if max(h, w) > max_side:
            scale = max_side / max(h, w)
            frame = cv2.resize(frame, (int(w * scale), int(h * scale)))
        frames.append(frame)
    cap.release()
    return frames


def _frame_to_data_url(frame: Any, jpeg_quality: int = 75) -> str:
    ok, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, jpeg_quality])
    if not ok:
        raise RuntimeError("帧编码 JPEG 失败")
    b64 = base64.b64encode(buf.tobytes()).decode()
    return f"data:image/jpeg;base64,{b64}"


class QwenVLProvider(VisualProvider):
    name = "qwen"

    def __init__(self, model: str = QWEN_MODEL) -> None:
        if not Config.DASHSCOPE_API_KEY:
            raise RuntimeError(
                "未配置 DASHSCOPE_API_KEY。请在 .env 中填入阿里云百炼 API key。"
            )
        self.model = model
        self.client = OpenAI(
            api_key=Config.DASHSCOPE_API_KEY,
            base_url=QWEN_BASE_URL,
        )

    def annotate(self, shot: Shot, n_frames: int = 8) -> dict[str, Any]:
        frames = _sample_frames(shot, n=n_frames)
        if not frames:
            logger.warning("镜头无可用帧: %s", shot)
            return {}

        image_parts = [
            {"type": "image_url", "image_url": {"url": _frame_to_data_url(f)}}
            for f in frames
        ]
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": image_parts + [{"type": "text", "text": USER_PROMPT}],
            },
        ]

        try:
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                response_format={"type": "json_object"},
                temperature=0.1,
            )
            text = resp.choices[0].message.content or "{}"
            data = json.loads(text)
            return data
        except json.JSONDecodeError as e:
            logger.warning("Qwen 返回非 JSON: %s | err=%s", text[:120], e)
            return {}
        except Exception as e:
            logger.warning("Qwen 调用失败: %s", e)
            return {}
