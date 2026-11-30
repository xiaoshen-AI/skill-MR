#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成自包含、可离线、可打印的 GitHub 热门项目商机日报 HTML。

数据源：GitHub 官方 Trending 日榜（fetch_trending.py 用 urllib + 正则 article.Box-row 抓取，
结果落盘 trending_data.json）。对比基准：工作区内日期早于今天的最近一份日报。
"""
import html
import glob
import os
import re

DATE = "2026-11-30"
WEEKDAY = "星期一"
SNAPSHOT = "2026-11-30 12:43（GMT+8）"
FETCH_METHOD = "官方页面直取（Python urllib + 正则解析 article.Box-row，未走 Search API）"
WORKDIR = "D:/WorkBuddy/GitHub热门项目"

# repo, lang, today, total, desc —— 数字取自当日 trending_data.json（官方页面直取快照）
REPOS = [
    ("elementalsouls/Claude-BugHunter", "Python", 1221, 28859, "面向 Claude Code 的漏洞 hunting / 红队技能包：85 个技能、16 个斜杠命令、24 类漏洞的 681 个已披露报告模式，附企业身份与基础设施攻击矩阵。"),
    ("obra/superpowers", "Shell", 826, 330027, "真正可用的 agentic 技能框架与软件开发方法论。"),
    ("HKUDS/CLI-Anything", "Python", 622, 68326, "让所有软件变成 Agent-Native：CLI-Hub 把任意软件封装为命令行接口。"),
    ("jingyaogong/minimind", "Python", 353, 73119, "两小时从 0 训出你的 64M 大模型，中文教程齐全。"),
    ("cursor/plugins", "TypeScript", 175, 20427, "Cursor 插件规范与官方插件集。"),
    ("firecrawl/firecrawl", "TypeScript", 655, 213104, "让 Agent 更聪明的数据基础设施：一个 API 搜索、抓取并访问 550+ 数据源。"),
    ("nginx/nginx", "C", 94, 33894, "NGINX 开源官方仓库。"),
    ("openvinotoolkit/openvino", "C++", 101, 13188, "用于优化与部署 AI 推理的开源工具套件。"),
    ("cathrynlavery/diagram-design", "HTML", 530, 75630, "面向 Claude Code / Codex / Copilot / Cursor 的编辑级示意图设计，52 种图表类型，自包含 HTML+SVG，无阴影、拒绝 Mermaid 味。"),
    ("mvanhorn/last30days-skill", "Python", 552, 77626, "跨 Reddit、X、YouTube、HN、Polymarket 和全网调研任意话题，再综合出有依据的摘要。"),
    ("google-labs-code/stitch-skills", "TypeScript", 332, 14433, "配合 Stitch MCP Server 的 Agent Skills 库，遵循开放标准，兼容 Gemini CLI、Claude Code、Cursor 等。"),
    ("mjmirza/app-store-compliance", "Shell", 715, 9275, "规避 App Store / Google Play 拒审：128 种拒审模式与修复、隐私清单与数据安全检查、117 个合规截止日期，附 AI 编程助手技能。"),
    ("Tracer-Cloud/opensre", "Python", 309, 16761, "面向 CI/CD 可靠性的开源 Agent。"),
    ("toeverything/AFFiNE", "TypeScript", 458, 80449, "不只是 Notion 和 Miro：下一代知识库，把规划、整理、创作合到一起，隐私优先、开源、可定制。"),
    ("XiaoYouChR/Ghost-Downloader-3", "Python", 614, 21297, "下载器的集大成者，一个下载器足矣。"),
    ("zhouxiaoka/autoclip", "Python", 557, 18820, "开源版 OpusClip：本地优先、零订阅的 AI 长视频切短视频工具，自动生成字幕、封面与发布文案，适配抖音、小红书、TikTok、Reels、Shorts。"),
]

# 商机方案：按「多久见回头钱」从快到慢排序。sort_key = 最早回本天数，用于保证表格顺序。
PLANS = [
    {
        "title": "用零订阅开源工具做「内容代生产」接单",
        "sort_key": 7,
        "pattern": "对应 autoclip（+557）、Ghost-Downloader-3（+614）、diagram-design（+530）—— 长视频切短视频、下载整理、做图这些重复劳动正被工具自动化；工具免费了，服务差价就是利润，且三者都主打本地优先 / 自包含。",
        "threshold": "50～200 元。一台能上网的电脑即可，工具开源免费；可选花几十块买素材 / 字体会员提升成品质感。",
        "first": "用 autoclip 把一段长视频切成短视频，再用 diagram-design 生成几张配图当样品。拿样品去闲鱼 / 豆瓣 / 朋友圈发「帮博主把长视频切短视频、配封面图」，先接 3 单练手。",
        "income": "30～100 元/条短视频、20～50 元/张图。攒够 10 个作品集后涨到 100～300 元/单，再包月接「每周 5 条」稳定客户。收钱对象是内容创作者、小商家、培训机构。",
        "payback": "1～3 周。所有方案里见回头钱最快的，交付即时、客户现成，第一周就能有试单。",
        "risk": "本质是服务生意，用时间换钱、上限受工时约束，客户可能反复改稿。提前写清「含几次修改」，并用工具把单条制作时间压到 10 分钟以内才划算。",
    },
    {
        "title": "卖「AI 技能包 / 提示词模板」数字产品",
        "sort_key": 14,
        "pattern": "对应 Claude-BugHunter（+1,221，冠军）、superpowers（+826）、stitch-skills（+332）、cursor/plugins（+175）—— 今日 Top 10 里 4 个项目都在做同一件事：把某个领域的 know-how 打包成 AI 能直接调用的技能文件。",
        "threshold": "0～20 元。闲鱼 / 爱发电开店免费；最多花十几块做一张封面图。",
        "first": "挑一个足够窄的场景（如「餐饮店朋友圈文案」「Excel 常用公式」「租房避坑话术」），用免费 AI 把经验整理成 10～20 条可直接复制的提示词 / 规则，导出 PDF，当天上架闲鱼，标题写清「帮用户省什么时间」。",
        "income": "9.9～49 元/份。先低价冲 20 个真实好评，再提到 29～99 元；积累案例后出「按你的场景定制版」199 元起。收钱对象是同平台的零散买家，不投广告、不囤货。",
        "payback": "2～4 周。闲鱼自带搜索流量，首单通常 1～2 周内出现；坚持日更 3～5 个链接，1 个月左右能稳定出单。",
        "risk": "同质化严重、免费内容会替代你。破法是持续更新 + 做「场景足够窄」的差异化（专做「餐饮店朋友圈文案」而非泛文案）；平台可能限流，需多平台备份。",
    },
    {
        "title": "卖「自查清单 / 避坑表」一次性文档",
        "sort_key": 14,
        "pattern": "对应 app-store-compliance（+715，今日逆势上涨 +35%）—— 128 种拒审模式 + 117 个合规截止日期，说明「把踩坑经验整理成可勾选清单」是高价值、可复制的产品形态，且今天热度还在逆势上升。",
        "threshold": "0～10 元。腾讯文档 / Canva 免费版足够做一份排版清晰的清单。",
        "first": "选一个高频踩坑场景（如「淘宝新店被罚的 30 个动作」「简历被 HR 刷掉的常见写法」「装修合同里的坑」），把你亲历或公开可查的案例整理成 30～50 条 + 一张可勾选自查表，导出 PDF。",
        "income": "9.9～39 元/份，配「付费答疑」59 元/次。每个新案例都补进清单，出「行业版 / 进阶版」再卖一轮。收钱对象是即将踩坑、愿花小钱买安心的普通人。",
        "payback": "2～6 周。清单类产品决策成本低，闲鱼 / 小红书挂出后 2～4 周内首单概率高；关键是标题写清「帮用户避免什么损失」。",
        "risk": "纯网上拼凑会被识破，最好有真实经历背书；涉及法律、医疗等专业领域只能做「信息整理」，不能给结论性建议，否则有合规风险。",
    },
    {
        "title": "做「跨源信息简报」付费订阅",
        "sort_key": 28,
        "pattern": "对应 last30days-skill（+552）与 firecrawl（+655）—— 一个跨 Reddit、X、YouTube、HN、全网汇总成有依据的摘要，一个用 API 打通 550+ 数据源：本质是把分散信息整理成别人懒得整理的成品。",
        "threshold": "0～30 元。飞书文档 / Notion / 腾讯文档建订阅免费；可选花十几块买个域名提升信任感。",
        "first": "选一个细分、刚需、更新快的信息（如「本地新出租房」「某品类二手成交价」「行业招标公示」），先用免费 AI + 公开网页整理 3 期样刊，发到微信群 / 小红书拉 20 个种子读者。",
        "income": "19～99 元/月订阅；满 100 名付费后涨价，叠加「帮找特定信息」59 元/次。收钱对象是信息焦虑的具体人群，不依赖大流量。",
        "payback": "4～8 周。前 3 期免费养信任，第 4 周开放付费；只要信息确实是别人愿意花钱省时间的，首批订阅通常第 5～6 周出现。",
        "risk": "信息源可能关闭或改版，用户留存难。必须选「每周都有新内容」的领域，并固定时间发刊养成习惯；本质是持续服务，停更就掉收入。",
    },
    {
        "title": "做「自包含单文件小工具」卖断 + 定制",
        "sort_key": 28,
        "pattern": "对应 diagram-design（52 种图表，自包含 HTML+SVG）、AFFiNE（隐私优先、可定制）、Ghost-Downloader-3 —— 用户厌烦订阅制，「一个 HTML 文件、双击就能用、不联网不付费」的轻量工具正被追捧。",
        "threshold": "0～50 元。代码可用免费 AI 生成，网盘托管免费，前期完全零成本。",
        "first": "找一个「小而痛」的需求（如「快递费计算器」「排班表生成器」「标签拼版计算器」），用 AI 生成一个双击即开的自包含 HTML 工具，免费版放网盘引流，留一个「高级功能」入口。",
        "income": "9.9～99 元高级功能解锁费，或按需求定制 199～999 元/个。收钱对象是被 Excel 和网页广告折磨的普通用户；工具零边际成本，卖第二份几乎不花时间。",
        "payback": "4～12 周。比服务类慢，但一旦做成就是被动收入；关键是把工具发到精准人群聚集的行业群、贴吧、小红书话题，而不是广撒网。",
        "risk": "需要一点学习能力，获客是最大难点，还需长期维护适配。破法是从「自己每天都要用」的工具做起，先解决自己的痛点，自然就有第一批用户。",
    },
    {
        "title": "做「AI 工具平民化教学」内容 + 社群",
        "sort_key": 56,
        "pattern": "对应 minimind（+353，两小时训出 64M 模型）、CLI-Anything（+622，让任意软件 Agent-Native）—— 把高深技术降维成「小白也能照做」的教程，是这个榜单反复出现的爆款公式。",
        "threshold": "0～30 元。手机 + 免费剪辑工具即可开号，无需投流。",
        "first": "挑一个今日上榜的开源工具（如 minimind 或 autoclip），用手机录一遍「从零到能用」的全过程，剪成 3 分钟小白教程发到 B站 / 小红书 / 抖音，主页放「完整教程文档 + 答疑群」入口。",
        "income": "平台流量分成 + 付费教程 29～199 元 + 答疑社群 99 元/年。收钱对象是被 AI 工具门槛挡住、想抄作业的普通人；内容还在，收入就还在。",
        "payback": "8～16 周。内容需要养，起量慢；但只要有一条视频跑起来，长尾收入能持续半年以上。",
        "risk": "起量不确定、平台规则会变、需要持续产出。别把宝押在单条爆款上，固定每周 2 条、连续做 3 个月再评估；教程必须真能让人跑通，否则口碑崩。",
    },
]


def esc(s):
    return html.escape(str(s), quote=True)


def fmt(n):
    return f"{n:,}"


def pct(new, old):
    """涨跌幅，四舍五入到整数百分比。"""
    return round((new - old) / old * 100)


def load_prior():
    """在工作区找日期早于今天的最近一份日报，返回 (日期, {repo: today_stars})。"""
    candidates = []
    for path in glob.glob(os.path.join(WORKDIR, "GitHub热门项目商机日报-*.html")):
        m = re.search(r"(\d{4}-\d{2}-\d{2})\.html$", os.path.basename(path))
        if m and m.group(1) < DATE:
            candidates.append((m.group(1), path))
    if not candidates:
        return None, {}
    prior_date, path = max(candidates)
    text = open(path, encoding="utf-8").read()
    pairs = re.findall(
        r'<td class="repo"><a href="https://github.com/([^"]+)".*?'
        r'<td class="num today">\+([\d,]+)</td>', text, re.S)
    data = {repo: int(num.replace(",", "")) for repo, num in pairs}
    return prior_date, data


def build_signals(prior_date, prior):
    """③ 重要信号标记：对比前一日，产出三张高亮卡片。"""
    if not prior_date or not prior:
        return (
            '<div class="card signal none"><h3>无对比基准</h3>'
            '<p>工作区内未找到日期早于 ' + esc(DATE) + ' 的日报文件，'
            '无法计算涨跌幅。本报告不编造对比数据。</p></div>'
        )

    today_map = {r[0]: r[2] for r in REPOS}
    common = [k for k in today_map if k in prior]
    deltas = [(k, today_map[k], prior[k], pct(today_map[k], prior[k])) for k in common]
    ups = sorted([d for d in deltas if d[3] > 0], key=lambda x: -x[3])
    downs = sorted([d for d in deltas if d[3] < 0], key=lambda x: x[3])

    champ = max(REPOS, key=lambda r: r[2])
    champ_delta = (pct(champ[2], prior[champ[0]]) if champ[0] in prior else None)
    today_total = sum(today_map.values())
    prior_total = sum(prior[k] for k in common)
    total_delta = pct(today_total, prior_total)
    biggest_drop = downs[0] if downs else None

    # (a) 逆势黑马
    if ups:
        up_lines = "".join(
            f'<li><a href="https://github.com/{esc(k)}" target="_blank" rel="noopener">{esc(k)}</a>'
            f' <b class="up">+{d}%</b>（{fmt(t)} vs 前一日 {fmt(p)}，净增 +{fmt(t - p)}）</li>'
            for k, t, p, d in ups[:3])
        a_body = (
            f'<p>16 个项目里仅 <b>{len(ups)}</b> 个较前一日上涨，'
            f'其余 {len(downs)} 个回落。逆势上涨的项目：</p><ul>{up_lines}</ul>'
        )
        lead = ups[0]
        a_meaning = (
            f'找商机的意义：大盘退潮时还涨的 <b>{esc(lead[0])}</b> 说明需求真实且仍在扩散——'
            f'它做的是「可勾选的避坑清单」，这类零成本数字产品今天逆势 +{lead[3]}%，'
            '是最值得立刻照抄的形态。'
        )
    else:
        a_body = "<p>今日 16 个项目的新增 star 全部低于前一日，没有逆势上涨者。</p>"
        a_meaning = "找商机的意义：全线退烧时不要追热点，先做低成本、可复用的数字产品试水。"

    # (b) 整体涨跌
    b_body = (
        f'<p>可对比的 <b>{len(common)}</b> 个项目，今日新增合计 '
        f'<b class="down">+{fmt(today_total)}</b>，前一日为 +{fmt(prior_total)}，'
        f'涨跌幅 <b class="down">{total_delta:+d}%</b>'
        f'（净变动 {today_total - prior_total:+,}）。</p>'
    )
    b_meaning = (
        '找商机的意义：整体热度回落意味着「蹭榜单一时流量」的窗口在收窄，'
        '但榜单本身就是需求说明书——挑逆势上涨的细分方向做长尾产品，比追总量更稳。'
    )

    # (c) 冠军退烧 + 跌幅最大
    if champ_delta is not None:
        c_body = (
            f'<p>冠军 <b>{esc(champ[0])}</b> 今日新增 <b>+{fmt(champ[2])}</b>，'
            f'前一日 +{fmt(prior[champ[0]])}，涨跌幅 '
            f'<b class="{"up" if champ_delta > 0 else "down"}">{champ_delta:+d}%</b>。'
        )
        if biggest_drop:
            c_body += (
                f' 跌幅最大的项目是 <b>{esc(biggest_drop[0])}</b>：'
                f'{fmt(biggest_drop[1])} vs {fmt(biggest_drop[2])}，'
                f'<b class="down">{biggest_drop[3]:+d}%</b>。'
            )
        c_body += "</p>"
    else:
        c_body = "<p>冠军项目在前一日榜单中不存在，无法计算退烧幅度。</p>"
    c_meaning = (
        '找商机的意义：连冠军都退烧，说明「AI 技能包」赛道虽然仍是最强信号，'
        '但单纯搬运模板的红利在减弱；要做就做「场景足够窄 + 持续更新」的定制版，'
        '而不是复制现成技能列表。'
    )

    return f"""
      <div class="signal-grid">
        <article class="signal s-a">
          <h3>🐴 (a) 逆势黑马</h3>
          {a_body}
          <p class="meaning">{a_meaning}</p>
        </article>
        <article class="signal s-b">
          <h3>📉 (b) 整体涨跌</h3>
          {b_body}
          <p class="meaning">{b_meaning}</p>
        </article>
        <article class="signal s-c">
          <h3>🌡️ (c) 冠军退烧</h3>
          {c_body}
          <p class="meaning">{c_meaning}</p>
        </article>
      </div>
      <p class="sec-note" style="margin-top:12px">对比基准：{esc(prior_date)} 日报 · 涨跌幅 =（今日新增 − 前一日新增）÷ 前一日新增，四舍五入取整。</p>
"""


def build():
    ranked = sorted(REPOS, key=lambda r: -r[2])
    max_today = ranked[0][2]
    prior_date, prior = load_prior()

    # ① 榜单表格行
    rows = []
    for i, (repo, lang, today, total, desc) in enumerate(REPOS, 1):
        owner, name = repo.split("/", 1)
        rows.append(f"""      <tr>
        <td class="rank">{i}</td>
        <td class="repo"><a href="https://github.com/{esc(repo)}" target="_blank" rel="noopener">{esc(owner)}/<b>{esc(name)}</b></a></td>
        <td class="num today">+{fmt(today)}</td>
        <td class="num">{fmt(total)}</td>
        <td class="lang"><span class="tag">{esc(lang)}</span></td>
        <td class="desc">{esc(desc)}</td>
      </tr>""")
    table_rows = "\n".join(rows)

    # ② 涨势条形图（纯 CSS，冠军红色）
    bars = []
    for i, (repo, lang, today, total, desc) in enumerate(ranked[:10], 1):
        pctw = today / max_today * 100
        champ = " champ" if i == 1 else ""
        bars.append(f"""      <div class="bar-row{champ}">
        <div class="bar-label"><span class="pos">{i}</span> {esc(repo)}</div>
        <div class="bar-track"><div class="bar-fill" style="width:{pctw:.2f}%"></div></div>
        <div class="bar-val">+{fmt(today)}</div>
      </div>""")
    bar_rows = "\n".join(bars)

    signals = build_signals(prior_date, prior)

    # ④ 商机方案：按回本速度排序，标记最先试手的两个
    plans_sorted = sorted(PLANS, key=lambda p: p["sort_key"])
    cmp_rows = []
    for i, p in enumerate(plans_sorted, 1):
        quick = ' class="quick"' if i <= 2 else ""
        badge = " ⭐最先试手" if i <= 2 else ""
        cmp_rows.append(
            f'        <tr{quick}><td>{i}</td><td><b>{esc(p["title"])}</b>{badge}</td>'
            f'<td>{esc(p["threshold"])}</td><td>{esc(p["payback"])}</td></tr>')
    cmp_table = "\n".join(cmp_rows)

    cards = []
    for i, p in enumerate(plans_sorted, 1):
        badge = '<span class="pick">⭐ 最先试手</span>' if i <= 2 else ""
        cards.append(f"""      <article class="plan">
        <h3><span class="plan-no">{i}</span>{esc(p['title'])}{badge}</h3>
        <p class="pattern"><b>榜单依据：</b>{esc(p['pattern'])}</p>
        <dl class="fields">
          <dt>门槛</dt><dd>{esc(p['threshold'])}</dd>
          <dt>起步动作</dt><dd>{esc(p['first'])}</dd>
          <dt>收入路径</dt><dd>{esc(p['income'])}</dd>
          <dt>多久见回头钱</dt><dd>{esc(p['payback'])}</dd>
          <dt>风险在哪</dt><dd>{esc(p['risk'])}</dd>
        </dl>
      </article>""")
    plan_cards = "\n".join(cards)

    doc = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>GitHub热门项目商机日报 · {DATE}</title>
<style>
  :root {{
    --ink:#1a1f2b; --muted:#5b6472; --line:#dde3ea; --bg:#f4f6f9; --card:#ffffff;
    --accent:#2563c9; --accent-soft:#eaf1fc; --champ:#e0303a; --champ-soft:#fdecee;
    --green:#137a4a; --amber:#b5761b;
  }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--ink);
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;
    font-size:14px; line-height:1.7; }}
  .wrap {{ max-width:1100px; margin:0 auto; padding:32px 20px 60px; }}
  header {{ background:linear-gradient(135deg,#1e293b,#334155); color:#fff; border-radius:14px;
    padding:30px 34px; box-shadow:0 4px 18px rgba(20,30,50,.18); }}
  header h1 {{ margin:0 0 8px; font-size:27px; letter-spacing:.5px; }}
  header .meta {{ opacity:.9; font-size:13px; margin-bottom:4px; }}
  header .meta span {{ margin-right:18px; }}
  .kpis {{ display:flex; gap:14px; flex-wrap:wrap; margin-top:20px; }}
  .kpi {{ background:rgba(255,255,255,.12); border:1px solid rgba(255,255,255,.18);
    border-radius:10px; padding:12px 18px; min-width:140px; }}
  .kpi b {{ display:block; font-size:22px; }}
  .kpi small {{ opacity:.8; }}
  section {{ margin-top:34px; }}
  section > h2 {{ font-size:20px; margin:0 0 6px; padding-left:12px;
    border-left:4px solid var(--accent); }}
  .sec-note {{ color:var(--muted); font-size:13px; margin:0 0 16px; padding-left:16px; }}
  .card {{ background:var(--card); border:1px solid var(--line); border-radius:12px;
    padding:20px 22px; box-shadow:0 2px 8px rgba(20,30,50,.05); }}
  table {{ width:100%; border-collapse:collapse; }}
  thead th {{ background:var(--accent-soft); color:#1c3f86; text-align:left;
    font-size:12px; padding:10px 8px; border-bottom:2px solid #cbd9f0; white-space:nowrap; }}
  tbody td {{ padding:10px 8px; border-bottom:1px solid var(--line); vertical-align:top; }}
  tbody tr:last-child td {{ border-bottom:none; }}
  tbody tr:hover {{ background:#f8fafc; }}
  td.rank {{ width:38px; text-align:center; color:var(--muted); font-weight:700; }}
  td.repo {{ width:230px; }}
  td.repo a {{ color:var(--accent); text-decoration:none; word-break:break-all; }}
  td.repo a:hover {{ text-decoration:underline; }}
  td.num {{ text-align:right; white-space:nowrap; font-variant-numeric:tabular-nums; }}
  td.today {{ color:var(--green); font-weight:700; }}
  td.lang {{ width:80px; }}
  .tag {{ display:inline-block; background:#eef2f7; border:1px solid var(--line);
    border-radius:20px; padding:1px 9px; font-size:11px; color:#445; }}
  td.desc {{ color:#39414d; font-size:12.5px; }}
  /* ② 条形图 */
  .bar-row {{ display:flex; align-items:center; gap:12px; margin:9px 0; }}
  .bar-label {{ width:250px; flex:none; font-size:12.5px; text-align:right;
    white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
  .bar-label .pos {{ display:inline-block; width:20px; color:var(--muted); font-weight:700; }}
  .bar-track {{ flex:1; background:#eef2f7; border-radius:6px; height:20px; overflow:hidden; }}
  .bar-fill {{ height:100%; background:linear-gradient(90deg,#5b8fe6,#2563c9); border-radius:6px; }}
  .bar-val {{ width:80px; flex:none; text-align:right; font-weight:700;
    font-variant-numeric:tabular-nums; color:#334155; }}
  .champ .bar-label, .champ .bar-val {{ color:var(--champ); font-weight:800; }}
  .champ .bar-track {{ background:var(--champ-soft); }}
  .champ .bar-fill {{ background:linear-gradient(90deg,#f47179,#e0303a); }}
  .champ .bar-label .pos {{ color:var(--champ); }}
  /* ③ 信号卡片 */
  .signal-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:14px; }}
  .signal {{ background:var(--card); border:1px solid var(--line); border-top:4px solid var(--accent);
    border-radius:10px; padding:16px 18px; box-shadow:0 2px 8px rgba(20,30,50,.05); }}
  .signal h3 {{ margin:0 0 10px; font-size:15px; }}
  .signal p {{ margin:0 0 8px; font-size:12.8px; }}
  .signal ul {{ margin:0 0 10px; padding-left:18px; font-size:12.5px; }}
  .signal li {{ margin-bottom:5px; }}
  .signal a {{ color:var(--accent); word-break:break-all; }}
  .signal .up {{ color:var(--champ); font-weight:800; }}
  .signal .down {{ color:var(--green); font-weight:800; }}
  .signal .meaning {{ background:#fff8e9; border-left:3px solid var(--amber);
    border-radius:5px; padding:8px 10px; color:#6b4b16; margin-top:10px; }}
  .signal.s-a {{ border-top-color:var(--champ); }}
  .signal.s-b {{ border-top-color:var(--green); }}
  .signal.s-c {{ border-top-color:var(--amber); }}
  .signal.none {{ border-top-color:var(--muted); }}
  /* ④ 方案 */
  .tip {{ background:var(--champ-soft); border:1px solid #f4b9bd; border-left:5px solid var(--champ);
    border-radius:9px; padding:12px 16px; margin-bottom:16px; font-size:13.5px; color:#8b1c24; }}
  .tip b {{ font-size:14.5px; }}
  .cmp {{ margin-bottom:18px; }}
  .cmp td {{ font-size:12.5px; }}
  tr.quick {{ background:#fff6f6; }}
  tr.quick td {{ font-weight:600; }}
  .plan {{ background:var(--card); border:1px solid var(--line); border-left:4px solid var(--accent);
    border-radius:10px; padding:16px 20px; margin-bottom:14px; box-shadow:0 2px 8px rgba(20,30,50,.05); }}
  .plan h3 {{ margin:0 0 8px; font-size:16px; }}
  .plan-no {{ display:inline-block; background:var(--accent); color:#fff; width:24px; height:24px;
    line-height:24px; text-align:center; border-radius:50%; font-size:12px; margin-right:10px; }}
  .pick {{ display:inline-block; background:var(--champ); color:#fff; font-size:11px;
    border-radius:12px; padding:2px 9px; margin-left:8px; vertical-align:middle; }}
  .pattern {{ margin:0 0 12px; font-size:12.5px; color:#5a4a8a; background:#f5f2fd;
    border-radius:6px; padding:8px 12px; }}
  dl.fields {{ display:grid; grid-template-columns:96px 1fr; gap:6px 12px; margin:0; }}
  dl.fields dt {{ font-weight:700; color:#334155; font-size:12.5px; }}
  dl.fields dd {{ margin:0; color:#39414d; font-size:12.5px; }}
  .disclaimer {{ margin-top:26px; font-size:12px; color:var(--muted); text-align:center; }}
  @media (max-width:720px) {{
    .bar-label {{ width:150px; }} td.repo {{ width:150px; }}
    dl.fields {{ grid-template-columns:1fr; }} dl.fields dd {{ margin-bottom:6px; }}
  }}
  @media print {{
    body {{ background:#fff; font-size:11px; }}
    .wrap {{ max-width:none; padding:0; }}
    header {{ background:#1e293b !important; -webkit-print-color-adjust:exact; print-color-adjust:exact; box-shadow:none; }}
    .card, .plan, .signal {{ box-shadow:none; break-inside:avoid; }}
    section {{ break-inside:auto; }}
    .plan {{ break-inside:avoid; }}
    thead th {{ -webkit-print-color-adjust:exact; print-color-adjust:exact; }}
    .champ .bar-fill, .bar-fill {{ -webkit-print-color-adjust:exact; print-color-adjust:exact; }}
    a {{ color:#1a1f2b !important; text-decoration:none; }}
    @page {{ margin:14mm; }}
  }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>GitHub 热门项目商机日报</h1>
    <div class="meta"><span>日期：{DATE}（{WEEKDAY}）</span><span>数据源：GitHub 官方 Trending 日榜</span></div>
    <div class="meta"><span>抓取方式：{esc(FETCH_METHOD)}</span><span>数据快照：{esc(SNAPSHOT)}</span></div>
    <div class="kpis">
      <div class="kpi"><b>{len(REPOS)}</b><small>上榜项目</small></div>
      <div class="kpi"><b>+{fmt(sum(r[2] for r in REPOS))}</b><small>今日新增 star 合计</small></div>
      <div class="kpi"><b>+{fmt(max_today)}</b><small>单日最高新增（冠军）</small></div>
      <div class="kpi"><b>{len(PLANS)}</b><small>可落地商机方向</small></div>
    </div>
  </header>

  <section>
    <h2>① 今日完整榜单</h2>
    <p class="sec-note">按官方 Trending 日榜顺序排列；项目名可点击跳转 GitHub。star 数据为 {esc(SNAPSHOT)} 的快照，可能与实时值有微小出入。</p>
    <div class="card">
      <table>
        <thead><tr><th>#</th><th>项目</th><th style="text-align:right">今日新增</th><th style="text-align:right">总星数</th><th>语言</th><th>一句话简介</th></tr></thead>
        <tbody>
{table_rows}
        </tbody>
      </table>
    </div>
  </section>

  <section>
    <h2>② 涨势最猛 Top 10</h2>
    <p class="sec-note">按「今日新增 star」从高到低排序，冠军以红色突出显示（A 股习惯：红涨绿跌）。</p>
    <div class="card">
{bar_rows}
    </div>
  </section>

  <section>
    <h2>③ 重要信号标记（对比前一日）</h2>
    <p class="sec-note">在工作区检索日期早于今天的最近一份日报并逐项对比「今日新增 star」；若找不到基准文件则如实标注，不编造数据。</p>
{signals}
  </section>

  <section>
    <h2>④ 商机方向对比方案</h2>
    <p class="sec-note">前提统一：普适、谁都能做、几块钱起步、坚持就有收入、不绑定任何特定职业。表格按「多久见回头钱」从快到慢排序，下方卡片给出可直接照做的五项细节。</p>
    <div class="tip">⭐ <b>最先能试手的两个：</b>①「用零订阅开源工具做内容代生产接单」（1～3 周见回头钱，50～200 元起步）、②「卖 AI 技能包 / 提示词模板」（2～4 周，0～20 元起步）。两者都不绑定任何特定职业，今天就能动手。</div>
    <div class="card cmp">
      <table>
        <thead><tr><th>#</th><th>方向</th><th>门槛（具体金额）</th><th>多久见回头钱</th></tr></thead>
        <tbody>
{cmp_table}
        </tbody>
      </table>
    </div>
{plan_cards}
  </section>

  <div class="disclaimer">本报告由 GitHub 官方 Trending 日榜自动生成 · 抓取方式：{esc(FETCH_METHOD)} · 快照：{esc(SNAPSHOT)} · 商机方向为基于当日项目模式的推演，非投资建议 · 收益因人而异，需亲自验证</div>
</div>
</body>
</html>
"""
    out = os.path.join(WORKDIR, f"GitHub热门项目商机日报-{DATE}.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(doc)
    print("WROTE", out, len(doc), "chars")
    print("PRIOR BASELINE:", prior_date or "无对比基准", len(prior), "repos")


if __name__ == "__main__":
    build()
