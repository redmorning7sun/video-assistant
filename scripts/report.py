"""Validate agent annotations against current evidence and export Markdown to stdout."""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit

VERDICTS = ("已证实", "基本准确", "部分准确", "存在误导", "错误", "无法核实", "未核查")


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def clean(value):
    require(isinstance(value, str) and value.strip(), "缺少文字")
    return " ".join(value.split()).replace("<", "&lt;").replace(">", "&gt;").replace("[", "［").replace("]", "］")


def stamp(seconds):
    t, ms = divmod(round(seconds*1000), 1000)
    return f"{t//3600:02}:{t//60%60:02}:{t%60:02}.{ms:03}"


def render(out, notes):
    raw = (out / "evidence.json").read_bytes()
    m = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    require(notes["evidence_sha256"] == hashlib.sha256(raw).hexdigest(), "证据已变化，请重新核对")
    rows = {r["id"]: r for r in json.loads(raw)}
    lines = [f"## {clean(m['title'] or '视频')}", ""]
    for c in notes.get("claims", []):
        refs = c["refs"]
        require(isinstance(refs, list) and refs and all(r in rows for r in refs), "证据编号无效")
        verdict = c.get("verdict", "未核查")
        confidence = c["extraction"]
        require(confidence in ("清晰", "存疑") and verdict in VERDICTS, "标签无效")
        sources = c.get("sources", [])
        if verdict not in ("无法核实", "未核查"):
            require(confidence == "清晰" and sources, "确定性结论需要清晰原话和外部来源")
        loc = "、".join(f"[{r}] {stamp(rows[r]['start'])}" for r in refs)
        lines.append(f"- {clean(c['claim'])}（{loc}，提取{confidence}，{verdict}）")
        lines.append(f"  - {clean(c['reason'])}")
        for source in sources:
            url = source["url"]
            parts = urlsplit(url)
            require(parts.scheme in ("http", "https") and parts.hostname and not parts.username
                    and not any(s in url for s in '<>\r\n '), "来源地址无效")
            checked = date.fromisoformat(source["checked"])
            lines.append(f"  - {checked} · {clean(source['title'])} <{url}>")
    for i, step in enumerate(notes.get("steps", []), 1):
        ref = step["ref"]
        require(ref in rows, "步骤缺少证据")
        lines.append(f"{i}. {stamp(rows[ref]['start'])} [{ref}] {clean(step['action'])}")
        lines.append(f"   - 前提为{clean(step['before'])}，预期结果为{clean(step['expected'])}")
    require(len(lines) > 2, "没有可输出的结论或步骤")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folders", nargs="+", type=Path)
    ap.add_argument("--template", action="store_true")
    args = ap.parse_args()
    if args.template:
        require(len(args.folders) == 1, "每次生成一份模板")
        raw = (args.folders[0] / "evidence.json").read_bytes()
        print(json.dumps(dict(evidence_sha256=hashlib.sha256(raw).hexdigest(), claims=[], steps=[]), indent=2))
        return
    sections = []
    for out in args.folders:
        notes = json.loads((out / "notes.json").read_text(encoding="utf-8-sig"))
        sections.append(render(out, notes))
    print("# 视频证据笔记 · Video evidence notes\n\n" + "\n\n".join(sections))


if __name__ == "__main__":
    main()
