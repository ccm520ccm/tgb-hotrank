# -*- coding: utf-8 -*-
"""GitHub Actions 内部常驻循环：每 5 分钟抓一次淘股吧 1 小时榜前 20，
提交 data/tgb.json 并 purge jsDelivr。单个 job 跑 25 分钟，
由每 10 分钟一次的 cron 排队接力，避免几小时的数据空窗。
"""
import os, subprocess, sys, time

BUDGET = 25 * 60              # 25 分钟，留 5 分钟给 job 上限 30 分钟
INTERVAL = 300                # 5 分钟一次
SQUASH_AFTER = 180            # 提交数超过就压成一条，避免仓库膨胀

ROOT = os.path.dirname(os.path.abspath(__file__))


def sh(cmd, check=True):
    r = subprocess.run(cmd, shell=True, cwd=ROOT, capture_output=True, text=True)
    if check and r.returncode != 0:
        print("命令失败:", cmd, "\n", (r.stderr or r.stdout)[-400:], flush=True)
    return r


def log(m):
    print(time.strftime("%H:%M:%S "), m, flush=True)


def fetch_once():
    r = sh("python tgb_fetch.py", check=False)
    out = (r.stdout or "") + (r.stderr or "")
    print(out[-600:], flush=True)
    return r.returncode == 0


def commit_push():
    st = sh("git status --porcelain data/tgb.json").stdout.strip()
    if not st:
        return False
    sh("git add data/tgb.json")
    sh('git -c user.name=tgb-relay-bot -c user.email=bot@users.noreply.github.com '
       'commit -q -m "chore: update tgb.json %s"' % time.strftime("%F %H:%M UTC", time.gmtime()))
    r = sh("git pull --rebase -q --autostash", check=False)
    r = sh("git push -q", check=False)
    if r.returncode != 0:
        log("push 失败，稍后重试")
        return False
    return True


def squash():
    n = sh("git rev-list --count HEAD", check=False).stdout.strip()
    try:
        n = int(n or 0)
    except ValueError:
        return
    if n <= SQUASH_AFTER:
        return
    log("提交数 %s，压缩历史" % n)
    sh("git checkout -q --orphan clean")
    sh("git add -A")
    sh('git -c user.name=tgb-relay-bot -c user.email=bot@users.noreply.github.com '
       'commit -q -m "chore: refresh history"')
    sh("git branch -q -M main")
    sh("git push -q -f origin main", check=False)


def purge():
    parts = (os.environ.get("GITHUB_REPOSITORY") or "/").split("/")
    if len(parts) != 2:
        return
    sh('curl -s -m 15 "https://purge.jsdelivr.net/gh/%s/%s@main/data/tgb.json"' % (parts[0], parts[1]),
       check=False)


def main():
    start = time.time()
    round_no = 0
    while time.time() - start < BUDGET:
        round_no += 1
        ok = fetch_once()
        if ok:
            if commit_push():
                purge()
        squash()
        log("第 %s 轮完成" % round_no)
        remain = BUDGET - (time.time() - start)
        if remain <= 0:
            break
        time.sleep(min(INTERVAL, remain))
    log("本轮 job 到时长上限，退出等下一轮调度")


if __name__ == "__main__":
    main()
