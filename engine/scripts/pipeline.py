#!/usr/bin/env python3
"""AI营 · 商业情报引擎 — 单批次自动流水线（采集 → 核验 → 成稿 → 校验 → 归档 → 构建 → 发布 → 验收）

用法:
  python3 scripts/pipeline.py --slot am [--date YYYY-MM-DD] [--trigger scheduler] [--no-publish]

设计:
  - 幂等：当天该批次已存在则直接跳过（不会重复生成或覆盖历史）。
  - 失败安全：任何一步失败都不写归档、不覆盖上一版前端数据；退出码非 0，由调度器重试。
  - 每次运行都写 data/runs/<时间>-<日期>-<批次>.json 执行记录（耗时、条数、来源、发布与验收结果）。
"""
import argparse
import json
import re
import os
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT.parent / "dist"
sys.path.insert(0, str(ROOT / "scripts"))
import compose  # noqa: E402
import radar  # noqa: E402

RUNS = ROOT / "data" / "runs"
PROPOSALS = ROOT / "data" / "db" / "proposals"
PUBLISH_JS = Path("/root/.codebuddy/skills/sites/scripts/publish.js")
PREVIEW_URL = "https://aec1c733f27788ffe.app.workbuddy.host/?sharecode=NTZJL7MCZ3"


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def git_sync_pull():
    """沙箱与云端共用同一仓库状态：跑之前先同步远端（失败不阻塞）。"""
    repo = ROOT.parent
    if os.environ.get("RADAR_GIT_SYNC") != "1" or not (repo / ".git").exists():
        return None
    try:
        r = subprocess.run(["git", "pull", "--rebase", "--autostash", "--quiet"], cwd=str(repo),
                           capture_output=True, text=True, timeout=120)
        return {"ok": r.returncode == 0, "tail": ((r.stdout or "") + (r.stderr or "")).strip()[-200:]}
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"[:160]}


def git_sync_push(msg):
    """发布成功后把归档与站点数据推回远端，供另一端与 GitHub Pages 复用。"""
    repo = ROOT.parent
    if os.environ.get("RADAR_GIT_SYNC") != "1" or not (repo / ".git").exists():
        return None
    try:
        subprocess.run(["git", "add", "engine/data", "dist"], cwd=str(repo), capture_output=True, text=True, timeout=120)
        r = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=str(repo), capture_output=True, text=True, timeout=60)
        if r.returncode == 0:
            return {"ok": True, "note": "无变更"}
        subprocess.run(["git", "commit", "-q", "-m", msg], cwd=str(repo), capture_output=True, text=True, timeout=120)
        p = subprocess.run(["git", "push", "--quiet", "origin", "HEAD"], cwd=str(repo), capture_output=True, text=True, timeout=180)
        return {"ok": p.returncode == 0, "tail": ((p.stdout or "") + (p.stderr or "")).strip()[-200:]}
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"[:160]}

def run_proposals(date_str, day, api_key, url, model, rec):
    """对当期最有潜力的 3 条，生成产品创意与验证方案草案（只写本地草稿，不发布、不产生费用）。"""
    try:
        items = []
        for e in day.get("editions", []):
            for it in e.get("items", []):
                items.append((it.get("score", 0), e["name"], it))
        items.sort(key=lambda x: x[0], reverse=True)
        top = items[:3]
        if not top:
            return None
        brief = "\n".join(
            f"- [{sc}] {it['title']}｜客户：{it.get('customer', '')[:80]}｜收费：{it.get('pricing', '')[:80]}｜成本：{it.get('cost', '')}"
            for sc, _, it in top
        )
        prompt = f"""今天是 {date_str}。以下是 AI营 当日评分最高的 3 条商业情报：
{brief}

请写一份「产品创意与商业验证方案」草案（Markdown），面向创始人时铭，要求：
1. 从这 3 条里挑出最适合做成产品的 1 个方向，说明为什么（需求是否真实、能否一个人启动、7 天内能否验证）。
2. 产品方案：目标用户、核心问题、最小可用功能（MVP）清单、交付形式、定价与打包方式。
3. 开发建议：建议的技术栈与现成工具/API、是否可以复用现有产品（小红书工作台 / 猎虫 / AI营）的能力、工期估算（人日）。
4. 7 天验证计划：每天做什么、找谁、看哪个指标、什么条件下继续/放弃。
5. 风险与合规：列出 2-3 个主要风险与应对。
6. 开头一行写：`状态：草案 · 待创始人确认（未授权自动发布，不产生额外费用）`。
7. 直接输出 Markdown 正文（标题、段落、列表即可），不要包 JSON、不要包代码块、不要任何解释。全文控制在 1800 字以内。"""
        md = compose.call_model(api_key, url, model, prompt, max_tokens=5000)
        # 模型偶尔会包一层 JSON（{"markdown": "..."}），这里统一拆出正文
        raw_md = md.strip()
        if raw_md.startswith("{") or raw_md.startswith("```json"):
            try:
                obj = compose.extract_json(raw_md)
                if isinstance(obj, dict):
                    md = obj.get("markdown") or obj.get("content") or obj.get("text") or raw_md
            except Exception:
                m2 = re.match(r'\{\s*"(?:markdown|content|text)"\s*:\s*"', raw_md)
                if m2:
                    body = raw_md[m2.end():]
                    for cut in range(0, 6):
                        try:
                            md = json.loads('"' + (body[:-cut] if cut else body) + '"')
                            break
                        except Exception:
                            continue
        md = re.sub(r"^```(?:markdown|md)?\s*|\s*```$", "", md.strip())
        PROPOSALS.mkdir(parents=True, exist_ok=True)
        f = PROPOSALS / f"{date_str}-product-brief.md"
        f.write_text(md.strip() + "\n", encoding="utf-8")
        manifest = PROPOSALS / "index.json"
        rows = radar.load_json(manifest, []) or []
        rows = [r for r in rows if r.get("file") != f.name]
        rows.append({
            "date": date_str, "file": f.name, "status": "draft-pending-approval",
            "sourceTitles": [it["title"] for _, _, it in top], "createdAt": now_iso(),
        })
        radar.dump_json(manifest, rows)
        rec["proposals"] = {"ok": True, "file": str(f.relative_to(ROOT))}
        return f
    except Exception as e:
        rec["proposals"] = {"ok": False, "error": f"{type(e).__name__}: {e}"[:200]}
        return None


def publish_site(rec):
    """调用平台发布脚本（静态站），失败不致命。"""
    if not PUBLISH_JS.exists():
        rec["publish"] = {"ok": False, "error": "publish.js 不存在"}
        return False
    t0 = time.time()
    try:
        env = dict(os.environ)
        # 沙箱自启（init）启动的调度器环境里没有 AGENTOS_RUNTIME_ID，从本地 600 权限文件补齐
        renv = ROOT / "config" / "runtime.env"
        if renv.exists():
            for line in renv.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    env.setdefault(k.strip(), v.strip())
        p = subprocess.run(["node", str(PUBLISH_JS), "--dir", str(DIST), "--language", "static"],
                           capture_output=True, text=True, timeout=240, env=env)
        ok = p.returncode == 0
        rec["publish"] = {"ok": ok, "seconds": round(time.time() - t0, 1),
                          "tail": (p.stdout or p.stderr or "").strip()[-300:]}
        return ok
    except Exception as e:
        rec["publish"] = {"ok": False, "error": f"{type(e).__name__}: {e}"[:200]}
        return False


def acceptance(date_str, slot, rec, check_live=True):
    """验收：本地数据一致 + 线上可读（未来时段不会被提前展示）。"""
    out = {"local": [], "live": None}
    ok = True
    try:
        ed = radar.load_json(DIST / "editions.json")
        day = radar.load_day(date_str)
        batch = next((e for e in day["editions"] if e["id"] == slot), None)
        n = len(batch["items"]) if batch else 0
        # 1) 归档 / 首页 / 索引一致
        out["local"].append({"check": "archive_batch", "ok": bool(batch) and n > 0, "items": n})
        idx = radar.load_json(DIST / "archive" / "index.json", {})
        row = next((d for d in idx.get("dates", []) if d["date"] == date_str), None)
        out["local"].append({"check": "archive_index", "ok": bool(row) and slot in row.get("batches", []),
                             "count": row.get("count") if row else 0})
        s = radar.load_json(DIST / "search.json", {})
        ids = {it["id"] for it in s.get("items", []) if it.get("d") == date_str and it.get("b") == slot}
        out["local"].append({"check": "search_index", "ok": len(ids) == n, "indexed": len(ids)})
        # 2) 线上首页 editions.json 与本批次一致（允许发布同步延迟，重试 3 次）
        if check_live:
            live_ok = False
            detail = ""
            for attempt in range(3):
                try:
                    req = urllib.request.Request("https://aec1c733f27788ffe.app.workbuddy.host/editions.json?sharecode=NTZJL7MCZ3",
                                                 headers={"User-Agent": "AIyingAcceptance/1.0"})
                    with urllib.request.urlopen(req, timeout=15) as r:
                        d = json.loads(r.read().decode("utf-8"))
                    if d.get("date") == date_str and any(e["id"] == slot for e in d.get("editions", [])):
                        live_ok = True
                        detail = f"live date={d.get('date')} batches={[e['id'] for e in d.get('editions', [])]}"
                        break
                    detail = f"live date={d.get('date')} batches={[e['id'] for e in d.get('editions', [])]}"
                except Exception as e:
                    detail = f"{type(e).__name__}: {e}"[:120]
                time.sleep(4)
            out["live"] = {"ok": live_ok, "detail": detail}
        # 3) 未来批次不得写进归档
        future = []
        now = datetime.now(timezone.utc)
        for e in day["editions"]:
            if e["id"] != slot and e.get("publishedAt"):
                try:
                    if datetime.fromisoformat(e["publishedAt"]) > now:
                        future.append(e["id"])
                except Exception:
                    pass
        out["local"].append({"check": "no_future_batch", "ok": not future, "future": future})
        ok = all(c["ok"] for c in out["local"]) and (out["live"] is None or out["live"]["ok"])
    except Exception as e:
        ok = False
        out["error"] = f"{type(e).__name__}: {e}"[:200]
    out["ok"] = ok
    rec["acceptance"] = out
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=radar.now_cn().strftime("%Y-%m-%d"))
    ap.add_argument("--slot", required=True, choices=["am", "noon", "pm"])
    ap.add_argument("--model", default=os.environ.get("RADAR_MODEL", "gpt-6.3-astra"))
    ap.add_argument("--trigger", default="manual")
    ap.add_argument("--no-publish", action="store_true")
    ap.add_argument("--no-collect", action="store_true")
    ap.add_argument("--backfill", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--no-push", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    t_start = time.time()
    RUNS.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    rec = {
        "runId": f"{stamp}-{args.date}-{args.slot}", "date": args.date, "slot": args.slot,
        "trigger": args.trigger, "startedAt": now_iso(), "model": args.model,
        "steps": [], "status": "running",
    }
    batch = next(b for b in radar.BATCHES if b["id"] == args.slot)

    def finish(status, error=None):
        rec["status"] = status
        if error:
            rec["error"] = str(error)[:500]
        rec["finishedAt"] = now_iso()
        rec["seconds"] = round(time.time() - t_start, 1)
        if status == "ok":
            gp = git_sync_push(f"chore(aiying): {args.date} {args.slot} auto publish ({args.trigger})")
            if gp is not None:
                rec["gitPush"] = gp
        out = RUNS / f"{rec['runId']}.json"
        radar.dump_json(out, rec)
        with (RUNS / "history.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps({k: rec.get(k) for k in ("runId", "date", "slot", "trigger", "status", "seconds", "error", "finishedAt")}, ensure_ascii=False) + "\n")
        print(f"[pipeline] {args.date} {batch['name']} → {status}（{rec['seconds']}s）记录 {out.name}", flush=True)
        return 0 if status in ("ok", "skipped", "dry-run-ok") else 1

    # 0) 与远端同步（沙箱 / 云端共用仓库状态，避免两端各发一批）
    sp = git_sync_pull()
    if sp is not None:
        rec["steps"].append({"step": "git-pull", "ok": sp.get("ok", False), **( {"tail": sp.get("tail")} if sp.get("tail") else {})})

    # 幂等：已有该批次 → 跳过（除非 --force）
    existing = radar.load_day(args.date) or {}
    if any(e["id"] == args.slot for e in existing.get("editions", [])) and not args.force:
        rec["steps"].append({"step": "idempotent", "ok": True, "note": "该批次已发布，跳过"})
        return finish("skipped")

    try:
        # 1) 采集
        if not args.no_collect:
            t0 = time.time()
            c = radar.collect(days=3)
            rec["steps"].append({"step": "collect", "ok": True, "seconds": round(time.time() - t0, 1),
                                 "pool": len(c.get("items", [])), "failedSources": len(c.get("errors", []))})
            # 2) 来源核验
            t0 = time.time()
            v = radar.verify()
            ok_n = sum(1 for i in v.get("items", []) if (i.get("verify") or {}).get("ok"))
            rec["steps"].append({"step": "verify", "ok": True, "seconds": round(time.time() - t0, 1), "reachable": ok_n})
        else:
            rec["steps"].append({"step": "collect", "ok": True, "skipped": True})

        # 3) 成稿 + 校验 + 写入归档
        t0 = time.time()
        api_key, url = compose.load_credentials()
        clues = compose.load_clues(args.date)
        rec["clues"] = len(clues)
        if len(clues) < compose.MIN_OK:
            raise RuntimeError(f"线索池仅 {len(clues)} 条，放弃成稿（不编造、不重复旧内容）")
        all_used = set()
        for other in existing.get("editions", []):
            for it in other.get("items", []):
                all_used.add(radar.canon_url(it["source"]["url"]))
        items = compose.compose_batch(api_key, url, args.model, args.date, batch, clues, all_used)
        if args.dry_run:
            # 只验证「云端口径能独立成稿并通过校验」，不写归档、不改站点、不推送
            edition = {"id": batch["id"], "name": batch["name"], "time": batch["time"], "theme": batch["theme"],
                       "desc": batch["desc"], "items": items}
            errs = radar.validate({"editions": [edition]})
            rec["steps"].append({"step": "compose", "ok": True, "seconds": round(time.time() - t0, 1),
                                 "items": len(items), "target": compose.TARGET,
                                 "shortfall": max(0, compose.TARGET - len(items)), "dryRun": True})
            rec["steps"].append({"step": "validate", "ok": not errs, "errors": errs[:5], "dryRun": True})
            rec["items"] = [{"id": x["id"], "title": x["title"], "score": x["score"], "cat": x["cat"],
                             "source": x["source"]["name"], "url": x["source"]["url"]} for x in items]
            if errs:
                return finish("failed", "dry-run 校验失败：" + "；".join(errs[:5]))
            return finish("dry-run-ok")
        day, edition = compose.write_batch(args.date, batch, items, args.model,
                                           backfilled=args.backfill, trigger=args.trigger)
        rec["steps"].append({"step": "compose", "ok": True, "seconds": round(time.time() - t0, 1),
                             "items": len(items), "target": compose.TARGET,
                             "shortfall": max(0, compose.TARGET - len(items))})
        rec["items"] = [{"id": x["id"], "title": x["title"], "score": x["score"], "cat": x["cat"],
                         "source": x["source"]["name"], "url": x["source"]["url"]} for x in items]

        # 4) 构建前端数据（校验失败会保留上一版）
        t0 = time.time()
        if radar.build() != 0:
            raise RuntimeError("build 失败，已保留上一版前端数据")
        rec["steps"].append({"step": "build", "ok": True, "seconds": round(time.time() - t0, 1)})

        # 5) 当日三批齐全时生成产品创意草案（失败不影响发布）
        if len(day.get("editions", [])) >= 3:
            t0 = time.time()
            try:
                run_proposals(args.date, day, api_key, url, args.model, rec)
            except Exception as e:
                rec["proposals"] = {"ok": False, "error": f"{type(e).__name__}: {e}"[:200]}
            rec["steps"].append({"step": "proposals", "ok": bool((rec.get("proposals") or {}).get("ok")), "seconds": round(time.time() - t0, 1)})

        # 6) 发布
        if args.no_publish:
            rec["publish"] = {"ok": True, "skipped": True}
        else:
            t0 = time.time()
            ok = publish_site(rec)
            rec["steps"].append({"step": "publish", "ok": ok, "seconds": round(time.time() - t0, 1)})
        # 7) 验收
        t0 = time.time()
        acc_ok = acceptance(args.date, args.slot, rec, check_live=not args.no_publish)
        rec["steps"].append({"step": "acceptance", "ok": acc_ok, "seconds": round(time.time() - t0, 1)})
        # 8) 推送 Top3（仅验收通过后；失败不影响发布结果，摘要始终落盘）
        if args.no_push:
            rec["notify"] = {"ok": True, "skipped": "--no-push"}
        elif not acc_ok:
            rec["notify"] = {"ok": False, "skipped": "acceptance not ok"}
        else:
            t0 = time.time()
            try:
                import notify
                nr = notify.notify_batch(args.date, args.slot, items)
                rec["notify"] = {k: nr.get(k) for k in ("ok", "key", "digest", "sent", "failed", "skipped", "digestError") if k in nr}
            except Exception as e:
                rec["notify"] = {"ok": False, "error": f"{type(e).__name__}: {e}"[:200]}
            rec["steps"].append({"step": "notify", "ok": bool((rec.get("notify") or {}).get("ok")), "seconds": round(time.time() - t0, 1)})
        if not acc_ok:
            rec["status_hint"] = "已写入并构建，但线上验收未通过（稍后自动复验）"
            return finish("ok_unverified")
        return finish("ok")
    except Exception as e:
        rec["steps"].append({"step": "failed", "ok": False, "error": f"{type(e).__name__}: {e}"[:300]})
        return finish("failed", e)


if __name__ == "__main__":
    sys.exit(main())
