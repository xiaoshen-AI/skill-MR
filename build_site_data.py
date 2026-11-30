#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""汇总工作区数据 -> site/data/portal_data.js（网站唯一数据源）。

数据源：
  1. trending_data.json  —— 最新一期榜单（含 forks，字段最全）
  2. GitHub热门项目商机日报-*.html —— 每期榜单（反解历史）
  3. build_report.py 的 PLANS / REPOS —— 商机方案 + 中文简介

输出 window.PORTAL_DATA，三页共用；纯静态、file:// 双击即可加载。
"""
import ast
import glob
import html
import json
import os
import re

WORKDIR = "D:/WorkBuddy/GitHub热门项目"
SITE = os.path.join(WORKDIR, "site")
OUT = os.path.join(SITE, "data", "portal_data.js")

# ---------- 从 build_report.py 提取 PLANS（用 ast，不执行脚本） ----------
def load_plans():
    src = open(os.path.join(WORKDIR, "build_report.py"), encoding="utf-8").read()
    tree = ast.parse(src)
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id == "PLANS":
                    return ast.literal_eval(node.value)
    return []

# ---------- 从日报 HTML 反解一期榜单 ----------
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

def load_latest_json():
    p = os.path.join(WORKDIR, "trending_data.json")
    if not os.path.isfile(p):
        return None
    arr = json.load(open(p, encoding="utf-8"))
    # 按 today 从高到低排，与日报「官方顺序」不同，但数据一致
    return arr

def main():
    snapshots = {}
    # 所有日报 HTML
    for path in glob.glob(os.path.join(WORKDIR, "GitHub热门项目商机日报-*.html")):
        snap = parse_report(path)
        if snap["repos"]:
            snapshots[snap["date"]] = snap

    # 最新一期用 trending_data.json 覆盖（字段更全，含 forks），并用日报补中文 desc/中文简介
    latest = load_latest_json()
    if latest:
        # 找到最新日报日期
        latest_date = max(snapshots) if snapshots else None
        # 用 build_report.py 的 REPOS 中文 desc 做覆盖
        src = open(os.path.join(WORKDIR, "build_report.py"), encoding="utf-8").read()
        tree = ast.parse(src)
        cn_desc = {}
        for node in tree.body:
            if isinstance(node, ast.Assign):
                for t in node.targets:
                    if isinstance(t, ast.Name) and t.id == "REPOS":
                        for r in ast.literal_eval(node.value):
                            cn_desc[r[0]] = r[4]
        jmap = {r["repo"]: r for r in latest}
        repos = []
        for r in latest:
            repos.append({
                "repo": r["repo"], "url": r["url"],
                "desc": cn_desc.get(r["repo"], r["desc"]),
                "lang": r["lang"], "today": r["today"], "total": r["total"],
                "forks": r.get("forks", 0),
            })
        if latest_date:
            snapshots[latest_date]["repos"] = repos
        else:
            # 无日报兜底：直接从 JSON 造一期
            from datetime import datetime
            d = datetime.now().strftime("%Y-%m-%d")
            snapshots[d] = {"date": d, "snapshot": "", "fetch": "", "repos": repos}

    periods = sorted(snapshots.keys(), reverse=True)
    data = {
        "meta": {
            "title": "GitHub 热门项目商机站",
            "periods": periods,
            "count": len(periods),
            "generated": __import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M"),
        },
        "plans": load_plans(),
        "snapshots": snapshots,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("window.PORTAL_DATA = ")
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write(";\n")
    print("WROTE", OUT)
    print("periods:", periods)
    print("plans:", len(data["plans"]))
    for d in periods:
        print("  ", d, len(snapshots[d]["repos"]), "repos")

if __name__ == "__main__":
    main()
