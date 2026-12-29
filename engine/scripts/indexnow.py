#!/usr/bin/env python3
"""向 IndexNow（Bing / Yandex / Seznam 等共享接口）主动提交当天新增的情报页，免账号、只验证站点 key 文件。"""
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT.parent / "dist"
BASE = "https://shiming-ai.github.io/crazy-friday/"
HOST = "shiming-ai.github.io"


def find_key():
    for p in DIST.glob("*.txt"):
        s = p.stem
        if 8 <= len(s) <= 128 and all(c.isalnum() or c == "-" for c in s):
            return s
    return None


def main():
    date = sys.argv[1] if len(sys.argv) > 1 else datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d")
    key = find_key()
    if not key:
        print("[indexnow] 没有找到站点 key 文件，跳过")
        return 0
    urls = [f"{BASE}i/{p.name}" for p in sorted((DIST / "i").glob(f"{date}-*.html"))]
    urls = [f"{BASE}"] + urls
    payload = json.dumps({
        "host": HOST,
        "key": key,
        "keyLocation": f"{BASE}{key}.txt",
        "urlList": urls[:10000],
    }).encode("utf-8")
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=payload,
                                 headers={"Content-Type": "application/json; charset=utf-8"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            print(f"[indexnow] 已提交 {len(urls)} 条 URL，HTTP {r.status}")
    except Exception as e:
        print(f"[indexnow] 提交失败（不影响发布）：{type(e).__name__}: {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
