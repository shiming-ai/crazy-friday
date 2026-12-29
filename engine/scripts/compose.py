#!/usr/bin/env python3
"""AI营 · 商业情报引擎 — 模型成稿（每批 10 条，9 项商业拆解）

用法:
  python3 scripts/compose.py --date 2026-12-29 --slot am [--model gpt-6.3-astra]
  python3 scripts/compose.py --date 2026-12-28 --slot all     # 历史归档补录（三批）

流程:
  load_clues -> 模型按 schema 成稿 -> normalize -> 校验（链接必须来自线索池、已核验、不重复）
  -> 不足 10 条自动补稿 -> 写入 data/archive/YYYY-MM-DD.json -> radar.build()
失败时不写盘、保留上一期有效内容。密钥只从环境变量 / 本机 models.json 读取。
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import radar  # noqa: E402

INBOX = ROOT / "data" / "inbox"
DEFAULT_URL = "https://modeladd.com/v1/workbuddy/chat/completions"
TARGET = 10
MIN_OK = 6
TOOL_HOSTS = {
    "openai.com", "chatgpt.com", "anthropic.com", "claude.ai", "claude.com", "google.com", "gemini.google.com",
    "github.com", "huggingface.co", "midjourney.com", "runwayml.com", "klingai.com", "deepseek.com",
    "coze.cn", "coze.com", "dify.ai", "n8n.io", "zapier.com", "make.com", "notion.so", "canva.com",
    "capcut.com", "jianying.com", "xinghuo.xfyun.cn", "tongyi.aliyun.com", "doubao.com", "kimi.moonshot.cn",
    "youtube.com", "tiktok.com", "reddit.com", "xiaohongshu.com", "douyin.com", "taobao.com", "xianyu.com",
    "apify.com", "replicate.com", "fal.ai", "stripe.com", "lemonsqueezy.com", "gumroad.com", "notion.com",
    "feishu.cn", "dingtalk.com", "weixin.qq.com", "wechat.com", "qq.com", "baidu.com", "aliyun.com",
    "cloud.tencent.com", "mistral.ai", "x.ai", "perplexity.ai", "cursor.com", "codeium.com", "windsurf.com",
    "vercel.com", "netlify.com", "cloudflare.com", "supabase.com", "langchain.com", "llamaindex.ai",
    "ollama.com", "openrouter.ai", "elevenlabs.io", "suno.com", "ideogram.ai", "flux1.ai", "liblib.art",
}

SCHEMA_HINT = """{
  "items": [
    {
      "id": "am-01",
      "cat": "收入案例",
      "title": "24-32 个汉字：谁用什么方式赚到了什么（具体、不夸张）",
      "why": "一句话价值（<=42 字，用于列表卡片）",
      "event": "具体事件：何时、谁、做了什么、结果如何（只用线索里的事实，不推断）",
      "insight": "信息差与商业价值：大多数人还不知道什么？为什么这里有差价/机会？",
      "metric": "关键数据：只引用线索里出现的数字或可核对事实（如用户数、收入、价格、融资金额）；没有数字就写事实，不硬凑",
      "customer": "目标客户与真实需求：具体到人群 + 他们现在正为什么发愁 + 为什么愿意付钱",
      "tools": [
        {"name": "工具或平台名", "entry": "官网域名或平台内搜索路径（不要编造不存在的网址）", "use": "用它做哪一步"}
      ],
      "cost": "启动成本：如 0 元 / 约 100 元 / $20/月",
      "time": "上手时间：如 2 小时 / 1 天",
      "level": "入门 / 进阶 / 专业",
      "pricing": "可测试收费方式：具体报价与交付物，如 单篇 199 元 / 月付 699 元含 8 篇",
      "channels": ["获客渠道1（具体平台 + 搜什么/发给谁）", "获客渠道2"],
      "steps": ["今天第 1 步（动词开头，30 分钟内能完成）", "第 2 步", "第 3 步"],
      "risk": "风险与验证方法：最大的不确定性 + 今天怎么用最小成本验证（如先收 3 个定金）",
      "score": 8.6,
      "source": {"name": "来源名", "url": "线索里给出的原始链接，原样照抄", "note": "12-28 收录"}
    }
  ]
}"""


def load_credentials():
    key = os.environ.get("MODELADD_API_KEY") or os.environ.get("OPENAI_API_KEY")
    url = os.environ.get("MODELADD_URL") or DEFAULT_URL
    if key:
        return key, url
    for p in (Path.home() / ".workbuddy" / "models.json", Path("/root/.workbuddy/models.json")):
        if not p.exists():
            continue
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        for row in (data if isinstance(data, list) else []):
            if row.get("apiKey") and row.get("url"):
                return row["apiKey"], row["url"] or url
    raise SystemExit("[compose] 缺少模型密钥：请设置 MODELADD_API_KEY")


def load_clues(date_str: str, include_used: bool = False):
    """线索池 = 人工/编辑 inbox（近 2 天）+ 已核验 RSS/HN 候选（近 3 天，跨日去重）。"""
    clues, seen = [], set()
    used = {} if include_used else (radar.load_json(radar.USED_URLS, {}) or {})
    today = datetime.strptime(date_str, "%Y-%m-%d")

    def add(c):
        cu = radar.canon_url(c["url"])
        if cu in seen:
            return
        if not include_used and cu in used and used[cu] < date_str:
            return  # 前几天用过的链接不再推荐
        seen.add(cu)
        clues.append(c)

    # 1) inbox：当天 / 前一天的编辑线索（视为已人工核对）
    for f in sorted(INBOX.glob("*.json")) if INBOX.exists() else []:
        try:
            d0 = datetime.strptime(f.stem[:10], "%Y-%m-%d")
        except ValueError:
            continue
        if not -1 <= (today - d0).days <= 1:
            continue
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"[warn] inbox 读取失败 {f.name}: {e}", file=sys.stderr)
            continue
        for it in data.get("items", []):
            if not it.get("url"):
                continue
            add({"source": it.get("source", ""), "title": it.get("title", ""), "url": it["url"],
                 "published": it.get("published", ""), "summary": (it.get("summary") or "")[:400],
                 "kind": "inbox", "verify": {"ok": True, "status": 200, "checkedAt": "editor"}})

    # 2) 候选池：必须通过 HTTP 来源核验、采集于近 3 天
    cand = radar.load_json(radar.CANDIDATES, {"items": []}) or {"items": []}
    for it in cand.get("items", []):
        v = it.get("verify") or {}
        if not v.get("ok"):
            continue
        col = it.get("collected", "")
        try:
            age = (today - datetime.strptime(col, "%Y-%m-%d")).days
        except Exception:
            continue
        if not -1 <= age <= 2:
            continue
        add({"source": it.get("source", ""), "title": it.get("title", ""), "url": it.get("link", ""),
             "published": it.get("published", ""), "summary": (it.get("summary") or "")[:360],
             "kind": "rss", "verify": v})
    print(f"[compose] 线索池 {len(clues)} 条（inbox + 已核验候选）", flush=True)
    return clues


def call_model(api_key: str, url: str, model: str, prompt: str, max_tokens: int = 9000, temperature: float = 0.45) -> str:
    body = json.dumps({
        "model": model,
        "messages": [
            {"role": "system", "content": "你是 AI营（Crazy Friday）的全球 AI 商业情报编辑，擅长把一条公开线索拆成可执行的生意。只写有来源的事实，不编造数字、案例、收入或网址，输出严格 JSON。"},
            {"role": "user", "content": prompt},
        ],
        "temperature": temperature,
        "max_tokens": max_tokens,
        "reasoning_effort": os.environ.get("RADAR_REASONING", "low"),
        "stream": False,
    }).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json", "Authorization": "Bearer " + api_key})
    last = None
    for attempt in (1, 2, 3):
        try:
            with urllib.request.urlopen(req, timeout=int(os.environ.get("RADAR_HTTP_TIMEOUT", "240"))) as r:
                data = json.loads(r.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code} {e.read().decode('utf-8', 'replace')[:200]}"
        except Exception as e:
            last = f"{type(e).__name__}: {e}"
        print(f"[warn] 模型第 {attempt} 次调用失败：{last[:200]}", file=sys.stderr, flush=True)
        time.sleep(3 * attempt)
    raise RuntimeError(f"模型调用失败：{last}")


def extract_json(text: str):
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.S)
    try:
        return json.loads(text)
    except Exception:
        i, j = text.find("{"), text.rfind("}")
        if i == -1 or j == -1:
            raise ValueError("没有找到 JSON")
        return json.loads(text[i:j + 1])


def batch_prompt(batch, clues, date_str, want: int, used_links):
    lines = []
    for i, c in enumerate(clues, 1):
        v = c.get("verify") or {}
        tag = "inbox" if c["kind"] == "inbox" else ("核验OK" if v.get("ok") else "未核验")
        lines.append(
            f"[{i}] 来源：{c['source']}｜标题：{c['title']}｜链接：{c['url']}｜发布：{c['published']}｜{tag}\n"
            f"    摘要：{c['summary']}"
        )
    used_txt = "\n".join(sorted(used_links)) if used_links else "（无）"
    return f"""今天是 {date_str}，你在编 AI营《每日商业情报》的「{batch['name']}」（{batch['time']}，主题：{batch['theme']}）。
任务：从下面的线索池里挑出最适合这一批的 {want} 条，写成「一个人 / 小团队今天就能动手」的商业情报；每条都必须有具体事件、信息差、客户、工具、成本、收费方式、获客、步骤、风险。

硬规则（必须全部遵守）：
1. 只能使用线索池里出现的来源名、原始链接与事实；链接原样照抄，不得改写、不得编造 URL、公司、收入或参数。
2. 每条 source.url 必须不同，且不得使用「已用链接」里的地址；同批不得重复。
3. 只选与 AI 商业机会直接相关的线索（产品、收入、融资、需求、平台规则、开源工具、创业案例、电商/内容/出海/自动化/Agent/MCP/API/Skill 等）；纯科普、纯评测、纯股价、无关社会新闻不要选。
4. 优先零成本 / 低成本、一个人能启动的机会；也可包含企业级高价值机会。宁缺毋滥：合格线索不足 {want} 条就少写，不要凑数。
5. id 从 {batch['id']}-01 起连续编号；cat 只能选：{ '、'.join(radar.CATS) }。
6. score 为 6.0-9.5 的编辑判断（需求明确度 × 启动成本 × 时效性 × 可复制性），保留一位小数。
7. 全部简体中文。禁止空泛建议（“加强学习”“持续优化”之类）、禁止机械缩写新闻、禁止重复推荐同一模式。
8. metric 只引用线索里的数字；没有数字就写可核对的事实，不硬凑。
9. tools 里的 entry 用官网域名 / 平台内搜索词；不确定是否为官网就不要写完整 http 链接。若写 http 链接，必须是线索原文链接或广为人知的官方域名。
10. steps 必须 3-5 步、动词开头、今天能执行；pricing 必须给出可测试的具体报价与交付物；channels 至少 2 个具体渠道；risk 必须写“风险 + 最小验证方法”。
11. 只输出一个 JSON 对象，不要解释、不要 markdown。格式：
{SCHEMA_HINT}

已用链接（前几批 / 往日已用过，禁止再用）：
{used_txt}

线索池：
{chr(10).join(lines) if lines else '（空）'}
"""


def _clean_list(v, sep="；"):
    if isinstance(v, list):
        return [str(x).strip() for x in v if str(x).strip()]
    return [x.strip() for x in re.split(sep, str(v or "")) if x.strip()]


def normalize(items, batch, clues, date_str, start_idx=1):
    by_url = {radar.canon_url(c["url"]): c for c in clues}
    out = []
    for k, raw in enumerate(items or []):
        it = dict(raw or {})
        src = it.get("source") or {}
        url = str(src.get("url") or "").strip()
        cu = radar.canon_url(url)
        if cu not in by_url:
            raise ValueError(f"第 {start_idx + k} 条来源链接不在线索池：{url}")
        clue = by_url[cu]
        cat = it.get("cat") if it.get("cat") in radar.CATS else "产业观察"
        steps = _clean_list(it.get("steps"))
        if len(steps) < 3:
            old = str(it.get("step") or "").strip()
            if old:
                steps = [s.strip() for s in re.split(r"[；;\n]", old) if s.strip()]
        tools = []
        for t in it.get("tools") or []:
            if isinstance(t, dict):
                name, entry, use = str(t.get("name") or "").strip(), str(t.get("entry") or "").strip(), str(t.get("use") or "").strip()
            else:
                name, entry, use = str(t).strip(), "", ""
            if not name:
                continue
            entry = entry or "官网或应用商店搜索名称"
            tools.append({"name": name, "entry": entry, "use": use})
        channels = _clean_list(it.get("channels") or it.get("channel"))
        try:
            score = round(float(it.get("score")), 1)
        except (TypeError, ValueError):
            raise ValueError(f"第 {start_idx + k} 条评分无效")
        if not 0 <= score <= 10:
            raise ValueError(f"第 {start_idx + k} 条评分越界：{score}")
        item = {
            "id": f"{batch['id']}-{start_idx + k:02d}",
            "cat": cat,
            "title": str(it.get("title") or "").strip(),
            "why": str(it.get("why") or "").strip(),
            "event": str(it.get("event") or "").strip(),
            "insight": str(it.get("insight") or "").strip(),
            "metric": str(it.get("metric") or "").strip(),
            "customer": str(it.get("customer") or "").strip(),
            "tools": tools,
            "cost": str(it.get("cost") or "").strip(),
            "time": str(it.get("time") or "").strip(),
            "level": str(it.get("level") or "入门").strip(),
            "pricing": str(it.get("pricing") or "").strip(),
            "channels": channels,
            "steps": steps,
            "step": "；".join(steps),
            "risk": str(it.get("risk") or "").strip(),
            "score": score,
            "collected": date_str,
            "art": radar_art(it.get("title", "")),
            "source": {
                "name": str(src.get("name") or clue["source"]).strip(),
                "url": clue["url"],  # 始终用线索池里的原始链接，避免模型改写
                "note": str(src.get("note") or f"{date_str[5:]} 收录").strip(),
                "published": clue.get("published", ""),
            },
            "verify": {k: clue["verify"].get(k) for k in ("ok", "status", "titleMatch") if clue.get("verify")},
        }
        out.append(item)
    return out


def radar_art(title: str) -> int:
    if re.search(r"工具|插件|仓库|Skills|API|工作流|开源|MCP|Agent|智能体|部署|SDK", title, re.I):
        return 2
    if re.search(r"视频|短剧|漫剧|YouTube|TikTok|UGC|剪辑|影视|直播|内容|带货|小红书|电商", title, re.I):
        return 0
    return 1


CHUNK = int(os.environ.get("RADAR_CHUNK", "4"))


def compose_batch(api_key, url, model, date_str, batch, clues, all_used):
    """生成一批（目标 10 条，最少 6 条；按 4 条一组请求降低超时风险，不足时补稿）。"""
    used = set(all_used)
    collected, errors = [], []
    used_in_batch = set()
    attempts = 0
    while len(collected) < TARGET and attempts < 7:
        need = min(CHUNK, TARGET - len(collected))
        pool = [c for c in clues if radar.canon_url(c["url"]) not in used]
        # 池子够大时给模型更多候选（最多 36 条），不够就全给
        if len(pool) < max(need, MIN_OK):
            break
        if len(pool) > 36:
            # 优先 inbox + 最近采集 + 标题核验匹配的
            pool = sorted(pool, key=lambda c: (c["kind"] != "inbox", (c.get("verify") or {}).get("titleMatch") is True), reverse=True)[:36]
        prompt = batch_prompt(batch, pool, date_str, need, used)
        if errors:
            prompt += "\n\n上一次输出有错：" + "；".join(errors[-3:]) + "。请修正后重写完整 JSON。"
        attempts += 1
        t0 = time.time()
        try:
            content = call_model(api_key, url, model, prompt, max_tokens=min(12000, 2600 + need * 2000))
            parsed = extract_json(content)
            raw_items = parsed.get("items") if isinstance(parsed, dict) else parsed
            if not isinstance(raw_items, list) or not raw_items:
                raise ValueError("模型没有返回 items 数组")
            items = normalize(raw_items[:need], batch, pool, date_str, start_idx=len(collected) + 1)
        except Exception as e:
            errors.append(str(e))
            print(f"[warn] {batch['id']} 第 {attempts} 次成稿失败（{time.time()-t0:.0f}s）：{e}", file=sys.stderr, flush=True)
            if len(errors) >= 4:
                break
            continue
        uniq = []
        for it in items:
            cu = radar.canon_url(it["source"]["url"])
            if cu in used_in_batch or cu in used:
                continue
            used_in_batch.add(cu)
            used.add(cu)
            uniq.append(it)
        if not uniq:
            errors.append("全部链接重复")
            continue
        collected.extend(uniq)
        print(f"[compose] {batch['id']} 第 {attempts} 轮 {len(uniq)} 条（{time.time()-t0:.0f}s），累计 {len(collected)}/{TARGET}", flush=True)
    if len(collected) < MIN_OK:
        raise RuntimeError(f"{batch['id']} 合格条目仅 {len(collected)} 条（少于 {MIN_OK}），放弃本批")
    if len(collected) < TARGET:
        print(f"[warn] {batch['id']} 仅 {len(collected)}/{TARGET} 条（合格线索不足，如实显示 {len(collected)} 条）", file=sys.stderr, flush=True)
    for i, it in enumerate(collected, 1):
        it["id"] = f"{batch['id']}-{i:02d}"
    return collected


def write_batch(date_str, batch, items, model, backfilled=False, trigger="manual"):
    """把一批写入当日归档（校验不过不写），并记录已用链接。"""
    now = datetime.now(timezone.utc)
    edition = {
        "id": batch["id"], "name": batch["name"], "time": batch["time"],
        "theme": batch["theme"], "desc": batch["desc"],
        "publishedAt": now.astimezone(radar.TZ).isoformat(timespec="seconds"),
        "model": model, "trigger": trigger, "items": items,
    }
    errs = radar.validate({"editions": [edition]})
    if errs:
        raise RuntimeError("校验失败：" + "；".join(errs[:5]))
    day = radar.save_day({"date": date_str, "model": model, "editions": [edition], "backfilled": backfilled})
    radar.record_used_urls({"date": date_str, "editions": [edition]})
    radar.append_opportunities({"date": date_str, "editions": [edition]})
    return day, edition


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=radar.now_cn().strftime("%Y-%m-%d"))
    ap.add_argument("--slot", default="am", choices=["am", "noon", "pm", "all"])
    ap.add_argument("--model", default=os.environ.get("RADAR_MODEL", "gpt-6.3-astra"))
    ap.add_argument("--backfill", action="store_true")
    ap.add_argument("--trigger", default="manual")
    args = ap.parse_args()
    api_key, url = load_credentials()
    clues = load_clues(args.date)
    if len(clues) < MIN_OK:
        raise SystemExit(f"[compose] 线索池仅 {len(clues)} 条，放弃成稿（不会用旧内容冒充更新）")
    slots = [b for b in radar.BATCHES if args.slot in ("all", b["id"])]
    for batch in slots:
        day = radar.load_day(args.date) or {}
        if any(e["id"] == batch["id"] for e in day.get("editions", [])):
            print(f"[compose] {args.date} {batch['name']} 已发布，跳过")
            continue
        all_used = set()
        for other in day.get("editions", []):
            for it in other.get("items", []):
                all_used.add(radar.canon_url(it["source"]["url"]))
        items = compose_batch(api_key, url, args.model, args.date, batch, clues, all_used)
        write_batch(args.date, batch, items, args.model, backfilled=args.backfill, trigger=args.trigger)
        print(f"[compose] {args.date} {batch['name']} 写入 {len(items)} 条")
    code = radar.build()
    if code:
        raise SystemExit(code)


if __name__ == "__main__":
    main()
