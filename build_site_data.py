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
  D.descMap  = {repo: 中文简介}  （榜单条目不再重复存 desc，渲染时按 repo 回查）
  D.meta.periods = 日榜日期轴（三维度共用）
  D.sources = 多源元数据 + 各源精简条目（每源留渲染所需的前 8 条）
  D.mentions = {repo: [{source}]}  用于给榜单/商机条目标注来源平台
体积优化：紧凑 JSON 输出（无 indent）；移除 snapshots 冗余别名；desc 全局去重
（118 唯一 repo，原文案重复 78KB）；sources 条目只留 title/url/repo 三字段。
前端 snapOf/renderRows/renderSources 已同步适配，展示与全量数据完全一致。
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
            # 体积优化：网站每源最多展示 4 条(首页)/5 条 repo(历史页)，
            # 只需保留渲染用到的 title/url/repo 三字段，且每源最多留 8 条（有 repo 优先）。
            # count 仍写原始条目数，统计用 total_items 保留原值，展示与全量时完全一致。
            kept = []
            total_items = 0
            for s in loaded.get("sources", []):
                if not s.get("ok") or not s.get("items"):
                    continue
                raw = s["items"]
                total_items += len(raw)
                with_repo = [it for it in raw if it.get("repo")]
                no_repo = [it for it in raw if not it.get("repo")]
                picked = (with_repo + no_repo)[:8]
                items = [{
                    "title": it.get("title", ""), "url": it.get("url", ""),
                    "repo": it.get("repo", ""),
                } for it in picked]
                kept.append({
                    "id": s["id"], "name": s["name"], "type": s["type"],
                    "url": s["url"], "count": len(raw), "items": items,
                })
            # mentions：网站只用到 source 名称做角标，按 repo 去重后仅保留 source，
            # 结构仍是 [{source:...}]，前端无需改动。
            mentions_slim = {}
            for repo, arr in loaded.get("mentions", {}).items():
                names, seen = [], set()
                for m in arr:
                    n = m.get("source", "")
                    if n and n not in seen:
                        seen.add(n)
                        names.append({"source": n})
                if names:
                    mentions_slim[repo] = names
            stats = dict(loaded.get("stats", {}))
            stats["total_items"] = total_items
            sources_payload = {
                "date": loaded.get("date", ""),
                "generated": loaded.get("generated", ""),
                "stats": stats,
                "sources": kept,
                "mentions": mentions_slim,
                "unavailable": loaded.get("unavailable", []),
            }
        except Exception as e:
            print("WARN sources_data.json parse failed:", e)

    # 体积优化：把每个 repo 的中文简介抽成全局字典（118 个唯一 repo，原文案在
    # 三维度多天里重复出现 78KB）。榜单条目只留 repo 键，渲染时按 repo 回查 descMap。
    # 同一 repo 的中文简介每天会被重写（33 个 repo 存在多版本），按日期升序遍历、
    # 让新日期覆盖旧日期，descMap 保留每个 repo 的最新简介。
    desc_map, rankings = {}, {}
    for dim in ("daily", "weekly", "monthly"):
        bucket = {"daily": daily, "weekly": weekly, "monthly": monthly}[dim]
        slim = {}
        for date in sorted(bucket):
            snap = bucket[date]
            repos = []
            for r in snap["repos"]:
                desc = r.get("desc", "")
                if desc:
                    desc_map[r["repo"]] = desc  # 日期升序，新版本覆盖旧版本
                repos.append({
                    "repo": r["repo"], "url": r["url"],
                    "lang": r.get("lang", ""), "today": r.get("today", 0),
                    "total": r.get("total", 0), "forks": r.get("forks", 0),
                })
            slim[date] = {"date": snap.get("date", date),
                          "snapshot": snap.get("snapshot", ""),
                          "fetch": snap.get("fetch", ""), "repos": repos}
        rankings[dim] = slim

    # ⑧ 真实案例沉淀：读 verified_cases.json（空则如实显示，网站据此展示"已验证案例"）
    try:
        _vc = json.load(open(os.path.join(WORKDIR, "verified_cases.json"), encoding="utf-8"))
        verified_cases = _vc.get("cases", [])
    except Exception:
        verified_cases = []

    # ⑦ 赚钱信号深挖：读 money_signals.json（AI 联网核对原文后写的赚钱逻辑链）
    try:
        _ms = json.load(open(os.path.join(WORKDIR, "money_signals.json"), encoding="utf-8"))
        money_signals = _ms.get("signals", [])
        money_note = _ms.get("note", "")
        money_date = _ms.get("date", "")
    except Exception:
        money_signals, money_note, money_date = [], "", ""
    # 回退候选：无深挖结果时展示机械筛出的候选清单（原文信息，待深挖）
    money_cands = []
    if not money_signals:
        try:
            _mc = json.load(open(os.path.join(WORKDIR, "money_candidates.json"), encoding="utf-8"))
            money_cands = _mc.get("candidates", [])[:12]
        except Exception:
            pass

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
        "verifiedCases": verified_cases,
        "moneySignals": money_signals,
        "moneyNote": money_note,
        "moneyDate": money_date,
        "moneyCandidates": money_cands,
        "rankings": rankings,
        "descMap": desc_map,
        # snapshots 冗余别名已移除（与 rankings.daily 完全重复，前端仅一处兜底引用已同步改造）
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
        # 紧凑输出：去掉 indent 产生的空白（原 indent=2 浪费约 114KB），gzip 后差异更小
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")

    print("WROTE", OUT)
    print("periods:", periods)
    print("plans:", len(data["plans"]))
    print("descMap:", len(desc_map), "repos")
    print("sources:", len(data["sources"]), "mentions:", len(data["mentions"]))
    print("moneySignals:", len(money_signals), "moneyCandidates:", len(money_cands))
    print("size:", round(os.path.getsize(OUT) / 1024, 1), "KB")
    for dim in ("daily", "weekly", "monthly"):
        snaps = data["rankings"][dim]
        print(f"  [{dim}] {len(snaps)} days:",
              ", ".join(f"{d}:{len(snaps[d]['repos'])}" for d in sorted(snaps, reverse=True)[:8]))


if __name__ == "__main__":
    main()
