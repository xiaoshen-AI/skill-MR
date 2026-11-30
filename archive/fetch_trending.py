#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""抓取 GitHub 官方 Trending 日榜页面，用 urllib + 正则解析 article.Box-row。"""
import urllib.request
import urllib.error
import re
import json
import sys

URL = "https://github.com/trending?since=daily"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}


def fetch_html(url):
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
            return data.decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        print(f"HTTPError: {e.code} {e.reason}", file=sys.stderr)
        raise
    except urllib.error.URLError as e:
        print(f"URLError: {e.reason}", file=sys.stderr)
        raise


def strip_tags(s):
    s = re.sub(r"<[^>]+>", "", s)
    s = s.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    s = s.replace("&quot;", '"').replace("&#39;", "'").replace("&nbsp;", " ")
    return re.sub(r"\s+", " ", s).strip()


def parse_trending(html):
    # 按 article.Box-row 切块
    articles = re.findall(r'<article class="Box-row".*?</article>', html, re.S)
    results = []
    for art in articles:
        # repo 全名: <h2 ...><a href="/owner/repo"
        m_repo = re.search(r'<h2[^>]*>\s*<a[^>]*href="/([^"/]+/[^"#?]+)"', art, re.S)
        if not m_repo:
            continue
        repo = m_repo.group(1).strip()

        # 简介: <p ...> ... </p>，class 通常含 col-9
        m_desc = re.search(r'<p[^>]*class="[^"]*col-9[^"]*"[^>]*>(.*?)</p>', art, re.S)
        desc = strip_tags(m_desc.group(1)) if m_desc else ""

        # 语言
        m_lang = re.search(r'itemprop="programmingLanguage">\s*([^<]+?)\s*</span>', art, re.S)
        lang = strip_tags(m_lang.group(1)) if m_lang else ""

        # stars today: "N stars today"
        m_today = re.search(r'([\d,]+)\s+stars?\s+today', art, re.S)
        today = int(m_today.group(1).replace(",", "")) if m_today else 0

        # total stars: href="/owner/repo/stargazers" 里的数字，取第一个 stat
        m_total = re.search(r'href="/' + re.escape(repo) + r'/stargazers"[^>]*>(.*?)</a>', art, re.S)
        if m_total:
            total_txt = strip_tags(m_total.group(1))
            num = re.search(r'([\d,]+)', total_txt)
            total = int(num.group(1).replace(",", "")) if num else 0
        else:
            total = 0

        # forks
        m_forks = re.search(r'href="/' + re.escape(repo) + r'/forks"[^>]*>(.*?)</a>', art, re.S)
        forks = 0
        if m_forks:
            num = re.search(r'([\d,]+)', strip_tags(m_forks.group(1)))
            forks = int(num.group(1).replace(",", "")) if num else 0

        results.append({
            "repo": repo,
            "url": f"https://github.com/{repo}",
            "desc": desc,
            "lang": lang,
            "today": today,
            "total": total,
            "forks": forks,
        })
    return results


def main():
    html = fetch_html(URL)
    print(f"HTML length: {len(html)}", file=sys.stderr)
    data = parse_trending(html)
    print(f"Parsed {len(data)} repos", file=sys.stderr)
    out = "D:/WorkBuddy/GitHub热门项目/trending_data.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    # 打印摘要
    for d in data[:30]:
        print(f"{d['today']:>6} | {d['total']:>8} | {d['lang']:<12} | {d['repo']:<45} | {d['desc'][:50]}")


if __name__ == "__main__":
    main()
