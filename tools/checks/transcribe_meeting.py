"""会议录音转写：ffmpeg 分片 + whisper large-v3-turbo，逐段落盘以便断点续跑。

用法：
    python tools/transcribe_meeting.py --list          列出分片计划
    python tools/transcribe_meeting.py --seg 0         转写第 0 片
    python tools/transcribe_meeting.py --merge         合并全部片，输出去重后的 segments_raw.json
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent.parent
# 2026-10-30 整理：录音原件已移入 01_录音与沟通记录/，这里做两处候选兼容旧位置
_AUDIO_NAME = "新录音_20261029134028.mp3"
_AUDIO_CANDIDATES = [
    ROOT / "01_录音与沟通记录" / _AUDIO_NAME,
    ROOT / _AUDIO_NAME,
]
AUDIO = next((p for p in _AUDIO_CANDIDATES if p.exists()), _AUDIO_CANDIDATES[0])
OUT_DIR = ROOT / "01_录音与沟通记录" / "转录"
SEG_DIR = OUT_DIR / "_segs"
RAW_JSON = OUT_DIR / "segments_raw.json"

SR = 16000
SEG_SEC = 300       # 每片 5 分钟
OVERLAP = 4         # 片间重叠 4 秒，防止切断词
MODEL_NAME = "large-v3-turbo"
LANGUAGE = "zh"

# initial_prompt 写成一整句自然上下文，让模型进入该语义场（堆词表会让输出走样）
INITIAL_PROMPT = (
    "以下是武汉艾特斯进出口贸易有限公司关于独立站 atsglobalparts.com 的项目会议录音。"
    "讨论了 Woodmart 模板、WooCommerce、WordPress、SKU 数量、Stripe 和 PayPal 支付、"
    "阿里国际站、托盘搬运车的 Body 车身、Wheel 轮子、Handle 手柄、驱动轮、液压泵、"
    "域名、企业邮箱和询价表单。"
)


def probe_duration(path: Path) -> float:
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path),
    ]
    out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.strip()
    return float(out)


def plan_segments(total: float) -> list[tuple[int, float, float]]:
    """返回 [(idx, offset, duration)]。相邻片起点相差 SEG_SEC - OVERLAP。"""
    step = SEG_SEC - OVERLAP
    segs: list[tuple[int, float, float]] = []
    offset = 0.0
    idx = 0
    while offset < total - 0.01:
        dur = min(float(SEG_SEC), total - offset)
        segs.append((idx, offset, dur))
        idx += 1
        offset += step
    return segs


def load_audio(path: Path, ss: float, dur: float) -> np.ndarray:
    """用 ffmpeg 解出 16kHz 单声道 float32 PCM，不落中间文件。"""
    cmd = [
        "ffmpeg", "-v", "error",
        "-ss", f"{ss:.3f}", "-t", f"{dur:.3f}", "-i", str(path),
        "-ar", str(SR), "-ac", "1",
        "-f", "f32le", "-acodec", "pcm_f32le", "-",
    ]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def run_one_seg(model, seg: tuple[int, float, float]) -> dict:
    idx, offset, dur = seg
    t0 = time.time()
    audio = load_audio(AUDIO, offset, dur)
    load_cost = time.time() - t0
    print(f"[seg {idx}] 解码 {dur:.1f}s 音频，耗时 {load_cost:.1f}s，样本数 {audio.size}", flush=True)

    t1 = time.time()
    result = model.transcribe(
        audio,
        language=LANGUAGE,
        initial_prompt=INITIAL_PROMPT,
        fp16=False,
        condition_on_previous_text=False,
        temperature=0.0,
        verbose=False,
        without_timestamps=False,
    )
    cost = time.time() - t1
    print(f"[seg {idx}] 转写完成，耗时 {cost:.1f}s（实时率 {cost / max(dur, 1e-9):.2f}x）", flush=True)

    items = []
    for s in result.get("segments", []):
        text = str(s.get("text", "")).strip()
        if not text:
            continue
        items.append({
            "idx": 0,
            "start": round(offset + float(s["start"]), 2),
            "end": round(offset + float(s["end"]), 2),
            "text": text,
            "seg": idx,
        })

    payload = {
        "seg": idx,
        "offset": offset,
        "duration": dur,
        "asr_seconds": round(cost, 1),
        "items": items,
    }
    SEG_DIR.mkdir(parents=True, exist_ok=True)
    out = SEG_DIR / f"seg_{idx:02d}.json"
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[seg {idx}] 写入 {out.name}，{len(items)} 句", flush=True)
    return payload


def merge(total: float) -> None:
    segs = plan_segments(total)
    parts = []
    for idx, offset, dur in segs:
        p = SEG_DIR / f"seg_{idx:02d}.json"
        if not p.exists():
            raise SystemExit(f"缺少分片结果：{p.name}，请先跑 --seg {idx}")
        parts.append(json.loads(p.read_text(encoding="utf-8")))

    # 重叠区以中点为界：前片保留中点之前的，后片保留中点之后的，做到不重不漏
    boundaries: dict[int, float] = {}
    for i in range(len(segs) - 1):
        _, off_cur, dur_cur = segs[i]
        _, off_next, _ = segs[i + 1]
        boundaries[i] = (off_next + (off_cur + dur_cur)) / 2.0

    kept: list[dict] = []
    for i, part in enumerate(parts):
        lo = boundaries.get(i - 1)   # 本片头部边界（不含）
        hi = boundaries.get(i)       # 本片尾部边界（不含）
        dropped = 0
        for it in part["items"]:
            st = it["start"]
            if lo is not None and st < lo:
                dropped += 1
                continue
            if hi is not None and st >= hi:
                dropped += 1
                continue
            kept.append(it)
        if dropped:
            print(f"[merge] seg {part['seg']} 丢弃重叠句 {dropped} 条", flush=True)

    kept.sort(key=lambda x: x["start"])
    for n, it in enumerate(kept):
        it["idx"] = n

    RAW_JSON.parent.mkdir(parents=True, exist_ok=True)
    RAW_JSON.write_text(json.dumps(kept, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[merge] 合计 {len(kept)} 句，写入 {RAW_JSON}", flush=True)

    if kept:
        print(f"[merge] 时间轴 {kept[0]['start']}s → {kept[-1]['end']}s / 音频 {total:.1f}s", flush=True)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--seg", type=int, default=None)
    ap.add_argument("--merge", action="store_true")
    args = ap.parse_args()

    if not AUDIO.exists():
        print(f"音频不存在：{AUDIO}")
        return 1

    total = probe_duration(AUDIO)
    segs = plan_segments(total)

    if args.list:
        print(f"音频 {total:.2f}s，{len(segs)} 片")
        for idx, off, dur in segs:
            print(f"  seg {idx}: offset={off:.1f}s dur={dur:.1f}s")
        return 0

    if args.merge:
        merge(total)
        return 0

    if args.seg is None:
        ap.print_help()
        return 1

    target = next((s for s in segs if s[0] == args.seg), None)
    if target is None:
        print(f"段号越界，可用 0..{len(segs) - 1}")
        return 1

    import whisper  # 延迟导入，--list/--merge 不必加载模型

    t0 = time.time()
    print(f"加载 {MODEL_NAME}（CPU）...", flush=True)
    model = whisper.load_model(MODEL_NAME, device="cpu")
    print(f"模型就绪，耗时 {time.time() - t0:.1f}s", flush=True)

    run_one_seg(model, target)
    return 0


if __name__ == "__main__":
    sys.exit(main())
