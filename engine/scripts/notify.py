#!/usr/bin/env python3
"""AI营 · 情报推送：每批发布后把 Top3 推到已配置的通道，并落盘每日摘要。

通道（在 engine/config/push.json 或环境变量里配置，未配置的自动跳过）：
  wecom      企业微信群机器人    webhook
  feishu     飞书群机器人        webhook
  dingtalk   钉钉群机器人        webhook (+ secret 可选，加签)
  serverchan Server酱（微信）    sendkey
  pushplus   PushPlus（微信）    token
  email      邮件 SMTP           host/port/user/password/to
  ntfy       ntfy 公开频道        topic（免注册，手机 App / 网页 / RSS 直接订阅）

用法：
  python3 scripts/notify.py --date 2026-12-29 --slot am --dry-run   # 只生成并打印消息 + 写摘要
  python3 scripts/notify.py --date 2026-12-29 --slot am             # 真实推送（已推过则跳过）
  python3 scripts/notify.py --test                                  # 发一条测试消息
"""
import argparse
import hashlib
import hmac
import base64
import json
import os
import re
import smtplib
import ssl
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from email.header import Header
from email.message import EmailMessage
from email.utils import formataddr
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import radar  # noqa: E402

DIGEST_DIR = ROOT / "data" / "db" / "digest"
SENT_FILE = DIGEST_DIR / ".sent.json"
DEFAULT_SITE = "https://shiming-ai.github.io/crazy-friday/"
CONFIG_PATH = Path(os.environ.get("AIYING_PUSH_CONFIG", str(ROOT / "config" / "push.json")))


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_config():
    cfg = {"enabled": True, "site": DEFAULT_SITE, "top": 3, "channels": {}}
    if CONFIG_PATH.exists():
        try:
            cfg.update(json.loads(CONFIG_PATH.read_text(encoding="utf-8")))
        except Exception as e:  # 配置坏了不阻塞发布
            print(f"[notify] 读取配置失败：{type(e).__name__}: {e}", flush=True)
    ch = cfg.setdefault("channels", {})
    env_map = {
        "wecom": {"webhook": os.environ.get("WECOM_WEBHOOK")},
        "feishu": {"webhook": os.environ.get("FEISHU_WEBHOOK")},
        "dingtalk": {"webhook": os.environ.get("DINGTALK_WEBHOOK"), "secret": os.environ.get("DINGTALK_SECRET")},
        "serverchan": {"sendkey": os.environ.get("SERVERCHAN_KEY")},
        "pushplus": {"token": os.environ.get("PUSHPLUS_TOKEN")},
        "email": {
            "host": os.environ.get("SMTP_HOST"), "port": os.environ.get("SMTP_PORT"),
            "user": os.environ.get("SMTP_USER"), "password": os.environ.get("SMTP_PASS"),
            "to": os.environ.get("SMTP_TO"), "ssl": os.environ.get("SMTP_SSL"),
        },
        "ntfy": {"topic": os.environ.get("NTFY_TOPIC"), "server": os.environ.get("NTFY_SERVER")},
    }
    for name, vals in env_map.items():
        vals = {k: v for k, v in vals.items() if v}
        if vals:
            ch[name] = {**(ch.get(name) or {}), **vals}
    cfg["channels"] = {k: v for k, v in ch.items() if isinstance(v, dict) and v}
    if os.environ.get("AIYING_PUSH_SITE"):
        cfg["site"] = os.environ["AIYING_PUSH_SITE"]
    return cfg


def site_parts(cfg):
    s = cfg.get("site") or DEFAULT_SITE
    u = urllib.parse.urlparse(s)
    q = urllib.parse.parse_qs(u.query)
    share = (q.get("sharecode") or [""])[0]
    base = f"{u.scheme}://{u.netloc}" + u.path.rstrip("/")
    return base, share


def read_url(cfg, date_str, item_id):
    """独立阅读链接：优先静态页 i/<date>-<id>.html（可分享、可被搜索收录），旧链接 read.html 仍可用。"""
    base, share = site_parts(cfg)
    u = f"{base}/i/{date_str}-{item_id}.html"
    return u + (f"?sharecode={share}" if share else "")


def home_url(cfg, date_str, slot):
    base, share = site_parts(cfg)
    u = f"{base}/?date={date_str}&slot={slot}"
    return u + (f"&sharecode={share}" if share else "")


def short(text, n=88):
    t = " ".join(str(text or "").split())
    return t if len(t) <= n else t[: n - 1] + "…"


def pick_top(items, n=3):
    return sorted(items or [], key=lambda x: float(x.get("score") or 0), reverse=True)[:n]


def brief_url(cfg, date_str):
    base, share = site_parts(cfg)
    u = f"{base}/brief/{date_str}.html"
    return u + (f"?sharecode={share}" if share else "")


def _esc(v):
    return escape(str(v if v is not None else ""), quote=True)


def build_message(cfg, date_str, slot, items, top_n=3, social=False):
    """返回 (标题, markdown 文本, 纯文本, html)。每条精选带：为什么值钱 / 信息差 / 今天就能做 / 可测试收费。"""
    batch = next((b for b in radar.BATCHES if b["id"] == slot), {"name": slot})
    day = date_str[5:].replace("-", ".")
    top = pick_top(items, top_n)
    total = len(items or [])
    home = home_url(cfg, date_str, slot)
    brief = brief_url(cfg, date_str)
    title = f"AI营 · {day} {batch['name']} · 今日精选 Top{len(top)}"
    lines_md = [f"**AI营 · {day} {batch['name']} · 今日精选**", ""]
    lines_txt = [title, ""]
    rows_html = []
    for i, it in enumerate(top, 1):
        url = read_url(cfg, date_str, it["id"])
        score = float(it.get("score") or 0)
        cat = it.get("cat", "")
        why = short(it.get("why"), 92)
        insight = short(it.get("insight"), 86)
        step0 = short((it.get("steps") or [""])[0], 88)
        price = short(it.get("pricing"), 88)
        # markdown（企微 / 钉钉 / Server酱 / PushPlus）
        lines_md.append(f"**{i}｜{cat} · {score:.1f}**  \n{it.get('title', '')}  ")
        lines_md.append(f"为什么值钱：{why}  ")
        if insight:
            lines_md.append(f"信息差：{insight}  ")
        if step0:
            lines_md.append(f"今天就能做：{step0}  ")
        if price:
            lines_md.append(f"可测试收费：{price}  ")
        lines_md.append(f"[读完整拆解 →]({url})")
        lines_md.append("")
        # 纯文本（飞书 text / 邮件兜底）
        lines_txt.append(f"{i}. [{cat} · {score:.1f}] {it.get('title', '')}")
        lines_txt.append(f"   为什么值钱：{why}")
        if insight:
            lines_txt.append(f"   信息差：{insight}")
        if step0:
            lines_txt.append(f"   今天就能做：{step0}")
        if price:
            lines_txt.append(f"   可测试收费：{price}")
        lines_txt.append(f"   读完整拆解：{url}")
        lines_txt.append("")
        # HTML（邮件）
        extra = ""
        if insight:
            extra += f'<div style="font-size:13px;line-height:1.65;color:#54655d;margin-top:6px"><b style="color:#0a8f6a">信息差：</b>{_esc(insight)}</div>'
        if step0:
            extra += f'<div style="font-size:13px;line-height:1.65;color:#54655d"><b style="color:#0a8f6a">今天就能做：</b>{_esc(step0)}</div>'
        if price:
            extra += f'<div style="font-size:13px;line-height:1.65;color:#54655d"><b style="color:#0a8f6a">可测试收费：</b>{_esc(price)}</div>'
        rows_html.append(
            f'<div style="padding:18px 24px;border-top:1px solid #eef2ef">'
            f'<div style="font-size:12px;font-weight:700;color:#0a8f6a;letter-spacing:.04em">{i}｜{_esc(cat)} · {score:.1f}</div>'
            f'<div style="font-size:18px;font-weight:800;line-height:1.45;color:#101a15;margin:6px 0 8px">{_esc(it.get("title"))}</div>'
            f'<div style="font-size:14px;line-height:1.7;color:#3c4b44">{_esc(why)}</div>'
            + extra +
            f'<div style="margin-top:10px"><a href="{url}" style="color:#0a8f6a;font-weight:700;text-decoration:none">读完整拆解 →</a></div>'
            f'</div>'
        )

    lines_md.append(f"[今日简报（三批汇总）→]({brief})  ｜  [本批全部 {total} 条 →]({home})")
    lines_txt.append(f"今日简报：{brief}")
    lines_txt.append(f"本批全部 {total} 条：{home}")
    html = (
        '<div style="background:#f4f7f5;padding:22px 12px;font-family:-apple-system,BlinkMacSystemFont,\'Segoe UI\',Roboto,\'PingFang SC\',\'Microsoft YaHei\',sans-serif">'
        '<div style="max-width:600px;margin:0 auto;background:#ffffff;border:1px solid #e2eae6;border-radius:16px;overflow:hidden">'
        '<div style="padding:22px 24px 16px;border-bottom:1px solid #eef2ef">'
        '<div style="font-size:11.5px;letter-spacing:.14em;color:#0a8f6a;font-weight:700">CRAZY FRIDAY · AI 营每日商业情报</div>'
        f'<div style="font-size:21px;font-weight:800;color:#101a15;margin-top:6px;letter-spacing:-.02em">{day} {_esc(batch["name"])} · 今日精选</div>'
        f'<div style="font-size:12.5px;color:#7a8a82;margin-top:4px">每天 08:00 / 12:30 / 19:30 · 每批 10 条 · 本期共 {total} 条</div>'
        '</div>'
        + "".join(rows_html) +
        '<div style="padding:18px 24px;border-top:1px solid #eef2ef;background:#fafcfb">'
        f'<a href="{brief}" style="display:inline-block;padding:11px 16px;border-radius:10px;background:#0a8f6a;color:#ffffff;font-weight:700;font-size:13.5px;text-decoration:none">看今日简报（三批汇总）→</a>'
        f'<div style="font-size:12px;color:#8a9a92;margin-top:10px">每天三批自动更新 · <a href="{home}" style="color:#0a8f6a;text-decoration:none">在网站上查看本批全部</a></div>'
        '</div></div></div>'
    )
    # 可直接复制到小红书 / 朋友圈 / 微信群的分发文案（只写入落盘摘要，不随推送发给读者）
    if top and social:
        it = top[0]
        u1 = read_url(cfg, date_str, it["id"])
        step1 = ((it.get("steps") or [""])[0] or "").strip()
        lines_md += [
            "",
            "---",
            "",
            "### 可复制分发文案（小红书 / 朋友圈）",
            "",
            f"{it.get('title', '')}",
            "",
            f"{short(it.get('why'), 80)}",
            (f"今天就能做：{short(step1, 80)}" if step1 else ""),
            f"完整拆解（免费看）：{u1}",
            "",
            "#AI工具 #AI变现 #副业 #独立开发 #出海",
            "",
            f"（微信群一句话版）{it.get('title', '')} —— {short(it.get('why'), 60)} {u1}",
        ]
    return title, "\n".join(lines_md).strip(), "\n".join(lines_txt).strip(), html


# ---------- 发送 ----------
def post_json(url, payload, timeout=20):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={
        "Content-Type": "application/json; charset=utf-8", "User-Agent": "AIyingNotify/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def send_wecom(c, title, md, txt, html):
    body = json.loads(post_json(c["webhook"], {"msgtype": "markdown", "markdown": {"content": md}}))
    if body.get("errcode") != 0:
        raise RuntimeError(f"wecom errcode={body.get('errcode')} {str(body.get('errmsg'))[:80]}")
    return "ok"


def send_feishu(c, title, md, txt, html):
    card = {
        "msg_type": "interactive",
        "card": {
            "config": {"wide_screen_mode": True, "enable_forward": True},
            "header": {"title": {"tag": "plain_text", "content": title}, "template": "green"},
            "elements": [{"tag": "markdown", "content": md}],
        },
    }
    body = json.loads(post_json(c["webhook"], card))
    code = body.get("code", body.get("StatusCode", 0))
    if code not in (0, None):
        raise RuntimeError(f"feishu code={code} {str(body.get('msg'))[:80]}")
    return "ok"


def send_dingtalk(c, title, md, txt, html):
    url = c["webhook"]
    if c.get("secret"):
        ts = str(round(time.time() * 1000))
        sign = base64.b64encode(hmac.new(c["secret"].encode(), f"{ts}\n{c['secret']}".encode(),
                                         hashlib.sha256).digest()).decode()
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode({"timestamp": ts, "sign": sign})
    body = json.loads(post_json(url, {"msgtype": "markdown", "markdown": {"title": title, "text": md}}))
    if body.get("errcode") != 0:
        raise RuntimeError(f"dingtalk errcode={body.get('errcode')} {str(body.get('errmsg'))[:80]}")
    return "ok"


def send_serverchan(c, title, md, txt, html):
    url = f"https://sctapi.ftqq.com/{c['sendkey']}.send"
    data = urllib.parse.urlencode({"title": title, "desp": md}).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/x-www-form-urlencoded",
                                                          "User-Agent": "AIyingNotify/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        body = json.loads(r.read().decode("utf-8", "replace"))
    if body.get("code") != 0:
        raise RuntimeError(f"serverchan code={body.get('code')} {str(body.get('message'))[:80]}")
    return "ok"


def send_pushplus(c, title, md, txt, html):
    body = json.loads(post_json("https://www.pushplus.plus/send", {
        "token": c["token"], "title": title, "content": md, "template": "markdown"}))
    if body.get("code") != 200:
        raise RuntimeError(f"pushplus code={body.get('code')} {str(body.get('msg'))[:80]}")
    return "ok"


def send_email(c, title, md, txt, html):
    to = c["to"]
    if isinstance(to, str):
        to = [x.strip() for x in to.replace(";", ",").split(",") if x.strip()]
    msg = EmailMessage()
    msg["Subject"] = title
    msg["From"] = formataddr((str(Header("AI营情报", "utf-8")), c["user"]))
    msg["To"] = ", ".join(to)
    msg.set_content(txt)
    msg.add_alternative(html, subtype="html")
    port = int(c.get("port") or 465)
    use_ssl = str(c.get("ssl", "true" if port == 465 else "false")).lower() not in ("0", "false", "no")
    ctx = ssl.create_default_context()
    if use_ssl:
        with smtplib.SMTP_SSL(c["host"], port, context=ctx, timeout=25) as s:
            s.login(c["user"], c["password"])
            s.send_message(msg)
    else:
        with smtplib.SMTP(c["host"], port, timeout=25) as s:
            s.starttls(context=ctx)
            s.login(c["user"], c["password"])
            s.send_message(msg)
    return "ok"


def send_ntfy(c, title, md, txt, html):
    """ntfy 公开频道：POST JSON 到 https://ntfy.sh，手机 App / 网页 / RSS 均可订阅。"""
    server = (c.get("server") or "https://ntfy.sh").rstrip("/")
    topic = c["topic"]
    msg = txt
    if len(msg.encode("utf-8")) > 3600:
        msg = msg.encode("utf-8")[:3400].decode("utf-8", "ignore").rsplit("\n", 1)[0] + "\n…（全文见今日简报）"
    m = re.search(r'href="([^"]*/brief/[^"]+)"', html or "")
    payload = {
        "topic": topic, "title": title, "message": msg,
        "priority": c.get("priority", 3), "tags": c.get("tags", ["newspaper"]),
        "click": m.group(1) if m else (c.get("click") or DEFAULT_SITE),
    }
    req = urllib.request.Request(server, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                                 headers={"Content-Type": "application/json; charset=utf-8",
                                          "User-Agent": "AIyingNotify/1.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        body = json.loads(r.read().decode("utf-8", "replace"))
    if not body.get("id"):
        raise RuntimeError(f"ntfy bad response: {str(body)[:120]}")
    return "ok"


SENDERS = {
    "wecom": send_wecom, "feishu": send_feishu, "dingtalk": send_dingtalk,
    "serverchan": send_serverchan, "pushplus": send_pushplus, "email": send_email,
    "ntfy": send_ntfy,
}


def send_all(cfg, title, md, txt, html, only=None):
    res = {}
    for name, fn in SENDERS.items():
        c = (cfg.get("channels") or {}).get(name)
        if not c or (only and name not in only):
            continue
        try:
            fn(c, title, md, txt, html)
            res[name] = {"ok": True}
        except Exception as e:
            res[name] = {"ok": False, "error": f"{type(e).__name__}: {e}"[:160]}
    return res


# ---------- 摘要落盘 ----------
def write_digest(cfg, date_str, slot, title, md):
    DIGEST_DIR.mkdir(parents=True, exist_ok=True)
    f = DIGEST_DIR / f"{date_str}-{slot}.md"
    f.write_text(f"{md}\n", encoding="utf-8")
    # 当日汇总：从归档重算（只含已发布批次）
    day = radar.load_day(date_str) or {}
    parts = [f"# AI营 · {date_str[5:].replace('-', '.')} 每日摘要", ""]
    for b in radar.BATCHES:
        ed = next((e for e in day.get("editions", []) if e["id"] == b["id"]), None)
        if not ed:
            continue
        t, m, _, _ = build_message(cfg, date_str, b["id"], ed.get("items", []), social=True)
        parts.append(m)
        parts.append("")
    (DIGEST_DIR / f"{date_str}.md").write_text("\n".join(parts).strip() + "\n", encoding="utf-8")
    return str(f.relative_to(ROOT))


def load_sent():
    return radar.load_json(SENT_FILE, {}) or {}


def notify_batch(date_str, slot, items, cfg=None, force=False, dry_run=False):
    """发布后推送该批 Top3。返回结果 dict；任何失败都不抛异常给调用方。"""
    cfg = cfg or load_config()
    title, md, txt, html = build_message(cfg, date_str, slot, items, int(cfg.get("top") or 3))
    _, md_digest, _, _ = build_message(cfg, date_str, slot, items, int(cfg.get("top") or 3), social=True)
    key = f"{date_str}-{slot}"
    out = {"ok": True, "key": key, "title": title, "dryRun": bool(dry_run), "channels": {}, "sent": [], "failed": {}}
    try:
        out["digest"] = write_digest(cfg, date_str, slot, title, md_digest)
    except Exception as e:
        out["digestError"] = f"{type(e).__name__}: {e}"[:160]
    if dry_run:
        out["message"] = md
        return out
    if not cfg.get("enabled", True):
        out["skipped"] = "push disabled"
        return out
    sent_map = load_sent()
    if sent_map.get(key) and not force:
        out["skipped"] = "already sent"
        out["sent"] = sent_map[key].get("channels", [])
        return out
    if not cfg.get("channels"):
        out["skipped"] = "no channels configured"
        return out
    res = send_all(cfg, title, md, txt, html)
    out["channels"] = res
    out["sent"] = [k for k, v in res.items() if v.get("ok")]
    out["failed"] = {k: v["error"] for k, v in res.items() if not v.get("ok")}
    out["ok"] = bool(out["sent"]) and not out["failed"]
    if out["sent"]:
        sent_map[key] = {"at": now_iso(), "channels": out["sent"]}
        radar.dump_json(SENT_FILE, sent_map)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=radar.now_cn().strftime("%Y-%m-%d"))
    ap.add_argument("--slot", choices=["am", "noon", "pm"])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--test", action="store_true", help="给已配置通道发一条测试消息")
    args = ap.parse_args()

    cfg = load_config()
    if args.test:
        title = "AI营推送测试"
        home = home_url(cfg, radar.now_cn().strftime("%Y-%m-%d"), "am")
        when_ = datetime.now().strftime("%m-%d %H:%M")
        txt = f"通道已打通，{when_} 起每批情报发布后会自动推送 Top3。\n打开情报页：{home}"
        md = f"### AI营推送测试\n\n通道已打通，{when_} 起每批情报发布后会自动推送 Top3。\n\n[打开情报页]({home})"
        if not cfg.get("channels"):
            print("[notify] 尚未配置任何通道（config/push.json 或环境变量）")
            return 1
        res = send_all(cfg, title, md, txt, f"<p>{txt}</p>")
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0 if all(v.get("ok") for v in res.values()) else 1

    slot = args.slot
    if not slot:
        day = radar.load_day(args.date) or {}
        eds = day.get("editions", [])
        if not eds:
            print(f"[notify] {args.date} 没有已发布批次")
            return 1
        slot = eds[-1]["id"]
    day = radar.load_day(args.date) or {}
    ed = next((e for e in day.get("editions", []) if e["id"] == slot), None)
    if not ed:
        print(f"[notify] {args.date} {slot} 尚未发布")
        return 1
    r = notify_batch(args.date, slot, ed.get("items", []), cfg=cfg, force=args.force, dry_run=args.dry_run)
    if args.dry_run:
        print(r.get("message", ""))
        print("\n---\n" + json.dumps({k: r[k] for k in ("key", "digest", "skipped", "channels") if k in r}, ensure_ascii=False))
        return 0
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0 if r.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
