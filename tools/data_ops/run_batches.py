# -*- coding: utf-8 -*-
"""逐批导入驱动：自动跑完所有批次，每批落日志，支持断点续跑。

用法：
    python tools/run_batches.py            # 跑全部未完成批次
    python tools/run_batches.py --max 5    # 最多跑 5 批（便于分段推进）

规则：
- 已有 批次NN.done 的批次跳过，不重复导图
- 每批 stdout 落到 批次NN.log，只记 IMPORTED/UPDATED/SKIPPED/FAILED 与失败原因
- 任一批 FAILED > 0 立即停止，写 _中断.txt 说明原因，不盲目重跑
- 单批超时 900 秒；超时视为失败并停止
"""
import argparse
import glob
import os
import re
import subprocess
import sys
import time
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BATCH_DIR = os.path.join(ROOT, "全量导入_批次记录")
PHP = r"D:\atslocal\php\php.exe"
CLI = r"D:\atslocal\bin\wp-cli.phar"
IMPORTER = os.path.join(ROOT, "tools", "wc_csv_import.php")
WP_ARGS = ["--path=D:\\ats-site\\public_html", "--allow-root", "--user=1"]


def log(msg):
    line = f"[{datetime.now():%H:%M:%S}] {msg}"
    print(line, flush=True)
    with open(os.path.join(BATCH_DIR, "_总进度.log"), "a", encoding="utf-8") as f:
        f.write(line + "\n")


def run_one(csv_path, base):
    cmd = [PHP, CLI, "eval-file", IMPORTER, csv_path, "real"] + WP_ARGS
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=900)
        out = (r.stdout or "") + (r.stderr or "")
    except subprocess.TimeoutExpired:
        out = "TIMEOUT after 900s"
    with open(os.path.join(BATCH_DIR, base + ".log"), "w", encoding="utf-8") as f:
        f.write(out)

    def num(tag):
        m = re.search(tag + r"\t(\d+)", out)
        return int(m.group(1)) if m else -1

    return {
        "imported": num("IMPORTED"),
        "updated": num("UPDATED"),
        "skipped": num("SKIPPED"),
        "failed": num("FAILED"),
        "raw": out,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max", type=int, default=0, help="本次最多跑几批，0=全部")
    args = ap.parse_args()

    files = sorted(glob.glob(os.path.join(BATCH_DIR, "批次*.csv")))
    if not files:
        log("没有找到批次文件，先跑 split_remaining_csv.py")
        return 1

    done = 0
    ran = 0
    for csv_path in files:
        base = os.path.splitext(os.path.basename(csv_path))[0]
        done_flag = os.path.join(BATCH_DIR, base + ".done")
        if os.path.exists(done_flag):
            done += 1
            continue
        if args.max and ran >= args.max:
            log(f"本次已达上限 {args.max} 批，剩余下次续跑")
            break

        t0 = time.time()
        res = run_one(csv_path, base)
        sec = int(time.time() - t0)
        # 阿里 CDN 偶发 TLS 中断（curl error 35）会整批失败。等 20 秒重跑一次，
        # 第二次仍失败才停，避免网络抖动把 40 多批的长任务反复打断。
        if res["failed"] > 0 and ("TLS connect" in res["raw"] or "curl error" in res["raw"].lower()):
            log(f"{base} 遇到网络波动，20 秒后重试一次（失败 {res['failed']} 条）")
            time.sleep(20)
            t0 = time.time()
            res = run_one(csv_path, base)
            sec = int(time.time() - t0)
        tag = f"{base} 导入={res['imported']} 更新={res['updated']} 跳过={res['skipped']} 失败={res['failed']} 耗时={sec}s"
        if res["failed"] > 0 or res["imported"] < 0:
            log("中断 " + tag)
            fails = [l for l in res["raw"].splitlines() if l.startswith("FAIL") or "Fatal" in l or "TIMEOUT" in l]
            with open(os.path.join(BATCH_DIR, "_中断.txt"), "w", encoding="utf-8") as f:
                f.write(tag + "\n\n" + "\n".join(fails[:20]) + "\n\n" + res["raw"][-3000:])
            return 1
        with open(done_flag, "w", encoding="utf-8") as f:
            f.write(tag + "\n")
        log("完成 " + tag)
        ran += 1
        done += 1

    total = len(files)
    log(f"进度 {done}/{total} 批" + ("（全部完成）" if done == total else "（未完成，可续跑）"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
