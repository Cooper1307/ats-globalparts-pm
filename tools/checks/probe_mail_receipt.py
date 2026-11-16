"""SMTP 收信探测：判定 atstrading.cn 的邮箱地址在飞书租户里是否存在。

只做只读探测，硬约束：
1. **只走到 RCPT 阶段就断开，绝不进入 DATA 阶段** —— 不产生任何邮件，不打扰任何真人；
2. 连接失败（25 端口被网关拦）与「邮箱不存在」是根本不同的结论，脚本分开报告，
   禁止用连接失败推断邮箱状态。

用法：
    python tools/probe_mail_receipt.py
    python tools/probe_mail_receipt.py --domain atstrading.cn --addr admin@atstrading.cn
"""

from __future__ import annotations

import argparse
import socket
import subprocess
from dataclasses import dataclass
from pathlib import Path

BASE = Path(r"d:\MyData\projects\02_独立站")

# 候选地址矩阵：主判定对象 + 对照组（区分「个别地址失效」与「整租户收信异常」）
DEFAULT_CANDIDATES = [
    ("admin@atstrading.cn", "主判定：用户反馈的退信地址"),
    ("maxtan@atstrading.cn", "对照：阿里云注册系统留的邮箱（用户称已处理好）"),
    ("max.tan@atstrading.cn", "核实用例：拟作 WordPress 管理员登录邮箱（带点写法，2026-10-30 实测不存在）"),
    ("domain@atstrading.cn", "拟建公司角色别名：探测是否已被占用（撞名风险）"),
    ("postmaster@atstrading.cn", "RFC 2142 必设地址：租户级收信健全性对照"),
    ("abuse@atstrading.cn", "RFC 2142 必设地址：租户级收信健全性对照"),
]

FALLBACK_MX = ["mx1.feishu.cn", "mx2.feishu.cn", "mx3.feishu.cn"]

VERDICT_ACCEPTED = "accepted"
VERDICT_USER_UNKNOWN = "user_unknown"
VERDICT_POLICY = "policy_rejected"
VERDICT_TEMP = "temp_error"
VERDICT_AMBIGUOUS = "ambiguous"
VERDICT_CONNECT_FAILED = "connect_failed"

MEANING = {
    VERDICT_ACCEPTED: "收信正常，地址存在且允许接收",
    VERDICT_USER_UNKNOWN: "该邮箱在租户里不存在（飞书无此用户 / 未开通该邮箱）",
    VERDICT_POLICY: "策略拒收（可能按来源 IP 或认证策略）",
    VERDICT_TEMP: "临时不可用 / 频控，不可据此定性",
    VERDICT_AMBIGUOUS: "响应歧义，需以真实测试信为终局判据",
    VERDICT_CONNECT_FAILED: "连接未建立（25 端口被拦或网络不可达），**不能据此判断邮箱状态**",
}


@dataclass(frozen=True)
class ProbeResult:
    """一次 RCPT 探测的结果。"""

    mx_host: str
    addr: str
    banner: str = ""
    ehlo: str = ""
    mail_code: int = 0
    mail_text: str = ""
    rcpt_code: int = 0
    rcpt_text: str = ""
    verdict: str = VERDICT_AMBIGUOUS
    confident: bool = False
    note: str = ""


def read_mx_hosts(domain: str) -> list[str]:
    """解析 MX，按优先级升序。失败返回空列表，由调用方降级为内置飞书 MX。"""
    try:
        out = subprocess.run(
            ["nslookup", "-type=mx", domain],
            capture_output=True,
            text=True,
            timeout=20,
        ).stdout
    except Exception:
        return []
    hosts: list[tuple[int, str]] = []
    for line in out.splitlines():
        if "mail exchanger =" not in line:
            continue
        try:
            right = line.split("mail exchanger =", 1)[1].strip()
            pref_text, host = right.split(None, 1)
            hosts.append((int(pref_text), host.strip().rstrip(".")))
        except ValueError:
            continue
    hosts.sort()
    seen: set[str] = set()
    ordered: list[str] = []
    for _, host in hosts:
        if host not in seen:
            seen.add(host)
            ordered.append(host)
    return ordered


def _read_line(sock: socket.socket, buf: bytearray) -> str:
    """读一行 SMTP 响应（以 CRLF 结尾），支持多行回复。"""
    while True:
        try:
            chunk = sock.recv(1024)
        except (socket.timeout, TimeoutError):
            return ""
        if not chunk:
            break
        buf.extend(chunk)
        while b"\r\n" in buf:
            line, _, rest = bytes(buf).partition(b"\r\n")
            buf.clear()
            buf.extend(rest)
            text = line.decode("utf-8", "replace")
            if len(text) >= 4 and text[3] == "-":
                continue  # 多行回复的中间行，继续读
            return text
    return bytes(buf).decode("utf-8", "replace")


def _send(sock: socket.socket, cmd: str) -> str:
    sock.sendall((cmd + "\r\n").encode("utf-8"))
    return _read_line(sock, bytearray())


def _int_code(text: str) -> int:
    head = text.strip()[:3]
    return int(head) if head.isdigit() else 0


def _classify(rcpt_code: int, rcpt_text: str) -> tuple[str, bool]:
    text = rcpt_text.lower()
    if rcpt_code == 250:
        return VERDICT_ACCEPTED, True
    # 飞书的拒绝文案是 "550 verify address failed, User not found <addr>"，
    # 与 RFC 常见的 "user unknown" / "5.1.1" / "does not exist" 属同一类明确信号
    if rcpt_code == 550 and (
        "user unknown" in text
        or "user not found" in text
        or "no such user" in text
        or "5.1.1" in text
        or "does not exist" in text
    ):
        return VERDICT_USER_UNKNOWN, True
    if rcpt_code == 550 and "5.7.1" in text:
        return VERDICT_POLICY, False
    if rcpt_code == 421:
        return VERDICT_TEMP, False
    return VERDICT_AMBIGUOUS, False


def probe_rcpt(mx_host: str, rcpt_addr: str, timeout: float = 15.0) -> ProbeResult:
    """连到 mx_host:25，只走到 RCPT 阶段并断开。禁止进入 DATA 阶段。"""
    try:
        with socket.create_connection((mx_host, 25), timeout=timeout) as sock:
            sock.settimeout(timeout)
            banner = _read_line(sock, bytearray())
            ehlo = _send(sock, "EHLO probe.local")
            mail_text = _send(sock, "MAIL FROM:<>")
            mail_code = _int_code(mail_text)
            if mail_code != 250:
                # 空发件人不被接受时，换一个占位发件人再试（仍不发 DATA）
                mail_text = _send(sock, "MAIL FROM:<probe@probe.local>")
                mail_code = _int_code(mail_text)
            rcpt_text = _send(sock, f"RCPT TO:<{rcpt_addr}>")
            rcpt_code = _int_code(rcpt_text)
            verdict, confident = _classify(rcpt_code, rcpt_text)
            try:
                sock.sendall(b"QUIT\r\n")
            except OSError:
                pass
            return ProbeResult(
                mx_host=mx_host,
                addr=rcpt_addr,
                banner=banner.strip(),
                ehlo=ehlo.strip(),
                mail_code=mail_code,
                mail_text=mail_text.strip(),
                rcpt_code=rcpt_code,
                rcpt_text=rcpt_text.strip(),
                verdict=verdict,
                confident=confident,
            )
    except (socket.timeout, TimeoutError) as exc:
        return ProbeResult(mx_host=mx_host, addr=rcpt_addr, verdict=VERDICT_CONNECT_FAILED, note=f"超时：{exc}")
    except OSError as exc:
        return ProbeResult(mx_host=mx_host, addr=rcpt_addr, verdict=VERDICT_CONNECT_FAILED, note=f"连接失败：{exc}")


def run_matrix(domain: str, candidates: list[tuple[str, str]]) -> tuple[list[ProbeResult], list[str]]:
    results: list[ProbeResult] = []
    hosts = read_mx_hosts(domain) or list(FALLBACK_MX)
    for addr, _note in candidates:
        for host in hosts:
            result = probe_rcpt(host, addr)
            results.append(result)
    return results, hosts


def render_report(domain: str, results: list[ProbeResult], candidates: list[tuple[str, str]], hosts: list[str]) -> str:
    notes = dict(candidates)
    lines: list[str] = []
    lines.append(f"# {domain} 收信探测结论（SMTP RCPT 只读探测，未发任何邮件）")
    lines.append("")
    lines.append(f"探测的 MX：{', '.join(hosts)}")
    lines.append("")
    lines.append("| 候选地址 | 用途 | MX | RCPT 响应 | 判定 | 置信度 |")
    lines.append("|---|---|---|---|---|---|")
    for r in results:
        mark = "" if r.confident else " [待核]"
        resp = f"{r.rcpt_code} {r.rcpt_text}" if r.rcpt_code else (r.note or "—")
        lines.append(
            f"| {r.addr} | {notes.get(r.addr, '')} | {r.mx_host} | {resp} | `{r.verdict}`{mark} | "
            f"{'高' if r.confident else '低'} |"
        )
    lines.append("")
    lines.append("## 判读表")
    lines.append("")
    lines.append("| 判定 | 含义 | 处置 |")
    lines.append("|---|---|---|")
    order = (VERDICT_ACCEPTED, VERDICT_USER_UNKNOWN, VERDICT_POLICY, VERDICT_TEMP, VERDICT_AMBIGUOUS, VERDICT_CONNECT_FAILED)
    for key in order:
        lines.append(f"| `{key}` | {MEANING[key]} | 见执行单第十三节决策树 |")
    lines.append("")
    lines.append("> 纪律：本表只回答「RCPT 是否被接受」。任何非 250 且非明确 550 5.1.1 的结果都标 [待核]，"
                 "终局判据是「真发一封测试信看是否到达」。")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SMTP 收信只读探测（不发 DATA）")
    parser.add_argument("--domain", default="atstrading.cn")
    parser.add_argument("--addr", action="append", default=None, help="可重复：指定候选地址")
    parser.add_argument("--timeout", type=float, default=15.0)
    args = parser.parse_args(argv)

    candidates = DEFAULT_CANDIDATES
    if args.addr:
        candidates = [(a, "命令行指定") for a in args.addr]

    results, hosts = run_matrix(args.domain, candidates)
    report = render_report(args.domain, results, candidates, hosts)
    print(report)

    out = BASE / "域名注册凭证" / f"{args.domain}_收信探测结论.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report, encoding="utf-8")
    print(f"\n已写出：{out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
