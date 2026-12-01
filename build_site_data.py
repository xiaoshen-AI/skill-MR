#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""汇总工作区数据 -> site/data/portal_data.js（网站唯一数据源）。

数据源：
  1. trending_data.json    —— 最新一期日榜（含 forks，字段最全）
  2. rankings_history.json —— 每日三维度快照 {日期:{daily/weekly/monthly:[...]}}
  3. GitHub热门项目商机日报-*.html —— 每期日榜历史（反解）
  4. build_report.py 的 PLANS / REPOS —— 商机方案 + 中文简介
  5. sources_data.json —— 多源情报（20+ 平台：榜单/博主媒体/包仓库），每条带来源平台

输出 window.PORTAL_DATA，三页共用；纯静态、file:// 双击即可加载。
  D.rankings = {daily:{date:snap}, weekly:{date:snap}, monthly:{date:snap}}
  D.snapshots = D.rankings.daily  （兼容旧代码）
  D.meta.periods = 日榜日期轴（三维度共用）
  D.sources = 多源元数据 + 各源条目（含 source 字段）
  D.mentions = {repo: [{source,...}]}  用于给榜单/商机条目标注来源平台
"""
import ast
import glob
import html
import json
import os
import re
from datetime import datetime

WORKDIR = "D:/WorkBuddy/GitHub热门项目"
SITE = os.path.join(WORKDIR, "site")
OUT = os.path.join(SITE, "data", "portal_data.js")


# ---------- 从 build_report.py 提取 PLANS / REPOS（用 ast，不执行脚本） ----------
def load_py_assign(name, default=None):
    src = open(os.path.join(WORKDIR, "build_report.py"), encoding="utf-8").read()
    tree = ast.parse(src)
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id == name:
                    return ast.literal_eval(node.value)
    return default


def load_plans():
    return load_py_assign("PLANS", [])


def load_cn_desc():
    cn = {}
    repos = load_py_assign("REPOS", [])
    for r in repos:
        # REPOS 元素结构: [repo, url, ?, ?, desc, ...] —— 取 [0] 和 [4]
        try:
            cn[r[0]] = r[4]
        except Exception:
            pass
    return cn


# ---------- 从日报 HTML 反解一期日榜 ----------
ROW = re.compile(
    r'<td class="repo"><a href="https://github.com/([^"]+)".*?'
    r'<td class="num today">\+([\d,]+)</td>\s*'
    r'<td class="num">([\d,]+)</td>\s*'
    r'<td class="lang"><span class="tag">([^<]+)</span></td>\s*'
    r'<td class="desc">(.*?)</td>', re.S)


def clean_desc(s):
    s = re.sub(r"<[^>]+>", "", s)
    return html.unescape(s).strip()


def parse_report(path):
    text = open(path, encoding="utf-8").read()
    date = re.search(r"(\d{4}-\d{2}-\d{2})\.html$", os.path.basename(path)).group(1)
    snap = re.search(r"数据快照[：:]\s*([^<]+)", text)
    fetch = re.search(r"抓取方式[：:]\s*([^<]+)", text)
    repos = []
    for repo, today, total, lang, desc in ROW.findall(text):
        repos.append({
            "repo": repo,
            "url": "https://github.com/" + repo,
            "desc": clean_desc(desc),
            "lang": lang.strip(),
            "today": int(today.replace(",", "")),
            "total": int(total.replace(",", "")),
        })
    return {
        "date": date,
        "snapshot": snap.group(1).strip() if snap else "",
        "fetch": fetch.group(1).strip() if fetch else "",
        "repos": repos,
    }


def decorate(arr, cn_desc):
    """给榜单数组补中文 desc、forks 字段，统一结构。"""
    out = []
    for r in arr:
        out.append({
            "repo": r["repo"], "url": r["url"],
            "desc": cn_desc.get(r["repo"], r.get("desc", "")),
            "lang": r.get("lang", ""), "today": r.get("today", 0),
            "total": r.get("total", 0), "forks": r.get("forks", 0),
        })
    return out


def main():
    cn_desc = load_cn_desc()
    gen_time = datetime.now().strftime("%Y-%m-%d %H:%M")

    # ===== daily：从日报 HTML 反解历史，最新一期用 trending_data.json 覆盖 =====
    daily = {}
    for path in glob.glob(os.path.join(WORKDIR, "GitHub热门项目商机日报-*.html")):
        snap = parse_report(path)
        if snap["repos"]:
            daily[snap["date"]] = snap

    latest = None
    p_json = os.path.join(WORKDIR, "trending_data.json")
    if os.path.isfile(p_json):
        latest = json.load(open(p_json, encoding="utf-8"))
    if latest:
        latest_date = max(daily) if daily else datetime.now().strftime("%Y-%m-%d")
        repos = decorate(latest, cn_desc)
        if latest_date in daily:
            daily[latest_date]["repos"] = repos
        else:
            daily[latest_date] = {"date": latest_date, "snapshot": "", "fetch": "", "repos": repos}

    # ===== weekly / monthly：从 rankings_history.json 读每日三维度 =====
    weekly, monthly = {}, {}
    p_rank = os.path.join(WORKDIR, "rankings_history.json")
    if os.path.isfile(p_rank):
        history = json.load(open(p_rank, encoding="utf-8"))
        for date, dims in history.items():
            if isinstance(dims, dict) and isinstance(dims.get("weekly"), list) and dims["weekly"]:
                weekly[date] = {"date": date, "snapshot": "", "fetch": "官方 Trending 周榜",
                                "repos": decorate(dims["weekly"], cn_desc)}
            if isinstance(dims, dict) and isinstance(dims.get("monthly"), list) and dims["monthly"]:
                monthly[date] = {"date": date, "snapshot": "", "fetch": "官方 Trending 月榜",
                                 "repos": decorate(dims["monthly"], cn_desc)}

    periods = sorted(daily.keys(), reverse=True)

    # ===== 多源情报：sources_data.json =====
    sources_payload = {"date": "", "generated": "", "stats": {}, "sources": [], "mentions": {}, "unavailable": []}
    p_src = os.path.join(WORKDIR, "sources_data.json")
    if os.path.isfile(p_src):
        try:
            loaded = json.load(open(p_src, encoding="utf-8"))
            # 只保留有效源、且每条去掉过长的空字段，控制文件体积
            kept = []
            for s in loaded.get("sources", []):
                if not s.get("ok") or not s.get("items"):
                    continue
                items = [{
                    "title": it.get("title", ""), "url": it.get("url", ""),
                    "desc": it.get("desc", ""), "repo": it.get("repo", ""),
                    "score": it.get("score", 0), "time": it.get("time", ""),
                } for it in s["items"]]
                kept.append({
                    "id": s["id"], "name": s["name"], "type": s["type"],
                    "url": s["url"], "count": len(items), "items": items,
                })
            sources_payload = {
                "date": loaded.get("date", ""),
                "generated": loaded.get("generated", ""),
                "stats": loaded.get("stats", {}),
                "sources": kept,
                "mentions": loaded.get("mentions", {}),
                "unavailable": loaded.get("unavailable", []),
            }
        except Exception as e:
            print("WARN sources_data.json parse failed:", e)

    data = {
        "meta": {
            "title": "GitHub 热门项目商机站",
            "periods": periods,
            "count": len(periods),
            "generated": gen_time,
            "dims": ["daily", "weekly", "monthly"],
            "dimLabels": {"daily": "日榜", "weekly": "周榜", "monthly": "月榜"},
        },
        "plans": load_plans(),
        "rankings": {"daily": daily, "weekly": weekly, "monthly": monthly},
        "snapshots": daily,  # 兼容旧代码
        "sources": sources_payload["sources"],
        "sourceMeta": {
            "date": sources_payload["date"], "generated": sources_payload["generated"],
            "stats": sources_payload["stats"], "unavailable": sources_payload["unavailable"],
        },
        "mentions": sources_payload["mentions"],
    }

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("window.PORTAL_DATA = ")
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write(";\n")

    print("WROTE", OUT)
    print("periods:", periods)
    print("plans:", len(data["plans"]))
    print("sources:", len(data["sources"]), "mentions:", len(data["mentions"]))
    for dim in ("daily", "weekly", "monthly"):
        snaps = data["rankings"][dim]
        print(f"  [{dim}] {len(snaps)} days:",
              ", ".join(f"{d}:{len(snaps[d]['repos'])}" for d in sorted(snaps, reverse=True)[:8]))


if __name__ == "__main__":
    main()
