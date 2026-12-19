# Learn AI

这个仓库用来记录我学习 AI 相关知识的代码

## 开发环境

- macOS + Apple Silicon（M 系列芯片），使用原生 ARM64 终端和 Python。
- Python 3.12（由 `.python-version` 指定）。
- 使用 [uv](https://docs.astral.sh/uv/) 管理 Python 和项目依赖。

如果尚未安装 uv，可在已安装 Homebrew 的情况下运行：

```bash
brew install uv
```

在项目根目录安装 Python 并同步依赖：

```bash
uv python install 3.12
uv sync --locked
```

`uv sync` 会创建或复用项目的 `.venv`，按 `uv.lock` 安装依赖；使用 `uv run` 运行代码时无需手动激活虚拟环境。

## Apple Silicon 配置

`pyproject.toml` 的 `required-environments` 已设置为 macOS `arm64`，用于要求无源码分发的依赖提供兼容该平台的 wheel，详见 [uv 官方说明](https://docs.astral.sh/uv/reference/settings/#required-environments)。

检查终端和项目 Python 的架构，以下两条命令均应输出 `arm64`：

```bash
uname -m
uv run --locked python -c "import platform; print(platform.machine())"
```

如果输出 `x86_64`，先关闭终端的“使用 Rosetta 打开”选项，并使用原生 ARM64 的 uv 和 Python。不要从旧电脑复制 `.venv`；迁移项目时通过 `uv sync --locked` 重新创建环境。

## 学习目录

| 名称 | 链接地址 |
| ---- | -------- |
| RAG | [./01-rag/](./01-rag/) |
| 文本分块 | [01-rag/01-chunking/main.py](./01-rag/01-chunking/main.py) |

在项目根目录运行文本分块示例：

```bash
uv run --locked python 01-rag/01-chunking/main.py
```

首次运行时，tiktoken 可能需要联网下载分词器数据。
