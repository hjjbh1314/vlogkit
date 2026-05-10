# Contributing to videologkit

欢迎贡献！下面是几个起步指引。

## 本地开发

```bash
git clone https://github.com/hjjbh1314/videologkit
cd videologkit
uv sync
cp .env.example .env  # 填 DASHSCOPE_API_KEY
```

跑测试：

```bash
uv run pytest
```

跑 lint：

```bash
uv run ruff check src/
```

## 易上手的贡献方向

### 1. 加 BGM 曲目（最简单）

编辑 `src/videologkit/bgm/catalog.py`，补一首 CC0 / CC-BY 4.0 的曲子。来源建议：
- [incompetech.com](https://incompetech.com)（Kevin MacLeod，CC BY 4.0）
- [pixabay.com/music](https://pixabay.com/music/)（CC0）
- [Free Music Archive](https://freemusicarchive.org)

加之前请在 PR 里附上一个 `curl -I` 截图证明 URL 有效。

### 2. 加视觉理解 provider

实现 `src/videologkit/understand/base.py:VisualProvider` 接口。已有参考：`qwen.py`。

候选 provider：
- 豆包（火山引擎）
- 智谱 GLM-4.5V
- 本地 Ollama（MiniCPM-V）

### 3. 加叙事模板

编辑 `src/videologkit/plan/narrative.py`，补一个新主题的 `ThemeBudget`。例如：

```python
WEDDING_TEMPLATE = [
    ThemeBudget("opening", 0.10),    # 仪式开场
    ThemeBudget("ceremony", 0.40),   # 仪式
    ThemeBudget("reception", 0.30),  # 宴会
    ThemeBudget("closing", 0.20),    # 离场镜头
]
```

### 4. 写测试

`tests/` 目录欢迎覆盖率提升。重点关注：
- `analyze/quality.py` 的边界值
- `beat/align.py` 的对齐正确性
- `plan/director.py` 的 fallback 路径

## 提 PR 前

1. 跑 `uv run ruff check src/` 确保无 lint 错误
2. 跑 `uv run pytest` 确保测试通过
3. PR 描述里包含：动机 / 改了什么 / 怎么测试

## 报 bug

issue 模板（手动填）：
- videologkit 版本（`videologkit --version`）
- macOS / Python / ffmpeg 版本
- 复现命令
- 报错或异常输出

---

感谢任何形式的贡献 🙏
