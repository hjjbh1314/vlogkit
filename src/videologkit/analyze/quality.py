"""画质指标：清晰度（拉普拉斯方差）/ 曝光 / 稳定性（光流幅度）。"""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np


def sample_frames(
    video_path: Path, start: float, end: float, n: int = 3
) -> list[np.ndarray]:
    """在 [start, end] 内均匀抽 n 帧。返回 BGR ndarray 列表。"""
    cap = cv2.VideoCapture(str(video_path))
    frames = []
    if end <= start or n <= 0:
        cap.release()
        return frames
    times = [start + (end - start) * (i + 1) / (n + 1) for i in range(n)]
    for t in times:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, frame = cap.read()
        if ok and frame is not None:
            frames.append(frame)
    cap.release()
    return frames


def blur_score(frame: np.ndarray) -> float:
    """拉普拉斯方差归一化到 0-1。经验：>200 = 清晰，<30 = 糊。"""
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    return min(1.0, var / 200.0)


def exposure_score(frame: np.ndarray) -> float:
    """惩罚过曝/欠曝。最佳灰度均值在 90-170 之间。"""
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    mean = float(gray.mean())
    if 90 <= mean <= 170:
        return 1.0
    if mean < 90:
        return max(0.0, mean / 90.0)
    return max(0.0, 1.0 - (mean - 170) / 85.0)


def stability_score(frames: list[np.ndarray]) -> float:
    """连续帧之间的光流幅度，越小越稳。<1 稳定，>5 抖动。"""
    if len(frames) < 2:
        return 1.0
    flows = []
    for i in range(len(frames) - 1):
        g1 = cv2.cvtColor(frames[i], cv2.COLOR_BGR2GRAY)
        g2 = cv2.cvtColor(frames[i + 1], cv2.COLOR_BGR2GRAY)
        # 降采样加速
        g1 = cv2.resize(g1, (160, 90))
        g2 = cv2.resize(g2, (160, 90))
        flow = cv2.calcOpticalFlowFarneback(
            g1, g2, None, 0.5, 3, 15, 3, 5, 1.2, 0
        )
        mag = float(np.sqrt(flow[..., 0] ** 2 + flow[..., 1] ** 2).mean())
        flows.append(mag)
    avg = float(np.mean(flows))
    return max(0.0, min(1.0, 1.0 - avg / 8.0))
