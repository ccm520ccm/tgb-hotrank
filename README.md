# 淘股吧中继 · GitHub Actions 免费版

## 这个方案在干什么

淘股吧榜单接口不允许跨域（网页直接抓会被浏览器拦），所以必须要有人替网页去抓。

原来替网页抓的是「云主机上的常驻脚本 + 境外 ntfy 中转」，问题是：
- 云主机一没会话就回收进程 → 一天重启 31 次，实际退回整点更新；
- ntfy 在境内 3~12 秒才回 → 网页等不及就退回快照。

现在换成：
```
GitHub Actions（云端定时，每 10 分钟，免费，不用开任何电脑）
        ↓ 抓淘股吧 1 小时榜
仓库里的 data/tgb.json（每次自动提交）
        ↓ jsDelivr 国内加速（免费、带 CORS）
手机网页（直接 fetch，几百毫秒）
```

成本 0 元；不需要 VPS、不需要家里电脑开着；网页侧不再依赖境外 ntfy。

## 你需要做的（一次性，约 10 分钟）

1. 在 GitHub 建一个 **Public** 仓库，名字随意，例如 `tgb-relay`。
2. 把本目录里所有文件（含 `.github/workflows/tgb.yml`、`tgb_fetch.py`、`data/`）上传到仓库根目录。
3. 仓库 → **Actions** 标签页 → 若提示，点 `I understand my workflows, go ahead and enable them`。
4. 点 `tgb-relay` → `Run workflow` 手动跑一次，看日志里是否打印
   `写入 data/tgb.json ... | 20 条 | top1 西安饮食 10.07`。
   - 如果日志报「榜单 HTTP 403/502」或「条数不足」，说明淘股吧对海外 IP 有风控，这个方案不能用，告诉我，改走「家里电脑常驻」。
5. 成功后，把仓库地址（`https://github.com/<你的用户名>/<仓库名>`）发给我，我把网页数据源切到
   `https://cdn.jsdelivr.net/gh/<用户名>/<仓库名>@main/data/tgb.json` 并发布。

## 说明

- 频率：cron 写的是 `*/10`，GitHub 免费排期常有 0~10 分钟延迟，实际 10~20 分钟一版。
- 抓失败不会覆盖旧数据（脚本直接退出，仓库保留上一版）。
- jsDelivr 有缓存，workflow 里已带 purge 步骤，提交后主动清缓存。
- 想更密可以改 `.github/workflows/tgb.yml` 里的 `*/10` 为 `*/5`，但 GitHub 免费排期不会严格 5 分钟。
