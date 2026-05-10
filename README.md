<div align="center">

# 🎬 videologkit

**让 AI 帮你剪 Vlog —— 国产模型优先，节拍卡点，抖音友好**

*AI-powered Vlog auto-editor for Mac. National-LLM-first. Beat-aligned. Douyin-friendly.*

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Made with Qwen](https://img.shields.io/badge/AI-Qwen3--VL-orange.svg)](https://bailian.console.aliyun.com)

![videologkit demo](docs/hero.png)

</div>

---

## 一句话介绍 / TL;DR

把一堆零散视频丢到 videologkit，**一行命令**出片：自动选片、按主题编排、卡点剪辑、双输出（抖音版 + 完整版）。

```bash
videologkit edit ~/视频/长沙游记 -d 60 --bgm vlog
```

**Drop a folder of clips into videologkit. One command produces a finished Vlog with story arc, beat-aligned cuts, and Douyin-friendly dual outputs.**

---

## ✨ 卖点

- 🇨🇳 **国产模型优先** —— 默认通义 Qwen3-VL（阿里云百炼），国内秒级响应、白菜价（剪一支 Vlog 约 ¥0.05–0.5）
- 🎭 **LLM 当导演** —— 不是"按模板填空"，而是 LLM 看完所有镜头后输出叙事脚本（开场→探索→美食→趣味→收尾）
- 🥁 **节拍卡点** —— 切点对齐 BGM beat（librosa 检测），自动出"卡点剪辑"质感
- 📱 **抖音友好** —— 双输出：静音卡点版（避免平台版权识别限流）+ 完整 BGM 版
- 🚫 **隐私过滤** —— 自动剔除含人脸的镜头（不想露脸默认开启）
- 🎵 **22 首免版权 BGM** —— 8 个分类（vlog/电影感/美食/City/古怪/国风/治愈/动感）随机选曲
- 🍎 **Mac 原生** —— Apple Silicon 跑得飞快

---

## 🎬 长沙游记 Demo

输入：`~/Documents/视频剪辑/`（14 段长沙游记原始素材，共 158 秒）

```bash
videologkit edit ~/Documents/视频剪辑 -d 60 --bgm vlog
```

LLM 自动生成的叙事脚本：

```
🌆 opening      (4.7s)  江景 + 城市天际线
🚂 exploration  (6.9s)  排队登小火车
🍢 food         (6.3s)  毛豆腐制作
🦜 fun          (6.8s)  玄凤鹦鹉
🚆 exploration  (6.9s)  树荫下小火车
🍳 food         (6.9s)  摊主夹肉饼
🌧 closing      (6.9s)  爱晚亭，雨中清幽
```

**叙事概念**（LLM 自己写的）：
> 一次在长沙的悠闲半日游：从江畔古韵出发，穿行于绿荫小火车与街头烟火气之间，最终回归湖亭静谧。

---

## 🚀 安装

依赖：macOS / Apple Silicon、Python 3.12、ffmpeg、[uv](https://github.com/astral-sh/uv)

```bash
brew install ffmpeg
brew install uv

git clone https://github.com/hjjbh1314/videologkit
cd videologkit
uv sync
cp .env.example .env
# 编辑 .env，填入 DASHSCOPE_API_KEY
```

API key 获取（5 分钟，免费送 100 万 tokens）：
1. 注册 [阿里云](https://www.aliyun.com)
2. 开通 [百炼平台](https://bailian.console.aliyun.com)
3. 模型广场 → 开通 `qwen3-vl-plus`（免费）
4. API-KEY 页面 → 创建 key（`sk-` 开头）

---

## 🎯 用法

```bash
# 最简单：从素材目录出片
videologkit edit ~/视频/长沙游记

# 指定时长 + BGM 风格
videologkit edit ~/视频/长沙游记 -d 45 --bgm chinese

# 用自己的 BGM
videologkit edit ~/视频/长沙游记 --bgm-file ~/Music/我的BGM.mp3

# 不过滤人脸（默认会过滤含人脸镜头保护隐私）
videologkit edit ~/视频/长沙游记 --no-face-filter

# 只要抖音版（静音 + 节奏标记）
videologkit edit ~/视频/长沙游记 --douyin-only

# 列出 BGM 曲库
videologkit bgm
videologkit bgm -c chinese
```

输出（写到 `./output/` 默认）：

```
<目录名>_完整版.mp4         60s 左右，带 BGM 和卡点
<目录名>_抖音版.mp4         静音版，配 cuts.json 节奏对齐
<目录名>_抖音版_cuts.json   每个切点的精确时间戳
<目录名>_抖音版_使用说明.txt 上传抖音后如何贴爆款 BGM 的指引
```

---

## 🧠 工作原理（5 阶段 Pipeline）

```
分析 → 理解 → 规划 → 卡点 → 渲染
```

| 阶段 | 模块 | 干什么 |
|---|---|---|
| 1. 分析 | `analyze/` | ffprobe 元数据 / PySceneDetect 切镜 / OpenCV 评估画质和稳定性 / Haar 人脸过滤 |
| 2. 理解 | `understand/` | 通义 Qwen3-VL Plus 给每个镜头打标（场景/主题/vibe），结果缓存避免重复计费 |
| 3. 规划 | `plan/` | LLM 全局导演（Qwen3-Max）输出叙事脚本：哪些镜头、什么顺序、各多长、为什么 |
| 4. 卡点 | `beat/` | librosa 检测 BGM beat，把切点对齐到拍子上 |
| 5. 渲染 | `render/` | ffmpeg 切片→统一规格→拼接→合 BGM→淡入淡出，输出双版本 |

---

## 🎵 BGM 曲库（22 首 / 8 分类）

全部为 [Kevin MacLeod](https://incompetech.com) 的 CC BY 4.0 免版权曲目，首次使用按需下载到 `~/.videologkit/bgm/`。

| 分类 | 曲目 |
|---|---|
| `vlog` | Carefree / Wholesome / Daily Beetle |
| `cinematic` | Wallpaper / The Builder / Inspired |
| `foodie` | Cheery Monday / Sneaky Snitch / Bushwick Tarantella |
| `citypop` | Local Forecast - Elevator / Funkorama |
| `fun` | Fluffing a Duck / Monkeys Spinning Monkeys / Pixelland |
| `chinese` | Asian Drums / Long Note Three |
| `healing` | Easy Lemon / Floating Cities / Heartwarming |
| `dynamic` | Faceoff / Reformat / Lobby Time |

每次跑 `--bgm <分类>` 会从该分类**随机挑一首**，不会单调。

> 📜 合规署名：所有 BGM 用于公开发布时建议在视频简介加 `Music: "<曲名>" Kevin MacLeod (incompetech.com) — CC BY 4.0`。

---

## 💸 成本

| 项 | 单次 | 100 支 Vlog |
|---|---|---|
| 通义 Qwen3-VL Plus（视觉理解） | 约 ¥0.05 | ¥5 |
| 通义 Qwen3-Max（LLM 导演） | 约 ¥0.05 | ¥5 |
| **合计** | **约 ¥0.1** | **¥10** |

阿里云百炼对新用户每个模型送 100 万 token，**前几个月基本不花钱**。

---

## 📋 路线图

- [x] **v0.1** 5 阶段 Pipeline + LLM 导演 + 卡点剪辑 + 22 首 BGM
- [ ] **v0.2** 豆包 / 智谱备选 provider，本地 MiniCPM-V 模式（零成本零隐私）
- [ ] **v0.3** Whisper 字幕 + 多模板（美食/运动/旅行）+ 9:16 竖屏输出
- [ ] **v0.4** AI 生成定制 BGM（Suno/MusicGen）+ TUI 大纲交互式编辑
- [ ] **v0.5** Web UI（拖文件夹即可，免命令行）

---

## 🤝 贡献

欢迎 PR！特别是：
- 加 BGM 曲库（CC0 / CC-BY 来源）
- 增加 provider（豆包 / 智谱 / 本地 LLaMA-Vision）
- 多模板（运动 / 婚礼 / 宠物）
- bug fix

---

## 📜 License

MIT

BGM 来自 [incompetech.com](https://incompetech.com) (Kevin MacLeod) — CC BY 4.0。

---

<div align="center">

**Built with ❤️ in 长沙 → 南京 by [@hjjbh1314](https://github.com/hjjbh1314)**

⭐ Star me if videologkit saves you 30 minutes of manual editing!

</div>
