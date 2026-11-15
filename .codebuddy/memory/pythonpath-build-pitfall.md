# 构建前先清空 IDE 注入的 PYTHONPATH

- id: pythonpath-build-pitfall
- tags: 构建, Python, 排坑
- 日期: 2026-11-15 实测，同日录入

## 问题场景
在本机用 uv/pip 装依赖、跑构建时莫名失败：setuptools 清理临时目录时报 FileNotFoundError，或 Python 启动行为怪异。真正原因是 CodeBuddy IDE 往 `PYTHONPATH` 注入了自己的 `sitecustomize.py`，会把 Python 的删除目录动作改成进回收站，拦住构建过程。

## 用过的壳
操作顺序（构建/装依赖前先清空环境变量再跑）。Windows cmd 示例：

```
set "PYTHONPATH=" && uv sync --python .venv\Scripts\python.exe
```

关键点：只清 `PYTHONPATH`，不动 `PYTHONHOME`；清空后 IDE 注入的钩子不再生效，构建恢复常规行为。

## 效果证据
2026-11-15 Windows-MCP 安装实测：首次 `uv sync` 失败（setuptools 报 FileNotFoundError）；清空 `PYTHONPATH` 后重跑，一次装成 86 个包（含 pywin32、dxcam 等 Windows 原生包）。同日验证 `import comtypes` 崩溃与该注入无关（系 Python 3.14 预览版兼容问题），排除过程也用的这个办法。

## 复用条件
本机（CodeBuddy IDE 环境）任何 uv/pip 构建安装前先清。别的机器没有这个注入，不需要这步；清空仅影响当次命令，不改系统配置。
注：工作区 `.venv` 已在 2026-11-16 治理时删除（scrapling 半成品环境），命令里的 `.venv` 路径指重建之后；系统 Python 3.13 直用不受影响。
