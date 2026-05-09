# vlogkit

AI 驱动的 Vlog 自动剪辑工具，给不会剪片的人。

> 🚧 **开发中**（v0.1 MVP）。Day 1 已完成（素材分析与画质评分）。

## 一句话

```bash
vlogkit edit ~/视频/长沙游记 -d 60 --bgm vlog
```

→ 自动出片 60 秒，带节拍卡点 + 抖音版（静音 + 节奏标记）+ 完整版（带 BGM）。

## 卖点

- 🇨🇳 **国产模型优先**：默认通义 Qwen3-VL（也将支持豆包 / 本地 MiniCPM-V）
- 🥁 **卡点剪辑**：切点对齐 BGM beat
- 📱 **抖音友好**：双输出，静音版避免限流，完整版自带 BGM
- 🍎 **Mac 原生**：M 系列亲测可跑
- 💸 **白菜价**：剪 100 支视频成本约 ¥30（默认 Qwen3-VL）

## 安装

```bash
git clone https://github.com/haiwenbao/vlogkit
cd vlogkit
uv sync
cp .env.example .env  # 填 DASHSCOPE_API_KEY
```

## License

MIT
