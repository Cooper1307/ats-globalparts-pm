"""Antigravity PreToolUse safety guard for the ATS workspace.

Enforces unambiguous red lines from AGENTS.md before shell commands or
file-modification tools run:
1. Block force-push (`git push --force` / `-f`) and hook-bypass (`--no-verify`).
2. Block deleting or mutating baseline delivery tag `v0-delivered-20261103`.
3. Block force-staging (`git add -f`) sensitive folders/files.
4. Block modifying/deleting read-only vendor delivery archive `建站方交付内容/`.
5. Block creating/editing real `wp-config.php` or `.env.local` credential files.
6. Block editing/deleting compatibility files in `ats-site/` root
   (`package.json`, `.npmrc`, `dev-server.js`).
"""

from __future__ import annotations

import json
import re
import sys
from typing import Any


SHELL_TOOLS = {"run_command", "run_shell_command", "bash", "execute_command"}
READ_ONLY_TOOLS = {
    "read_file",
    "view_file",
    "view_file_outline",
    "view_code_item",
    "list_dir",
    "grep_search",
    "find_by_name",
    "search_web",
    "list_resources",
    "read_resource",
}
PATH_KEYS = (
    "Path",
    "path",
    "filePath",
    "file_path",
    "TargetFile",
    "targetFile",
    "target_file",
    "DestinationPath",
    "destinationPath",
)
PROTECTED_TAG = "v0-delivered-20261103"
SENSITIVE_ADD_MARKERS = (
    "公司资料",
    "建站方交付内容",
    "wp-config.php",
    ".env.local",
    "c3157",
)


def _emit(payload: dict[str, Any]) -> int:
    sys.stdout.buffer.write((json.dumps(payload, ensure_ascii=True) + "\n").encode("utf-8"))
    return 0


def _deny(reason: str) -> int:
    return _emit({"decision": "deny", "reason": reason})


def _strip_commit_messages(segment: str) -> str:
    """Strip `-m "..."` / `--message "..."` text so flag checks don't false-trigger."""
    return re.sub(
        r"""(?:^|\s)(?:-m|--message)(?:\s*=\s*|\s+)(?:"(?:\\.|[^"])*"|'(?:\\.|[^'])*')""",
        " ",
        segment,
    )


def _check_shell_command(command: str) -> str | None:
    if not command.strip():
        return None

    segments = re.split(r"\r?\n|&&|\|\||;", command)
    for raw_seg in segments:
        seg = raw_seg.strip()
        if not seg:
            continue
        seg_no_msg = _strip_commit_messages(seg)
        seg_lower = seg.lower()

        if re.search(
            r"(?i)(?:^|[\s|&])git(?:\.exe)?(?:\s+-[^\s|&]+(?:\s+[^\s|&]+)?)*\s+push\b",
            seg_no_msg,
        ) and re.search(r"(?:^|\s)(?:--force(?:-with-lease)?|--mirror|-f)(?=\s|$)", seg_no_msg):
            return "禁止强制推送（git push --force / -f），以免改写或覆盖提交历史（见 AGENTS.md Git 规矩）。"

        if re.search(
            r"(?i)(?:^|[\s|&])git(?:\.exe)?(?:\s+-[^\s|&]+(?:\s+[^\s|&]+)?)*\s+(?:commit|push)\b",
            seg_no_msg,
        ) and re.search(r"(?:^|\s)--no-verify(?=\s|$)", seg_no_msg):
            return "禁止用 --no-verify 跳过 .githooks/pre-commit 的隐私与大文件检查。"

        if PROTECTED_TAG in seg_lower and re.search(
            r"(?i)\bgit(?:\.exe)?\b.*(?:\btag\s+-(?:d|D)\b|\bupdate-ref\s+-d\b|\bpush\b.*(?::v0-delivered-20261103\b|--delete\b))",
            seg_no_msg,
        ):
            return "禁止删除或改动交付当天原样标签 v0-delivered-20261103（见 AGENTS.md 硬约束第 4 条）。"

        if (
            re.search(
                r"(?i)(?:^|[\s|&])git(?:\.exe)?(?:\s+-[^\s|&]+(?:\s+[^\s|&]+)?)*\s+add\b",
                seg_no_msg,
            )
            and re.search(r"(?:^|\s)(?:-f|--force)(?=\s|$)", seg_no_msg)
            and any(marker in seg_lower for marker in SENSITIVE_ADD_MARKERS)
        ):
            return "禁止强制把公司资料、交付原件或本地口令文件（.env.local / wp-config.php）加入 Git。"

        if re.search(
            r"(?i)(?:^|[\s|&])(?:del|erase|rm|rmdir|rd|remove-item|move-item|rename-item|clear-content|set-content)\b",
            seg,
        ):
            if "建站方交付内容" in seg:
                return "建站方交付内容/ 为只读保全目录，禁止修改、移动或删除其中文件。"
            if re.search(
                r"""(?i)ats-site[/\\](?:package\.json|\.npmrc|dev-server\.js)(?:["'\s|&]|$)""",
                seg,
            ):
                return "源码仓根目录 package.json、.npmrc、dev-server.js 为兼容件，禁止修改或删除（AGENTS.md 硬约束第 5 条）。"

    return None


def _check_file_path(raw_path: str) -> str | None:
    norm = raw_path.replace("\\", "/").strip().lower()
    if not norm:
        return None

    if re.search(r"(?:^|/)建站方交付内容(?:/|$)", norm):
        return "建站方交付内容/ 为只读保全目录，禁止修改或覆盖其中文件。"

    if re.search(r"(?:^|/)(?:wp-config\.php|\.env\.local)$", norm):
        return "禁止由助手新建或改动真实 wp-config.php / .env.local 凭据文件（AGENTS.md 硬约束第 6 条）。"

    if re.search(r"(?:^|/)ats-site/(?:package\.json|\.npmrc|dev-server\.js)$", norm):
        return "源码仓根目录 package.json、.npmrc、dev-server.js 为兼容件，禁止修改或删除（AGENTS.md 硬约束第 5 条）。"

    return None


def main() -> int:
    raw_stdin = sys.stdin.buffer.read().decode("utf-8", errors="replace").strip()
    if not raw_stdin:
        return _emit({})

    try:
        payload = json.loads(raw_stdin)
    except json.JSONDecodeError:
        return _emit({})

    if not isinstance(payload, dict):
        return _emit({})

    tool_name = str(payload.get("toolName") or payload.get("tool_name") or "").strip().lower()
    tool_input = payload.get("toolInput") or payload.get("tool_input") or {}
    if not isinstance(tool_input, dict):
        tool_input = {}

    if tool_name in SHELL_TOOLS or any(k in tool_input for k in ("CommandLine", "commandLine", "command", "cmd")):
        cmd = str(
            tool_input.get("CommandLine")
            or tool_input.get("commandLine")
            or tool_input.get("command")
            or tool_input.get("cmd")
            or ""
        )
        reason = _check_shell_command(cmd)
        if reason:
            return _deny(reason)

    if tool_name not in READ_ONLY_TOOLS and (
        not tool_name
        or any(word in tool_name for word in ("write", "edit", "replace", "delete", "move", "create", "patch"))
    ):
        for key in PATH_KEYS:
            val = tool_input.get(key)
            if isinstance(val, str):
                reason = _check_file_path(val)
                if reason:
                    return _deny(reason)

    return _emit({})


if __name__ == "__main__":
    raise SystemExit(main())
