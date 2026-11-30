/* GitHub 热门项目商机站 —— 共享逻辑 */
(function () {
  'use strict';

  const D = window.PORTAL_DATA;
  const $ = (s, root) => (root || document).querySelector(s);
  const $$ = (s, root) => Array.from((root || document).querySelectorAll(s));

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

  // 找某期的前一期（日期更早、最近的一份）
  function priorOf(date) {
    const idx = D.meta.periods.indexOf(date);
    if (idx < 0 || idx + 1 >= D.meta.periods.length) return null;
    return D.meta.periods[idx + 1];
  }

  // 计算三张重要信号卡
  function computeSignals(date) {
    const cur = D.snapshots[date];
    const pdate = priorOf(date);
    if (!pdate) return null;
    const prev = D.snapshots[pdate];
    const cm = {}, pm = {};
    cur.repos.forEach(r => cm[r.repo] = r.today);
    prev.repos.forEach(r => pm[r.repo] = r.today);
    const common = Object.keys(cm).filter(k => pm[k] != null);

    // 逆势黑马：涨幅最高者
    let hero = null;
    common.forEach(k => {
      const p = pct(cm[k], pm[k]);
      if (p == null) return;
      if (!hero || p > hero.pct) hero = { repo: k, now: cm[k], before: pm[k], pct: p };
    });

    // 整体涨跌
    const cSum = cur.repos.reduce((a, r) => a + r.today, 0);
    const pSum = prev.repos.reduce((a, r) => a + r.today, 0);
    const totalPct = pct(cSum, pSum);

    // 冠军 + 跌幅最大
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

  function renderSignals(date) {
    const box = $('#signals');
    if (!box) return;
    const s = computeSignals(date);
    if (!s) {
      box.innerHTML = '<div class="signal blue"><h3>无对比基准</h3><p>当前只有一期数据，暂无可对比的历史快照。等下一次抓取后即可显示异动信号。</p></div>';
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
        '<p>16 项新增合计 ' + fmt(s.cSum) + '，前一日 ' + fmt(s.pSum) + '</p>' +
        '<div class="meaning"><b>对找商机的意义：</b>单日波动看趋势不看绝对值，总星仍在累积，日常盯即可。</div>' +
      '</div>' +
      '<div class="signal blue"><h3>🔵 冠军退烧</h3>' +
        '<div class="val ' + (s.champ.pct >= 0 ? 'up' : 'down') + '">' + (s.champ.pct >= 0 ? '+' : '') + s.champ.pct + '%</div>' +
        '<p>冠军 ' + esc(s.champ.repo.split('/')[1]) + ' +' + fmt(s.champ.today) +
          (s.worst ? '；跌幅最大 ' + esc(s.worst.repo.split('/')[1]) + ' ' + s.worst.pct + '%' : '') + '</p>' +
        '<div class="meaning"><b>对找商机的意义：</b>头部格局稳定=跟风窗口收窄，要做就做窄领域、趁早。</div>' +
      '</div>';
  }

  function renderKpis(date) {
    const box = $('#kpis');
    if (!box) return;
    const snap = D.snapshots[date];
    const total = snap.repos.reduce((a, r) => a + r.today, 0);
    const champ = snap.repos.reduce((a, b) => b.today > a.today ? b : a);
    box.innerHTML =
      '<div class="kpi"><b>' + snap.repos.length + '</b><small>上榜项目</small></div>' +
      '<div class="kpi"><b class="red">+' + fmt(total) + '</b><small>今日新增 star 合计</small></div>' +
      '<div class="kpi"><b class="red">+' + fmt(champ.today) + '</b><small>单日最高新增（冠军）</small></div>' +
      '<div class="kpi"><b>' + D.plans.length + '</b><small>可落地商机方向</small></div>';
  }

  function renderRows(date, limit) {
    const box = $('#rows');
    if (!box) return;
    let repos = D.snapshots[date].repos.slice();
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

  function renderBars(date) {
    const box = $('#bars');
    if (!box) return;
    const top = D.snapshots[date].repos.slice().sort((a, b) => b.today - a.today).slice(0, 10);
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

  // 暴露给页面
  window.GH = {
    D, $, $$, fmt, esc, shortDate, weekday, initNav,
    computeSignals, renderSignals, renderKpis, renderRows, renderBars, renderPlans,
    priorOf
  };
})();
