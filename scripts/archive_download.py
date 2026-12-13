#!/usr/bin/env python3
"""回收自动化浏览器下载的 PDF，校验并归档。

自动化浏览器的下载落在 Downloads\\dsh-browser\\<uuid>（无扩展名），
本脚本取时间窗内最新的那个文件，确认是 PDF 后复制到目标目录。

退出码：0 成功；2 无新文件；3 不是 PDF；4 目标已存在。
"""

import argparse
import json
import os
import shutil
import sys
import time

DEFAULT_DOWNLOADS = os.path.join(os.environ.get("USERPROFILE", ""), "Downloads", "dsh-browser")


def list_candidates(downloads, since_minutes):
    if not os.path.isdir(downloads):
        return []
    cutoff = time.time() - since_minutes * 60
    out = []
    for name in os.listdir(downloads):
        path = os.path.join(downloads, name)
        if not os.path.isfile(path):
            continue
        mtime = os.path.getmtime(path)
        if mtime >= cutoff:
            out.append((mtime, path))
    out.sort(reverse=True)
    return out


def main():
    ap = argparse.ArgumentParser(description="回收并归档自动化浏览器下载的 PDF")
    ap.add_argument("--name", help="目标文件名，如 2026_Author_Title.pdf")
    ap.add_argument("--dest", help="目标目录")
    ap.add_argument("--since-minutes", type=float, default=10.0, help="只看最近多少分钟内产生的下载")
    ap.add_argument("--downloads", default=DEFAULT_DOWNLOADS, help="驱动下载目录")
    ap.add_argument("--list", action="store_true", help="只列出候选，不归档")
    ap.add_argument("--dry-run", action="store_true", help="校验但不复制")
    args = ap.parse_args()

    cands = list_candidates(args.downloads, args.since_minutes)
    if args.list:
        print(json.dumps({
            "downloads_dir": args.downloads,
            "candidates": [
                {"path": p, "bytes": os.path.getsize(p),
                 "mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(m))}
                for m, p in cands
            ],
        }, ensure_ascii=False, indent=2))
        return 0

    if not cands:
        print(json.dumps({"error": "no-new-file", "downloads_dir": args.downloads,
                          "window_minutes": args.since_minutes}, ensure_ascii=False))
        return 2

    src = cands[0][1]
    with open(src, "rb") as f:
        head = f.read(4)
    if head != b"%PDF":
        print(json.dumps({"error": "not-a-pdf", "source": src,
                          "head_bytes": head.decode("latin-1")}, ensure_ascii=False))
        return 3

    if not args.name or not args.dest:
        print(json.dumps({"error": "missing-args", "hint": "需要 --name 和 --dest（或用 --list 先看）",
                          "source": src, "bytes": os.path.getsize(src)}, ensure_ascii=False))
        return 1

    os.makedirs(args.dest, exist_ok=True)
    dst = os.path.join(args.dest, args.name)
    if os.path.exists(dst):
        print(json.dumps({"error": "exists", "target": dst}, ensure_ascii=False))
        return 4

    if not args.dry_run:
        shutil.copy2(src, dst)

    print(json.dumps({
        "ok": True,
        "source": src,
        "bytes": os.path.getsize(src),
        "target": dst,
        "dry_run": bool(args.dry_run),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
