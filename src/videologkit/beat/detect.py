"""用 librosa 检测 BGM 节拍。"""
from __future__ import annotations

from pathlib import Path

import librosa
import numpy as np


def detect_beats(audio_path: Path) -> tuple[float, np.ndarray]:
    """加载音频并检测节拍。返回 (BPM, beat 时间数组（秒）)。"""
    y, sr = librosa.load(str(audio_path), sr=None, mono=True)
    tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr)
    beat_times = librosa.frames_to_time(beat_frames, sr=sr)
    bpm = float(np.atleast_1d(tempo)[0])
    return bpm, beat_times


def downbeats(beat_times: np.ndarray, every: int = 4) -> np.ndarray:
    """从 beat 序列中每隔 every 拍取一个作为"重拍"（适合长镜头切换）。"""
    return beat_times[::every]
