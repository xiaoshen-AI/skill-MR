/* GitHub 热门项目商机站 —— 共享逻辑（支持 日榜/周榜/月榜 三维度） */
(function () {
  'use strict';

  const D = window.PORTAL_DATA;
  const $ = (s, root) => (root || document).querySelector(s);
  const $$ = (s, root) => Array.from((root || document).querySelectorAll(s));

  const DIMS = (D && D.meta && D.meta.dims) || ['daily', 'weekly', 'monthly'];
  // 默认结构；dimLabels 数据里可能是字符串（仅 name），只取 name 覆盖，保留 gain/unit
  const DIM_LABEL = {
    daily: { name: '日榜', gain: '今日新增', unit: '日' },
    weekly: { name: '周榜', gain: '本周新增', unit: '周' },
    monthly: { name: '月榜', gain: '本月新增', unit: '月' }
  };
  const _dl = (D && D.meta && D.meta.dimLabels) || {};
  DIMS.forEach(d => {
    const v = _dl[d];
    if (typeof v === 'string') DIM_LABEL[d].name = v;
    else if (v && typeof v === 'object') Object.assign(DIM_LABEL[d], v);
  });

  function fmt(n) { return Number(n).toLocaleString('en-US'); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, c =>
      ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }
  function pct(newV, oldV) {
    if (!oldV) return null;
    return Math.round((newV - oldV) / oldV * 100);
  }
  function shortDate(d) {
    const p = d.split('-');
    return p[1] + '-' + p[2];
  }
  const WEEK = ['星期日', '星期一', '星期二', '星期三', '星期四', '星期五', '星期六'];
  function weekday(d) {
    const dt = new Date(d + 'T00:00:00');
    return WEEK[dt.getDay()];
  }

  // 某维度的日期列表（倒序），无数据则空数组
  function periodsOf(dim) {
    dim = dim || 'daily';
    const r = D.rankings && D.rankings[dim];
    return r ? Object.keys(r).sort().reverse() : [];
  }
  // 某维度某期快照
  function snapOf(date, dim) {
    dim = dim || 'daily';
    const r = D.rankings && D.rankings[dim];
    return (r && r[date]) || null;
  }
  // 榜单条目的中文简介：优先条目自带 desc，否则从全局 descMap 按 repo 回查
  function descOf(r) {
    if (r.desc) return r.desc;
    const m = D.descMap;
    return (m && (m[r.repo] || m[(r.repo || '').toLowerCase()])) || '';
  }
  // 某维度最新一期
  function latestOf(dim) {
    const ps = periodsOf(dim);
    return ps.length ? ps[0] : null;
  }

  // 主题
  function applyTheme(t) {
    document.documentElement.setAttribute('data-theme', t);
    try { localStorage.setItem('gh-portal-theme', t); } catch (e) {}
    const b = $('#themeBtn');
    if (b) b.textContent = t === 'dark' ? '☀️ 浅色' : '🌙 深色';
  }
  let saved = 'light';
  try { saved = localStorage.getItem('gh-portal-theme') || 'light'; } catch (e) {}
  applyTheme(saved);

  // 顶部导航高亮
  function initNav(active) {
    $$('nav.tabs a[data-nav]').forEach(a => {
      if (a.getAttribute('data-nav') === active) a.classList.add('active');
    });
    const tb = $('#themeBtn');
    if (tb) tb.addEventListener('click', () => {
      const cur = document.documentElement.getAttribute('data-theme');
      applyTheme(cur === 'dark' ? 'light' : 'dark');
    });
    if (D) {
      const el = $('#latestDate');
      if (el) el.textContent = shortDate(D.meta.periods[0]) + ' ' + weekday(D.meta.periods[0]);
    }
  }

  // 维度切换控件：渲染到容器，点击回调 onChange(dim)
  function renderDimBar(containerId, activeDim, onChange) {
    const box = document.getElementById(containerId);
    if (!box) return;
    box.innerHTML = DIMS.map(d => {
      const label = DIM_LABEL[d] && DIM_LABEL[d].name ? DIM_LABEL[d].name : d;
      const cnt = periodsOf(d).length;
      return '<button class="dim-btn' + (d === activeDim ? ' active' : '') +
        '" data-dim="' + d + '"' + (cnt === 0 ? ' disabled title="该维度暂无数据"' : '') + '>' +
        label + (cnt ? ' <small>' + cnt + '</small>' : ' —') + '</button>';
    }).join('');
    $$('.dim-btn', box).forEach(b => b.addEventListener('click', () => {
      onChange(b.getAttribute('data-dim'));
    }));
  }

  // 找某维度某期的前一期（同维度、日期更早、最近的一份）
  function priorOf(date, dim) {
    dim = dim || 'daily';
    const ps = periodsOf(dim);
    const idx = ps.indexOf(date);
    if (idx < 0 || idx + 1 >= ps.length) return null;
    return ps[idx + 1];
  }

  // 计算三张重要信号卡（同维度对比）
  function computeSignals(date, dim) {
    dim = dim || 'daily';
    const cur = snapOf(date, dim);
    if (!cur) return null;
    const pdate = priorOf(date, dim);
    if (!pdate) return null;
    const prev = snapOf(pdate, dim);
    const cm = {}, pm = {};
    cur.repos.forEach(r => cm[r.repo] = r.today);
    prev.repos.forEach(r => pm[r.repo] = r.today);
    const common = Object.keys(cm).filter(k => pm[k] != null);

    let hero = null;
    common.forEach(k => {
      const p = pct(cm[k], pm[k]);
      if (p == null) return;
      if (!hero || p > hero.pct) hero = { repo: k, now: cm[k], before: pm[k], pct: p };
    });

    const cSum = cur.repos.reduce((a, r) => a + r.today, 0);
    const pSum = prev.repos.reduce((a, r) => a + r.today, 0);
    const totalPct = pct(cSum, pSum);

    const champ = cur.repos.reduce((a, b) => b.today > a.today ? b : a);
    const champPct = pct(champ.today, pm[champ.repo]);
    let worst = null;
    common.forEach(k => {
      const p = pct(cm[k], pm[k]);
      if (p == null) return;
      if (!worst || p < worst.pct) worst = { repo: k, pct: p };
    });

    return {
      priorDate: pdate, hero, cSum, pSum, totalPct,
      champ: { repo: champ.repo, today: champ.today, pct: champPct },
      worst
    };
  }

  function renderSignals(date, dim) {
    dim = dim || 'daily';
    const box = $('#signals');
    if (!box) return;
    const label = DIM_LABEL[dim] || DIM_LABEL.daily;
    const s = computeSignals(date, dim);
    if (!s) {
      box.innerHTML = '<div class="signal blue"><h3>无对比基准</h3><p>该维度当前只有一期数据，暂无可对比的历史快照。等下一次抓取后即可显示异动信号。</p></div>';
      return;
    }
    const hero = s.hero;
    const heroPct = hero && hero.pct > 0 ? 'up' : 'down';
    box.innerHTML =
      '<div class="signal green"><h3>🟢 逆势黑马（对比 ' + shortDate(s.priorDate) + '）</h3>' +
        '<div class="val ' + heroPct + '">' + (hero && hero.pct > 0 ? '+' : '') + (hero ? hero.pct : 0) + '%</div>' +
        '<p>' + esc(hero ? hero.repo : '-') + '：+' + fmt(hero ? hero.before : 0) + ' → +' + fmt(hero ? hero.now : 0) + '</p>' +
        '<div class="meaning"><b>对找商机的意义：</b>逆势上涨的项目对应需求正在升温，优先看它指向的赚钱方向。</div>' +
      '</div>' +
      '<div class="signal orange"><h3>🟠 整体涨跌</h3>' +
        '<div class="val ' + (s.totalPct >= 0 ? 'up' : 'down') + '">' + (s.totalPct >= 0 ? '+' : '') + s.totalPct + '%</div>' +
        '<p>' + label.gain + '合计 ' + fmt(s.cSum) + '，上一' + label.unit + ' ' + fmt(s.pSum) + '</p>' +
        '<div class="meaning"><b>对找商机的意义：</b>单' + label.unit + '波动看趋势不看绝对值，总星仍在累积，日常盯即可。</div>' +
      '</div>' +
      '<div class="signal blue"><h3>🔵 冠军变化</h3>' +
        '<div class="val ' + (s.champ.pct >= 0 ? 'up' : 'down') + '">' + (s.champ.pct == null ? '—' : (s.champ.pct >= 0 ? '+' : '') + s.champ.pct + '%') + '</div>' +
        '<p>冠军 ' + esc(s.champ.repo.split('/')[1]) + ' +' + fmt(s.champ.today) +
          (s.worst ? '；跌幅最大 ' + esc(s.worst.repo.split('/')[1]) + ' ' + s.worst.pct + '%' : '') + '</p>' +
        '<div class="meaning"><b>对找商机的意义：</b>头部格局稳定=跟风窗口收窄，要做就做窄领域、趁早。</div>' +
      '</div>';
  }

  function renderKpis(date, dim) {
    dim = dim || 'daily';
    const box = $('#kpis');
    if (!box) return;
    const label = DIM_LABEL[dim] || DIM_LABEL.daily;
    const snap = snapOf(date, dim);
    if (!snap) {
      box.innerHTML = '<div class="note">该维度在此日期暂无数据</div>';
      return;
    }
    const total = snap.repos.reduce((a, r) => a + r.today, 0);
    const champ = snap.repos.reduce((a, b) => b.today > a.today ? b : a);
    box.innerHTML =
      '<div class="kpi"><b>' + snap.repos.length + '</b><small>上榜项目</small></div>' +
      '<div class="kpi"><b class="red">+' + fmt(total) + '</b><small>' + label.gain + ' star 合计</small></div>' +
      '<div class="kpi"><b class="red">+' + fmt(champ.today) + '</b><small>单' + label.unit + '最高（冠军）</small></div>' +
      '<div class="kpi"><b>' + D.plans.length + '</b><small>可落地商机方向</small></div>';
  }

  // 某 repo 被哪些站外源提及（多源情报交叉标注）
  function sourcesFor(repo) {
    if (!repo || !D.mentions) return [];
    return D.mentions[repo] || D.mentions[repo.toLowerCase()] || [];
  }
  function sourceTags(repo, max) {
    const srcs = sourcesFor(repo);
    if (!srcs.length) return '';
    const names = [];
    srcs.forEach(s => { if (names.indexOf(s.source) < 0) names.push(s.source); });
    return '<div class="src-tags">📡 ' + names.slice(0, max || 4).map(n =>
      '<span class="src-tag">' + esc(n) + '</span>').join('') +
      (names.length > (max || 4) ? '<span class="src-tag more">+' + (names.length - (max || 4)) + '</span>' : '') +
      '</div>';
  }

  function renderRows(date, limit, dim) {
    dim = dim || 'daily';
    const box = $('#rows');
    if (!box) return;
    const snap = snapOf(date, dim);
    if (!snap) { box.innerHTML = '<div class="note">该维度在此日期暂无数据</div>'; return; }
    let repos = snap.repos.slice();
    if (limit) repos = repos.slice(0, limit);
    box.innerHTML = repos.map((r, i) =>
      '<div class="row">' +
        '<div class="rank ' + (i < 3 ? 'top' : '') + '">' + (i + 1) + '</div>' +
        '<div class="info">' +
          '<div class="name"><a href="' + esc(r.url) + '" target="_blank" rel="noopener">' + esc(r.repo) + ' ↗</a></div>' +
          '<div class="desc">' + esc(descOf(r)) + '</div>' +
          sourceTags(r.repo, 5) +
        '</div>' +
        '<div class="lang"><span>' + esc(r.lang) + '</span></div>' +
        '<div class="nums"><div class="today">+' + fmt(r.today) + '</div><div class="total">★ ' + fmt(r.total) + '</div></div>' +
      '</div>').join('');
  }

  // 多源情报：按平台分组展示，每条标来源；只显示识别出 GitHub repo 的条目（对找商机更有用）
  function renderSources(boxId, opts) {
    const box = $(boxId);
    if (!box) return;
    opts = opts || {};
    const sources = (D.sources || []).slice();
    if (!sources.length) {
      box.innerHTML = '<div class="note">暂无多源情报数据，等待下一次抓取。</div>';
      return;
    }
    const meta = D.sourceMeta || {};
    const st = meta.stats || {};
    // 展示的情报总数用抓取时的原始统计（条目已按展示需要裁剪，不能用裁剪后的长度）
    const totalItems = st.total_items || sources.reduce((a, s) => a + (s.items ? s.items.length : 0), 0);
    let html = '<div class="src-summary">已接入 <b>' + sources.length + '</b> 个有效平台' +
      (st.total_sources ? '（尝试 ' + st.total_sources + ' 个）' : '') +
      '，共 <b>' + fmt(totalItems) + '</b> 条情报' +
      (st.repos_mentioned ? '，其中 <b>' + fmt(st.repos_mentioned) + '</b> 条指向 GitHub 项目' : '') +
      '</div>';
    // 类型分组
    const byType = {};
    sources.forEach(s => { (byType[s.type] = byType[s.type] || []).push(s); });
    const typeOrder = ['博主/媒体', '榜单', '包仓库', '需求信号'];
    const shown = opts.repoOnly
      ? src => src.items.filter(it => it.repo).slice(0, opts.repoOnly)
      : src => src.items.slice(0, opts.perSource || 4);

    typeOrder.forEach(type => {
      const group = byType[type];
      if (!group) return;
      html += '<div class="src-group"><div class="src-group-title">' + esc(type) +
        ' <small>' + group.length + ' 个平台</small></div><div class="src-grid">';
      group.forEach(s => {
        const items = shown(s);
        html += '<div class="src-card"><div class="src-card-h">' +
          '<a href="' + esc(s.url) + '" target="_blank" rel="noopener">' + esc(s.name) + ' ↗</a>' +
          '<span class="src-count">' + s.count + ' 条</span></div><ul class="src-list">';
        if (!items.length) {
          html += '<li class="muted">该源本轮无 GitHub 项目，其余见原始平台</li>';
        }
        items.forEach(it => {
          html += '<li>' + (it.repo
            ? '<a href="https://github.com/' + esc(it.repo) + '" target="_blank" rel="noopener" class="repo-link">' + esc(it.repo) + '</a>'
            : (it.url ? '<a href="' + esc(it.url) + '" target="_blank" rel="noopener">' + esc(it.title.slice(0, 38)) + '</a>' : esc(it.title.slice(0, 38)))) +
            (it.title && it.repo ? '<div class="it-title">' + esc(it.title.slice(0, 70)) + '</div>' : '') +
            '</li>';
        });
        html += '</ul></div>';
      });
      html += '</div></div>';
    });

    const un = meta.unavailable || [];
    if (un.length) {
      html += '<details class="src-un"><summary>本轮未取到的平台（' + un.length + ' 个，点击展开）</summary><ul>' +
        un.map(u => '<li>' + esc(u.name) + '：' + esc(u.reason) + '</li>').join('') + '</ul></details>';
    }
    box.innerHTML = html;
  }

  function renderBars(date, dim) {
    dim = dim || 'daily';
    const box = $('#bars');
    if (!box) return;
    const snap = snapOf(date, dim);
    if (!snap || !snap.repos.length) { box.innerHTML = '<div class="note">该维度在此日期暂无数据</div>'; return; }
    const top = snap.repos.slice().sort((a, b) => b.today - a.today).slice(0, 10);
    const max = top[0].today;
    box.innerHTML = top.map((r, i) =>
      '<div class="bar-row">' +
        '<div class="bl" title="' + esc(r.repo) + '">' + (i + 1) + '. ' + esc(r.repo.split('/')[1]) + '</div>' +
        '<div class="bar-track"><div class="bar-fill ' + (i === 0 ? 'champ' : '') +
          '" style="width:' + (r.today / max * 100).toFixed(1) + '%"></div></div>' +
        '<div class="bv">+' + fmt(r.today) + '</div>' +
      '</div>').join('');
  }

  function renderPlans() {
    const box = $('#plans');
    if (!box) return;
    const plans = D.plans.slice().sort((a, b) => a.sort_key - b.sort_key);
    const fastest = Math.min.apply(null, plans.map(p => p.sort_key));
    box.innerHTML = plans.map((p, i) => {
      const signal = p.signal || p.pattern || '';
      const translate = p.translate || '';
      const action = p.action_today || p.first || '';
      const evidence = p.evidence || '未验证（尚无真实案例）';
      return '<div class="plan">' +
        '<div class="ph"><div class="pnum">' + (i + 1) + '</div>' +
          '<div class="ptitle">' + esc(p.title) + '</div>' +
          (p.sort_key === fastest ? '<span class="fast">⚡ 最先试手</span>' : '') +
        '</div>' +
        '<div class="pflow">' +
          '<div class="pstep"><span class="ptag sig">① 今日信号</span>' + esc(signal) + '</div>' +
          (translate ? '<div class="pstep"><span class="ptag tr">② 翻译成机会</span>' + esc(translate) + '</div>' : '') +
          '<div class="pstep act"><span class="ptag ac">③ 今天就能做</span>' + esc(action) + '</div>' +
        '</div>' +
        '<div class="pfields">' +
          '<div class="pfield"><div class="lab">💰 门槛</div><div class="val">' + esc(p.threshold) + '</div></div>' +
          '<div class="pfield"><div class="lab">⏱️ 多久见回头钱</div><div class="val">' + esc(p.payback) + '</div></div>' +
          '<div class="pfield full"><div class="lab">📈 收入路径</div><div class="val">' + esc(p.income) + '</div></div>' +
          '<div class="pfield full risk"><div class="lab">⚠️ 风险在哪</div><div class="val">' + esc(p.risk) + '</div></div>' +
          '<div class="pfield full ev"><div class="lab">✅ 验证状态</div><div class="val">' + esc(evidence) + '</div></div>' +
        '</div>' +
      '</div>';
    }).join('');
  }

  // 赚钱信号深挖：真实案例 → 谁在掏钱→钱怎么流→我从哪切入→今天第一步
  function renderMoneySignals() {
    const box = $('#moneySignals');
    if (!box) return;
    const signals = D.moneySignals || [];
    const note = D.moneyNote || '';
    if (!signals.length) {
      const cands = D.moneyCandidates || [];
      if (cands.length) {
        box.innerHTML = '<div class="note">今日深挖尚未生成，以下为机械筛出的候选清单（原文信息，待深挖）：</div>' +
          '<ul class="mn-cands">' + cands.map(c =>
            '<li>' + (c.url ? '<a href="' + esc(c.url) + '" target="_blank" rel="noopener">' + esc((c.title || '').slice(0, 76)) + '</a>'
              : esc((c.title || '').slice(0, 76))) +
            ' <span class="mn-src">[' + esc(c.source || '') + ' · ' + esc(c.hook || '') + ']</span></li>').join('') + '</ul>';
      } else {
        box.innerHTML = '<div class="note">今日暂无赚钱信号候选，等待下一次抓取。</div>';
      }
      return;
    }
    box.innerHTML = signals.map((s, i) => {
      const src = s.source || '';
      const link = s.source_url
        ? '<a href="' + esc(s.source_url) + '" target="_blank" rel="noopener">' + esc(src) + ' 原文 ↗</a>'
        : esc(src);
      const vs = s.verify_status || '未核对';
      const vt = s.verify_time || '';
      const vn = s.verify_note || '';
      const cls = vs === '全文核对' ? 'ok' : (vs === '仅meta' ? 'meta' : 'none');
      const icon = vs === '全文核对' ? '✓' : (vs === '仅meta' ? '◐' : '○');
      const badge = '<span class="mn-verify ' + cls + '" title="' + esc(vn) + '">' +
        icon + ' 联网核对：' + esc(vs) + (vt ? ' · ' + esc(vt) : '') + '</span>';
      const vnote = vn ? '<div class="mn-verify-note">' + esc(vn) + '</div>' : '';
      return '<div class="money-card">' +
        '<div class="mn-h"><span class="mn-num">' + (i + 1) + '</span><div class="mn-title">' + esc(s.title || '') + '</div></div>' +
        '<div class="mn-hook">🔗 原文钩子：' + esc(s.hook || '') + ' <span class="mn-src">' + link + '</span> ' + badge + '</div>' +
        '<div class="mn-flow">' +
          '<div class="mn-step"><span class="mn-tag who">① 谁在掏钱</span>' + esc(s.who_pays || '') + '</div>' +
          '<div class="mn-step"><span class="mn-tag flow">② 钱怎么流</span>' + esc(s.money_flow || '') + '</div>' +
          '<div class="mn-step"><span class="mn-tag cut">③ 我从哪切入</span>' + esc(s.my_cut || '') + '</div>' +
          '<div class="mn-step act"><span class="mn-tag do">④ 今天第一步</span>' + esc(s.action_today || '') + '</div>' +
        '</div>' +
        '<div class="mn-fields">' +
          '<div><span class="lab">💰 门槛</span><span class="val">' + esc(s.threshold || '') + '</span></div>' +
          '<div><span class="lab">✅ 来源与验证</span><span class="val">' + esc(s.evidence || '') + '</span></div>' +
        '</div>' +
        vnote +
      '</div>';
    }).join('');
  }

  window.GH = {
    D, $, $$, fmt, esc, shortDate, weekday, initNav,
    DIMS, DIM_LABEL, periodsOf, snapOf, latestOf, renderDimBar,
    computeSignals, renderSignals, renderKpis, renderRows, renderBars, renderPlans,
    sourcesFor, sourceTags, renderSources, renderMoneySignals,
    priorOf
  };
})();
