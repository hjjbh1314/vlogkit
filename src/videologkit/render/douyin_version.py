"""抖音版渲染：静音 mp4 + cuts.json + 使用说明 txt。

设计动机：抖音平台对外来 BGM 有版权识别+限流；而抖音 App 内贴热门 BGM 反
而能吃到推荐流量。所以抖音版只输出"静音的卡点视频"，让用户在抖音 App
内贴 BGM —— cuts.json 帮用户精确把节奏对到 BGM 的 beat 上。
"""
from __future__ import annotations

import json
from pathlib import Path

from videologkit.config import Config
from videologkit.types import Timeline

from . import ffmpeg_ops as ff


def render_douyin(
    timeline: Timeline,
    out_path: Path,
    bgm_bpm: float | None = None,
) -> tuple[Path, Path, Path]:
    """渲染抖音版。返回 (mp4, cuts.json, 使用说明.txt) 路径。"""
    tmp = Config.temp_dir() / f"douyin_{out_path.stem}"
    tmp.mkdir(parents=True, exist_ok=True)

    clip_paths: list[Path] = []
    cut_times: list[float] = [0.0]
    cursor = 0.0
    for i, clip in enumerate(timeline.clips):
        clip_out = tmp / f"clip_{i:03d}.mp4"
        ff.cut_clip(
            source=clip.shot.source_path,
            start=clip.src_start,
            duration=clip.duration,
            out_path=clip_out,
            silent=True,
        )
        clip_paths.append(clip_out)
        cursor += clip.duration
        cut_times.append(cursor)

    if not clip_paths:
        raise RuntimeError("时间线为空，无法渲染")

    joined = tmp / "joined.mp4"
    ff.concat_clips(clip_paths, joined)
    ff.add_video_fades(joined, duration=timeline.total_duration, out_path=out_path)

    # cuts.json
    cuts_json_path = out_path.with_name(out_path.stem + "_cuts.json")
    cuts_json_path.write_text(
        json.dumps(
            {
                "total_duration": round(timeline.total_duration, 3),
                "cut_times": [round(t, 3) for t in cut_times],
                "clip_count": len(timeline.clips),
                "expected_bpm": bgm_bpm,
                "clips": [
                    {
                        "index": i,
                        "start": round(sum(c.duration for c in timeline.clips[:i]), 3),
                        "duration": round(c.duration, 3),
                        "theme": c.theme,
                        "scene": c.shot.scene,
                    }
                    for i, c in enumerate(timeline.clips)
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
    )

    # 使用说明
    readme_path = out_path.with_name(out_path.stem + "_使用说明.txt")
    readme_path.write_text(_build_readme(timeline, bgm_bpm))

    return out_path, cuts_json_path, readme_path


def _build_readme(timeline: Timeline, bgm_bpm: float | None) -> str:
    lines = [
        "===== 抖音版使用说明 =====",
        "",
        "1. 把这个 mp4 上传到抖音 App",
        "2. 抖音里点【选择音乐】→ 用任意一首热门 BGM（推荐选你想要的爆款）",
        "3. 调整 BGM 起点，让节奏对齐下面这些时间点（视频画面切换时刻）：",
        "",
        "   切点时间（秒）：",
    ]
    cursor = 0.0
    for i, c in enumerate(timeline.clips):
        next_cursor = cursor + c.duration
        lines.append(
            f"   {next_cursor:6.2f}s  ← 第{i+1}段{c.theme} 结束 "
            f"({c.shot.scene or '镜头'})"
        )
        cursor = next_cursor
    lines += [
        "",
        f"4. 总时长：{timeline.total_duration:.2f} 秒",
    ]
    if bgm_bpm:
        lines.append(f"5. 卡点节奏来自 BPM ≈ {bgm_bpm:.0f} 的 BGM。")
        lines.append("   抖音里选 BPM 接近的爆款会最贴。")
    lines += [
        "",
        "为什么不直接合 BGM？因为抖音对外来 BGM 有版权识别+限流，",
        "用 App 内置 BGM 才能吃到算法推荐流量。",
    ]
    return "\n".join(lines)
