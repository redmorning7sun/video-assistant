"""Media analysis plans, scene sampling and evidence reuse. No network calls."""
import hashlib
import json
import math
import re
import time
from pathlib import Path

MODES = ("watch", "quick", "deep", "verify", "learn", "reproduce")
PROFILES = {
    "math": ("定理|证明|数学|公式|calculus|theorem", "逐步核对公式、前提和推导"),
    "code": ("编程|代码|python|javascript|coding|程序", "核对代码、版本、输出和报错"),
    "software": ("教程|操作|录屏|screencast|tutorial", "记录操作前后界面和可验证结果"),
    "news": ("快讯|日报|资讯|新闻|news", "区分公告、转述、猜测，记录日期"),
    "research": ("论文|学术|研究|paper|research", "核对样本、方法及结论边界"),
    "review": ("测评|评测|开箱|review|benchmark", "对比测试条件、商业关系和样本"),
    "documentary": ("纪录片|documentary", "区分史料、重演与叙事观点"),
    "general": ("", "按问题定位时间和证据"),
}


def plan(mode, profile, title, segs, duration, offset):
    if profile == "auto":
        sample = (title or "") + " " + " ".join(s["text"] for s in segs[:12])[:800]
        profile = next(k for k, (pattern, _) in PROFILES.items() if re.search(pattern, sample, re.I))
    return dict(mode=mode, profile=profile, focus=PROFILES[profile][1],
                windows=[dict(start=offset+i*300, end=offset+min(duration, (i+1)*300))
                         for i in range(math.ceil(duration/300))])


def scene_times(video, info, duration, run, limit=24):
    # Score every decoded frame at low resolution. Select across the whole clip,
    # not just the first busy scene. Keep the exact cut for single-frame flashes.
    result = run(["ffmpeg", "-nostdin", "-v", "error", "-i", video,
                  "-map", f"0:{info['video_index']}", "-vf",
                  "setpts=PTS-STARTPTS,scale=160:-2,select='gt(scene,0.10)',metadata=print:file=-",
                  "-an", "-f", "null", "-"], timeout=1800)
    best = {}
    for pts, score in re.findall(r"pts_time:([\d.eE+-]+)\s+lavfi.scene_score=([\d.]+)", result.stdout):
        t = float(pts)
        if 0 < t < duration:
            bucket = int(t * limit / duration)
            best[bucket] = max(best.get(bucket, (0, 0)), (float(score), t))
    return sorted({round(t+delta, 6) for _, t in best.values()
                   for delta in (-.12, 0, .18) if 0 <= t+delta < duration})


def evidence(segs, tracks, frames, offset):
    rows = []
    cues = [dict(c, track=n, source=tr["source"], language=tr.get("language"),
                 auto_generated=tr.get("auto_generated"))
            for n, tr in enumerate(tracks) for c in tr["cues"]]
    for kind, items in [("讲", segs), ("字", cues), ("示", frames)]:
        for i, item in enumerate(items):
            start = item["start"]
            rows.append(dict(id=f"{kind}{i}", start=round(offset+start, 6),
                             end=round(offset+item.get("end", start), 6),
                             text=item.get("text"), frame=item.get("path"),
                             origin={k: item[k] for k in ("track", "source", "language", "auto_generated",
                                                          "subtitle", "sub_diff") if k in item},
                             flags=item.get("flags", []),
                             extraction="需复查" if item.get("flags") else "待核对",
                             verdict="未核查"))
    return sorted(rows, key=lambda row: row["start"])


def signature(args, sidecars, model):
    values = [args.source, args.playlist_item, args.start, args.end, args.lang,
              args.subtitle_region, args.chunk_min, args.mode, args.profile, model, 1]
    if not args.is_url:
        src = Path(args.source)
        for p in [src, *(f for f, _ in sidecars(src))]:
            stat = p.stat()
            values.append((str(p), stat.st_size, stat.st_mtime_ns))
    return hashlib.sha256(json.dumps(values, ensure_ascii=False).encode()).hexdigest()


def inventory(m):
    paths = [m[k] for k in ("video", "meta", "segments", "transcript", "evidence",
                              "quick_view", "subs_sample", "revisions") if m.get(k)]
    paths += [m["native_subtitles"][k] for k in ("txt", "json")]
    paths.extend(m["subs_check"])
    paths.extend(f["path"] for f in m["scene_frames"])
    for part in m["frame_parts"]:
        paths.extend(part["overviews"])
        paths.extend(str(p) for p in Path(part["frames_dir"]).glob("*") if p.is_file())
    result = {}
    for path in paths:
        stat = Path(path).stat()
        result[str(path)] = [stat.st_size, stat.st_mtime_ns]
    return result


def cached(out, key, remote):
    try:
        m = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
        if m["cache_key"] != key or not m["inventory"]:
            return
        if remote and not 0 <= time.time()-m["prepared_at"] < 3600:
            return
        if inventory(m) == m["inventory"]:
            return m
    except (OSError, ValueError, TypeError, KeyError):
        return
