#!/usr/bin/env python3
"""AI营 · 商业情报引擎 — 常驻调度器（北京时间 08:00 / 12:30 / 19:30 自动发布）

用法:
  python3 scripts/scheduler.py --daemon                  # 常驻运行（生产用）
  python3 scripts/scheduler.py --once                    # 只跑一轮检查（测试/手动补跑）
  python3 scripts/scheduler.py --selftest --at "2026-12-29T08:00:05+08:00"   # 只验证到点判定，不执行
  RADAR_BOOTSTRAP="2026-12-29:am" python3 scripts/scheduler.py --daemon      # 启动时立即补跑指定批次（仅当缺失）

特性:
  - 不依赖手机 / 电脑：部署在云端服务器（本沙箱），由 supervisord / 后台任务常驻。
  - 幂等：某批次已归档则跳过；同一批次失败自动重试（最多 3 次，指数退避），不覆盖历史。
  - 心跳：每 10 秒写 data/health.json（进程号、下一班时间、今日已发/待发），供外部巡检。
  - 补跑窗口：每班次到点后 8 小时内缺失会自动补发；不会提前发布未来批次。
"""
import argparse
import fcntl
import json
import os
import signal
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import radar  # noqa: E402

PY = sys.executable or "python3"
STATE = ROOT / "data" / "scheduler_state.json"
HEALTH = ROOT / "data" / "health.json"
LOG = ROOT / "data" / "logs" / "scheduler.log"
RUNS = ROOT / "data" / "runs"
CATCHUP_HOURS = 8
MAX_ATTEMPTS = 3
BACKOFF = [90, 600, 1800]
BOOTSTRAP = [x.strip() for x in (os.environ.get("RADAR_BOOTSTRAP") or "").split(",") if x.strip()]

_stop = False


def log(msg):
    line = f"[{radar.now_cn().strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line, flush=True)
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open("a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def load_state():
    return radar.load_json(STATE, {}) or {}


def save_state(st):
    radar.dump_json(STATE, st)


def due_slots(now=None):
    """返回当前应执行的 [(date, slot, reason)]：到点且缺失、在补跑窗口内、未超过重试次数。"""
    now = now or radar.now_cn()
    today = now.strftime("%Y-%m-%d")
    st = load_state()
    attempts = st.get("attempts", {})
    day = radar.load_day(today) or {}
    have = {e["id"] for e in day.get("editions", [])}
    due = []
    for b in radar.BATCHES:
        sid = b["id"]
        t = radar.slot_dt(today, sid)
        if not (t <= now <= t + timedelta(hours=CATCHUP_HOURS)):
            continue
        if sid in have:
            continue
        key = f"{today}:{sid}"
        a = attempts.get(key, {})
        if a.get("count", 0) >= MAX_ATTEMPTS:
            continue
        if a.get("last"):
            try:
                elapsed = (now - datetime.fromisoformat(a["last"])).total_seconds()
                if elapsed < BACKOFF[min(a.get("count", 1) - 1, len(BACKOFF) - 1)]:
                    continue
            except Exception:
                pass
        due.append((today, sid, "scheduled"))
    # 启动补跑（仅当缺失 & 当天）
    for item in BOOTSTRAP:
        try:
            d, sid = item.split(":")
        except ValueError:
            continue
        if d == today and sid not in have and not any(x[1] == sid for x in due):
            due.append((today, sid, "bootstrap"))
    return due


def next_slot(now=None):
    now = now or radar.now_cn()
    cands = []
    for delta in (0, 1):
        d = (now + timedelta(days=delta)).strftime("%Y-%m-%d")
        day = radar.load_day(d) or {}
        have = {e["id"] for e in day.get("editions", [])}
        for b in radar.BATCHES:
            t = radar.slot_dt(d, b["id"])
            if t > now and b["id"] not in have:
                cands.append((t, d, b["id"], b["name"]))
    cands.sort()
    if not cands:
        return None
    t, d, sid, name = cands[0]
    return {"at": t.isoformat(timespec="seconds"), "date": d, "slot": sid, "name": name,
            "inSeconds": int((t - now).total_seconds())}


def run_slot(date_str, slot, reason):
    t0 = time.time()
    st = load_state()
    key = f"{date_str}:{slot}"
    attempts = st.setdefault("attempts", {})
    a = attempts.setdefault(key, {"count": 0})
    a["count"] = a.get("count", 0) + 1
    a["last"] = radar.now_cn().isoformat(timespec="seconds")
    save_state(st)
    log(f"开始执行 {date_str} {slot}（第 {a['count']} 次，原因 {reason}）")
    cmd = [PY, str(ROOT / "scripts" / "pipeline.py"), "--date", date_str, "--slot", slot, "--trigger", f"scheduler:{reason}"]
    try:
        env = dict(os.environ); env["RADAR_GIT_SYNC"] = "1"
        p = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, timeout=1500, env=env)
        tail = (p.stdout or "").strip().splitlines()[-6:] + (p.stderr or "").strip().splitlines()[-6:]
        ok = p.returncode == 0
        log(f"结束 {date_str} {slot}：exit={p.returncode} 用时 {time.time()-t0:.0f}s｜" + " / ".join(tail[-4:]))
    except subprocess.TimeoutExpired:
        ok = False
        log(f"超时 {date_str} {slot}（>1500s）")
    except Exception as e:
        ok = False
        log(f"异常 {date_str} {slot}：{type(e).__name__}: {e}")
    st = load_state()
    a = st.setdefault("attempts", {}).setdefault(key, {"count": 0})
    a["lastResult"] = "ok" if ok else "failed"
    a["seconds"] = round(time.time() - t0, 1)
    if ok:
        a["count"] = 0  # 成功后清零，保留 lastResult 供查
        st.setdefault("done", {})[date_str] = sorted(set(st.get("done", {}).get(date_str, [])) | {slot})
    else:
        # 失败的尝试保留次数以触发退避；成功后次数归零
        a["count"] = max(1, a.get("count", 0))
    st["lastRun"] = {"date": date_str, "slot": slot, "reason": reason, "ok": ok,
                     "at": radar.now_cn().isoformat(timespec="seconds"), "seconds": round(time.time() - t0, 1)}
    save_state(st)
    return ok


def write_health(extra=None):
    now = radar.now_cn()
    today = now.strftime("%Y-%m-%d")
    day = radar.load_day(today) or {}
    have = [e["id"] for e in day.get("editions", [])]
    info = {
        "alive": True, "pid": os.getpid(), "updatedAt": now.isoformat(timespec="seconds"),
        "timezone": "Asia/Shanghai", "schedule": [f"{b['time']} {b['name']}" for b in radar.BATCHES],
        "next": next_slot(now), "today": {"date": today, "published": have,
                                          "pending": [b["id"] for b in radar.BATCHES if b["id"] not in have]},
        "lastRun": (load_state() or {}).get("lastRun"),
        "archiveDays": len(radar.archive_dates()),
    }
    if extra:
        info.update(extra)
    radar.dump_json(HEALTH, info)


def selftest(at_str):
    now = datetime.fromisoformat(at_str)
    today = now.strftime("%Y-%m-%d")
    rows = []
    for b in radar.BATCHES:
        t = radar.slot_dt(today, b["id"])
        due = t <= now <= t + timedelta(hours=CATCHUP_HOURS)
        rows.append({"slot": b["id"], "time": b["time"], "dueAt": t.isoformat(timespec="seconds"),
                     "inWindow": due, "beforeSlot": now < t})
    print(json.dumps({"now": now.isoformat(timespec="seconds"), "rows": rows, "next": next_slot(now)}, ensure_ascii=False, indent=1))


def handle_signal(signum, frame):
    global _stop
    _stop = True
    log(f"收到信号 {signum}，准备退出")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--daemon", action="store_true")
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--at", default="")
    ap.add_argument("--interval", type=int, default=10)
    args = ap.parse_args()
    if args.selftest:
        selftest(args.at or radar.now_cn().isoformat(timespec="seconds"))
        return 0
    signal.signal(signal.SIGTERM, handle_signal)
    signal.signal(signal.SIGINT, handle_signal)
    # 单实例锁：防止多个调度器同时触发同一班次
    lock_path = ROOT / "data" / "scheduler.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_fd = open(lock_path, "w")
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        lock_fd.write(str(os.getpid()))
        lock_fd.flush()
    except BlockingIOError:
        print("[scheduler] 已有实例在运行，退出", flush=True)
        return 0
    log(f"调度器启动：pid={os.getpid()} 班次={'/'.join(b['time'] for b in radar.BATCHES)} 时区 Asia/Shanghai bootstrap={BOOTSTRAP}")
    if args.once:
        due = due_slots()
        log(f"[once] 到期批次：{due}")
        for d, s, r in due:
            run_slot(d, s, r)
        write_health()
        return 0
    while not _stop:
        try:
            due = due_slots()
            if due:
                write_health({"running": [f"{d}:{s}" for d, s, _ in due]})
                for d, s, r in due:
                    if _stop:
                        break
                    run_slot(d, s, r)
            write_health()
        except Exception as e:
            log(f"循环异常：{type(e).__name__}: {e}")
        for _ in range(max(1, args.interval)):
            if _stop:
                break
            time.sleep(1)
    write_health({"alive": False})
    log("调度器已退出")
    return 0


if __name__ == "__main__":
    sys.exit(main())
