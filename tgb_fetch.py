# -*- coding: utf-8 -*-
"""淘股吧 1 小时人气榜前 20 抓取 → data/tgb.json（给网页读的 v2 格式）

由 GitHub Actions 定时调度（云端运行，不需要任何电脑开机）。
抓取失败则不写文件，保留上一版，避免把好数据覆盖成空。
"""
import json, os, sys, re, datetime
import requests

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
H = {"User-Agent": UA, "Accept": "application/json, text/plain, */*"}
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "tgb.json")
TOP = 20


def norm(full):
    m = re.search(r"(\d{6})", str(full or ""))
    return m.group(1) if m else str(full or "")


def quotes(full_codes):
    if not full_codes:
        return {}
    for _ in range(3):
        try:
            r = requests.get("https://hq.tgb.cn/tgb/realHQList",
                             params={"stockCodeList": json.dumps(full_codes[:50])},
                             headers={**H, "Referer": "https://www.tgb.cn/"}, timeout=15)
            d = r.json()
            lst = d.get("dto") or d.get("data") or []
            out = {}
            for q in lst:
                out[str(q.get("stockCode") or q.get("fullCode") or "")] = q
            return out
        except Exception as e:
            print("行情重试:", e, file=sys.stderr)
    return {}


def main():
    r = requests.get("https://www.tgb.cn/new/nrnt/getNoticeStock",
                     params={"type": "H"},
                     headers={**H, "Referer": "https://www.tgb.cn/new/nrnt/toPopularityBoard",
                              "X-Requested-With": "XMLHttpRequest"}, timeout=20)
    if r.status_code != 200:
        print("榜单 HTTP", r.status_code, "→ 保持上一版", file=sys.stderr)
        return 1
    d = r.json().get("dto") or []
    if len(d) < TOP:
        print("榜单条数不足 %d（%d 条）→ 保持上一版" % (TOP, len(d)), file=sys.stderr)
        return 1

    rows, codes = [], []
    for i, it in enumerate(d[:TOP], 1):
        gns = [g.get("gnName") for g in (it.get("gnList") or []) if g.get("gnName")]
        fc = str(it.get("fullCode") or "")
        codes.append(fc)
        rows.append({"rank": int(it.get("ranking") or i), "fullCode": fc,
                     "code": norm(fc), "name": (it.get("stockName") or "").strip(),
                     "chg": None, "tag": "、".join(gns[:2]),
                     "p": None if it.get("popularValue") is None else int(it["popularValue"]),
                     "u": None if it.get("continuenum") is None else int(it["continuenum"]),
                     "lb": str(it["linkingBoard"]) if it.get("linkingBoard") else None})

    qs = quotes(codes)
    for x in rows:
        q = qs.get(x["fullCode"]) or qs.get(x["code"]) or {}
        rate, price = q.get("pxChangeRate"), q.get("price")
        if rate is not None and (price or 0) > 0:
            x["chg"] = round(float(rate), 2)

    rows.sort(key=lambda x: x["rank"])
    now = datetime.datetime.utcnow() + datetime.timedelta(hours=8)
    payload = {"stamp": now.strftime("%Y-%m-%d %H:%M"), "ts": int(now.timestamp() * 1000),
               "v": 2, "src": "gh-actions", "tgb": rows}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)
    print("写入", OUT, "| stamp", payload["stamp"], "|", len(rows), "条 | top1",
          rows[0]["name"], rows[0]["chg"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
