#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""查域名 WHOIS 关键状态 + RDAP 实时状态 + 解析情况。

用法:
    python tools/check_domain_whois.py atsglobalparts.com

做三件事：
1) 走 verisign(.com) -> 注册商 whois 两级查询，抓 Domain Status / Registrant / 到期日
2) 直连 Verisign RDAP 取注册局实时状态（比 whois 快照准，锁是否真的写入以它为准）
3) 查 NS 与权威 SOA，判断解析是否正常

注意：本机 8.8.8.8 会被代理/fake-ip 干扰，可能误报 NXDOMAIN，故改用 223.5.5.5 + 权威服务器。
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


def rdap_lookup(domain: str):
    """直连 Verisign RDAP 取注册局实时状态。返回 dict 或 None。"""
    import json
    import urllib.request

    tld = domain.rsplit(".", 1)[-1].lower()
    base = {
        "com": "https://rdap.verisign.com/com/v1/domain/",
        "net": "https://rdap.verisign.com/net/v1/domain/",
    }.get(tld)
    if not base:
        return None
    req = urllib.request.Request(base + domain, headers={"Accept": "application/rdap+json"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.load(resp)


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
        print("  [!] whois 状态仅 ok = 没有任何保护锁（真正的锁状态见下方 RDAP 段）")

    has_registrant = any(
        re.match(r"Registrant (Name|Organization|Email)\s*:", l, re.I) for l in text.splitlines()
    )
    print(f"  {'[有]' if has_registrant else '[无]'}  Registrant 实名信息是否写入注册局记录")

    print()
    print("=== RDAP（Verisign 注册局实时状态，锁以它为准）===")
    try:
        r = rdap_lookup(domain)
        if r is None:
            print("  [!] 该后缀不支持 RDAP 直查，请以 whois 段为准")
        else:
            st = [str(s) for s in (r.get("status") or [])]
            ns = [n.get("ldhName") for n in (r.get("nameservers") or [])]
            ev = {e.get("eventAction"): e.get("eventDate") for e in (r.get("events") or [])}
            print("  STATUS : " + (", ".join(st) or "（空）"))
            print("  NS     : " + (", ".join([x for x in ns if x]) or "（无）"))
            print("  LAST   : " + str(ev.get("last changed")))
            flat = " ".join(st).lower().replace("-", " ")
            if "client transfer prohibited" in flat:
                print("  [有] 禁止转移锁已写入注册局（clientTransferProhibited）")
            else:
                print("  [无] 注册局无禁止转移锁 —— 控制台显示「已开启」不等于已写入")
            if "client update prohibited" in flat:
                print("  [有] 禁止更新锁已写入（改 NS / 改信息前必须先关）")
            else:
                print("  [无] 无禁止更新锁（改 NS / 改持有者信息不受注册局阻）")
            if "client delete prohibited" in flat:
                print("  [有] 禁止删除锁已写入")
            if "hold" in flat:
                print("  [红] 存在 hold 类状态，域名可能不解析，需看控制台站内信")
    except Exception as e:  # noqa: BLE001
        print(f"  [!] RDAP 查询失败: {e}")

    print()
    print("=== 解析（223.5.5.5 + 权威 SOA；本机 8.8.8.8 有代理干扰，不采用）===")
    try:
        import subprocess

        def _nsl(dns: str, qtype: str) -> str:
            _r = subprocess.run(
                ["nslookup", f"-type={qtype}", domain, dns],
                capture_output=True, text=True, timeout=25,
                encoding="utf-8", errors="replace",
            )
            return (_r.stdout or "") + (_r.stderr or "")

        out = _nsl("223.5.5.5", "NS")
        low = out.lower()
        if "nxdomain" in low:
            print("  [红] NXDOMAIN —— 域名在公共 DNS 里不存在，www 完全打不开")
        elif "nameserver" in low:
            ns2 = re.findall(r"(?:nameserver|Nameserver)\s*=\s*(\S+)", out)
            print("  [绿] 公共 DNS 可解析 NS: " + (", ".join(ns2) if ns2 else "（见原始输出）"))
        else:
            print("  [注意] 223.5.5.5 输出异常：")
            print(out.strip()[:300])

        soa = _nsl("dns11.hichina.com", "SOA")
        if "serial" in soa.lower():
            m2 = re.search(r"serial\s*=\s*(\S+)", soa)
            print("  [绿] 权威 zone 存在" + (f"，serial={m2.group(1)}" if m2 else ""))
        else:
            print("  [注意] 权威 SOA 无结果（NS 可能尚未指向 hichina）")
    except Exception as e:  # noqa: BLE001
        print(f"  [!] nslookup 失败: {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
