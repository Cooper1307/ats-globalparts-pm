#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""查域名 WHOIS 关键状态 + 公共 DNS 解析情况。

用法:
    python tools/check_domain_whois.py atsglobalparts.com

只做两件事：
1) 走 verisign(.com) -> 注册商 whois 两级查询，抓 Domain Status / Registrant / 到期日
2) 走 8.8.8.8 查 NS，判断是否 NXDOMAIN

不复述全文，只输出判定需要的字段。
"""
import re
import socket
import sys
import time


def whois_query(server: str, query: str, timeout: int = 15) -> str:
    with socket.create_connection((server, 43), timeout=timeout) as s:
        s.sendall((query + "\r\n").encode("utf-8", "replace"))
        chunks = []
        while True:
            try:
                buf = s.recv(4096)
            except socket.timeout:
                break
            if not buf:
                break
            chunks.append(buf)
    return b"".join(chunks).decode("utf-8", "replace")


def fetch_full_whois(domain: str) -> str:
    tld = domain.rsplit(".", 1)[-1].lower()
    ref_server = {"com": "whois.verisign-grs.com", "net": "whois.verisign-grs.com"}.get(tld)
    if not ref_server:
        return whois_query("whois.iana.org", domain)
    first = whois_query(ref_server, "=" + domain)
    m = re.search(r"Registrar WHOIS Server:\s*(\S+)", first, re.I)
    if not m:
        return first
    time.sleep(1)
    try:
        return whois_query(m.group(1), domain)
    except Exception as e:  # noqa: BLE001
        return first + f"\n\n[!] 注册商 whois 查询失败: {e}\n"


KEY_FIELDS = [
    "Domain Name",
    "Registrar",
    "Registrant",
    "Registrant Name",
    "Registrant Organization",
    "Registrant Email",
    "Creation Date",
    "Registration Time",
    "Expiration Date",
    "Expiration Time",
    "Domain Status",
    "Name Server",
    "DNSSEC",
]


def main() -> int:
    if len(sys.argv) < 2:
        print("用法: python tools/check_domain_whois.py <domain>")
        return 2
    domain = sys.argv[1].strip().lower()

    print(f"=== WHOIS: {domain} ===")
    text = fetch_full_whois(domain)
    statuses, seen = [], set()
    for line in text.splitlines():
        raw = line.strip()
        if not raw or raw.startswith(("%", "#", ">>>")):
            continue
        for field in KEY_FIELDS:
            if raw.lower().startswith(field.lower()):
                if raw not in seen:
                    seen.add(raw)
                    print("  " + raw)
                    if field == "Domain Status":
                        statuses.append(raw)
                break

    print()
    print("—— 判定 ——")
    if not statuses:
        print("  [!] 未抓到 Domain Status，需人工看原始输出")
    for flag, label in [
        ("clienthold", "clientHold（域名被暂停解析，www 打不开）"),
        ("clientrenewprohibited", "clientRenewProhibited（不能续费）"),
        ("clienttransferprohibited", "clientTransferProhibited（不能转出，安全锁）"),
        ("clientdeleteprohibited", "clientDeleteProhibited（不能删）"),
        ("clientupdateprohibited", "clientUpdateProhibited（不能改信息）"),
        ("serverhold", "serverHold（注册局层面暂停，最严重）"),
    ]:
        hit = any(flag in s.lower() for s in statuses)
        print(f"  {'[有]' if hit else '[无]'}  {label}")

    only_ok = bool(statuses) and all(" ok " in f" {s.lower()} " for s in statuses)
    if only_ok:
        print("  [!] 状态仅 ok = 没有任何保护锁，安全锁需在控制台重新开启")

    has_registrant = any(
        re.match(r"Registrant (Name|Organization|Email)\s*:", l, re.I) for l in text.splitlines()
    )
    print(f"  {'[有]' if has_registrant else '[无]'}  Registrant 实名信息是否写入注册局记录")

    print()
    print("=== 公共 DNS 解析（8.8.8.8）===")
    try:
        import subprocess

        r = subprocess.run(
            ["nslookup", "-type=NS", domain, "8.8.8.8"],
            capture_output=True, text=True, timeout=25, encoding="utf-8", errors="replace",
        )
        out = (r.stdout or "") + (r.stderr or "")
        low = out.lower()
        if "nxdomain" in low:
            print("  [红] NXDOMAIN —— 域名在全球 DNS 里不存在，www 完全打不开")
        elif "nameserver" in low or "nameservers" in low:
            ns = re.findall(r"(?:nameserver|Nameserver)\s*=\s*(\S+)", out)
            print("  [绿] 可解析 NS: " + (", ".join(ns) if ns else "（见原始输出）"))
        else:
            print("  [注意] 输出异常，原始内容：")
            print(out.strip()[:500])
    except Exception as e:  # noqa: BLE001
        print(f"  [!] nslookup 失败: {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
