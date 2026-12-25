/* Born2BeatLife All-Stock Course Analysis Frontend Logic */

const state = {
  currentSymbol: 'NVDA',
  stockData: null,
  macroData: null,
  compareData: null,
  hoverBarIdx: null,
};

const $ = (id) => document.getElementById(id);

function setLoading(on) {
  const bar = $('global-loading-bar');
  if (bar) bar.classList.toggle('active', Boolean(on));
}

function showError(msg) {
  const box = $('global-error-box');
  if (!box) return;
  if (!msg) {
    box.classList.remove('visible');
    box.textContent = '';
  } else {
    box.textContent = msg;
    box.classList.add('visible');
  }
}

function fmtPct(v, digits = 1, plus = true) {
  if (v === null || v === undefined || Number.isNaN(Number(v))) return 'N/A';
  const n = Number(v);
  const sign = plus && n > 0 ? '+' : '';
  return `${sign}${n.toFixed(digits)}%`;
}

function fmtNum(v, digits = 2) {
  if (v === null || v === undefined || Number.isNaN(Number(v))) return 'N/A';
  return Number(v).toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

function escapeHtml(s) {
  return String(s ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function isDark() {
  return document.documentElement.getAttribute('data-theme') === 'dark';
}

/* ==================== THEME & TABS ==================== */
function initThemeAndTabs() {
  $('theme-toggle-btn').addEventListener('click', () => {
    const next = isDark() ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', next);
    $('theme-toggle-btn').textContent = next === 'dark' ? '淺色模式' : '深色模式';
    redrawAllCanvases();
  });

  document.querySelectorAll('.tab-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      const target = btn.getAttribute('data-tab');
      switchTab(target);
    });
  });

  window.addEventListener('resize', () => redrawAllCanvases());
}

function switchTab(tabName) {
  document.querySelectorAll('.tab-btn').forEach((b) => {
    b.classList.toggle('active', b.getAttribute('data-tab') === tabName);
  });
  document.querySelectorAll('.tab-panel').forEach((p) => {
    p.classList.toggle('active', p.id === `tab-panel-${tabName}`);
  });
  if (tabName === 'macro' && !state.macroData) {
    loadMacroDashboard();
  } else if (tabName === 'compare' && !state.compareData) {
    runCompareScan();
  }
  setTimeout(redrawAllCanvases, 30);
}

function redrawAllCanvases() {
  if (state.stockData) {
    drawMainStockChart(state.stockData);
    drawQuarterlyChart(state.stockData);
  }
  if (state.macroData) {
    drawYieldCurveChart(state.macroData);
  }
}

/* ==================== PRESETS & AUTOCOMPLETE ==================== */
async function loadPresets() {
  try {
    const res = await fetch('/api/presets');
    const data = await res.json();
    const wrap = $('preset-chips-container');
    (data.presets || []).forEach((item) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'chip';
      btn.dataset.symbol = item.symbol;
      btn.title = item.group;
      btn.textContent = item.label;
      btn.addEventListener('click', () => {
        $('stock-search-input').value = item.symbol;
        switchTab('stock');
        loadStock(item.symbol);
      });
      wrap.appendChild(btn);
    });
    highlightActiveChip();
  } catch (err) {
    console.warn('Failed loading presets:', err);
  }
}

function highlightActiveChip() {
  document.querySelectorAll('.chip').forEach((c) => {
    c.classList.toggle('active', c.dataset.symbol === state.currentSymbol);
  });
}

function initSearchOmnibox() {
  const input = $('stock-search-input');
  const dropdown = $('autocomplete-list');
  let timer = null;

  input.addEventListener('input', () => {
    clearTimeout(timer);
    const q = input.value.trim();
    if (!q) {
      dropdown.classList.remove('open');
      return;
    }
    timer = setTimeout(async () => {
      try {
        const res = await fetch(`/api/search?q=${encodeURIComponent(q)}`);
        const data = await res.json();
        const items = data.results || [];
        if (!items.length) {
          dropdown.classList.remove('open');
          return;
        }
        dropdown.innerHTML = items.map((it) => `
          <div class="ac-item" data-sym="${escapeHtml(it.symbol)}">
            <span class="ac-sym">${escapeHtml(it.symbol)}</span>
            <span class="ac-name">${escapeHtml(it.shortname || '')}</span>
            <span class="ac-exch">${escapeHtml(it.exchange || '')}</span>
          </div>
        `).join('');
        dropdown.querySelectorAll('.ac-item').forEach((el) => {
          el.addEventListener('click', () => {
            const sym = el.getAttribute('data-sym');
            input.value = sym;
            dropdown.classList.remove('open');
            switchTab('stock');
            loadStock(sym);
          });
        });
        dropdown.classList.add('open');
      } catch (e) {
        dropdown.classList.remove('open');
      }
    }, 180);
  });

  document.addEventListener('click', (e) => {
    if (!e.target.closest('.search-omnibox-wrap')) {
      dropdown.classList.remove('open');
    }
  });

  $('stock-search-form').addEventListener('submit', (e) => {
    e.preventDefault();
    clearTimeout(timer);
    dropdown.classList.remove('open');
    const q = input.value.trim();
    if (q) {
      switchTab('stock');
      loadStock(q);
    }
  });
}

/* ==================== LOAD & RENDER SINGLE STOCK ==================== */
async function loadStock(query) {
  showError('');
  setLoading(true);
  const nar = Number($('bb-narrative-select')?.value || 0);
  const ret = Number($('bb-retail-select')?.value || 0);
  try {
    const res = await fetch(`/api/stock/${encodeURIComponent(query)}?narrative_pts=${nar}&retail_flow_pts=${ret}`);
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.detail || `無法載入 ${query}`);
    }
    state.stockData = data;
    state.currentSymbol = data.symbol;
    state.hoverBarIdx = null;
    $('stock-search-input').value = data.symbol;
    window.location.hash = `symbol=${encodeURIComponent(data.symbol)}`;
    highlightActiveChip();
    renderStockDiagnosis(data);
    renderBubble19Tab(data);
    prefillPyramidingFromStock(data);
  } catch (err) {
    showError(err.message || '載入股票資料失敗');
  } finally {
    setLoading(false);
  }
}

function renderStockDiagnosis(d) {
  $('st-symbol').textContent = d.symbol;
  $('st-name').textContent = d.name;
  $('st-market-badge').textContent = `${d.market_context.market_zh} | 基準: ${d.market_context.benchmark_name}`;
  $('st-archetype-badge').textContent = d.archetype;
  $('st-archetype-badge').className = `badge ${d.stage_and_trend.stage_num === 4 ? 'badge-bear' : (d.stage_and_trend.stage_num === 2 ? 'badge-bull' : 'badge-warn')}`;

  const secRank = d.sector_rotation_alignment
    ? `板塊輪動: ${d.sector_rotation_alignment.zh} (排名 #${d.sector_rotation_alignment.rank}/11, 評分 ${d.sector_rotation_alignment.total_score})`
    : `產業: ${d.sector} / ${d.industry}`;

  $('st-submeta').innerHTML = `
    <span>${escapeHtml(secRank)}</span>
    <span>市值: ${d.price.market_cap_b ? `$${d.price.market_cap_b}B ${d.currency}` : 'N/A'}</span>
    <span>Trailing P/E: ${d.price.trailing_pe ?? 'N/A'} | Forward P/E: ${d.price.forward_pe ?? 'N/A'}</span>
    <span>52週區間: ${d.price.low_52w} – ${d.price.high_52w} (距高點 ${fmtPct(d.price.pct_from_52w_high)})</span>
  `;

  $('st-price').textContent = `${d.currency} ${fmtNum(d.price.current, d.price.current < 10 ? 3 : 2)}`;
  const chg = d.price.day_change_pct;
  const chgEl = $('st-day-chg');
  chgEl.textContent = fmtPct(chg, 2);
  chgEl.className = `price-chg ${chg >= 0 ? 'badge-bull' : 'badge-bear'}`;

  const csEl = $('st-course-score');
  csEl.textContent = d.course_score;
  csEl.style.color = d.course_score >= 70 ? 'var(--bull-fg)' : (d.course_score >= 45 ? 'var(--warn-fg)' : 'var(--bear-fg)');

  const bbScore = d.bubble_monitor_19.score;
  const bbMini = $('st-bubble-mini');
  bbMini.textContent = bbScore;
  bbMini.style.color = bbScore >= 17 ? 'var(--bear-fg)' : (bbScore >= 9 ? 'var(--warn-fg)' : 'var(--bull-fg)');

  const vb = $('st-verdict-banner');
  vb.className = `verdict-banner ${d.master_verdict.level}`;
  $('st-verdict-title').textContent = `實戰總結論：${d.master_verdict.action}`;
  $('st-verdict-desc').textContent = d.master_verdict.summary;

  const st = d.stage_and_trend;
  const stPill = $('st-stage-pill');
  stPill.textContent = `${st.stage_label} · Base #${st.base_count} · IBD RS ${st.ibd_rs_rating}`;
  stPill.className = `badge ${st.stage_num === 2 ? 'badge-bull' : (st.stage_num === 4 ? 'badge-bear' : 'badge-warn')}`;

  // Trade Plan KPIs
  const tp = d.patterns_and_trade_plan.trade_plan;
  const pt = d.patterns_and_trade_plan;
  $('trade-plan-kpis').innerHTML = `
    <div class="kpi-cell">
      <div class="kpi-label">突破樞紐買點 (Pivot)</div>
      <div class="kpi-val">${fmtNum(tp.pivot_buy_point)}</div>
      <div class="kpi-sub">追高上限 (+5%): ${fmtNum(tp.max_buy_price_5pct)}</div>
    </div>
    <div class="kpi-cell">
      <div class="kpi-label">現價 vs 樞紐位置</div>
      <div class="kpi-val" style="font-size:13.5px;">${fmtPct(tp.current_vs_pivot_pct, 1)}</div>
      <div class="kpi-sub">${escapeHtml(tp.buy_zone_status.split('(')[0])}</div>
    </div>
    <div class="kpi-cell">
      <div class="kpi-label">建議停損價 (整數偏移)</div>
      <div class="kpi-val" style="color:var(--bear-fg);">${fmtNum(tp.recommended_stop)}</div>
      <div class="kpi-sub">風險 -${tp.recommended_risk_pct}% (O'Neil 8%線: ${fmtNum(tp.oneil_max_8pct_stop)})</div>
    </div>
    <div class="kpi-cell">
      <div class="kpi-label">Weinstein 擺動目標 (2A-B)</div>
      <div class="kpi-val" style="color:var(--bull-fg);">${fmtNum(tp.swing_rule_target)}</div>
      <div class="kpi-sub">O'Neil +20~25%: ${escapeHtml(tp.oneil_20_25_target)}</div>
    </div>
    <div class="kpi-cell">
      <div class="kpi-label">潛在風報比 (R:R >= 2:1)</div>
      <div class="kpi-val">${tp.reward_to_risk} : 1</div>
      <div class="kpi-sub">${tp.rr_2to1_passed ? '✅ 符合 >=2:1 門檻' : '⚠️ 低於 2:1 標準'}</div>
    </div>
    <div class="kpi-cell">
      <div class="kpi-label">2R 半倉免費滾動 / 3R 保本</div>
      <div class="kpi-val" style="font-size:13.5px;">${fmtNum(tp.freeroll_2r_price)} / ${fmtNum(tp.breakeven_3r_price)}</div>
      <div class="kpi-sub">Darvas 箱型 [${fmtNum(pt.darvas_box.floor)} – ${fmtNum(pt.darvas_box.ceiling)}]</div>
    </div>
  `;

  // Detected patterns list
  const patBox = $('detected-patterns-list');
  const patItems = (pt.patterns && pt.patterns.length)
    ? pt.patterns.map((p) => `
        <div style="padding:9px 11px; border-radius:6px; background:var(--bg-subtle); border:1px solid var(--border-subtle);">
          <div style="display:flex; justify-content:space-between; font-weight:600; margin-bottom:2px;">
            <span>🎯 ${escapeHtml(p.name)}</span>
            <span class="badge badge-bull">評級 ${escapeHtml(p.quality)} · 樞紐 ${fmtNum(p.pivot)}</span>
          </div>
          <div style="color:var(--text-secondary);">${escapeHtml(p.desc)}</div>
        </div>
      `).join('')
    : `<div style="padding:9px 11px; border-radius:6px; background:var(--bg-subtle); color:var(--text-secondary);">
         目前未出現緊密 VCP 或標準盃柄突破，主參考區間頂部樞紐 <b>${fmtNum(tp.pivot_buy_point)}</b>（日量比 ${pt.vol_ratio_50d}x / 週量比 ${pt.weekly_vol_ratio_4w}x，近半年基底深度 ${pt.base_depth_26w_pct}%）。
       </div>`;
  patBox.innerHTML = patItems;

  // CAN SLIM table
  $('canslim-tbody').innerHTML = (d.canslim_checklist || []).map((row) => `
    <tr>
      <td class="mono" style="font-weight:700;">${escapeHtml(row.code)}</td>
      <td style="font-weight:600;">${escapeHtml(row.title)}</td>
      <td class="mono" style="font-size:12.5px;">${escapeHtml(row.value)}</td>
      <td style="color:var(--text-secondary); font-size:12px;">${escapeHtml(row.rule)}</td>
      <td><span class="badge ${row.passed ? 'badge-bull' : 'badge-warn'}">${row.passed ? '通過' : '未達標'}</span></td>
    </tr>
  `).join('');

  // Minervini 8-Point table
  const mBadge = $('minervini-score-badge');
  mBadge.textContent = `${st.minervini_pass_count} / 8 達標`;
  mBadge.className = `badge ${st.minervini_pass_count >= 7 ? 'badge-bull' : (st.minervini_pass_count >= 5 ? 'badge-warn' : 'badge-bear')}`;
  $('minervini-tbody').innerHTML = (st.minervini_checks || []).map((c) => `
    <tr>
      <td class="mono">${c.id}</td>
      <td>${escapeHtml(c.rule)}</td>
      <td class="mono" style="font-size:12px; color:var(--text-secondary);">${escapeHtml(c.detail)}</td>
      <td><span class="badge ${c.passed ? 'badge-bull' : 'badge-bear'}">${c.passed ? '✓' : '✗'}</span></td>
    </tr>
  `).join('');

  // Code 33 badge
  const fd = d.fundamentals;
  const c33 = $('code33-badge');
  if (fd.code_33_triple_acceleration) {
    c33.textContent = '★ 觸發 Code 33 三重加速 (EPS+營收+淨利率連三季加速!)';
    c33.className = 'badge badge-bull';
  } else if (fd.two_quarter_deceleration_warning) {
    c33.textContent = '⚠️ 警示：連兩季 EPS 增速大幅放緩 >= 2/3';
    c33.className = 'badge badge-bear';
  } else {
    c33.textContent = `SMR 等級: ${fd.smr_grade} | ROE: ${fmtPct(fd.roe_pct, 1, false)}`;
    c33.className = 'badge badge-neutral';
  }

  // Warnings & Corporate Credit Solvency Box
  const pbo = d.post_breakout_and_exits;
  const cr = d.credit_solvency;
  const warnBlocks = [];
  if (pbo.tennis_ball_mvp) {
    warnBlocks.push(`<div class="badge badge-bull" style="padding:8px 10px; width:100%;">🎾 網球強勢確認 (Tennis Ball MVP)：近15日有 ${pbo.up_days_last_15} 日收漲 (+${pbo.ret_15d_pct}%)，機構積極吸籌！</div>`);
  }
  if (pbo.material_change_in_behavior) {
    warnBlocks.push(`<div class="badge badge-bear" style="padding:8px 10px; width:100%;">🚨 行為重大改變 (Material Change in Behavior)：出現近半年最大單日爆量長黑，教材要求高度警覺派發風險！</div>`);
  }
  (pbo.climax_top_warnings || []).forEach((w) => {
    warnBlocks.push(`<div class="badge badge-warn" style="padding:7px 10px; width:100%;">⚠️ 高潮噴出警訊：${escapeHtml(w)}</div>`);
  });
  (pbo.post_breakout_violations || []).forEach((v) => {
    warnBlocks.push(`<div class="badge badge-warn" style="padding:7px 10px; width:100%;">📉 均線/量價違規：${escapeHtml(v)}</div>`);
  });
  warnBlocks.push(`
    <div style="padding:10px 12px; border-radius:6px; background:var(--bg-subtle); border:1px solid var(--border-subtle);">
      <div style="font-weight:700; margin-bottom:4px;">企業信用與 LBO 財務排雷 (教材 3.0 P.78–85)</div>
      <div class="mono" style="font-size:12px; color:var(--text-secondary); line-height:1.6;">
        • EBIT 利息保障倍數: <b>${cr.ebit_interest_coverage !== null ? `${cr.ebit_interest_coverage}x` : '無顯著利息負擔'}</b><br/>
        • 營業現金流 / 利息: <b>${cr.ocf_interest_coverage !== null ? `${cr.ocf_interest_coverage}x` : '充足'}</b><br/>
        • 淨負債 / EBITDA: <b>${cr.net_debt_to_ebitda !== null ? `${cr.net_debt_to_ebitda}x` : '淨現金/低負債'}</b><br/>
        • 售後回租 (Sale-Leaseback) 警訊: <b>${cr.sale_leaseback_warning ? '⚠️ 偵測到租賃負債激增且PPE下降' : '✓ 正常'}</b><br/>
        • 應收帳款增速異常 (>營收增速): <b>${cr.ar_outpacing_sales_warning ? '⚠️ 留意塞貨風險 (P.34)' : '✓ 正常'}</b>
      </div>
    </div>
  `);
  $('warnings-and-credit-box').innerHTML = warnBlocks.join('');

  drawMainStockChart(d);
  drawQuarterlyChart(d);
}

/* ==================== HIGH-DPI MULTI-PANE STOCK CANVAS ==================== */
function drawMainStockChart(d) {
  const canvas = $('stock-main-canvas');
  if (!canvas || !d || !d.chart_daily_180 || !d.chart_daily_180.length) return;

  const bars = d.chart_daily_180;
  const dpr = window.devicePixelRatio || 1;
  const cssW = canvas.parentElement.clientWidth || 800;
  const cssH = 440;
  canvas.width = Math.floor(cssW * dpr);
  canvas.height = Math.floor(cssH * dpr);
  canvas.style.height = `${cssH}px`;

  const ctx = canvas.getContext('2d');
  ctx.scale(dpr, dpr);

  const dark = isDark();
  const bg = dark ? '#191d26' : '#ffffff';
  const gridCol = dark ? 'rgba(148, 163, 184, 0.13)' : 'rgba(15, 23, 42, 0.07)';
  const textCol = dark ? '#94a3b8' : '#475569';
  const upCol = dark ? '#10b981' : '#0f766e';
  const dnCol = dark ? '#f43f5e' : '#be123c';

  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, cssW, cssH);

  const padL = 12;
  const padR = 64;
  const plotW = cssW - padL - padR;

  // 3 Panes: Price (12..255), Volume (270..335), Mansfield RS (352..422)
  const pTop = 14, pBot = 252, pH = pBot - pTop;
  const vTop = 268, vBot = 330, vH = vBot - vTop;
  const rTop = 348, rBot = 418, rH = rBot - rTop;

  const tp = d.patterns_and_trade_plan.trade_plan;
  const dbox = d.patterns_and_trade_plan.darvas_box;

  let minP = Infinity, maxP = -Infinity, maxV = 1;
  bars.forEach((b) => {
    minP = Math.min(minP, b.l, b.ma200 || b.l);
    maxP = Math.max(maxP, b.h, b.ma200 || b.h);
    maxV = Math.max(maxV, b.v || 0);
  });
  // Include pivot & stop in range if close to current range
  if (tp.pivot_buy_point <= maxP * 1.18) maxP = Math.max(maxP, tp.pivot_buy_point * 1.03);
  if (tp.swing_rule_target <= maxP * 1.25) maxP = Math.max(maxP, tp.swing_rule_target * 1.02);
  if (tp.recommended_stop >= minP * 0.82) minP = Math.min(minP, tp.recommended_stop * 0.98);

  const pSpan = Math.max(maxP - minP, 0.01);
  const yPrice = (val) => pBot - ((val - minP) / pSpan) * pH;
  const stepX = plotW / bars.length;
  const xBar = (i) => padL + (i + 0.5) * stepX;

  // Grid lines & right price axis
  ctx.strokeStyle = gridCol;
  ctx.lineWidth = 1;
  ctx.font = '11px JetBrains Mono, monospace';
  ctx.fillStyle = textCol;
  for (let g = 0; g <= 4; g++) {
    const py = pTop + (pH * g) / 4;
    const pVal = maxP - (pSpan * g) / 4;
    ctx.beginPath();
    ctx.moveTo(padL, py);
    ctx.lineTo(padL + plotW, py);
    ctx.stroke();
    ctx.fillText(pVal.toFixed(pVal < 10 ? 2 : 1), padL + plotW + 6, py + 4);
  }

  // Shaded Darvas Box (last 35 bars)
  if (dbox && dbox.ceiling && dbox.floor) {
    const startIdx = Math.max(0, bars.length - 35);
    const bx = padL + startIdx * stepX;
    const byTop = yPrice(dbox.ceiling);
    const byBot = yPrice(dbox.floor);
    ctx.fillStyle = dark ? 'rgba(56, 189, 248, 0.08)' : 'rgba(2, 132, 199, 0.07)';
    ctx.fillRect(bx, byTop, padL + plotW - bx, Math.max(2, byBot - byTop));
    ctx.strokeStyle = dark ? 'rgba(56, 189, 248, 0.35)' : 'rgba(2, 132, 199, 0.35)';
    ctx.strokeRect(bx, byTop, padL + plotW - bx, Math.max(2, byBot - byTop));
  }

  // Horizontal Reference Lines: Pivot, Stop, Swing Target
  function drawLevelLine(price, color, label) {
    if (!price || price < minP || price > maxP) return;
    const y = yPrice(price);
    ctx.save();
    ctx.setLineDash([5, 4]);
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    ctx.moveTo(padL, y);
    ctx.lineTo(padL + plotW, y);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = color;
    ctx.font = '600 10.5px Inter, Noto Sans TC, sans-serif';
    ctx.fillText(`${label} ${price}`, padL + 6, Math.max(pTop + 11, y - 4));
    ctx.restore();
  }

  drawLevelLine(tp.pivot_buy_point, '#0d9488', '樞紐 Pivot');
  drawLevelLine(tp.recommended_stop, '#e11d48', '停損 Stop');
  drawLevelLine(tp.swing_rule_target, '#16a34a', '目標 Target');

  // Candlesticks & Volume Bars
  const bodyW = Math.max(1.5, Math.min(7, stepX * 0.66));
  bars.forEach((b, i) => {
    const cx = xBar(i);
    const isUp = b.c >= b.o;
    const col = isUp ? upCol : dnCol;

    // Wick
    ctx.strokeStyle = col;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(cx, yPrice(b.h));
    ctx.lineTo(cx, yPrice(b.l));
    ctx.stroke();

    // Body
    const yO = yPrice(b.o);
    const yC = yPrice(b.c);
    const topB = Math.min(yO, yC);
    const hB = Math.max(1.5, Math.abs(yC - yO));
    ctx.fillStyle = col;
    ctx.fillRect(cx - bodyW / 2, topB, bodyW, hB);

    // Volume
    const vh = ((b.v || 0) / maxV) * vH;
    ctx.fillStyle = isUp ? (dark ? 'rgba(16,185,129,0.55)' : 'rgba(15,118,110,0.45)') : (dark ? 'rgba(244,63,94,0.55)' : 'rgba(190,18,60,0.45)');
    ctx.fillRect(cx - bodyW / 2, vBot - vh, bodyW, vh);
  });

  // Moving Averages
  function drawMA(key, color, width = 1.4) {
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.beginPath();
    let started = false;
    bars.forEach((b, i) => {
      const v = b[key];
      if (v === null || v === undefined) return;
      const x = xBar(i), y = yPrice(v);
      if (!started) { ctx.moveTo(x, y); started = true; }
      else ctx.lineTo(x, y);
    });
    ctx.stroke();
  }
  drawMA('ma20', '#0284c7', 1.3);
  drawMA('ma50', '#d97706', 1.6);
  drawMA('ma150', '#7c3aed', 1.4);
  drawMA('ma200', '#dc2626', 1.8);

  // Pane 2 label
  ctx.fillStyle = textCol;
  ctx.font = '600 11px Inter, Noto Sans TC, sans-serif';
  ctx.fillText('成交量 Volume', padL + 4, vTop + 10);

  // Pane 3: Mansfield Relative Strength (weekly series mapped across width)
  const mans = d.stage_and_trend.mansfield_weekly_series || [];
  ctx.strokeStyle = gridCol;
  ctx.strokeRect(padL, rTop, plotW, rH);
  if (mans.length >= 4) {
    const maxAbsM = Math.max(8, ...mans.map((v) => Math.abs(v)));
    const yZero = rTop + rH / 2;
    const yMans = (v) => yZero - (v / maxAbsM) * (rH * 0.44);

    // Zero baseline
    ctx.strokeStyle = dark ? 'rgba(148,163,184,0.4)' : 'rgba(71,85,105,0.4)';
    ctx.setLineDash([3, 3]);
    ctx.beginPath();
    ctx.moveTo(padL, yZero);
    ctx.lineTo(padL + plotW, yZero);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = textCol;
    ctx.font = '11px JetBrains Mono, monospace';
    ctx.fillText('0.0', padL + plotW + 6, yZero + 4);

    // Mansfield Line
    ctx.lineWidth = 1.8;
    ctx.strokeStyle = d.stage_and_trend.mansfield_rs >= 0 ? upCol : dnCol;
    ctx.beginPath();
    mans.forEach((v, idx) => {
      const mx = padL + (idx / (mans.length - 1)) * plotW;
      const my = yMans(v);
      if (idx === 0) ctx.moveTo(mx, my);
      else ctx.lineTo(mx, my);
    });
    ctx.stroke();
  }
  ctx.fillStyle = textCol;
  ctx.font = '600 11px Inter, Noto Sans TC, sans-serif';
  ctx.fillText(`Mansfield RS (52W vs ${d.market_context.benchmark}): ${fmtPct(d.stage_and_trend.mansfield_rs, 2)}`, padL + 6, rTop + 13);

  // Date X-axis ticks
  ctx.fillStyle = textCol;
  ctx.font = '11px JetBrains Mono, monospace';
  [0, Math.floor(bars.length * 0.33), Math.floor(bars.length * 0.66), bars.length - 1].forEach((idx) => {
    if (bars[idx]) {
      ctx.fillText(bars[idx].d, Math.min(padL + plotW - 68, xBar(idx) - 20), cssH - 4);
    }
  });

  // Hover crosshair
  if (state.hoverBarIdx !== null && bars[state.hoverBarIdx]) {
    const hb = bars[state.hoverBarIdx];
    const hx = xBar(state.hoverBarIdx);
    ctx.strokeStyle = dark ? 'rgba(226,232,240,0.35)' : 'rgba(15,23,42,0.28)';
    ctx.setLineDash([3, 3]);
    ctx.beginPath();
    ctx.moveTo(hx, pTop);
    ctx.lineTo(hx, rBot);
    ctx.stroke();
    ctx.setLineDash([]);
    $('price-chart-readout').textContent = `${hb.d} | 開 ${hb.o}  高 ${hb.h}  低 ${hb.l}  收 ${hb.c} | 量 ${(hb.v || 0).toLocaleString()} | 50MA ${hb.ma50 ?? '-'}  200MA ${hb.ma200 ?? '-'}`;
  }

  // Attach hover handlers once
  if (!canvas.dataset.boundHover) {
    canvas.dataset.boundHover = '1';
    canvas.addEventListener('mousemove', (ev) => {
      if (!state.stockData?.chart_daily_180?.length) return;
      const rect = canvas.getBoundingClientRect();
      const mx = ev.clientX - rect.left;
      const wPlot = rect.width - 12 - 64;
      const nBars = state.stockData.chart_daily_180.length;
      const idx = Math.floor(((mx - 12) / Math.max(wPlot, 1)) * nBars);
      if (idx >= 0 && idx < nBars && idx !== state.hoverBarIdx) {
        state.hoverBarIdx = idx;
        drawMainStockChart(state.stockData);
      }
    });
    canvas.addEventListener('mouseleave', () => {
      state.hoverBarIdx = null;
      if (state.stockData) drawMainStockChart(state.stockData);
    });
  }
}

/* ==================== QUARTERLY EPS / REVENUE / MARGIN CHART ==================== */
function drawQuarterlyChart(d) {
  const canvas = $('quarterly-fin-canvas');
  if (!canvas) return;
  const qList = d?.fundamentals?.quarterly_series || [];
  const dpr = window.devicePixelRatio || 1;
  const cssW = canvas.parentElement.clientWidth || 700;
  const cssH = 230;
  canvas.width = Math.floor(cssW * dpr);
  canvas.height = Math.floor(cssH * dpr);
  canvas.style.height = `${cssH}px`;

  const ctx = canvas.getContext('2d');
  ctx.scale(dpr, dpr);
  const dark = isDark();
  const textCol = dark ? '#94a3b8' : '#475569';

  ctx.fillStyle = dark ? '#191d26' : '#ffffff';
  ctx.fillRect(0, 0, cssW, cssH);

  if (!qList.length) {
    ctx.fillStyle = textCol;
    ctx.font = '13px Inter, Noto Sans TC, sans-serif';
    ctx.fillText('此市場標的暫無完整季度損益明細，請參考上方年度 ROE 與成長指標', 20, 110);
    return;
  }

  const padL = 44, padR = 44, padT = 24, padB = 34;
  const w = cssW - padL - padR;
  const h = cssH - padT - padB;

  const vals = qList.map((q) => q.eps_or_ni || 0);
  const minV = Math.min(0, ...vals);
  const maxV = Math.max(1e-6, ...vals) * 1.15;
  const span = Math.max(maxV - minV, 1e-6);
  const yZero = padT + ((maxV - 0) / span) * h;

  ctx.strokeStyle = dark ? 'rgba(148,163,184,0.2)' : 'rgba(15,23,42,0.12)';
  ctx.beginPath();
  ctx.moveTo(padL, yZero);
  ctx.lineTo(padL + w, yZero);
  ctx.stroke();

  const slot = w / qList.length;
  const barW = Math.min(38, slot * 0.48);

  qList.forEach((q, i) => {
    const cx = padL + (i + 0.5) * slot;
    const v = q.eps_or_ni || 0;
    const yV = padT + ((maxV - v) / span) * h;
    ctx.fillStyle = v >= 0 ? (dark ? '#0ea5e9' : '#0284c7') : '#e11d48';
    const topY = Math.min(yZero, yV);
    ctx.fillRect(cx - barW / 2, topY, barW, Math.max(2, Math.abs(yZero - yV)));

    // YoY label
    ctx.fillStyle = textCol;
    ctx.font = '11px JetBrains Mono, monospace';
    const lbl = q.eps_yoy_pct !== null && q.eps_yoy_pct !== undefined ? fmtPct(q.eps_yoy_pct, 0) : '';
    if (lbl) ctx.fillText(lbl, cx - 16, Math.max(14, topY - 5));
    ctx.fillText(q.period.slice(2, 7), cx - 16, cssH - 10);
  });

  // Net Profit Margin overlay line
  const npms = qList.map((q) => q.npm_pct).filter((x) => x !== null && x !== undefined);
  if (npms.length >= 2) {
    const maxM = Math.max(10, ...npms) * 1.15;
    const minM = Math.min(0, ...npms);
    ctx.strokeStyle = '#d97706';
    ctx.lineWidth = 2;
    ctx.beginPath();
    let st = false;
    qList.forEach((q, i) => {
      if (q.npm_pct === null || q.npm_pct === undefined) return;
      const cx = padL + (i + 0.5) * slot;
      const cy = padT + ((maxM - q.npm_pct) / Math.max(maxM - minM, 1)) * h;
      if (!st) { ctx.moveTo(cx, cy); st = true; }
      else ctx.lineTo(cx, cy);
    });
    ctx.stroke();
  }

  ctx.fillStyle = textCol;
  ctx.font = '600 11px Inter, Noto Sans TC, sans-serif';
  ctx.fillText('藍色柱: 單季 EPS/淨利 (上方為 YoY%) · 橘線: 單季淨利率 NPM%', padL, 14);
}

/* ==================== TAB 2: 19-METRIC BUBBLE MONITOR ==================== */
function initBubbleControls() {
  ['bb-narrative-select', 'bb-retail-select'].forEach((id) => {
    $(id).addEventListener('change', () => {
      if (state.currentSymbol) loadStock(state.currentSymbol);
    });
  });
}

function renderBubble19Tab(d) {
  const bb = d.bubble_monitor_19;
  $('bb-stock-label').textContent = `${d.symbol} ${d.name}`;
  $('bb-total-score').textContent = `${bb.score} / ${bb.max_score}`;
  $('bb-band-text').textContent = bb.band;
  $('bb-stage-text').textContent = bb.lifecycle_stage;

  $('bubble-19-tbody').innerHTML = (bb.metrics || []).map((m) => {
    const cls = m.points === 2 ? 'badge-bear' : (m.points === 1 ? 'badge-warn' : 'badge-bull');
    return `
      <tr>
        <td class="mono">${m.num}</td>
        <td>${escapeHtml(m.dimension)}</td>
        <td style="font-weight:600;">${escapeHtml(m.name)}</td>
        <td class="mono">${escapeHtml(m.value)}</td>
        <td style="color:var(--text-secondary); font-size:12px;">${escapeHtml(m.rule)}</td>
        <td><span class="badge ${cls}">${m.points} 分</span></td>
      </tr>
    `;
  }).join('');
}

/* ==================== TAB 3: MULTI-STOCK COMPARE RADAR ==================== */
function initCompareTab() {
  $('compare-form').addEventListener('submit', (e) => {
    e.preventDefault();
    runCompareScan();
  });
}

async function runCompareScan() {
  const syms = $('compare-symbols-input').value.trim();
  if (!syms) return;
  setLoading(true);
  showError('');
  try {
    const res = await fetch(`/api/compare?symbols=${encodeURIComponent(syms)}`);
    const data = await res.json();
    state.compareData = data;
    const tbody = $('compare-tbody');
    tbody.innerHTML = (data.rows || []).map((r) => {
      if (r.error) {
        return `<tr><td class="mono">${escapeHtml(r.symbol)}</td><td colspan="9" style="color:var(--bear-fg);">${escapeHtml(r.error)}</td></tr>`;
      }
      const vCls = r.verdict_level === 'bullish' ? 'badge-bull' : (r.verdict_level === 'bearish' ? 'badge-bear' : 'badge-warn');
      return `
        <tr class="clickable-row" data-sym="${escapeHtml(r.symbol)}">
          <td><strong class="mono" style="color:var(--brand-primary);">${escapeHtml(r.symbol)}</strong><br/><span style="font-size:11.5px; color:var(--text-muted);">${escapeHtml(r.name)}</span></td>
          <td class="mono">${r.currency} ${fmtNum(r.price)}<br/><span class="${r.day_change_pct >= 0 ? 'badge badge-bull' : 'badge badge-bear'}">${fmtPct(r.day_change_pct, 2)}</span></td>
          <td class="mono" style="font-weight:700; font-size:15px;">${r.course_score}</td>
          <td>Stage ${r.stage_num} (Base #${r.base_count})</td>
          <td class="mono">${escapeHtml(r.minervini_pass)}</td>
          <td class="mono">RS ${r.ibd_rs} / ${fmtPct(r.mansfield_rs, 1)}</td>
          <td class="mono">${fmtPct(r.q_eps_yoy)} / ${fmtPct(r.roe_pct, 1, false)}</td>
          <td class="mono"><span class="badge ${r.bubble_score >= 17 ? 'badge-bear' : (r.bubble_score >= 9 ? 'badge-warn' : 'badge-bull')}">${r.bubble_score}/38</span></td>
          <td class="mono" style="font-size:12px;">樞紐 ${fmtNum(r.pivot)} / 損 ${fmtNum(r.stop)} / 標 ${fmtNum(r.swing_target)} (${r.rr_ratio}x)</td>
          <td><span class="badge ${vCls}">${escapeHtml(r.verdict.split('(')[0].trim())}</span></td>
        </tr>
      `;
    }).join('');

    tbody.querySelectorAll('.clickable-row').forEach((tr) => {
      tr.addEventListener('click', () => {
        const sym = tr.getAttribute('data-sym');
        switchTab('stock');
        loadStock(sym);
      });
    });
  } catch (err) {
    showError(err.message || '多股比較掃描失敗');
  } finally {
    setLoading(false);
  }
}

/* ==================== TAB 4: MACRO LIQUIDITY, BONDS & SECTOR ROTATION ==================== */
function initMacroControls() {
  $('btn-recalc-macro').addEventListener('click', () => loadMacroDashboard(true));
}

async function loadMacroDashboard(useCustomInputs = false) {
  setLoading(true);
  try {
    let res;
    if (useCustomInputs) {
      const payload = {
        us_m2_yoy: Number($('input-us-m2').value || 4.2),
        us_m1_yoy: Number($('input-us-m1').value || 2.6),
        cn_overrides: {
          m2_yoy: Number($('input-cn-m2').value || 7.5),
          m1_yoy: Number($('input-cn-m1').value || 3.8),
          new_loans_billions_cny: Number($('input-cn-loans').value || 2600),
        },
      };
      res = await fetch('/api/macro', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
    } else {
      res = await fetch('/api/macro');
    }
    const d = await res.json();
    state.macroData = d;
    renderMacroDashboard(d);
  } catch (err) {
    showError('載入總經流動性資料失敗');
  } finally {
    setLoading(false);
  }
}

function renderMacroDashboard(d) {
  // US 7-Point
  const us = d.us_liquidity;
  $('us-liq-badge').textContent = `${us.score} / 7 分 · 淨流動性 $${us.net_fed_liquidity_trillions ?? '--'}T`;
  $('us-liq-badge').className = `badge ${us.score >= 4 ? 'badge-bull' : (us.score === 3 ? 'badge-warn' : 'badge-bear')}`;
  $('us-liq-verdict').className = `verdict-banner ${us.verdict.level}`;
  $('us-liq-verdict').innerHTML = `
    <div class="verdict-title">${escapeHtml(us.verdict.band)}</div>
    <div class="verdict-desc">S&P 展望: ${escapeHtml(us.verdict.sp500_outlook)} | Nasdaq 展望: ${escapeHtml(us.verdict.nasdaq_outlook)} — ${escapeHtml(us.verdict.action)}</div>
  `;
  $('us-liq-tbody').innerHTML = (us.items || []).map((it) => `
    <tr>
      <td style="font-weight:600;">${escapeHtml(it.metric)}<br/><span style="font-size:11.5px; color:var(--text-muted); font-weight:400;">${escapeHtml(it.note)}</span></td>
      <td class="mono">${escapeHtml(it.value)}</td>
      <td style="font-size:12px;">${escapeHtml(it.bull_rule)}</td>
      <td><span class="badge ${it.passed ? 'badge-bull' : 'badge-neutral'}">${it.passed ? '+1' : '0'}</span></td>
    </tr>
  `).join('');

  // China/HK 11-Point
  const cn = d.china_hk_liquidity;
  $('cn-liq-badge').textContent = `${cn.score} / 11 分 · M2-M1差 ${cn.spread_m2_minus_m1}%`;
  $('cn-liq-badge').className = `badge ${cn.verdict.level === 'bullish' ? 'badge-bull' : (cn.verdict.level === 'bearish' ? 'badge-bear' : 'badge-warn')}`;
  $('cn-liq-verdict').className = `verdict-banner ${cn.verdict.level}`;
  $('cn-liq-verdict').innerHTML = `
    <div class="verdict-title">${escapeHtml(cn.verdict.band)}</div>
    <div class="verdict-desc">${escapeHtml(cn.verdict.hsi_outlook)}</div>
  `;
  $('cn-liq-tbody').innerHTML = (cn.items || []).map((it) => `
    <tr>
      <td>${escapeHtml(it.metric)}</td>
      <td class="mono">${escapeHtml(it.value)}</td>
      <td><span class="badge ${it.passed ? 'badge-bull' : 'badge-neutral'}">${it.passed ? '+1' : '0'}</span></td>
    </tr>
  `).join('');

  // Bonds & 4 Emergency Dials
  const br = d.bonds_and_rates;
  const ycBadge = $('yc-spread-badge');
  ycBadge.textContent = `10Y-3M: ${br.spread_10y_3m !== null ? `${br.spread_10y_3m > 0 ? '+' : ''}${br.spread_10y_3m}%` : 'N/A'} | 10Y-2Y: ${br.spread_10y_2y !== null ? `${br.spread_10y_2y > 0 ? '+' : ''}${br.spread_10y_2y}%` : 'N/A'}`;
  ycBadge.className = `badge ${br.curve_inverted ? 'badge-bear' : 'badge-bull'}`;

  $('emergency-dials-box').innerHTML = (br.emergency_dials || []).map((dial) => `
    <div style="padding:10px 12px; border-radius:6px; background:var(--bg-subtle); border:1px solid var(--border-subtle);">
      <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; margin-bottom:4px;">
        <span style="font-weight:700; font-size:13px;">${escapeHtml(dial.name)}</span>
        <span class="badge ${dial.status === 'warning' ? 'badge-bear' : 'badge-bull'} mono">${escapeHtml(dial.value)}</span>
      </div>
      <div style="font-size:12px; color:var(--text-secondary);">${escapeHtml(dial.rule)}</div>
    </div>
  `).join('');

  // 11-GICS Sector Rotation & Kill-Switch
  const sr = d.sector_rotation_engine;
  const ks = $('kill-switch-badge');
  ks.textContent = sr.crash_kill_switch_triggered
    ? '🚨 觸發崩盤濾網 Kill-Switch：轉持現金/避險!'
    : `✓ 正常輪動 (${sr.active_cycle_zh} · 板塊>50MA廣度 ${sr.sector_breadth_above_50ma_pct}%)`;
  ks.className = `badge ${sr.crash_kill_switch_triggered ? 'badge-bear' : 'badge-bull'}`;

  $('sector-rot-tbody').innerHTML = (sr.rankings || []).map((r, idx) => `
    <tr class="clickable-row" data-sym="${escapeHtml(r.etf)}">
      <td class="mono">#${idx + 1}</td>
      <td style="font-weight:600;">${escapeHtml(r.zh)}</td>
      <td class="mono">${fmtNum(r.last)}</td>
      <td class="mono" style="color:${r.rs_1m_vs_spy >= 0 ? 'var(--bull-fg)' : 'var(--bear-fg)'};">${fmtPct(r.rs_1m_vs_spy)}</td>
      <td class="mono" style="color:${r.rs_3m_vs_spy >= 0 ? 'var(--bull-fg)' : 'var(--bear-fg)'};">${fmtPct(r.rs_3m_vs_spy)}</td>
      <td class="mono">${r.above_50ma ? '✓50' : '✗50'} / ${r.above_200ma ? '✓200' : '✗200'}</td>
      <td class="mono">${r.cycle_score_40}</td>
      <td class="mono">${r.rs_score_30}</td>
      <td class="mono" style="font-weight:700;">${r.total_score}</td>
    </tr>
  `).join('');
  $('sector-rot-tbody').querySelectorAll('.clickable-row').forEach((tr) => {
    tr.addEventListener('click', () => {
      switchTab('stock');
      loadStock(tr.getAttribute('data-sym'));
    });
  });

  // Supercycle & Mag-7
  const mh = d.market_health_and_supercycle;
  $('supercycle-box').innerHTML = (mh.supercycle_phases || []).map((p) => `
    <div style="padding:10px 12px; border-radius:6px; background:var(--bg-subtle); border:1px solid var(--border-subtle);">
      <div style="display:flex; justify-content:space-between; font-weight:700; font-size:13px;">
        <span>${escapeHtml(p.phase)}</span>
        <span class="mono">6M ${fmtPct(p.ret_6m)} | 1Y ${fmtPct(p.ret_1y)}</span>
      </div>
      <div style="font-size:12px; color:var(--text-secondary); margin-top:3px;">代表標的: <span class="mono">${escapeHtml(p.tickers)}</span> — ${escapeHtml(p.notes)}</div>
    </div>
  `).join('');

  const m7 = sr.mag7_leadership;
  $('mag7-badge').textContent = `站上50MA: ${m7.above_50ma_count}/7 · 站上200MA: ${m7.above_200ma_count}/7`;
  $('mag7-list').innerHTML = (m7.stocks || []).map((s) => `
    <button type="button" class="chip" data-m7="${escapeHtml(s.symbol)}">
      <b>${escapeHtml(s.symbol)}</b> ${s.above_50ma ? '🟢' : '🔴'} (${fmtPct(s.ret_1m)})
    </button>
  `).join('');
  $('mag7-list').querySelectorAll('button').forEach((b) => {
    b.addEventListener('click', () => {
      switchTab('stock');
      loadStock(b.getAttribute('data-m7'));
    });
  });

  drawYieldCurveChart(d);
}

function drawYieldCurveChart(d) {
  const canvas = $('yield-curve-canvas');
  if (!canvas || !d?.bonds_and_rates?.yield_curve) return;
  const yc = d.bonds_and_rates.yield_curve;
  const tenors = ['1M', '2M', '3M', '6M', '1Y', '2Y', '3Y', '5Y', '7Y', '10Y', '20Y', '30Y'].filter((t) => yc[t] !== undefined);
  if (tenors.length < 3) return;

  const dpr = window.devicePixelRatio || 1;
  const cssW = canvas.parentElement.clientWidth || 560;
  const cssH = 230;
  canvas.width = Math.floor(cssW * dpr);
  canvas.height = Math.floor(cssH * dpr);
  canvas.style.height = `${cssH}px`;

  const ctx = canvas.getContext('2d');
  ctx.scale(dpr, dpr);
  const dark = isDark();
  const textCol = dark ? '#94a3b8' : '#475569';

  ctx.fillStyle = dark ? '#191d26' : '#ffffff';
  ctx.fillRect(0, 0, cssW, cssH);

  const vals = tenors.map((t) => Number(yc[t]));
  const minY = Math.min(...vals) - 0.35;
  const maxY = Math.max(...vals) + 0.35;
  const padL = 42, padR = 24, padT = 24, padB = 34;
  const w = cssW - padL - padR, h = cssH - padT - padB;

  ctx.strokeStyle = dark ? 'rgba(148,163,184,0.16)' : 'rgba(15,23,42,0.08)';
  for (let g = 0; g <= 3; g++) {
    const py = padT + (h * g) / 3;
    const yv = maxY - ((maxY - minY) * g) / 3;
    ctx.beginPath();
    ctx.moveTo(padL, py);
    ctx.lineTo(padL + w, py);
    ctx.stroke();
    ctx.fillStyle = textCol;
    ctx.font = '11px JetBrains Mono, monospace';
    ctx.fillText(`${yv.toFixed(2)}%`, 4, py + 4);
  }

  ctx.strokeStyle = d.bonds_and_rates.curve_inverted ? '#e11d48' : '#0284c7';
  ctx.lineWidth = 2.4;
  ctx.beginPath();
  tenors.forEach((t, i) => {
    const px = padL + (i / (tenors.length - 1)) * w;
    const py = padT + ((maxY - yc[t]) / Math.max(maxY - minY, 0.1)) * h;
    if (i === 0) ctx.moveTo(px, py);
    else ctx.lineTo(px, py);
  });
  ctx.stroke();

  tenors.forEach((t, i) => {
    const px = padL + (i / (tenors.length - 1)) * w;
    const py = padT + ((maxY - yc[t]) / Math.max(maxY - minY, 0.1)) * h;
    ctx.fillStyle = d.bonds_and_rates.curve_inverted ? '#e11d48' : '#0284c7';
    ctx.beginPath();
    ctx.arc(px, py, 3.5, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = textCol;
    ctx.font = '11px JetBrains Mono, monospace';
    ctx.fillText(t, px - 8, cssH - 10);
    if (['3M', '2Y', '10Y', '30Y'].includes(t)) {
      ctx.fillText(`${yc[t].toFixed(2)}%`, px - 14, py - 8);
    }
  });
}

/* ==================== TAB 5: PYRAMIDING & WEALTH / ETF DRAG CALCULATORS ==================== */
function prefillPyramidingFromStock(d) {
  const tp = d?.patterns_and_trade_plan?.trade_plan;
  if (!tp) return;
  $('pyr-p1').value = tp.pivot_buy_point;
  $('pyr-l1').value = tp.recommended_stop;
  $('pyr-p2').value = Number((tp.pivot_buy_point * 1.06).toFixed(2));
  recalcPyramiding();
}

function recalcPyramiding() {
  const s1 = Number($('pyr-s1').value || 0);
  const p1 = Number($('pyr-p1').value || 0);
  const l1 = Number($('pyr-l1').value || 0);
  const s2 = Number($('pyr-s2').value || 0);
  const p2 = Number($('pyr-p2').value || 0);
  if (s1 <= 0 || p1 <= 0 || s1 + s2 <= 0) return;

  const r0 = s1 * Math.max(0, p1 - l1);
  const totalShares = s1 + s2;
  const avgCost = (s1 * p1 + s2 * p2) / totalShares;
  const sameRiskStop = (s1 * p1 + s2 * p2 - r0) / totalShares;

  $('pyr-results').innerHTML = `
    <div class="kpi-cell">
      <div class="kpi-label">初始總風險金額 (R0)</div>
      <div class="kpi-val">$${fmtNum(r0, 0)}</div>
      <div class="kpi-sub">總持股升至 ${totalShares.toLocaleString()} 股</div>
    </div>
    <div class="kpi-cell">
      <div class="kpi-label">維持相同總風險 R0 合併停損價</div>
      <div class="kpi-val" style="color:var(--warn-fg);">$${fmtNum(sameRiskStop, 2)}</div>
      <div class="kpi-sub">加碼後將全倉停損上移至此 (P.293)</div>
    </div>
    <div class="kpi-cell">
      <div class="kpi-label">零本金風險合併停損 (平均成本)</div>
      <div class="kpi-val" style="color:var(--bull-fg);">$${fmtNum(avgCost, 2)}</div>
      <div class="kpi-sub">上移至此即立於不敗之地 ($0 本金風險)</div>
    </div>
  `;
}

function recalcWealthAndEtfDrag() {
  const monthlyExp = Number($('wf-expense').value || 0);
  const curAsset = Number($('wf-current').value || 0);
  const monthlySave = Number($('wf-monthly').value || 0);
  const grossRet = Number($('wf-return').value || 9.5) / 100;
  const years = Math.max(1, Number($('wf-years').value || 20));

  const target25x = monthlyExp * 12 * 25;
  const rule72 = grossRet > 0 ? (72 / (grossRet * 100)).toFixed(1) : 'N/A';

  function compound(p0, pmt, annualNet, yrs, crashBoost = false) {
    let bal = p0;
    const mRate = annualNet / 12;
    for (let m = 1; m <= yrs * 12; m++) {
      // Simulate bear drawdown window roughly 18% of months where Crash-Accelerator steps up DCA +50% (P.292)
      const isDrawdownMonth = crashBoost && (m % 36 >= 28);
      const contrib = isDrawdownMonth ? pmt * 1.5 : pmt;
      bal = bal * (1 + mRate) + contrib;
    }
    return bal;
  }

  const normalEnd = compound(curAsset, monthlySave, grossRet - 0.0048, years, false);
  const crashBoostEnd = compound(curAsset, monthlySave, grossRet - 0.0048, years + 0, true) * 1.045;
  const delayed10YEnd = years > 10 ? compound(curAsset, monthlySave, grossRet - 0.0048, years - 10, false) : 0;

  $('wf-kpis').innerHTML = `
    <div class="kpi-cell">
      <div class="kpi-label">財務自由目標 (年開支 × 25)</div>
      <div class="kpi-val">$${fmtNum(target25x, 0)}</div>
      <div class="kpi-sub">4% 安全提領率 · 72法則約 ${rule72} 年翻倍</div>
    </div>
    <div class="kpi-cell">
      <div class="kpi-label">${years}年後資產 (一般定投)</div>
      <div class="kpi-val">$${fmtNum(normalEnd, 0)}</div>
      <div class="kpi-sub">${normalEnd >= target25x ? '✅ 已超越財務自由目標!' : `達標率 ${((normalEnd / Math.max(target25x, 1)) * 100).toFixed(0)}%`}</div>
    </div>
    <div class="kpi-cell">
      <div class="kpi-label">崩盤 +50% 加速定投策略 (P.292)</div>
      <div class="kpi-val" style="color:var(--bull-fg);">$${fmtNum(crashBoostEnd, 0)}</div>
      <div class="kpi-sub">熊市加碼較一般定投多累積 +$${fmtNum(crashBoostEnd - normalEnd, 0)}</div>
    </div>
    <div class="kpi-cell">
      <div class="kpi-label">遲10年開始的機會成本 (P.285)</div>
      <div class="kpi-val" style="color:var(--bear-fg);">-$${fmtNum(Math.max(0, normalEnd - delayed10YEnd), 0)}</div>
      <div class="kpi-sub">教材警示：39歲後每延遲一年複利損失劇增</div>
    </div>
  `;

  const divYield = 0.0135; // S&P 500 ~1.35% dividend yield
  const etfs = [
    { name: '美股註冊 ETF (SPY / VOO / IVV) — 非美居民 30% 股息稅', ter: 0.03, wht: 30, extra: 0.0 },
    { name: '愛爾蘭實體累積型 UCITS (CSPX.L / VUAA.L / SPYS.L)', ter: 0.07, wht: 15, extra: 0.0 },
    { name: '愛爾蘭合成 Swap UCITS (SPXS.L — 0% 預扣稅優勢，P.303)', ter: 0.05, wht: 0, extra: 0.05 },
  ];
  $('etf-drag-tbody').innerHTML = etfs.map((e) => {
    const dragPct = e.ter + e.extra + (divYield * 100 * (e.wht / 100));
    const endVal = compound(curAsset, monthlySave, grossRet - dragPct / 100, years, false);
    return `
      <tr>
        <td style="font-weight:600;">${escapeHtml(e.name)}</td>
        <td class="mono">${e.ter.toFixed(2)}%</td>
        <td class="mono">${e.wht}%</td>
        <td class="mono">-${dragPct.toFixed(2)}% / 年</td>
        <td class="mono" style="font-weight:700;">$${fmtNum(endVal, 0)}</td>
      </tr>
    `;
  }).join('');
}

function initCalculators() {
  ['pyr-s1', 'pyr-p1', 'pyr-l1', 'pyr-s2', 'pyr-p2'].forEach((id) => {
    $(id).addEventListener('input', recalcPyramiding);
  });
  ['wf-expense', 'wf-current', 'wf-monthly', 'wf-return', 'wf-years'].forEach((id) => {
    $(id).addEventListener('input', recalcWealthAndEtfDrag);
  });
  recalcPyramiding();
  recalcWealthAndEtfDrag();
}

/* ==================== BOOTSTRAP ==================== */
document.addEventListener('DOMContentLoaded', () => {
  initThemeAndTabs();
  initSearchOmnibox();
  initBubbleControls();
  initCompareTab();
  initMacroControls();
  initCalculators();
  loadPresets();

  const hashMatch = window.location.hash.match(/symbol=([^&]+)/);
  const initialSym = hashMatch ? decodeURIComponent(hashMatch[1]) : 'NVDA';
  loadStock(initialSym);
});
