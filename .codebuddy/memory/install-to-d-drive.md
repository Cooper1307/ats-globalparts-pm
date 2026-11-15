# 本机装工具一律落 D 盘 installations

- id: install-to-d-drive
- tags: 安装, 工具, D盘
- 日期: 既有规矩，2026-11-15 录入

## 问题场景
装新工具时随手装进 C 盘，时间长了 C 盘吃紧，也不好备份和迁移。

## 用过的壳
既定规矩：一律装到 `D:\MyData\installations\<工具名>\`，便携版优先。大工具再分子目录，例如 2026-11-15 装 Windows-MCP 时分成：

```
D:\MyData\installations\Windows-MCP\
├── python\   （Python 解释器，配 UV_PYTHON_INSTALL_DIR 指过来）
├── cache\    （uv 缓存，配 UV_CACHE_DIR 指过来）
└── repo\     （仓库与虚拟环境）
```

通过环境变量（`UV_CACHE_DIR`、`UV_PYTHON_INSTALL_DIR`）把缓存和解释器都指到 D 盘，不污染 C 盘与系统 PATH。

## 效果证据
2026-11-15 Windows-MCP 全套（解释器、缓存、仓库、虚拟环境）按此结构安装，全程未往 C 盘写文件（learning_log.txt 镜像除外，系用户单独批准）。

## 复用条件
本机装一切工具默认照用。例外：驱动类、系统级必须装 C 盘的，先问用户再动。
