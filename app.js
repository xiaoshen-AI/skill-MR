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
  // 某维度某期快照（带兼容别名）
  function snapOf(date, dim) {
    dim = dim || 'daily';
    const r = D.rankings && D.rankings[dim];
    if (r && r[date]) return r[date];
    if (dim === 'daily' && D.snapshots && D.snapshots[date]) return D.snapshots[date];
    return null;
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
          '<div class="desc">' + esc(r.desc) + '</div>' +
        '</div>' +
        '<div class="lang"><span>' + esc(r.lang) + '</span></div>' +
        '<div class="nums"><div class="today">+' + fmt(r.today) + '</div><div class="total">★ ' + fmt(r.total) + '</div></div>' +
      '</div>').join('');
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
    box.innerHTML = plans.map((p, i) =>
      '<div class="plan">' +
        '<div class="ph"><div class="pnum">' + (i + 1) + '</div>' +
          '<div class="ptitle">' + esc(p.title) + '</div>' +
          (p.sort_key === fastest ? '<span class="fast">⚡ 最先试手</span>' : '') +
        '</div>' +
        '<div class="pattern">📌 ' + esc(p.pattern) + '</div>' +
        '<div class="pfields">' +
          '<div class="pfield"><div class="lab">💰 门槛</div><div class="val">' + esc(p.threshold) + '</div></div>' +
          '<div class="pfield"><div class="lab">⏱️ 多久见回头钱</div><div class="val">' + esc(p.payback) + '</div></div>' +
          '<div class="pfield full"><div class="lab">🚀 起步动作</div><div class="val">' + esc(p.first) + '</div></div>' +
          '<div class="pfield full"><div class="lab">📈 收入路径</div><div class="val">' + esc(p.income) + '</div></div>' +
          '<div class="pfield full risk"><div class="lab">⚠️ 风险在哪</div><div class="val">' + esc(p.risk) + '</div></div>' +
        '</div>' +
      '</div>').join('');
  }

  window.GH = {
    D, $, $$, fmt, esc, shortDate, weekday, initNav,
    DIMS, DIM_LABEL, periodsOf, snapOf, latestOf, renderDimBar,
    computeSignals, renderSignals, renderKpis, renderRows, renderBars, renderPlans,
    priorOf
  };
})();
