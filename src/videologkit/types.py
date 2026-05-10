"""核心数据类型：VideoMeta、Shot、Timeline。"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class VideoMeta:
    path: Path
    duration: float
    width: int
    height: int
    fps: float


@dataclass
class Shot:
    """一个原子镜头：某个视频文件中无内部切镜的一段。"""

    source_path: Path
    start: float          # 在源视频中的起点（秒）
    end: float            # 在源视频中的终点（秒）

    # 画质评估
    blur: float = 0.0          # 0-1，越大越清晰
    exposure: float = 0.0      # 0-1，越大越正常
    stability: float = 0.0     # 0-1，越大越稳定
    face: bool = False         # 是否含人脸

    # 视觉理解（Day 2 填）
    scene: str | None = None
    objects: list[str] = field(default_factory=list)
    place: str | None = None
    vibe: str | None = None
    theme: str | None = None       # 归类：opening/exploration/food/fun/closing
    theme_confidence: float = 0.0  # 主题置信度 0-1

    @property
    def duration(self) -> float:
        return self.end - self.start

    @property
    def quality_score(self) -> float:
        """画质综合分：清晰 + 曝光 + 稳定。"""
        return 0.5 * self.blur + 0.3 * self.exposure + 0.2 * self.stability

    def __repr__(self) -> str:
        return (
            f"Shot({self.source_path.name}@{self.start:.1f}-{self.end:.1f}s, "
            f"q={self.quality_score:.2f}, face={self.face}, theme={self.theme})"
        )


@dataclass
class TimelineClip:
    """成片时间线上的一段。引用一个 Shot 的 [start, start+duration]。"""

    shot: Shot
    duration: float        # 实际使用时长（可能比 shot.duration 短）
    sub_start: float = 0.0 # 在 shot 内的起点偏移
    theme: str = ""

    @property
    def src_start(self) -> float:
        return self.shot.start + self.sub_start

    @property
    def src_end(self) -> float:
        return self.src_start + self.duration


@dataclass
class Timeline:
    clips: list[TimelineClip] = field(default_factory=list)

    @property
    def total_duration(self) -> float:
        return sum(c.duration for c in self.clips)
