"""人脸检测：用 OpenCV 自带的 Haar Cascade（零依赖、零下载、CPU 就能跑）。

只用于二值判断"该镜头是否含人脸"以做隐私过滤，所以 Haar 的准确度足够。
"""
from __future__ import annotations

from typing import Any

import cv2
import numpy as np

_classifier: Any = None


def _get_classifier() -> Any:
    global _classifier
    if _classifier is None:
        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        _classifier = cv2.CascadeClassifier(cascade_path)
        if _classifier.empty():
            raise RuntimeError(f"无法加载人脸级联分类器: {cascade_path}")
    return _classifier


def has_face(
    frames: list[np.ndarray],
    min_size_ratio: float = 0.10,
    require_in_n_frames: int = 2,
) -> bool:
    """检测"明显有人脸"的镜头（用于隐私过滤）。

    min_size_ratio：人脸最小占帧短边的比例。0.10 = 至少 10%（自拍/近景才会触发，
    人群远景小脸不会误判）。
    require_in_n_frames：至少 N 帧检测到人脸才算（避免单帧抖动误判）。默认 2，
    传 1 则任一帧检出即触发。
    """
    classifier = _get_classifier()
    hits = 0
    for frame in frames:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape
        min_side = max(40, int(min(h, w) * min_size_ratio))
        faces = classifier.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=8,        # 更严格，减少误判
            minSize=(min_side, min_side),
        )
        if len(faces) > 0:
            hits += 1
            if hits >= require_in_n_frames:
                return True
    return False
