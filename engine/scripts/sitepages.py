#!/usr/bin/env python3
"""站点静态化：为每条情报生成可被搜索引擎索引、可直接分享的独立页面，并产出 sitemap / robots / RSS。

由 radar.build() 在每次发布后调用；只读归档数据，不改变任何已有文件结构。
"""
import html
import json
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path

BASE = "https://shiming-ai.github.io/crazy-friday/"
SITE_NAME = "Crazy Friday · AI营"
ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT.parent / "dist"


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def money(s):
    return esc(s)


CSS = """
:root{color-scheme:dark}
*{box-sizing:border-box}
html,body{margin:0}
body{background:#070b0a;color:#e9f2ed;font:15px/1.65 system-ui,-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;-webkit-font-smoothing:antialiased}
a{color:#8bf3c1;text-decoration:none}
a:hover{text-decoration:underline}
.top{position:sticky;top:0;z-index:5;display:flex;align-items:center;justify-content:space-between;gap:12px;padding:10px 18px;background:#070b0aee;border-bottom:1px solid #1a2622;backdrop-filter:blur(8px)}
.top .brand{display:flex;align-items:center;gap:8px;color:#f3f9f6;font-weight:700;letter-spacing:-.02em}
.top .brand img{width:26px;height:24px}
.top .back{font-size:13px;color:#a8c4b9;padding:8px 0}
main{max-width:760px;margin:0 auto;padding:26px 18px 60px}
.crumb{display:flex;flex-wrap:wrap;gap:6px;align-items:center;color:#84a89b;font-size:12.5px;letter-spacing:.02em}
.crumb b{color:#8bf3c1;font-weight:600}
h1{font-size:clamp(25px,4.4vw,36px);line-height:1.24;letter-spacing:-.035em;margin:12px 0 10px;text-wrap:balance}
.lead{font-size:17px;line-height:1.65;color:#cfe0d8;margin:0 0 6px}
.source{display:inline-flex;align-items:center;gap:6px;margin:8px 0 0;font-size:13px;color:#8bf3c1;word-break:break-all}
.sec{margin-top:22px;padding-top:18px;border-top:1px solid #182520}
.sec h2{font-size:12px;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:#79d7ae;margin:0 0 7px}
.sec p{margin:0;font-size:16px;line-height:1.78;color:#d3e0d9}
.sec.two{display:grid;grid-template-columns:1fr 1fr;gap:18px}
.sec.two>div+div{padding-left:18px;border-left:1px solid #182520}
ul.clean{list-style:none;margin:0;padding:0;display:grid;gap:8px}
ul.clean li{font-size:15.5px;line-height:1.65;color:#d3e0d9}
ul.tools li b{color:#fff;font-weight:650}
ul.tools code{font:12.5px/1.5 ui-monospace,SFMono-Regular,Menlo,monospace;color:#8fd8b8;background:#0b1310;border:1px solid #1d2f28;padding:2px 6px;border-radius:6px;margin:0 4px;word-break:break-all}
.chips{display:flex;flex-wrap:wrap;gap:7px;margin:0;padding:0;list-style:none}
.chips li{font-size:13px;padding:6px 11px;border:1px solid #22362e;border-radius:999px;background:#0b1310;color:#c1e3d5}
ol.steps{margin:0;padding-left:21px}
ol.steps li{font-size:16px;line-height:1.75;color:#d3e0d9;margin:6px 0;padding-left:3px}
ol.steps li::marker{color:#7fd9b0;font-weight:700}
.score{margin-top:24px;padding:14px 16px;border:1px solid #1c2c26;border-radius:14px;background:#0b1210;color:#93aba1;font-size:12.5px;line-height:1.65}
.score b{color:#8bf3c1}
.pager{display:flex;gap:10px;justify-content:space-between;margin-top:22px;flex-wrap:wrap}
.pager a{flex:1 1 220px;min-width:0;display:block;padding:13px 15px;border:1px solid #1f302a;border-radius:14px;background:#0b1210;color:#d7e7df;font-size:13.5px;line-height:1.5}
.pager a small{display:block;color:#7f9a8f;font-size:11.5px;margin-bottom:3px;letter-spacing:.04em}
.pager a:hover{border-color:#356453;text-decoration:none}
.cta{display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap;margin-top:26px;padding:18px;border:1px solid #1f3a30;border-radius:16px;background:linear-gradient(140deg,#0e1a16,#0a100e)}
.cta b{display:block;font-size:16px;color:#f2faf6}
.cta span{font-size:13px;color:#9bb5aa}
.cta a{flex:none;padding:11px 15px;border-radius:11px;background:#8bf0be;color:#06130d;font-weight:700;font-size:14px}
.cta a:hover{text-decoration:none;background:#a6ffd2}
footer{margin-top:34px;padding-top:16px;border-top:1px solid #16221d;color:#6f867c;font-size:12px;display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}
@media(max-width:640px){
  main{padding:20px 15px 44px}
  .lead{font-size:16px}
  .sec p,ol.steps li{font-size:15.5px}
  .sec.two{grid-template-columns:1fr;gap:14px}
  .sec.two>div+div{padding-left:0;border-left:0;border-top:1px solid #182520;padding-top:14px}
}
"""


def sec(title, text):
    return f'<div class="sec"><h2>{esc(title)}</h2><p>{esc(text or "—")}</p></div>'


def slot_file(day, it):
    return f"{day['date']}-{it['id']}.html"


def page_html(day, ed, it, prev_row, next_row):
    date = day["date"]
    url = f"{BASE}i/{slot_file(day, it)}"
    src = it.get("source") or {}
    src_html = ""
    if src.get("url"):
        pub = f" · {esc(str(src.get('published'))[:16])}" if src.get("published") else ""
        src_html = (f'<a class="source" href="{esc(src["url"])}" target="_blank" rel="noopener noreferrer">'
                    f'{esc(src.get("name") or "原文")}{pub} · 查看原始来源 ↗</a>')
    tools_html = ""
    for t in it.get("tools") or []:
        entry = t.get("entry") or ""
        use = f" — {esc(t.get('use'))}" if t.get("use") else ""
        if entry.startswith("http"):
            entry_html = f' <a href="{esc(entry)}" target="_blank" rel="noopener noreferrer"><code>{esc(entry)}</code></a>'
        elif entry:
            entry_html = f" <code>{esc(entry)}</code>"
        else:
            entry_html = ""
        tools_html += f"<li><b>{esc(t.get('name'))}</b>{entry_html}{use}</li>"
    chips = "".join(f"<li>{esc(c)}</li>" for c in (it.get("channels") or []))
    steps = "".join(f"<li>{esc(s)}</li>" for s in (it.get("steps") or []))
    desc = (it.get("why") or "").strip() or (it.get("insight") or "")[:120]
    desc_meta = esc(desc[:150])
    ld = {
        "@context": "https://schema.org",
        "@type": "NewsArticle",
        "headline": it.get("title"),
        "description": desc,
        "datePublished": ed.get("publishedAt") or f"{date}T00:00:00+08:00",
        "dateModified": ed.get("publishedAt") or f"{date}T00:00:00+08:00",
        "inLanguage": "zh-CN",
        "articleSection": it.get("cat"),
        "author": {"@type": "Organization", "name": "Crazy Friday · AI营"},
        "publisher": {"@type": "Organization", "name": "Crazy Friday"},
        "mainEntityOfPage": {"@type": "WebPage", "@id": url},
        "isPartOf": {"@type": "WebSite", "name": SITE_NAME, "url": BASE},
    }
    ld_json = json.dumps(ld, ensure_ascii=False)

    prev_html = (f'<a href="{esc(slot_file(prev_row[0], prev_row[2]))}"><small>← 上一条</small>{esc(prev_row[2]["title"])}</a>'
                 if prev_row else '<a hidden></a>')
    next_html = (f'<a href="{esc(slot_file(next_row[0], next_row[2]))}"><small>下一条 →</small>{esc(next_row[2]["title"])}</a>'
                 if next_row else '<a hidden></a>')

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(it.get("title"))} · AI营情报</title>
<meta name="description" content="{desc_meta}">
<link rel="canonical" href="{esc(url)}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="{esc(SITE_NAME)}">
<meta property="og:title" content="{esc(it.get("title"))}">
<meta property="og:description" content="{desc_meta}">
<meta property="og:url" content="{esc(url)}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="../friday.svg">
<link rel="alternate" type="application/rss+xml" title="AI营每日情报" href="../feed.xml">
<style>{CSS}</style>
<script type="application/ld+json">{ld_json}</script>
</head>
<body>
<header class="top">
  <a class="brand" href="../index.html"><img src="../friday.svg" alt="">Crazy Friday</a>
  <a class="back" href="../index.html?date={esc(date)}&amp;slot={esc(ed.get("id"))}#studio26">← 回到 AI 营情报</a>
</header>
<main>
<article>
  <div class="crumb"><span>{esc(date[5:].replace("-", "."))} {esc(ed.get("name"))} {esc(ed.get("time"))}</span><span>·</span><b>{esc(it.get("cat"))}</b><span>·</span><span>AI营评分 {esc(round(float(it.get("score") or 0) * 10) / 10)}</span></div>
  <h1>{esc(it.get("title"))}</h1>
  <p class="lead">{esc(it.get("why"))}</p>
  <div class="sec"><h2>发生了什么</h2><p>{esc(it.get("event") or "—")}</p>{src_html}</div>
  {sec("信息差与商业价值", it.get("insight"))}
  {sec("目标客户与真实需求", it.get("customer"))}
  <div class="sec"><h2>工具与入口</h2><ul class="clean tools">{tools_html}</ul></div>
  <div class="sec two"><div><h2>启动成本</h2><p>{esc(it.get("cost") or "—")}</p></div><div><h2>上手时间</h2><p>{esc(it.get("time") or "—")} · {esc(it.get("level") or "入门")}</p></div></div>
  {sec("可测试的收费方式", it.get("pricing"))}
  <div class="sec"><h2>获客渠道</h2><ul class="chips">{chips}</ul></div>
  <div class="sec"><h2>今天就能做</h2><ol class="steps">{steps}</ol></div>
  {sec("风险与验证", it.get("risk"))}
  {sec("关键数据", it.get("metric"))}
  <div class="score"><b>说明：</b>AI营评分与「可测试收费」是编辑判断和待验证假设，不是收益承诺；动手前请自行核对原始来源与平台规则。</div>
  <div class="pager">{prev_html}{next_html}</div>
  <div class="cta"><div><b>每天 08:00 / 12:30 / 19:30 三批，每批 10 条</b><span>具体事件 · 信息差 · 客户 · 工具入口 · 成本 · 收费 · 获客 · 今天就能做</span></div><a href="../subscribe.html?from=item&amp;ref={esc(date)}-{esc(it["id"])}">开通年度订阅 ¥299/年 →</a></div>
</article>
<footer>
  <span>© Crazy Friday · AI 营每日商业情报</span>
  <a href="../index.html?from=item&amp;ref={esc(date)}-{esc(it["id"])}#contact43">联系时铭 →</a>
</footer>
</main>
</body>
</html>
"""


BRIEF_CSS = """
.kicker{font-size:12px;letter-spacing:.14em;color:#79d7ae;font-weight:700}
h1.bh{font-size:clamp(30px,6vw,46px);line-height:1.06;letter-spacing:-.045em;margin:10px 0 8px}
.bmeta{display:flex;flex-wrap:wrap;gap:6px 16px;color:#84a89b;font-size:13px}
.secttl{font-size:12px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;color:#79d7ae;margin:26px 0 10px}
.picks{display:grid;gap:14px}
.pick{display:block;padding:18px 18px 16px;border:1px solid #1f3a30;border-radius:18px;background:linear-gradient(150deg,#0f1d18,#0a110f);color:inherit}
.pick:hover{text-decoration:none;border-color:#3b7a63}
.pick .pk{display:flex;align-items:center;gap:9px;font-size:12px;color:#84a89b}
.pick .num{font-weight:800;color:#8bf3c1;font-size:13px}
.pick .cat{padding:3px 10px;border:1px solid #24443a;border-radius:999px}
.pick .sc{margin-left:auto;color:#8bf3c1;font-weight:700}
.pick h3{font-size:clamp(20px,3.4vw,26px);line-height:1.3;letter-spacing:-.03em;margin:10px 0 6px;color:#f3faf6}
.pick .pw{color:#cfe0d8;font-size:15.5px;line-height:1.65;margin:0 0 12px}
.pick dl{display:grid;gap:10px;margin:0 0 12px}
.pick dt{font-size:11px;letter-spacing:.1em;color:#79d7ae;font-weight:700;margin-bottom:2px}
.pick dd{margin:0;font-size:14.5px;line-height:1.68;color:#c6d8ce;overflow-wrap:anywhere}
.pick .go{font-size:13px;color:#8bf3c1}
.bgrp{margin-top:24px}
.bgrp h2{display:flex;align-items:baseline;gap:10px;font-size:19px;letter-spacing:-.02em;margin:0 0 10px;color:#f3faf6}
.bgrp h2 small{font-size:12.5px;color:#84a89b;font-weight:500}
.blist{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:minmax(0,1fr);gap:8px}
.blist li{min-width:0}
.blist a{display:flex;gap:12px;align-items:center;padding:12px 14px;border:1px solid #1a2a24;border-radius:13px;background:#0a110f;color:inherit}
.blist a:hover{border-color:#356453;text-decoration:none}
.blist .bi{flex:1;min-width:0}
.blist b{display:block;font-size:15px;line-height:1.45;color:#eaf4ef;font-weight:650}
.blist small{display:block;font-size:12.5px;color:#7f9a8f;margin-top:3px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.blist .arr{color:#8bf3c1;flex:none}
@media(max-width:640px){
  .pick{padding:16px 15px 14px;border-radius:16px}
  .pick .pw{font-size:15px}
  .pick dd{font-size:14px}
  .blist b{font-size:14.5px}
}
"""

_WD = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]


def short(s, n=60):
    t = " ".join(str(s if s is not None else "").split())
    return t if len(t) <= n else t[: n - 1] + "…"


def date_cn(date):
    y, m, d = date.split("-")
    try:
        wd = _WD[datetime.strptime(date, "%Y-%m-%d").weekday()]
    except Exception:
        wd = ""
    return f"{int(m)} 月 {int(d)} 日" + (f" · {wd}" if wd else "")


def brief_html(day):
    """一天的每日简报：今日看点（按评分 Top3）+ 按批次列出全部；返回 HTML 字符串或 None。"""
    date = day["date"]
    url = f"{BASE}brief/{date}.html"
    eds = [e for e in (day.get("editions") or []) if (e.get("items") or [])]
    rows = [(ed, it) for ed in eds for it in ed["items"]]
    if not rows:
        return None
    total = len(rows)
    top = sorted(rows, key=lambda x: float(x[1].get("score") or 0), reverse=True)[:3]

    picks = ""
    for i, (ed, it) in enumerate(top, 1):
        u = f"../i/{esc(slot_file(day, it))}"
        step0 = (it.get("steps") or [""])[0]
        dl = []
        if it.get("insight"):
            dl.append(f'<div><dt>信息差与商业价值</dt><dd>{esc(it["insight"])}</dd></div>')
        if step0:
            dl.append(f'<div><dt>今天就能做</dt><dd>{esc(step0)}</dd></div>')
        if it.get("pricing"):
            dl.append(f'<div><dt>可测试的收费方式</dt><dd>{esc(it["pricing"])}</dd></div>')
        picks += (
            f'<a class="pick" href="{u}">'
            f'<div class="pk"><span class="num">{i:02d}</span><span class="cat">{esc(it.get("cat"))}</span>'
            f'<span class="sc">{esc(round(float(it.get("score") or 0), 1))}</span></div>'
            f'<h3>{esc(it.get("title"))}</h3>'
            f'<p class="pw">{esc(it.get("why"))}</p>'
            f'<dl>{"".join(dl)}</dl>'
            f'<span class="go">读完整拆解 →</span></a>'
        )

    groups = ""
    for ed in sorted(eds, key=lambda e: str(e.get("time") or "")):
        its = sorted(ed.get("items") or [], key=lambda x: float(x.get("score") or 0), reverse=True)
        lis = ""
        for it in its:
            lis += (
                f'<li><a href="../i/{esc(slot_file(day, it))}">'
                f'<span class="bi"><b>{esc(it.get("title"))}</b>'
                f'<small>{esc(it.get("cat"))} · {esc(round(float(it.get("score") or 0), 1))} · {esc(short(it.get("why"), 48))}</small></span>'
                f'<span class="arr">→</span></a></li>'
            )
        groups += (
            f'<section class="bgrp"><h2>{esc(ed.get("name"))}'
            f'<small>{esc(ed.get("time"))} · {len(its)} 条</small></h2>'
            f'<ol class="blist">{lis}</ol></section>'
        )

    desc = f"{date_cn(date)} 每日商业情报简报：已更新 {len(eds)} 批共 {total} 条，含今日看点、信息差、可测试收费与今天就能做的动作。"
    ld = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": f"AI营每日简报 · {date}",
        "url": url,
        "numberOfItems": total,
        "itemListElement": [
            {"@type": "ListItem", "position": i, "url": f"{BASE}i/{slot_file(day, it)}", "name": it.get("title")}
            for i, (ed, it) in enumerate(top, 1)
        ],
    }
    ld_json = json.dumps(ld, ensure_ascii=False)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(date_cn(date))} 每日简报 · AI营商业情报</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(url)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{esc(SITE_NAME)}">
<meta property="og:title" content="{esc(date_cn(date))} 每日简报 · AI营商业情报">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(url)}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="../friday.svg">
<link rel="alternate" type="application/rss+xml" title="AI营每日情报" href="../feed.xml">
<style>{CSS}{BRIEF_CSS}</style>
<script type="application/ld+json">{ld_json}</script>
</head>
<body>
<header class="top">
  <a class="brand" href="../index.html"><img src="../friday.svg" alt="">Crazy Friday</a>
  <a class="back" href="../index.html#studio26">← 打开 AI 营情报</a>
</header>
<main>
  <div class="kicker">DAILY BRIEF · AI 营每日商业情报</div>
  <h1 class="bh">{esc(date_cn(date))}</h1>
  <div class="bmeta"><span>已更新 {len(eds)} 批 · {total} 条</span><span>每天 08:00 / 12:30 / 19:30 自动更新</span></div>
  <h2 class="secttl">今日看点</h2>
  <div class="picks">{picks}</div>
  {groups}
  <div class="cta"><div><b>每天三批 · 每批 10 条商业机会</b><span>具体事件 · 信息差 · 客户 · 工具入口 · 成本 · 收费 · 获客 · 今天就能做</span></div><a href="../subscribe.html?from=brief&amp;ref={esc(date)}">开通年度订阅 ¥299/年 →</a></div>
</main>
<footer style="max-width:760px;margin:0 auto;padding:0 18px 40px">
  <span>© Crazy Friday · 每日商业情报</span>
  <span><a href="../index.html#studio26">今日全部情报</a> · <a href="../index.html?from=brief&amp;ref={esc(date)}#contact43">联系时铭 →</a></span>
</footer>
</body>
</html>
"""


def build(all_rows):
    """all_rows: [(day, edition, item)]，按发布时间倒序传入。返回统计。"""
    out_dir = DIST / "i"
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = [r for r in all_rows]
    n = len(rows)
    for idx, (day, ed, it) in enumerate(rows):
        prev_row = rows[idx + 1] if idx + 1 < n else None
        next_row = rows[idx - 1] if idx > 0 else None
        (out_dir / slot_file(day, it)).write_text(page_html(day, ed, it, prev_row, next_row), encoding="utf-8")

    # 每日简报页（每个日期一份，含当日已发布全部批次）
    brief_dir = DIST / "brief"
    brief_dir.mkdir(parents=True, exist_ok=True)
    by_date = {}
    for day, ed, it in rows:
        if day["date"] not in by_date:
            by_date[day["date"]] = day
    brief_days = []
    for d, day in by_date.items():
        page = brief_html(day)
        if page:
            (brief_dir / f"{d}.html").write_text(page, encoding="utf-8")
            brief_days.append(d)

    # sitemap / robots
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    urls = [f"<url><loc>{BASE}</loc><lastmod>{today}</lastmod><changefreq>daily</changefreq><priority>1.0</priority></url>"]
    urls.append(f"<url><loc>{BASE}subscribe.html</loc><lastmod>{today}</lastmod><changefreq>monthly</changefreq><priority>0.9</priority></url>")
    urls.append(f"<url><loc>{BASE}workbench.html</loc><lastmod>{today}</lastmod><changefreq>weekly</changefreq><priority>0.8</priority></url>")
    for d in sorted(brief_days, reverse=True):
        urls.append(f"<url><loc>{BASE}brief/{d}.html</loc><lastmod>{d}</lastmod><changefreq>daily</changefreq><priority>0.9</priority></url>")
    for day, ed, it in rows:
        lm = (ed.get("publishedAt") or day["date"])[:10]
        urls.append(f"<url><loc>{BASE}i/{slot_file(day, it)}</loc><lastmod>{lm}</lastmod><changefreq>monthly</changefreq><priority>0.6</priority></url>")
    (DIST / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n",
        encoding="utf-8")
    (DIST / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {BASE}sitemap.xml\n", encoding="utf-8")

    # RSS（最新 30 条）
    feed_items = []
    for day, ed, it in rows[:30]:
        try:
            dt = datetime.fromisoformat((ed.get("publishedAt") or day["date"]).replace("Z", "+00:00"))
        except Exception:
            dt = datetime.now(timezone.utc)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        desc = f"{it.get('why', '')}\n\n{it.get('insight', '')}".strip()
        feed_items.append(
            "    <item>\n"
            f"      <title>{esc(it.get('title'))}</title>\n"
            f"      <link>{BASE}i/{slot_file(day, it)}</link>\n"
            f"      <guid isPermaLink=\"true\">{BASE}i/{slot_file(day, it)}</guid>\n"
            f"      <pubDate>{format_datetime(dt)}</pubDate>\n"
            f"      <category>{esc(it.get('cat'))}</category>\n"
            f"      <description>{esc(desc)}</description>\n"
            "    </item>"
        )
    latest_dt = None
    if rows:
        try:
            latest_dt = datetime.fromisoformat((rows[0][1].get("publishedAt") or rows[0][0]["date"]).replace("Z", "+00:00"))
        except Exception:
            latest_dt = None
    if latest_dt and latest_dt.tzinfo is None:
        latest_dt = latest_dt.replace(tzinfo=timezone.utc)
    build_dt = format_datetime(latest_dt or datetime.now(timezone.utc))
    feed = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n'
        "  <channel>\n"
        f"    <title>{esc(SITE_NAME)} · 每日商业情报</title>\n"
        f"    <link>{BASE}</link>\n"
        "    <description>每天 08:00 / 12:30 / 19:30 三批、每批 10 条全球 AI 商业机会：具体事件、信息差、目标客户、工具入口、成本、收费方式、获客渠道、今天就能做与风险验证。</description>\n"
        "    <language>zh-cn</language>\n"
        f"    <lastBuildDate>{build_dt}</lastBuildDate>\n"
        f'    <atom:link href="{BASE}feed.xml" rel="self" type="application/rss+xml"/>\n'
        + "\n".join(feed_items) + "\n"
        "  </channel>\n"
        "</rss>\n"
    )
    (DIST / "feed.xml").write_text(feed, encoding="utf-8")
    return {"pages": n, "sitemap": len(urls), "feed": len(feed_items), "briefs": len(brief_days)}
