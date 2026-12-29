#!/usr/bin/env python3
"""AI营 · 商业情报引擎 — 全球采集 / 来源核验 / 校验 / 构建（零第三方依赖）

用法:
  python3 scripts/radar.py --collect [--date YYYY-MM-DD]
  python3 scripts/radar.py --verify
  python3 scripts/radar.py --build
  python3 scripts/radar.py --all          # collect + verify + build

目录:
  data/candidates.json        候选池（近 7 天，带 collected / verify / score 线索）
  data/archive/YYYY-MM-DD.json 每日归档（按批次保存已发布内容，历史不覆盖）
  data/archive/index.json     归档索引
  data/db/used_urls.json      已用来源链接（跨日去重，避免重复推荐）
  data/db/opportunities.jsonl 商业机会库（逐条追加，可搜索 / 可分类）
  ../dist/editions.json       首页当前数据（由 build 生成）
  ../dist/archive/*.json      前端历史查询用归档
  ../dist/search.json         全站情报搜索索引
"""
import argparse
import concurrent.futures as cf
import email.utils
import hashlib
import html
import json
import re
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT.parent / "dist"
DATA = ROOT / "data"
ARCHIVE = DATA / "archive"
DB = DATA / "db"
CANDIDATES = DATA / "candidates.json"
USED_URLS = DB / "used_urls.json"
OPP_JSONL = DB / "opportunities.jsonl"
TZ = timezone(timedelta(hours=8))

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"


def now_cn():
    return datetime.now(TZ)


def load_json(p: Path, default=None):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def dump_json(p: Path, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(p)


# ---------------------------------------------------------------- 信息源
# 每个源独立失败：单源 403 / 超时 / 改版都不影响其它源。
RSS_SOURCES = [
    ("TechCrunch", "https://techcrunch.com/feed/", "en"),
    ("The Verge · AI", "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml", "en"),
    ("Ars Technica", "https://arstechnica.com/feed/", "en"),
    ("Wired", "https://www.wired.com/feed/rss", "en"),
    ("ReadWrite", "https://readwrite.com/feed/", "en"),
    ("Sifted", "https://sifted.eu/feed", "en"),
    ("Techmeme", "https://www.techmeme.com/feed.xml", "en"),
    ("Product Hunt", "https://www.producthunt.com/feed", "en"),
    ("OpenAI News", "https://openai.com/news/rss.xml", "en"),
    ("DEV Community", "https://dev.to/feed", "en"),
    ("Hacker News · Show HN", "https://hn.algolia.com/api/v1/search_by_date?tags=story&query=Show%20HN&numericFilters=created_at_i%3E{since},points%3E3&hitsPerPage=60", "json"),
    ("Hacker News · Agent", "https://hn.algolia.com/api/v1/search_by_date?tags=story&query=AI%20agent&numericFilters=created_at_i%3E{since}&hitsPerPage=60", "json"),
    ("Hacker News · Startup", "https://hn.algolia.com/api/v1/search_by_date?tags=story&query=startup&numericFilters=created_at_i%3E{since}&hitsPerPage=60", "json"),
    ("Hacker News · Revenue", "https://hn.algolia.com/api/v1/search_by_date?tags=story&query=revenue&numericFilters=created_at_i%3E{since}&hitsPerPage=60", "json"),
    ("Hacker News · Claude", "https://hn.algolia.com/api/v1/search_by_date?tags=story&query=Claude&numericFilters=created_at_i%3E{since}&hitsPerPage=60", "json"),
    ("Hacker News · Freelance", "https://hn.algolia.com/api/v1/search_by_date?tags=story&query=freelance&numericFilters=created_at_i%3E{since}&hitsPerPage=40", "json"),
    ("36氪", "https://www.36kr.com/feed", "zh"),
    ("量子位", "https://www.qbitai.com/feed", "zh"),
    ("InfoQ 中国", "https://www.infoq.cn/feed", "zh"),
    ("OSCHINA", "https://www.oschina.net/news/rss", "zh"),
    ("Solidot", "https://www.solidot.org/index.rss", "zh"),
    ("少数派", "https://sspai.com/feed", "zh"),
    ("爱范儿", "https://www.ifanr.com/feed", "zh"),
    ("雷锋网", "https://www.leiphone.com/feed", "zh"),
    ("IT之家", "https://www.ithome.com/rss/", "zh"),
]

AI_WORDS = re.compile(
    r"\b(ai|a\.i\.|gpt|chatgpt|claude|gemini|llm|agent|agents|automation|prompt|openai|anthropic|"
    r"copilot|midjourney|sora|mcp|rag|workflow|no-code|saas|api|plugin|indie hacker|side project)\b"
    r"|模型|智能体|自动化|大模型|提示词|开源|智能|算法|机器人|数字人|漫剧|短剧|插件|工作流",
    re.I,
)
MONEY_WORDS = re.compile(
    r"revenue|mrr|arr|pricing|monetiz|income|paid|subscription|profit|earning|sell|sales|launch|"
    r"funding|acquir|freelanc|client|customers|hire|hiring|bounty|gig|job|market|growth|startup|"
    r"indie|maker|business|licens|api pricing|token cost|cost",
    re.I,
)
MONEY_ZH = re.compile(
    r"变现|赚钱|收入|报价|接单|订阅|定价|利润|付费|融资|收购|上线|订单|客户|需求|招募|招聘|副业|"
    r"兼职|外包|创业|营收|成本|价格|商用|授权|落地|出海|电商|带货|直播|课程|社群|咨询|定制|开发|工具|"
    r"开源|发布|更新|合作|企业|市场|增长|变现|盈利|商业化|付费|会员"
)


def clean(s: str) -> str:
    s = re.sub(r"<[^>]+>", " ", html.unescape(s or ""))
    return re.sub(r"\s+", " ", s).strip()


def _published(pub: str):
    pub = (pub or "").strip()
    if not pub:
        return None
    try:
        return email.utils.parsedate_to_datetime(pub)
    except Exception:
        pass
    try:
        return datetime.fromisoformat(pub.replace("Z", "+00:00"))
    except Exception:
        return None


def canon_url(u: str) -> str:
    u = (u or "").strip()
    u = re.sub(r"^https?://(www\.)?", "", u, flags=re.I)
    u = re.sub(r"[?#].*$", "", u)
    return u.rstrip("/").lower()


def title_key(t: str) -> str:
    t = re.sub(r"[\s\W_]+", "", (t or "").lower())
    return hashlib.md5(t.encode("utf-8")).hexdigest()[:12]


def fetch(url: str, timeout: int = 12, ua: str = UA):
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def parse_feed(raw: bytes, lang: str):
    """兼容 RSS 2.0 / Atom，返回 [(title, link, published, summary)]"""
    out = []
    root = ET.fromstring(raw)
    for it in root.findall(".//item"):
        title = clean(it.findtext("title") or "")
        link = (it.findtext("link") or "").strip()
        desc = clean(it.findtext("description") or "")
        pub = it.findtext("pubDate") or it.findtext("{http://purl.org/dc/elements/1.1/}date") or ""
        if title and link:
            out.append((title, link, pub, desc))
    if not out:
        for it in root.findall(".//{http://www.w3.org/2005/Atom}entry"):
            title = clean(it.findtext("{http://www.w3.org/2005/Atom}title") or "")
            link = ""
            for le in it.findall("{http://www.w3.org/2005/Atom}link"):
                if le.get("rel") in (None, "alternate"):
                    link = le.get("href") or ""
                    break
            desc = clean(it.findtext("{http://www.w3.org/2005/Atom}summary") or it.findtext("{http://www.w3.org/2005/Atom}content") or "")
            pub = it.findtext("{http://www.w3.org/2005/Atom}published") or it.findtext("{http://www.w3.org/2005/Atom}updated") or ""
            if title and link:
                out.append((title, link, pub, desc))
    return out


def parse_hn(raw: bytes):
    data = json.loads(raw.decode("utf-8", "replace"))
    out = []
    for h in data.get("hits", []):
        title = clean(h.get("title") or "")
        url = h.get("url") or f"https://news.ycombinator.com/item?id={h.get('objectID')}"
        desc = clean(f"{h.get('points', 0)} points · {h.get('num_comments', 0)} comments · " + (h.get("story_text") or ""))[:400]
        out.append((title, url, h.get("created_at") or "", desc))
    return out


def fetch_source(src, since_epoch):
    name, url, lang = src
    u = url.replace("{since}", str(since_epoch))
    raw = fetch(u, timeout=14)
    try:
        rows = parse_hn(raw) if lang == "json" else parse_feed(raw, lang)
    except Exception:
        rows = []
    return name, rows


def collect(days: int = 3):
    """并发抓取全部信息源，按 AI × 商业 过滤、去重、保留近 N 天。"""
    now = datetime.now(timezone.utc)
    since_epoch = int((now - timedelta(days=days)).timestamp())
    today = now.astimezone(TZ).strftime("%Y-%m-%d")
    prev = load_json(CANDIDATES, {"updated": None, "items": [], "sources": {}}) or {"items": []}
    old_items = prev.get("items") or []
    by_canon = {canon_url(i["link"]): i for i in old_items if i.get("link")}
    by_title = {i.get("tkey") or title_key(i.get("title", "")): i for i in old_items}
    stats = {}
    new_count = 0
    errors = []
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(fetch_source, s, since_epoch): s[0] for s in RSS_SOURCES}
        for fut in cf.as_completed(futs, timeout=90):
            name = futs[fut]
            try:
                name, rows = fut.result()
            except Exception as e:  # 单源失败不影响其它源
                errors.append(f"{name}: {type(e).__name__}")
                stats[name] = {"ok": 0, "err": str(e)[:80]}
                continue
            kept = 0
            for title, link, pub, desc in rows:
                if not title or not link.startswith(("http://", "https://")):
                    continue
                dt = _published(pub)
                if dt is not None:
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=timezone.utc)
                    if (now - dt).days > days or dt > now + timedelta(hours=6):
                        continue
                hay = title + " " + desc
                if not AI_WORDS.search(hay):
                    continue
                if not (MONEY_WORDS.search(hay) or MONEY_ZH.search(hay)):
                    continue
                cu, tk = canon_url(link), title_key(title)
                if cu in by_canon or tk in by_title:
                    continue
                item = {
                    "source": name,
                    "title": title[:180],
                    "link": link,
                    "published": pub,
                    "summary": desc[:360],
                    "collected": today,
                    "tkey": tk,
                }
                by_canon[cu] = item
                by_title[tk] = item
                old_items.append(item)
                kept += 1
                new_count += 1
            stats[name] = {"ok": kept}
    # 只保留最近 7 天采集的候选，防止候选池无限膨胀
    cutoff = (now.astimezone(TZ) - timedelta(days=7)).strftime("%Y-%m-%d")
    old_items = [i for i in old_items if (i.get("collected") or today) >= cutoff]
    out = {"updated": now.isoformat(timespec="seconds"), "items": old_items, "sources": stats, "errors": errors}
    dump_json(CANDIDATES, out)
    print(f"[collect] 新候选 {new_count} 条，池内 {len(old_items)} 条，失败源 {len(errors)} 个")
    for k, v in stats.items():
        if v.get("err"):
            print(f"  ! {k}: {v['err'][:60]}")
    return out


# ---------------------------------------------------------------- 来源核验
VERIFY_CACHE = DATA / "verify_cache.json"


def verify_one(item, timeout=8):
    url = item["link"]
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            code = r.status
            final = r.geturl()
            raw = r.read(200_000)
        page_title = ""
        m = re.search(rb"<title[^>]*>(.*?)</title>", raw, re.I | re.S)
        if m:
            page_title = clean(m.group(1).decode("utf-8", "replace"))[:200]
        ok = 200 <= code < 400 or code in (401, 403, 429)
        return {
            "ok": ok, "status": code, "finalUrl": final, "pageTitle": page_title,
            "titleMatch": _title_overlap(item.get("title", ""), page_title),
            "checkedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
    except urllib.error.HTTPError as e:
        ok = e.code in (401, 403, 429)
        return {"ok": ok, "status": e.code, "finalUrl": url, "pageTitle": "", "titleMatch": None,
                "checkedAt": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    except Exception as e:
        return {"ok": False, "status": 0, "error": type(e).__name__, "checkedAt": datetime.now(timezone.utc).isoformat(timespec="seconds")}


def _title_overlap(a: str, b: str):
    if not a or not b:
        return None
    la = set(re.findall(r"[a-z0-9]{3,}", a.lower())) | {a[i:i + 2] for i in range(len(a) - 1) if "\u4e00" <= a[i] <= "\u9fff"}
    lb = set(re.findall(r"[a-z0-9]{3,}", b.lower())) | {b[i:i + 2] for i in range(len(b) - 1) if "\u4e00" <= b[i] <= "\u9fff"}
    if not la or not lb:
        return None
    return round(len(la & lb) / len(la), 2)


def verify(limit: int = 400, refresh_hours: int = 24):
    """对候选池里近 3 天未核验的条目做真实 HTTP 访问；结果写回 candidates.json。"""
    cand = load_json(CANDIDATES, {"items": []})
    items = cand.get("items") or []
    today = now_cn().strftime("%Y-%m-%d")
    recent = [i for i in items if i.get("collected", "") >= (now_cn() - timedelta(days=3)).strftime("%Y-%m-%d")]
    recent.sort(key=lambda x: (x.get("collected", ""), x.get("published", "")), reverse=True)
    todo = []
    now = datetime.now(timezone.utc)
    for it in recent:
        v = it.get("verify")
        if v and v.get("checkedAt"):
            try:
                age = (now - datetime.fromisoformat(v["checkedAt"])).total_seconds() / 3600
                if age < refresh_hours:
                    continue
            except Exception:
                pass
        todo.append(it)
        if len(todo) >= limit:
            break
    if not todo:
        print("[verify] 没有需要核验的候选")
        return cand
    ok_n = 0
    with cf.ThreadPoolExecutor(max_workers=10) as ex:
        for it, v in zip(todo, ex.map(verify_one, todo)):
            it["verify"] = v
            it["collected"] = it.get("collected") or today
            if v.get("ok"):
                ok_n += 1
    dump_json(CANDIDATES, cand)
    print(f"[verify] 核验 {len(todo)} 条，可达 {ok_n} 条，不可达 {len(todo) - ok_n} 条")
    return cand


# ---------------------------------------------------------------- 校验
CATS = ["收入案例", "工具新品", "平台规则", "需求信号", "玩法拆解", "风险提示", "产业观察"]
REQUIRED = ("id", "cat", "title", "why", "event", "insight", "metric", "customer", "cost", "time",
            "level", "pricing", "risk", "score", "source", "steps", "tools", "channels")
MIN_LEN = {"title": 8, "event": 16, "insight": 16, "customer": 12, "pricing": 8, "risk": 14, "cost": 3, "time": 2, "metric": 8}
URL_OK = re.compile(r"^https?://[^\s]+$")


def validate(data, require_full_day: bool = False) -> list:
    """严格校验：字段齐全 + 有最小信息量 + 来源/链接合格 + 无重复链接。"""
    errors = []
    eds = data.get("editions") or []
    if not eds:
        errors.append("editions 为空")
    if require_full_day and len({e.get("id") for e in eds}) < 3:
        errors.append("未满一天三批")
    ids, urls = set(), set()
    for ed in eds:
        if not ed.get("id") or not ed.get("time"):
            errors.append(f"批次缺少 id/time: {ed.get('name')}")
        if ed.get("id") not in ("am", "noon", "pm"):
            errors.append(f"批次 id 非 am/noon/pm: {ed.get('id')}")
        for it in ed.get("items") or []:
            iid = it.get("id") or "(无 id)"
            for k in REQUIRED:
                v = it.get(k)
                if v is None or v == "" or v == []:
                    errors.append(f"{iid} 缺少字段 {k}")
            for k, n in MIN_LEN.items():
                if isinstance(it.get(k), str) and 0 < len(it[k].strip()) < n:
                    errors.append(f"{iid} 字段 {k} 过短（{len(it[k].strip())} < {n}）")
            if it.get("cat") not in CATS:
                errors.append(f"{iid} 赛道不在允许范围: {it.get('cat')}")
            if iid in ids:
                errors.append(f"id 重复: {iid}")
            ids.add(iid)
            steps = it.get("steps") or []
            if not isinstance(steps, list) or len(steps) < 3:
                errors.append(f"{iid} 今天可执行步骤少于 3 步")
            tools = it.get("tools") or []
            if not isinstance(tools, list) or not tools:
                errors.append(f"{iid} 缺少工具与入口")
            else:
                for t in tools:
                    if not isinstance(t, dict) or not t.get("name") or not t.get("entry"):
                        errors.append(f"{iid} 工具条目缺 name/entry")
                    elif str(t.get("entry", "")).startswith("http") and not URL_OK.match(t["entry"]):
                        errors.append(f"{iid} 工具入口链接格式错误")
            ch = it.get("channels")
            if not ch or (isinstance(ch, list) and not any(str(c).strip() for c in ch)):
                errors.append(f"{iid} 缺少获客渠道")
            s = it.get("source") or {}
            if not s.get("name") or not s.get("url"):
                errors.append(f"{iid} 缺少来源 name/url")
            elif not URL_OK.match(str(s.get("url"))):
                errors.append(f"{iid} 来源不是 http(s) 链接")
            elif canon_url(s["url"]) in urls:
                errors.append(f"{iid} 来源链接重复: {s['url']}")
            urls.add(canon_url(s.get("url", "")))
            try:
                sc = float(it.get("score"))
                if not 0 <= sc <= 10:
                    errors.append(f"{iid} 评分越界: {sc}")
            except (TypeError, ValueError):
                errors.append(f"{iid} 评分不是数字")
            if it.get("verify") and not it["verify"].get("ok"):
                errors.append(f"{iid} 来源未通过核验: {s.get('url')}")
    return errors


# ---------------------------------------------------------------- 归档读写
BATCHES = [
    {"id": "am", "name": "早报", "time": "08:00", "theme": "海外收入与资本",
     "desc": "隔夜海外收入案例、资本动向与一人公司产品。"},
    {"id": "noon", "name": "午报", "time": "12:30", "theme": "国内平台 · 需求与接单",
     "desc": "国内平台规则、真实报价与能接到的活。"},
    {"id": "pm", "name": "晚报", "time": "19:30", "theme": "开源工具与落地工作流",
     "desc": "开源工具、AI 工作流与可以今晚就试的产线。"},
]


def slot_dt(date_str: str, slot_id: str) -> datetime:
    """北京时间某日某批次的发布时刻。"""
    t = next(b["time"] for b in BATCHES if b["id"] == slot_id)
    hh, mm = map(int, t.split(":"))
    d = datetime.strptime(date_str, "%Y-%m-%d")
    return d.replace(hour=hh, minute=mm, tzinfo=TZ)


def load_day(date_str: str):
    p = ARCHIVE / f"{date_str}.json"
    return load_json(p) if p.exists() else None


def save_day(date_obj):
    date_str = date_obj["date"]
    # 归档只追加、不丢历史批次：已有批次全部保留
    old = load_day(date_str)
    merged = {}
    if old:
        for e in old.get("editions", []):
            merged[e["id"]] = e
    for e in date_obj.get("editions", []):
        merged[e["id"]] = e
    editions = [merged[b["id"]] for b in BATCHES if b["id"] in merged]
    out = {
        "date": date_str,
        "updatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "model": date_obj.get("model") or (old or {}).get("model", ""),
        "backfilled": bool(date_obj.get("backfilled") or (old or {}).get("backfilled", False)),
        "editions": editions,
    }
    dump_json(ARCHIVE / f"{date_str}.json", out)
    return out


def archive_dates():
    out = []
    if ARCHIVE.exists():
        for p in sorted(ARCHIVE.glob("*.json"), reverse=True):
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", p.stem):
                continue
            d = load_json(p)
            if not d or not d.get("editions"):
                continue
            items = sum(len(e.get("items") or []) for e in d["editions"])
            out.append({
                "date": d["date"],
                "count": items,
                "batches": [e["id"] for e in d["editions"]],
                "backfilled": bool(d.get("backfilled")),
            })
    return out


def record_used_urls(date_obj):
    today = date_obj["date"]
    used = load_json(USED_URLS, {}) or {}
    for e in date_obj.get("editions", []):
        for it in e.get("items", []):
            u = canon_url((it.get("source") or {}).get("url", ""))
            if u:
                used[u] = today
    # 只保留近 45 天，文件不膨胀
    cutoff = (now_cn() - timedelta(days=45)).strftime("%Y-%m-%d")
    used = {k: v for k, v in used.items() if v >= cutoff}
    dump_json(USED_URLS, used)


def append_opportunities(date_obj):
    """长期积累：把每条情报逐条追加进机会库（按 id 去重，可重跑）。"""
    OPP_JSONL.parent.mkdir(parents=True, exist_ok=True)
    have = set()
    if OPP_JSONL.exists():
        for line in OPP_JSONL.read_text(encoding="utf-8").splitlines():
            try:
                have.add(json.loads(line)["uid"])
            except Exception:
                pass
    rows = []
    for e in date_obj.get("editions", []):
        for it in e.get("items", []):
            uid = f"{date_obj['date']}-{e['id']}-{it['id']}"
            if uid in have:
                continue
            rows.append({
                "uid": uid, "date": date_obj["date"], "batch": e["id"], "batchName": e["name"],
                "cat": it["cat"], "title": it["title"], "event": it.get("event", ""),
                "insight": it.get("insight", ""), "customer": it.get("customer", ""),
                "tools": it.get("tools", []), "cost": it.get("cost", ""), "pricing": it.get("pricing", ""),
                "channels": it.get("channels", []), "risk": it.get("risk", ""), "score": it.get("score"),
                "source": it.get("source", {}),
            })
    if rows:
        with OPP_JSONL.open("a", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    # 汇总索引（按赛道 / 按日期）
    all_rows = [json.loads(l) for l in OPP_JSONL.read_text(encoding="utf-8").splitlines()] if OPP_JSONL.exists() else []
    cats = {}
    for r in all_rows:
        cats[r.get("cat", "")] = cats.get(r.get("cat", ""), 0) + 1
    dump_json(DB / "opportunities_index.json", {
        "updatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "total": len(all_rows), "byCat": cats,
        "byDate": {d["date"]: d["count"] for d in archive_dates()},
    })
    return len(rows)


# ---------------------------------------------------------------- 构建前端数据
def room_payload(data) -> dict:
    """写进 ../dist/editions.json 的首页数据。"""
    return data


def build():
    dates = archive_dates()
    if not dates:
        print("[build] 还没有任何归档", file=sys.stderr)
        return 1
    latest_date = dates[0]["date"]
    day = load_day(latest_date)
    errors = validate({"editions": day["editions"]})
    if errors:
        for e in errors:
            print(f"[error] {e}", file=sys.stderr)
        print(f"[build] 校验失败：{len(errors)} 处，保留上一版前端数据", file=sys.stderr)
        return 1

    # 全部归档校验 + 写入 dist/archive 与搜索索引
    search = []
    db_items = []
    ok_days = []
    page_rows = []
    for d in dates:
        obj = load_day(d["date"])
        errs = validate(obj)
        if errs:
            print(f"[warn] {d['date']} 归档校验失败，跳过：{errs[:3]}", file=sys.stderr)
            continue
        ok_days.append(d)
        dump_json(DIST / "archive" / f"{d['date']}.json", obj)
        for e in reversed(obj["editions"]):
            for it in e["items"]:
                page_rows.append((obj, e, it))
        for e in obj["editions"]:
            for it in e["items"]:
                tools = " ".join(f"{t.get('name', '')} {t.get('use', '')}" for t in it.get("tools") or [])
                search.append({
                    "d": obj["date"], "b": e["id"], "id": it["id"], "t": it["title"], "c": it["cat"],
                    "s": it["score"], "k": f"{it.get('event', '')} {it.get('insight', '')} {it.get('customer', '')} {tools} {it.get('pricing', '')}"[:260],
                    "src": (it.get("source") or {}).get("name", ""),
                })
                db_items.append(it)
    if not ok_days:
        print("[build] 没有通过校验的归档", file=sys.stderr)
        return 1

    archive_meta = {
        "updatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "dates": ok_days,
        "days": len(ok_days),
        "items": sum(d["count"] for d in ok_days),
    }
    dump_json(DIST / "archive" / "index.json", archive_meta)
    search.sort(key=lambda x: (x["d"], x["b"]), reverse=True)
    dump_json(DIST / "search.json", {"builtAt": datetime.now(timezone.utc).isoformat(timespec="seconds"), "items": search})

    # 首页当前数据：最新日期（只包含已发布批次 —— 归档中本来就只有已发布批次）
    data = {
        "date": latest_date,
        "builtAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "updatedAt": day.get("updatedAt") or datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "via": day.get("model", ""),
        "backfilled": bool(day.get("backfilled")),
        "schedule": {
            "timezone": "Asia/Shanghai",
            "slots": [{"id": b["id"], "name": b["name"], "time": b["time"], "theme": b["theme"]} for b in BATCHES],
        },
        "archive": archive_meta,
        "scoreNote": "AI营评分（满分 10）为需求明确度、启动成本、时效性、可复制性的编辑判断，不是收益承诺。",
        "editions": day["editions"],
    }
    errs = validate(data)
    if errs:
        for e in errs:
            print(f"[error] {e}", file=sys.stderr)
        return 1
    dump_json(DIST / "editions.json", data)
    data["builtAt"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    (ROOT / "editions.js").write_text("window.RADAR = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")
    n = sum(len(e["items"]) for e in data["editions"])
    try:
        import sitepages
        stats = sitepages.build(page_rows)
        print(f"[build] 静态页 {stats['pages']} 个、sitemap {stats['sitemap']} 条、RSS {stats['feed']} 条")
    except Exception as e:
        print(f"[warn] 静态页生成失败（不影响首页）：{type(e).__name__}: {e}", file=sys.stderr)
    print(f"[build] 首页数据 {latest_date}：{len(data['editions'])} 批 {n} 条；归档 {archive_meta['days']} 天 {archive_meta['items']} 条；搜索索引 {len(search)} 条")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--collect", action="store_true")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--days", type=int, default=3)
    args = ap.parse_args()
    if args.all or args.collect:
        collect(days=args.days)
    if args.all or args.verify:
        verify()
    if args.all or args.build:
        sys.exit(build())
    if not (args.collect or args.verify or args.build):
        ap.print_help()
        sys.exit(1)
