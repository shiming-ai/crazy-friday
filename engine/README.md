# AI营 · 商业情报引擎（V51）

Crazy Friday 首页「AI 营 · 每日商业情报」的数据与自动化底座。每天北京时间 **08:00 / 12:30 / 19:30** 各发布 10 条，每天 30 条；全流程无人值守。

## 1. 每天自动做什么

```
每班次 pipeline.py（单批）：
  1) collect   全球信息源并发抓取（20 个源，见 radar.py RSS_SOURCES）
  2) verify    对候选 URL 做真实 HTTP 访问（状态码 / 最终地址 / 页标题匹配），不过核验不进池
  3) compose   模型成稿：按 9 项商业拆解写 10 条（每 4 条一组请求，不足 10 自动补稿，最少 6 条）
  4) validate  字段完整性 + 最小信息量 + 唯一链接 + 来源核验 + 跨日去重（重复推荐=0）
  5) store     写 data/archive/YYYY-MM-DD.json（只追加不覆盖）、data/db/opportunities.jsonl、used_urls.json
  6) build     校验全部归档 → ../dist/editions.json、archive/*.json、archive/index.json、search.json
  7) proposals 当日三批齐全后，取评分最高 3 条生成产品创意草案（data/db/proposals/，仅本地草稿，需创始人授权）
  8) publish   调平台 publish.js 发布静态站
  9) accept    本地一致性 + 线上 editions.json 回读校验，写 data/runs/*.json
```

失败处理：任一步失败 → 不写归档、不覆盖上一版前端数据，退出码非 0；调度器按下班退避重试（90s → 10min → 30min，最多 3 次）。旧批次永不删除。

## 2. 每条情报的字段（9 项商业拆解）

| 字段 | 含义 |
| --- | --- |
| `event` | 具体事件（谁、何时、做了什么） |
| `source{name,url,published}` | 原始来源与链接（必须是线索池原始 URL，且已通过 HTTP 核验） |
| `insight` | 信息差与商业价值 |
| `customer` | 目标客户与真实需求 |
| `tools[{name,entry,use}]` | 具体工具与入口 |
| `cost` / `time` / `level` | 启动成本、上手时间、门槛 |
| `pricing` | 可测试的收费方式（具体报价与交付物） |
| `channels[]` | 获客渠道 |
| `steps[]` | 今天就能做的 3-5 步 |
| `risk` | 风险与最小验证方法 |
| `metric` / `why` / `score` / `cat` | 关键数据 / 一句话价值 / 编辑评分 / 赛道 |

校验（`radar.validate`）会拦下：字段缺失、文本过短、步骤<3、工具为空、链接重复/非 http、未通过核验、评分越界、赛道非法、未来批次混入。

## 3. 常驻调度器

```bash
cd /workspace/projects/09-crazy-friday-v51/engine
python3 scripts/scheduler.py --daemon            # 常驻：每 10 秒检查班次
python3 scripts/scheduler.py --once              # 只跑一轮（补跑/测试）
python3 scripts/scheduler.py --selftest --at "2026-12-29T08:00:05+08:00"
```

- 时区固定 `Asia/Shanghai`；班次 `08:00 am / 12:30 noon / 19:30 pm`（`radar.slot_dt`）。
- 幂等：当天该批次已归档 → 跳过；`RADAR_BOOTSTRAP="2026-12-29:am"` 可让缺失的当日批次立即补跑一次。
- 补跑窗口：到点后 8 小时内缺失自动补发；**不会提前发布未来批次**。
- 心跳：`data/health.json`（pid、下一班时间、今日已发/待发、最近一次运行）。
- 状态：`data/scheduler_state.json`（各批次尝试次数/结果）；日志：`data/logs/scheduler.log`。
- 执行记录：`data/runs/<UTC时间>-<日期>-<批次>.json` + `data/runs/history.jsonl`。

## 4. 云端方案（GitHub Actions + Pages，与沙箱双保险）

仓库：`shiming-ai/crazy-friday`（公开），站点：https://shiming-ai.github.io/crazy-friday/ 。工作流 `.github/workflows/radar.yml`：

- 定时：UTC `00:20 / 04:50 / 11:50`（北京时间 `08:20 / 12:50 / 19:50`），比沙箱调度器晚 20 分钟做兜底；沙箱已发则该次运行幂等跳过，仅重新部署 Pages。
- 手动：`gh workflow run radar.yml -f slot=noon -f date=2026-12-29 -f dry_run=false`；`dry_run=true` 只验证能否成稿并通过校验，不写归档、不部署。
- 流程：`pipeline.py --trigger github-actions --no-publish` → 提交 `engine/data` 与 `dist` → 上传并部署 Pages。
- Secrets：`MODELADD_API_KEY`（必需）；推送通道变量见第 5 节。
- 与沙箱同步：沙箱端 `pipeline.py` 在 `RADAR_GIT_SYNC=1` 时跑前 `git pull --rebase --autostash`、成功后 `git add engine/data dist && commit && push`，两端以仓库为单一事实来源。

## 4.4 运行环境（runtime.env）

由容器 `workspace-init/init` 自启的调度器进程环境里没有 `AGENTOS_RUNTIME_ID`，会导致 `publish.js` 无法发布预览位。已做两层修复：

- `engine/config/runtime.env`（`chmod 600`，已加入 `.gitignore`，不入库）保存 `AGENTOS_RUNTIME_ID`；`pipeline.publish_site()` 调用发布脚本前从这里补齐环境变量。
- `/.PlnPyKFp4CRfFtgC1/workspace-init/init` 的自启段启动调度器前 `source` 同一文件。

若沙箱重建导致 runtime id 变化，更新 `config/runtime.env` 即可（或重新以交互环境启动调度器）。

## 4.5 增长与收录（自动）

- 每条情报生成静态页 `dist/i/<日期>-<批次>-<序号>.html`（11 个板块、NewsArticle 结构化数据、canonical、上下篇、订阅 CTA `咨询年度订阅 ¥299/年`、联系入口），由 `radar.build()` 调用 `scripts/sitepages.py` 生成。
- 同时产出 `dist/sitemap.xml`、`dist/robots.txt`、`dist/feed.xml`（最新 30 条 RSS）。
- 发布后云端自动跑 `scripts/indexnow.py`：用站点根目录的 `<32位key>.txt` 向 IndexNow 提交当天新增 URL（Bing / Yandex 等），不需要额外账号。
- 推送/分发链接默认指向 Pages：`https://shiming-ai.github.io/crazy-friday/i/<日期>-<批次>-<序号>.html`；`notify.py` 生成的每日摘要（`data/db/digest/`）附「可复制分发文案」（小红书 / 朋友圈 / 微信群一句话版），可直接粘贴发布。

## 4.6 每日简报页（brief）

- `dist/brief/<YYYY-MM-DD>.html`：一天的每日简报。顶部「今日看点」按评分取 Top3（每条含 为什么值钱 / 信息差与商业价值 / 今天就能做 / 可测试的收费方式），下面按早报 / 午报 / 晚报列出当日全部条目，底部订阅 CTA。随每批发布由 `sitepages.brief_html()` 刷新，并写入 `sitemap.xml`。
- 首页情报区底部 `.ayfoot51` 的「今日简报 →」入口（`#brief51`）随日期自动指向当天简报页。
- 推送与分发链接均指向该页：`brief/<date>.html`（页面可被搜索收录，也适合直接转发）。

## 5. 情报推送（每批 Top3）

每批发布并通过线上验收后，`pipeline.py` 自动调用 `notify.py`：把该批 Top3（按评分）推到已配置的通道，同时把摘要写入 `data/db/digest/YYYY-MM-DD-<slot>.md`（当天汇总 `YYYY-MM-DD.md`）。推送失败不影响发布结果，记录在 `data/runs/<run>.json` 的 `notify` 字段。

推送内容：每条精选含 为什么值钱 / 信息差 / 今天就能做 / 可测试收费 四行要点 + 读完整拆解链接，末尾附「今日简报」与「本批全部」链接。飞书走 interactive 卡片，邮件走 HTML 卡片（纯文本兜底），企业微信/钉钉/Server酱/PushPlus 走 markdown。小红书/朋友圈/微信群分发文案只写入落盘摘要（digest），不随推送发出。

| 通道 | 配置项（`config/push.json`） | 环境变量 |
|---|---|---|
| 企业微信机器人 | `wecom.webhook` | `WECOM_WEBHOOK` |
| 飞书机器人 | `feishu.webhook` | `FEISHU_WEBHOOK` |
| 钉钉机器人 | `dingtalk.webhook` + `secret`（可选加签） | `DINGTALK_WEBHOOK` / `DINGTALK_SECRET` |
| Server酱（微信） | `serverchan.sendkey` | `SERVERCHAN_KEY` |
| PushPlus（微信） | `pushplus.token` | `PUSHPLUS_TOKEN` |
| 邮件 SMTP | `email.host/port/user/password/to` | `SMTP_HOST` `SMTP_PORT` `SMTP_USER` `SMTP_PASS` `SMTP_TO` `SMTP_SSL` |

- 配置模板：`config/push.example.json`，复制为 `config/push.json`（`chmod 600`），**不要提交到仓库**；环境变量优先于文件。
- 未配置任何通道时只落盘摘要，不报错。
- 测试：`python3 scripts/notify.py --test`；只预览不发送：`python3 scripts/notify.py --date 2026-12-29 --slot am --dry-run`；重发：加 `--force`。
- 去重：已发送记录在 `data/db/digest/.sent.json`，同批重复调用自动跳过。
- 推送链接：`read.html?date=&id=&sharecode=`（独立阅读）与首页 `?date=&slot=&sharecode=`（直达对应批次）。

## 6. 凭证与安全

- 模型密钥只从环境变量 `MODELADD_API_KEY` 或本机 `~/.workbuddy/models.json` 读取；**不写入仓库、归档、前端或执行记录**。
- 情报只收录公开来源，不抓取付费会员内容、不绕过登录与付费墙。
- 产品创意草案只写本地 `data/db/proposals/`，状态固定为 `draft-pending-approval`，不自动发布、不产生费用。

## 7. 验收与回滚

```bash
python3 scripts/radar.py --build            # 校验并重建前端数据
cat data/health.json                        # 调度器心跳
tail -n 20 data/logs/scheduler.log          # 调度日志
ls data/runs | tail                         # 最近执行记录
```

回滚：升级前完整备份在 `/workspace/backups/20261229-0340-pre-v51-baseline.tar.gz`（V50+3D+播报 / 合作空间 V50 / 04 雷达 v0.3）；历史每日归档各自独立文件，可直接回退 `dist/editions.json` 到任意一天。
