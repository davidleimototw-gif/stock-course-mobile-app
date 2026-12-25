"""Comprehensive Single-Stock Course Analysis Engine (Works on ANY Global Stock Ticker).

Encodes Charles Chan (#Born2BeatLife) Modules 1, 2.0, 2.1, 3.0 (Pt 1 & 2), and 3.1 (Pt 1 & 2):
1. Regional Market & Benchmark Selection (US -> SPY/^IXIC, HK/CN -> ^HSI, TW -> ^TWII, JP -> ^N225)
2. CAN SLIM "M" Market Direction (25-day Distribution/Stalling Counter, 30W SMA Gate, Index P/D Gas & Spark)
3. Weinstein 4-Stage Analysis + Base Count + 2.5Y/10Y Overhead Supply Audit + Swing Rule Target (2A - B)
4. Minervini 8-Point Trend Template + Mansfield 52-Week RS + Synthetic IBD RS (1-99) & SMR Grades
5. CAN SLIM ("C, A, N, S, L, I") + Finviz + "The Code 33" Triple Acceleration + 2Q Deceleration + Forensic Checks
6. Automated 11-Pattern Breakout & Pivot Scanner (VCP, Cup & Handle, Double Bottom, Flat Base, Square Box,
   High Tight Flag, Ascending Base, Darvas Box, 3C Cheat, Triple-Threat) + Stop-Loss Round-Number Offset & R:R Math
7. Post-Breakout & Sell Warning Scanner (Tennis Ball MVP, Climax Top, Material Change in Behavior, 20/50DMA Violations)
8. Module 3.0 Pt 1 Corporate Credit & LBO Solvency Red-Flag Scanner
9. Module 3.0 Pt 2 Exact 19-Metric Stock Bubble Scoring Engine (0-38 Points, P.223)
"""

from __future__ import annotations

import math
import time
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import yfinance as yf

from backend.macro_engine import GICS_SECTORS, build_macro_dashboard
from backend.search_resolver import resolve_symbol

_STOCK_CACHE: Dict[str, Tuple[float, Dict[str, Any]]] = {}
STOCK_TTL_SECONDS = 300  # 5 minutes per symbol

SECTOR_TO_ETF = {
    "Technology": "XLK",
    "Financial Services": "XLF",
    "Financial": "XLF",
    "Consumer Cyclical": "XLY",
    "Industrials": "XLI",
    "Basic Materials": "XLB",
    "Energy": "XLE",
    "Consumer Defensive": "XLP",
    "Healthcare": "XLV",
    "Utilities": "XLU",
    "Real Estate": "XLRE",
    "Communication Services": "XLC",
}


def _sf(val: Any, default: Optional[float] = None) -> Optional[float]:
    try:
        if val is None:
            return default
        f = float(val)
        if math.isnan(f) or math.isinf(f):
            return default
        return f
    except Exception:
        return default


def _round_stop_offset(raw_stop: float, currency: str = "USD") -> float:
    """Apply Weinstein Round & Half-Number Stop Offset Rule (3.1 P.270-P.271).
    Places sell-stops slightly beneath whole ($X.00) or half ($X.50) numbers where buy orders cluster.
    """
    if raw_stop <= 0:
        return 0.01
    if raw_stop < 5:
        return round(raw_stop * 0.99, 3)
    frac = raw_stop - math.floor(raw_stop)
    base = float(math.floor(raw_stop))
    if frac < 0.15:
        # Very close to whole number X.00 -> place at (X - 1) + 0.88
        return round(base - 0.12, 2)
    if 0.48 <= frac <= 0.62:
        # Just above half number X.50 -> tuck beneath X.50 at X.38
        return round(base + 0.38, 2)
    return round(raw_stop, 2)


def _detect_market_and_benchmark(symbol: str) -> Dict[str, str]:
    s = symbol.upper()
    if s.endswith(".HK"):
        return {"market": "HK", "market_zh": "港股 (HKEX)", "benchmark": "^HSI", "benchmark_name": "恒生指數 (HSI)", "liquidity_model": "CHINA_11PT"}
    if s.endswith(".SS") or s.endswith(".SZ"):
        return {"market": "CN", "market_zh": "A股 (滬深)", "benchmark": "000300.SS", "benchmark_name": "滬深300 (CSI 300)", "liquidity_model": "CHINA_11PT"}
    if s.endswith(".TW") or s.endswith(".TWO"):
        return {"market": "TW", "market_zh": "台股 (TWSE)", "benchmark": "^TWII", "benchmark_name": "台灣加權指數 (TAIEX)", "liquidity_model": "US_7PT"}
    if s.endswith(".T"):
        return {"market": "JP", "market_zh": "日股 (TSE)", "benchmark": "^N225", "benchmark_name": "日經225 (Nikkei)", "liquidity_model": "US_7PT"}
    if s.endswith(".L"):
        return {"market": "UK", "market_zh": "英股 (LSE)", "benchmark": "SPY", "benchmark_name": "S&P 500 (SPY)", "liquidity_model": "US_7PT"}
    return {"market": "US", "market_zh": "美股 (US)", "benchmark": "SPY", "benchmark_name": "S&P 500 (SPY)", "liquidity_model": "US_7PT"}


def _get_stmt_row(df: Optional[pd.DataFrame], candidates: List[str]) -> pd.Series:
    if df is None or df.empty:
        return pd.Series(dtype=float)
    idx_map = {str(k).strip().lower(): k for k in df.index}
    for c in candidates:
        key = idx_map.get(c.lower())
        if key is not None:
            s = pd.to_numeric(df.loc[key], errors="coerce").dropna()
            if not s.empty:
                return s.sort_index()
    return pd.Series(dtype=float)


def _compute_market_direction_m(bench_df: pd.DataFrame, bench_symbol: str, bench_div_yield_pct: Optional[float]) -> Dict[str, Any]:
    """CAN SLIM 'M' (3.1 P.59-71) + Weinstein Index 30W SMA & P/D Gas & Spark (3.1 P.337-342)."""
    if bench_df is None or bench_df.empty or len(bench_df) < 35:
        return {"state": "UNKNOWN", "state_zh": "資料不足", "dist_days_25d": 0, "stalling_days_25d": 0, "above_30w_sma": None}

    recent = bench_df.tail(26).copy()
    recent["ret"] = recent["Close"].pct_change()
    recent["vol_up"] = recent["Volume"] > recent["Volume"].shift(1)
    rng = (recent["High"] - recent["Low"]).replace(0, np.nan)
    recent["close_pos"] = (recent["Close"] - recent["Low"]) / rng

    last25 = recent.iloc[1:]
    has_vol = bool((last25["Volume"] > 0).sum() >= 15)
    dist_days = 0
    stall_days = 0
    if has_vol:
        dist_mask = (last25["ret"] < -0.002) & last25["vol_up"]
        stall_mask = (last25["ret"] >= 0.0) & (last25["ret"] < 0.002) & last25["vol_up"] & (last25["close_pos"] < 0.5)
        dist_days = int(dist_mask.sum())
        stall_days = int(stall_mask.sum())

    total_dist = dist_days + stall_days
    close_now = float(bench_df["Close"].iloc[-1])
    sma150 = float(bench_df["Close"].tail(150).mean()) if len(bench_df) >= 150 else float(bench_df["Close"].mean())
    sma150_prev = float(bench_df["Close"].iloc[-170:-20].mean()) if len(bench_df) >= 170 else sma150
    above_30w = close_now >= sma150
    rising_30w = sma150 >= sma150_prev * 0.998

    # Follow-Through Day (FTD) check in last 20 sessions
    ftd_recent = False
    if has_vol:
        ftd_bars = last25[(last25["ret"] >= 0.015) & last25["vol_up"]]
        ftd_recent = not ftd_bars.empty

    if not above_30w and not rising_30w:
        state = "MARKET_IN_CORRECTION"
        state_zh = "空頭/修正期 (跌破 30週均線 — 暫停新買入)"
    elif total_dist >= 5:
        state = "UPTREND_UNDER_PRESSURE"
        state_zh = f"上升趨勢受壓 (近25日有 {total_dist} 個出貨/滯漲日 >= 5)"
    elif total_dist == 4:
        state = "CAUTION_UPTREND"
        state_zh = f"多頭警戒 (近25日累積 {total_dist} 個出貨日，留意減碼)"
    else:
        state = "CONFIRMED_UPTREND"
        state_zh = "確認多頭趨勢 (指數站上 30週線且出貨日受控)"

    # Index Price/Dividend Ratio (P.339-340 Gas & Spark)
    pd_ratio = None
    pd_zone = "N/A"
    if bench_div_yield_pct and bench_div_yield_pct > 0.05:
        pd_ratio = round(100.0 / bench_div_yield_pct, 1)
        if pd_ratio <= 17.0:
            pd_zone = "14-17 極度低估安全區 (Bargain Zone)"
        elif pd_ratio < 26.0:
            pd_zone = "17-26 合理估值區 (Fair Value)"
        elif pd_ratio < 30.0:
            pd_zone = "26-30 高估值警戒區 (High Risk)"
        else:
            pd_zone = f">=30 歷史高估區 (P/D={pd_ratio} — 依 Gas & Spark 法則：未跌破30週線前仍順勢操作)"

    return {
        "benchmark": bench_symbol,
        "close": round(close_now, 2),
        "sma_30w_150d": round(sma150, 2),
        "above_30w_sma": above_30w,
        "rising_30w_sma": rising_30w,
        "dist_days_25d": dist_days,
        "stalling_days_25d": stall_days,
        "total_distribution_count": total_dist,
        "has_volume_data": has_vol,
        "recent_ftd_detected": ftd_recent,
        "state": state,
        "state_zh": state_zh,
        "index_pd_ratio": pd_ratio,
        "index_pd_zone": pd_zone,
    }


def _scan_patterns_and_pivots(daily: pd.DataFrame, weekly: pd.DataFrame, stage_num: int) -> Dict[str, Any]:
    """Scan daily & weekly OHLCV for Module 3.1's 11 technical patterns, VCP footprint, Darvas Box, and Swing Target."""
    closes = daily["Close"]
    highs = daily["High"]
    lows = daily["Low"]
    vols = daily["Volume"]

    curr = float(closes.iloc[-1])
    vol50 = float(vols.tail(50).mean()) if len(vols) >= 20 else float(vols.mean() or 1.0)
    vol_today = float(vols.iloc[-1]) if len(vols) else 0.0
    vol_ratio_50d = round(vol_today / vol50, 2) if vol50 > 0 else 1.0
    min_vol_5d_ratio = round(float(vols.tail(5).min()) / vol50, 2) if vol50 > 0 and len(vols) >= 5 else 1.0

    # Weekly volume ratio vs prior 4 weeks
    wk_vols = weekly["Volume"]
    wk_vol_4w = float(wk_vols.iloc[-5:-1].mean()) if len(wk_vols) >= 6 else float(wk_vols.mean() or 1.0)
    wk_vol_ratio = round(float(wk_vols.iloc[-1]) / wk_vol_4w, 2) if wk_vol_4w > 0 and len(wk_vols) else 1.0

    detected_patterns: List[Dict[str, Any]] = []

    # Look at recent 65-day (~13W) and 130-day (~26W) windows
    w130 = daily.tail(min(130, len(daily)))
    base_high_26w = float(w130["High"].max())
    base_low_26w = float(w130["Low"].min())
    base_depth_26w = round((1.0 - base_low_26w / base_high_26w) * 100.0, 1) if base_high_26w > 0 else 0.0

    # 1. VCP (Volatility Contraction Pattern — 3.1 P.163-177)
    # Measure progressive range contractions across 3 segments of last 60 trading days (20d -> 20d -> last 10d)
    vcp_detected = False
    vcp_footprint = None
    if len(daily) >= 60:
        seg1 = daily.iloc[-60:-35]
        seg2 = daily.iloc[-35:-12]
        seg3 = daily.iloc[-12:]
        d1 = (float(seg1["High"].max()) - float(seg1["Low"].min())) / max(float(seg1["High"].max()), 1e-6) * 100.0
        d2 = (float(seg2["High"].max()) - float(seg2["Low"].min())) / max(float(seg2["High"].max()), 1e-6) * 100.0
        d3 = (float(seg3["High"].max()) - float(seg3["Low"].min())) / max(float(seg3["High"].max()), 1e-6) * 100.0
        vcp_footprint = f"12W {d1:.0f}/{d2:.0f}/{d3:.0f} 3T"
        if d1 >= 10.0 and d1 <= 42.0 and d2 < d1 * 0.82 and d3 < d2 * 0.85 and d3 <= 9.5:
            vcp_detected = True
            vcp_piv = round(float(daily.tail(35)["High"].max()), 2)
            detected_patterns.append({
                "name": f"VCP 波動收縮型態 ({vcp_footprint})",
                "pivot": vcp_piv,
                "stop_ref": round(float(seg3["Low"].min()), 2),
                "quality": "A+" if (min_vol_5d_ratio <= 0.65 and stage_num == 2) else "A",
                "desc": f"振幅由 {d1:.1f}% → {d2:.1f}% → {d3:.1f}% 逐級收斂，近5日最低量為50日均量 {min_vol_5d_ratio:.2f}x（教材 3.1 P.164-177）",
            })

    # 2. High Tight Flag / PowerPlay (3.1 P.140-148: +100% surge in 4-8w, then 12-30d tight <=25% flag)
    if len(daily) >= 65:
        window_prior = daily.iloc[-65:-15]
        low_prior = float(window_prior["Low"].min())
        high_prior = float(daily.iloc[-35:]["High"].max())
        flag_win = daily.tail(18)
        flag_depth = (1.0 - float(flag_win["Low"].min()) / max(high_prior, 1e-6)) * 100.0
        if low_prior > 0 and (high_prior / low_prior - 1.0) >= 0.95 and 5.0 <= flag_depth <= 25.0:
            detected_patterns.append({
                "name": "High Tight Flag 高緊旗形 / PowerPlay",
                "pivot": round(high_prior, 2),
                "stop_ref": round(float(flag_win["Low"].min()), 2),
                "quality": "A+",
                "desc": f"短期飆升 {(high_prior/low_prior-1)*100:.0f}% 後橫向緊密整理（回撤僅 {flag_depth:.1f}% <= 25%），屬教材允許豁免當期獲利門檻之爆發型態（P.141）",
            })

    # 3. Flat Base / Square Box (3.1 P.132-139: 5-12w tight range <= 15% depth in Stage 2)
    if len(daily) >= 30:
        fb = daily.tail(30)
        fb_hi = float(fb["High"].max())
        fb_lo = float(fb["Low"].min())
        fb_depth = (1.0 - fb_lo / max(fb_hi, 1e-6)) * 100.0
        if 4.5 <= fb_depth <= 15.0 and stage_num == 2:
            detected_patterns.append({
                "name": "Flat Base / Square Box 平底箱型整理",
                "pivot": round(fb_hi, 2),
                "stop_ref": round(fb_lo, 2),
                "quality": "A",
                "desc": f"近6週箱型震盪深度僅 {fb_depth:.1f}% (符合 <=15% 規範)，籌碼鎖定良好（教材 3.1 P.133-139）",
            })

    # 4. Cup and Handle (3.1 P.107-120: 7-40w rounded cup 12%-35% deep, upper-half non-wedging handle <=12%)
    if len(daily) >= 55:
        cup_win = daily.tail(min(110, len(daily)))
        left_part = cup_win.iloc[: max(15, len(cup_win) // 3)]
        left_hi = float(left_part["High"].max())
        cup_lo = float(cup_win["Low"].min())
        cup_depth = (1.0 - cup_lo / max(left_hi, 1e-6)) * 100.0
        handle = cup_win.tail(12)
        h_hi = float(handle["High"].max())
        h_lo = float(handle["Low"].min())
        h_depth = (1.0 - h_lo / max(h_hi, 1e-6)) * 100.0
        mid_cup = cup_lo + 0.5 * (left_hi - cup_lo)
        sma50_now = float(closes.tail(50).mean())
        # Wedging handle check: slope of handle daily lows > 0 while below left high
        lows_arr = handle["Low"].values.astype(float)
        low_slope = float(np.polyfit(np.arange(len(lows_arr)), lows_arr, 1)[0]) if len(lows_arr) >= 5 else 0.0
        wedging = low_slope > (curr * 0.003)
        if 12.0 <= cup_depth <= 38.0 and h_lo >= mid_cup and h_lo >= sma50_now * 0.98 and 3.0 <= h_depth <= 13.5 and h_hi <= left_hi * 1.03:
            detected_patterns.append({
                "name": "Cup & Handle 盃柄型態" + (" (注意楔形柄部警訊)" if wedging else ""),
                "pivot": round(h_hi, 2),
                "stop_ref": round(h_lo, 2),
                "quality": "B (Wedging Handle)" if wedging else "A",
                "desc": f"盃深 {cup_depth:.1f}%，柄部位置處於上半部且回撤 {h_depth:.1f}%" + ("；惟柄部低點上傾屬 Wedging 瑕疵（P.316）" if wedging else "，符合標準盃柄買點（P.108）"),
            })

    # 5. Double Bottom "W" (3.1 P.123-131: 2nd low D matches or undercuts 1st low B, pivot = middle peak C)
    if len(daily) >= 50:
        db = daily.tail(90)
        n = len(db)
        first_leg = db.iloc[int(n * 0.15): int(n * 0.48)]
        mid_peak_seg = db.iloc[int(n * 0.35): int(n * 0.72)]
        second_leg = db.iloc[int(n * 0.60): int(n * 0.92)]
        if not first_leg.empty and not mid_peak_seg.empty and not second_leg.empty:
            b_low = float(first_leg["Low"].min())
            c_peak = float(mid_peak_seg["High"].max())
            d_low = float(second_leg["Low"].min())
            a_high = float(db.iloc[: int(n * 0.25)]["High"].max())
            w_depth = (1.0 - min(b_low, d_low) / max(a_high, 1e-6)) * 100.0
            if 12.0 <= w_depth <= 40.0 and d_low <= b_low * 1.015 and c_peak < a_high and c_peak > d_low * 1.06 and curr >= d_low * 1.04:
                detected_patterns.append({
                    "name": "Double Bottom 雙底 (W底洗盤型態)",
                    "pivot": round(c_peak, 2),
                    "stop_ref": round(max(d_low, c_peak * 0.92), 2),
                    "quality": "A",
                    "desc": f"第二隻腳 (${d_low:.2f}) 跌破/測試第一隻腳 (${b_low:.2f}) 完成洗盤 (Shakeout)，樞紐買點為中峰 C (${c_peak:.2f})（教材 P.124）",
                })

    # 6. Darvas Box State Machine (3.1 P.178-185)
    box_win = daily.tail(35)
    darvas_ceiling = round(float(box_win["High"].max()), 2)
    darvas_floor = round(float(box_win.tail(20)["Low"].min()), 2)
    darvas_box = {
        "ceiling": darvas_ceiling,
        "floor": darvas_floor,
        "buy_stop": round(darvas_ceiling * 1.002, 2),
        "trailing_stop": _round_stop_offset(darvas_floor),
        "box_height_pct": round((darvas_ceiling - darvas_floor) / max(darvas_ceiling, 1e-6) * 100.0, 1),
    }

    # Choose Primary Pivot & Structural Stop
    if detected_patterns:
        primary = detected_patterns[0]
        pivot = primary["pivot"]
        raw_struct_stop = primary["stop_ref"]
        primary_pattern_name = primary["name"]
    else:
        # Default Stage / Darvas resistance pivot (20-day / 10-week high)
        pivot = darvas_ceiling
        raw_struct_stop = darvas_floor
        primary_pattern_name = "Darvas Box / 區間突破樞紐" if stage_num == 2 else "尚無標準第二階段突破型態 (觀察區間頂部)"

    # Weinstein Upside Swing Rule Target (3.1 P.277: Target C = A + (A - B) = 2A - B)
    # Anchor A to the active base resistance pivot, and B to the swing low of the active 35-day base (capped at 35% depth)
    swing_win = daily.tail(min(45, len(daily)))
    swing_A = float(max(pivot, float(swing_win["High"].max())))
    raw_swing_B = float(swing_win["Low"].min())
    swing_B = float(max(raw_swing_B, swing_A * 0.68))
    if swing_A <= swing_B * 1.03:
        swing_B = round(swing_A * 0.88, 2)
    swing_target = round(2.0 * swing_A - swing_B, 2)
    oneil_target_20 = round(pivot * 1.20, 2)
    oneil_target_25 = round(pivot * 1.25, 2)
    effective_target = max(swing_target, oneil_target_20)

    # Stop-loss calculations (Round-number offset + O'Neil -8% trader cap + Weinstein -15% investor cap)
    entry_ref = curr if (pivot * 0.98 <= curr <= pivot * 1.05) else pivot
    struct_stop = _round_stop_offset(raw_struct_stop)
    oneil_8pct_stop = _round_stop_offset(entry_ref * 0.92)
    # Trader uses tighter of structural stop and -8% hard cap (if structural stop is >8% below entry, cap at -8% and flag)
    struct_risk_pct = round((1.0 - struct_stop / max(entry_ref, 1e-6)) * 100.0, 2)
    recommended_stop = struct_stop if (1.5 <= struct_risk_pct <= 8.0) else oneil_8pct_stop
    rec_risk_pct = round((1.0 - recommended_stop / max(entry_ref, 1e-6)) * 100.0, 2)
    reward_pct = round((effective_target / max(entry_ref, 1e-6) - 1.0) * 100.0, 2)
    rr_ratio = round(reward_pct / max(rec_risk_pct, 0.5), 2)

    dist_from_pivot_pct = round((curr / max(pivot, 1e-6) - 1.0) * 100.0, 2)
    if 0.0 <= dist_from_pivot_pct <= 5.0:
        buy_zone_status = "IN_BUY_ZONE (處於樞紐 +0%~+5% 標準買入區)"
    elif dist_from_pivot_pct > 5.0:
        buy_zone_status = f"EXTENDED (+{dist_from_pivot_pct:.1f}% > +5% 追高上限 — 嚴禁追價，等待拉回或新箱型)"
    elif -3.0 <= dist_from_pivot_pct < 0.0:
        buy_zone_status = f"APPROACHING_PIVOT (距突破點僅 {abs(dist_from_pivot_pct):.1f}% — 列入 Buy Alert)"
    else:
        buy_zone_status = f"BELOW_PIVOT (低於樞紐 {abs(dist_from_pivot_pct):.1f}% — 耐心等待突破確認)"

    risk_amt = max(entry_ref - recommended_stop, 0.01)
    freeroll_2r = round(entry_ref + 2.0 * risk_amt, 2)
    breakeven_3r = round(entry_ref + 3.0 * risk_amt, 2)

    return {
        "primary_pattern": primary_pattern_name,
        "vcp_detected": vcp_detected,
        "vcp_footprint": vcp_footprint,
        "patterns": detected_patterns,
        "darvas_box": darvas_box,
        "base_depth_26w_pct": base_depth_26w,
        "vol_ratio_50d": vol_ratio_50d,
        "weekly_vol_ratio_4w": wk_vol_ratio,
        "min_vol_5d_vs_50d": min_vol_5d_ratio,
        "trade_plan": {
            "pivot_buy_point": round(pivot, 2),
            "max_buy_price_5pct": round(pivot * 1.05, 2),
            "current_vs_pivot_pct": dist_from_pivot_pct,
            "buy_zone_status": buy_zone_status,
            "structural_stop": struct_stop,
            "structural_risk_pct": struct_risk_pct,
            "oneil_max_8pct_stop": oneil_8pct_stop,
            "recommended_stop": recommended_stop,
            "recommended_risk_pct": rec_risk_pct,
            "weinstein_15pct_gate_passed": struct_risk_pct <= 15.0,
            "swing_rule_peak_A": round(swing_A, 2),
            "swing_rule_low_B": round(swing_B, 2),
            "swing_rule_target": swing_target,
            "oneil_20_25_target": f"{oneil_target_20} ~ {oneil_target_25}",
            "reward_pct": reward_pct,
            "reward_to_risk": rr_ratio,
            "rr_2to1_passed": rr_ratio >= 2.0,
            "freeroll_2r_price": freeroll_2r,
            "breakeven_3r_price": breakeven_3r,
        },
    }


def _scan_post_breakout_and_exit_warnings(daily: pd.DataFrame, sma20: float, sma50: float, sma200: float, base_count: int) -> Dict[str, Any]:
    """Check Module 3.1 Tennis Ball MVP, Climax Top, Material Change in Behavior & MA Violations."""
    closes = daily["Close"]
    highs = daily["High"]
    lows = daily["Low"]
    vols = daily["Volume"]
    curr = float(closes.iloc[-1])
    vol50 = float(vols.tail(50).mean()) if len(vols) >= 20 else 1.0

    # 1. Tennis Ball MVP (3.1 P.158: >=12 of 15 up days, +20%+ gain, +25%+ volume)
    last15 = daily.tail(16).copy()
    last15["ret"] = last15["Close"].pct_change()
    up_days_15 = int((last15["ret"].iloc[1:] > 0).sum())
    ret_15d = (float(closes.iloc[-1]) / float(closes.iloc[-16]) - 1.0) * 100.0 if len(closes) >= 16 else 0.0
    vol_15d_ratio = (float(vols.tail(15).mean()) / float(vols.iloc[-30:-15].mean())) if len(vols) >= 30 and float(vols.iloc[-30:-15].mean()) > 0 else 1.0
    mvp_triggered = (up_days_15 >= 12 and ret_15d >= 20.0 and vol_15d_ratio >= 1.25)

    # 2. Climax Top Warning (3.1 P.295-314: >70% above 200DMA, or +25-50% in 1-3w at Base >=4, or >=8/10 up days vertical surge)
    dist_200_pct = (curr / sma200 - 1.0) * 100.0 if sma200 > 0 else 0.0
    ret_10d = (curr / float(closes.iloc[-11]) - 1.0) * 100.0 if len(closes) >= 11 else 0.0
    up_days_10 = int((last15["ret"].tail(10) > 0).sum())
    climax_warnings: List[str] = []
    if dist_200_pct >= 70.0:
        climax_warnings.append(f"股價高出 200MA 達 +{dist_200_pct:.1f}% (>=70% 極度乖離高潮警訊，P.310)")
    if ret_10d >= 28.0 and (base_count >= 3 or dist_200_pct >= 45.0):
        climax_warnings.append(f"近10個交易日垂直急升 +{ret_10d:.1f}%（後期噴出 Climax Top 風險，宜逢高分批獲利，P.296/310）")
    if up_days_10 >= 8 and dist_200_pct >= 50.0:
        climax_warnings.append(f"近10日有 {up_days_10} 日收紅且遠離均線（留意竭盡缺口與最大單日振幅，P.310）")

    # 3. "Material Change in Behavior" (3.1 P.57-58: largest 1-day drop in 6M on >=2x 50d volume in last 10 sessions)
    w126 = daily.tail(min(126, len(daily))).copy()
    w126["ret"] = w126["Close"].pct_change() * 100.0
    worst_6m_drop = float(w126["ret"].min()) if len(w126) > 5 else 0.0
    recent10 = w126.tail(10)
    material_change = False
    for _, row in recent10.iterrows():
        r_val = _sf(row.get("ret"), 0.0) or 0.0
        v_val = _sf(row.get("Volume"), 0.0) or 0.0
        if r_val <= -4.0 and r_val <= worst_6m_drop * 0.95 and vol50 > 0 and (v_val / vol50) >= 1.8:
            material_change = True
            break

    # 4. Short-term Violations (Close < 20DMA, Close < 50DMA on high vol, Three Lower Lows on expanding vol)
    violations: List[str] = []
    if curr < sma20:
        violations.append("跌破 20日均線 (突破後若短期失守20MA，勝率下降50%，P.288)")
    if curr < sma50 and len(vols) and vol50 > 0 and (float(vols.iloc[-1]) / vol50) >= 1.25:
        violations.append("放量跌破 50日均線 (嚴重機構派發違規訊號，P.288)")
    if len(lows) >= 4:
        l_vals = lows.tail(4).values.astype(float)
        v_vals = vols.tail(4).values.astype(float)
        if l_vals[1] < l_vals[0] and l_vals[2] < l_vals[1] and l_vals[3] < l_vals[2] and v_vals[3] > v_vals[1]:
            violations.append("連續3日創新低且成交量放大 (Three Lower Lows Violation，P.288)")

    return {
        "tennis_ball_mvp": mvp_triggered,
        "up_days_last_15": up_days_15,
        "ret_15d_pct": round(ret_15d, 2),
        "climax_top_warnings": climax_warnings,
        "material_change_in_behavior": material_change,
        "post_breakout_violations": violations,
    }


def _compute_bubble_19_metrics(
    info: Dict[str, Any],
    daily: pd.DataFrame,
    weekly: pd.DataFrame,
    bench_weekly: pd.DataFrame,
    ann_inc: pd.DataFrame,
    ann_bs: pd.DataFrame,
    ann_cf: pd.DataFrame,
    eps_yoy_pct: Optional[float],
    rev_2y_pct: Optional[float],
    narrative_pts: int = 0,
    retail_flow_pts: int = 0,
) -> Dict[str, Any]:
    """Exact Module 3.0 Part 2 (P.223) 19-Metric Stock Bubble Scoring Engine (0-38 Points)."""
    curr = float(daily["Close"].iloc[-1])
    sma200 = float(daily["Close"].tail(200).mean()) if len(daily) >= 200 else float(daily["Close"].mean())
    dist_200_pct = (curr / sma200 - 1.0) * 100.0 if sma200 > 0 else 0.0

    def _wk_ret(df: pd.DataFrame, wks: int) -> Optional[float]:
        if df is None or df.empty or len(df) <= wks:
            return None
        p0 = float(df["Close"].iloc[-1 - wks])
        p1 = float(df["Close"].iloc[-1])
        return round((p1 / p0 - 1.0) * 100.0, 2) if p0 > 0 else None

    ret_6m = _wk_ret(weekly, 26)
    ret_1y = _wk_ret(weekly, 52)
    ret_2y = _wk_ret(weekly, min(104, len(weekly) - 1)) if len(weekly) > 60 else None
    bench_1y = _wk_ret(bench_weekly, 52)
    bench_2y = _wk_ret(bench_weekly, min(104, len(bench_weekly) - 1)) if len(bench_weekly) > 60 else None

    trail_pe = _sf(info.get("trailingPE"))
    fwd_pe = _sf(info.get("forwardPE"))
    ps_now = _sf(info.get("priceToSalesTrailing12Months"))
    pb_now = _sf(info.get("priceToBook"))
    ev_sales_now = _sf(info.get("enterpriseToRevenue"))
    peg_now = _sf(info.get("pegRatio")) or _sf(info.get("trailingPegRatio"))
    if peg_now is None and trail_pe and eps_yoy_pct and eps_yoy_pct > 5:
        peg_now = round(trail_pe / eps_yoy_pct, 2)

    # Approximate multi-year historical medians from annual financial statements + historical year-end prices
    shares = _sf(info.get("sharesOutstanding"))
    rev_s = _get_stmt_row(ann_inc, ["Total Revenue", "Operating Revenue"])
    ni_s = _get_stmt_row(ann_inc, ["Net Income", "Net Income Common Stockholders"])
    eq_s = _get_stmt_row(ann_bs, ["Stockholders Equity", "Common Stock Equity", "Total Equity Gross Minority Interest"])

    hist_pes, hist_pss, hist_pbs = [], [], []
    if shares and shares > 0 and not weekly.empty:
        for dt, rev_v in rev_s.items():
            try:
                ts = pd.Timestamp(dt).tz_localize(None)
                wk_idx = weekly.index.tz_localize(None) if weekly.index.tz is not None else weekly.index
                sub = weekly.iloc[wk_idx <= ts]
                if sub.empty:
                    continue
                px = float(sub["Close"].iloc[-1])
                mcap = px * shares
                if rev_v and rev_v > 0:
                    hist_pss.append(mcap / float(rev_v))
                if dt in ni_s.index and float(ni_s.loc[dt]) > 0:
                    pe_h = mcap / float(ni_s.loc[dt])
                    if 2.0 < pe_h < 250.0:
                        hist_pes.append(pe_h)
                if dt in eq_s.index and float(eq_s.loc[dt]) > 0:
                    hist_pbs.append(mcap / float(eq_s.loc[dt]))
            except Exception:
                continue

    med_pe = float(np.median(hist_pes)) if len(hist_pes) >= 2 else 22.0
    med_ps = float(np.median(hist_pss)) if len(hist_pss) >= 2 else 4.0
    med_pb = float(np.median(hist_pbs)) if len(hist_pbs) >= 2 else 3.5
    sector_med_fpe = 23.0 if info.get("sector") in ("Technology", "Communication Services", "Consumer Cyclical") else 17.5

    # Leverage & Cash burn metrics
    total_debt = _sf(info.get("totalDebt"), 0.0) or 0.0
    total_cash = _sf(info.get("totalCash"), 0.0) or 0.0
    ebitda = _sf(info.get("ebitda"))
    net_debt_ebitda = round((total_debt - total_cash) / ebitda, 2) if (ebitda and ebitda > 0) else None

    ebit_s = _get_stmt_row(ann_inc, ["EBIT", "Operating Income"])
    int_s = _get_stmt_row(ann_inc, ["Interest Expense", "Interest Expense Non Operating"])
    int_cov = None
    if not ebit_s.empty and not int_s.empty and abs(float(int_s.iloc[-1])) > 0:
        int_cov = round(float(ebit_s.iloc[-1]) / abs(float(int_s.iloc[-1])), 2)

    fcf_s = _get_stmt_row(ann_cf, ["Free Cash Flow"])
    fcf_latest = float(fcf_s.iloc[-1]) if not fcf_s.empty else (_sf(info.get("freeCashflow")) or 0.0)
    runway_months = None
    if fcf_latest < 0 and total_cash > 0:
        runway_months = round(total_cash / (abs(fcf_latest) / 12.0), 1)

    peak_2y = float(weekly.tail(min(104, len(weekly)))["High"].max()) if not weekly.empty else curr
    dd_from_peak = round((1.0 - curr / max(peak_2y, 1e-6)) * 100.0, 2)

    metrics: List[Dict[str, Any]] = []

    def _add(num: int, dim: str, name: str, val_str: str, pts: int, rule: str):
        metrics.append({"num": num, "dimension": dim, "name": name, "value": val_str, "points": pts, "rule": rule})

    # 1. Trailing P/E vs historical median
    r1 = (trail_pe / med_pe) if (trail_pe and med_pe > 0) else None
    _add(1, "估值擴張", "Trailing P/E vs 歷史中位數", f"{r1:.2f}x (PE {trail_pe:.1f})" if r1 else "N/A", 2 if (r1 and r1 >= 2.0) else (1 if (r1 and r1 >= 1.5) else 0), ">=1.5x (1分) / >=2.0x (2分)")

    # 2. Forward P/E vs sector median
    r2 = (fwd_pe / sector_med_fpe) if (fwd_pe and sector_med_fpe > 0) else None
    _add(2, "估值擴張", "Forward P/E vs 板塊中位數", f"{r2:.2f}x (FwdPE {fwd_pe:.1f})" if r2 else "N/A", 2 if (r2 and r2 >= 1.7) else (1 if (r2 and r2 >= 1.3) else 0), ">=1.3x (1分) / >=1.7x (2分)")

    # 3. P/S vs historical median
    r3 = (ps_now / med_ps) if (ps_now and med_ps > 0) else None
    _add(3, "估值擴張", "Price/Sales vs 歷史中位數", f"{r3:.2f}x (P/S {ps_now:.1f})" if r3 else "N/A", 2 if (r3 and r3 >= 2.0) else (1 if (r3 and r3 >= 1.5) else 0), ">=1.5x (1分) / >=2.0x (2分)")

    # 4. P/B vs historical median
    r4 = (pb_now / med_pb) if (pb_now and med_pb > 0) else None
    _add(4, "估值擴張", "Price/Book vs 歷史中位數", f"{r4:.2f}x (P/B {pb_now:.1f})" if r4 else "N/A", 2 if (r4 and r4 >= 2.0) else (1 if (r4 and r4 >= 1.5) else 0), ">=1.5x (1分) / >=2.0x (2分)")

    # 5. EV/Sales vs historical PS proxy
    r5 = (ev_sales_now / med_ps) if (ev_sales_now and med_ps > 0) else None
    _add(5, "估值擴張", "EV/Sales vs 歷史基準", f"{r5:.2f}x (EV/S {ev_sales_now:.1f})" if r5 else "N/A", 2 if (r5 and r5 >= 2.0) else (1 if (r5 and r5 >= 1.5) else 0), ">=1.5x (1分) / >=2.0x (2分)")

    # 6. PEG ratio
    _add(6, "估值擴張", "PEG 本益成長比", f"{peg_now:.2f}" if peg_now is not None else "N/A", 2 if (peg_now and peg_now >= 3.0) else (1 if (peg_now and peg_now >= 2.0) else 0), ">=2.0 (1分) / >=3.0 (2分)")

    # 7. 1Y Price gain minus 1Y EPS growth
    disc1 = round(ret_1y - (eps_yoy_pct or 0.0), 1) if ret_1y is not None else None
    _add(7, "基本面脫節", "1Y 股價漲幅減 1Y EPS 增速", f"{disc1:+.1f} pts" if disc1 is not None else "N/A", 2 if (disc1 and disc1 >= 100) else (1 if (disc1 and disc1 >= 50) else 0), ">=50 pts (1分) / >=100 pts (2分)")

    # 8. 2Y Price gain minus 2Y Revenue growth
    disc2 = round(ret_2y - (rev_2y_pct or 0.0), 1) if ret_2y is not None else None
    _add(8, "基本面脫節", "2Y 股價漲幅減 2Y 營收增速", f"{disc2:+.1f} pts" if disc2 is not None else "N/A", 2 if (disc2 and disc2 >= 150) else (1 if (disc2 and disc2 >= 75) else 0), ">=75 pts (1分) / >=150 pts (2分)")

    # 9. 1Y excess return vs benchmark
    ex1 = round(ret_1y - (bench_1y or 0.0), 1) if ret_1y is not None else None
    _add(9, "相對漲幅過熱", "1Y 超額回報 (vs 大盤)", f"{ex1:+.1f} pts" if ex1 is not None else "N/A", 2 if (ex1 and ex1 >= 200) else (1 if (ex1 and ex1 >= 100) else 0), ">=100 pts (1分) / >=200 pts (2分)")

    # 10. 2Y excess return vs benchmark
    ex2 = round(ret_2y - (bench_2y or 0.0), 1) if ret_2y is not None else None
    _add(10, "相對漲幅過熱", "2Y 超額回報 (vs 大盤)", f"{ex2:+.1f} pts" if ex2 is not None else "N/A", 2 if (ex2 and ex2 >= 250) else (1 if (ex2 and ex2 >= 150) else 0), ">=150 pts (1分) / >=250 pts (2分)")

    # 11. 2Y return multiple vs benchmark
    mult2 = round(ret_2y / bench_2y, 2) if (ret_2y and bench_2y and bench_2y > 5.0) else None
    _add(11, "相對漲幅過熱", "2Y 大盤漲幅倍數", f"{mult2:.2f}x" if mult2 is not None else "N/A", 2 if (mult2 and mult2 >= 5.0) else (1 if (mult2 and mult2 >= 3.0) else 0), ">=3.0x (1分) / >=5.0x (2分)")

    # 12. 6M annualized return
    ann6m = round(((1.0 + ret_6m / 100.0) ** 2 - 1.0) * 100.0, 1) if (ret_6m is not None and ret_6m > -95) else None
    _add(12, "動能加速度", "6個月年化報酬率", f"{ann6m:+.1f}%" if ann6m is not None else "N/A", 2 if (ann6m and ann6m >= 150) else (1 if (ann6m and ann6m >= 80) else 0), ">=80% (1分) / >=150% (2分)")

    # 13. Distance above 200DMA
    _add(13, "動能加速度", "高於 200MA 乖離率", f"{dist_200_pct:+.1f}%", 2 if dist_200_pct >= 40 else (1 if dist_200_pct >= 25 else 0), ">=25% (1分) / >=40% (2分)")

    # 14. Net Debt / EBITDA
    _add(14, "槓桿脆弱度", "淨負債 / EBITDA", f"{net_debt_ebitda:.2f}x" if net_debt_ebitda is not None else "淨現金/無虞", 2 if (net_debt_ebitda and net_debt_ebitda >= 5.0) else (1 if (net_debt_ebitda and net_debt_ebitda >= 3.0) else 0), ">=3.0x (1分) / >=5.0x (2分)")

    # 15. Interest coverage
    _add(15, "槓桿脆弱度", "利息保障倍數 (EBIT/Int)", f"{int_cov:.1f}x" if int_cov is not None else "無顯著利息壓力", 2 if (int_cov is not None and int_cov <= 2.0) else (1 if (int_cov is not None and int_cov <= 4.0) else 0), "<=4.0x (1分) / <=2.0x (2分)")

    # 16. Cash burn runway
    _add(16, "燒錢稀釋風險", "現金流跑道 (Cash Runway)", f"{runway_months:.1f} 個月" if runway_months is not None else "FCF 正向自給自足", 2 if (runway_months is not None and runway_months < 12) else (1 if (runway_months is not None and runway_months < 24) else 0), "<24個月 (1分) / <12個月 (2分)")

    # 17. Narrative dominance
    _add(17, "敘事與情緒", "敘事主導度 (可於介面微調)", f"{narrative_pts} 分", int(np.clip(narrative_pts, 0, 2)), "故事主導 (1分) /『這次不一樣』(2分)")

    # 18. Retail / options frenzy
    _add(18, "籌碼擁擠度", "散戶與期權狂熱度 (可於介面微調)", f"{retail_flow_pts} 分", int(np.clip(retail_flow_pts, 0, 2)), "主題擁擠 (1分) / 期權狂熱 (2分)")

    # 19. Drawdown after break
    _add(19, "泡沫破裂確認", "自2年高點回撤幅度", f"-{dd_from_peak:.1f}%", 2 if dd_from_peak >= 35 else (1 if dd_from_peak >= 20 else 0), ">=20% (1分) / >=35% (2分，確認退潮)")

    total_pts = sum(m["points"] for m in metrics)
    if total_pts >= 25:
        band = "25+ EXTREME BUBBLE (極度泡沫高危區)"
        level = "extreme"
        stage_5 = "Panic / Unwind (破裂退潮期)" if dd_from_peak >= 25 else "Euphoria / Profit-Taking (狂熱見頂期)"
    elif total_pts >= 17:
        band = "17-24 HIGH BUBBLE (高度泡沫警戒區)"
        level = "high"
        stage_5 = "Profit-Taking (獲利了結分化期)" if dd_from_peak >= 15 else "Euphoria (泡沫加速狂熱期)"
    elif total_pts >= 9:
        band = "9-16 WATCH / ELEVATED (估值偏熱觀察區)"
        level = "elevated"
        stage_5 = "Boom (主升擴張期)"
    else:
        band = "0-8 LOW / NORMAL (正常健康估值區)"
        level = "normal"
        stage_5 = "Displacement / Value (基本面驅動期)"

    return {
        "score": total_pts,
        "max_score": 38,
        "band": band,
        "level": level,
        "lifecycle_stage": stage_5,
        "metrics": metrics,
    }


def analyze_stock(
    query: str,
    narrative_pts: int = 0,
    retail_flow_pts: int = 0,
) -> Dict[str, Any]:
    """Run the complete 5-Module #Born2BeatLife analysis on ANY stock ticker."""
    symbol = resolve_symbol(query)
    cache_key = f"{symbol}:{narrative_pts}:{retail_flow_pts}"
    now = time.time()
    if cache_key in _STOCK_CACHE and (now - _STOCK_CACHE[cache_key][0] < STOCK_TTL_SECONDS):
        return _STOCK_CACHE[cache_key][1]

    mkt_ctx = _detect_market_and_benchmark(symbol)
    bench_sym = mkt_ctx["benchmark"]

    tk = yf.Ticker(symbol)
    daily = tk.history(period="2y", interval="1d", auto_adjust=True)
    if daily is not None and not daily.empty:
        daily = daily.dropna(subset=["Open", "High", "Low", "Close"])
    if daily is None or daily.empty:
        raise ValueError(f"找不到股票代號「{query}」(解析為 {symbol}) 的市場數據，請確認代號是否正確（例如 AAPL, NVDA, 0700.HK, 2330.TW）。")

    weekly = tk.history(period="10y", interval="1wk", auto_adjust=True)
    if weekly is not None and not weekly.empty:
        weekly = weekly.dropna(subset=["Open", "High", "Low", "Close"])
    if weekly is None or weekly.empty:
        weekly = daily.resample("W").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last", "Volume": "sum"}).dropna()

    bench_tk = yf.Ticker(bench_sym)
    bench_daily = bench_tk.history(period="2y", interval="1d", auto_adjust=True)
    if bench_daily is not None and not bench_daily.empty:
        bench_daily = bench_daily.dropna(subset=["Open", "High", "Low", "Close"])
    bench_weekly = bench_tk.history(period="10y", interval="1wk", auto_adjust=True)
    if bench_weekly is not None and not bench_weekly.empty:
        bench_weekly = bench_weekly.dropna(subset=["Open", "High", "Low", "Close"])

    try:
        info = tk.info or {}
    except Exception:
        info = {}

    try:
        q_inc = tk.quarterly_income_stmt
        q_bs = tk.quarterly_balance_sheet
        ann_inc = tk.income_stmt
        ann_bs = tk.balance_sheet
        ann_cf = tk.cashflow
    except Exception:
        q_inc = q_bs = ann_inc = ann_bs = ann_cf = pd.DataFrame()

    curr_price = round(float(daily["Close"].iloc[-1]), 3)
    prev_close = float(daily["Close"].iloc[-2]) if len(daily) >= 2 else curr_price
    day_chg_pct = round((curr_price / prev_close - 1.0) * 100.0, 2) if prev_close > 0 else 0.0
    currency = info.get("currency") or ("HKD" if symbol.endswith(".HK") else ("TWD" if ".TW" in symbol else "USD"))

    # Moving averages
    closes = daily["Close"]
    sma20 = float(closes.tail(20).mean())
    sma50 = float(closes.tail(50).mean()) if len(closes) >= 50 else float(closes.mean())
    sma150 = float(closes.tail(150).mean()) if len(closes) >= 150 else float(closes.mean())
    sma200 = float(closes.tail(200).mean()) if len(closes) >= 200 else float(closes.mean())
    sma200_1m_ago = float(closes.iloc[-221:-21].mean()) if len(closes) >= 221 else sma200
    sma200_4m_ago = float(closes.iloc[-284:-84].mean()) if len(closes) >= 284 else sma200_1m_ago
    sma200_rising_1m = sma200 > sma200_1m_ago
    sma200_rising_4m = sma200 > sma200_4m_ago

    wk_closes = weekly["Close"]
    sma30w = float(wk_closes.tail(30).mean()) if len(wk_closes) >= 30 else sma150
    sma30w_prev = float(wk_closes.iloc[-35:-5].mean()) if len(wk_closes) >= 35 else sma30w
    sma30w_slope_pct = round((sma30w / max(sma30w_prev, 1e-6) - 1.0) * 100.0, 2)

    w252 = daily.tail(min(252, len(daily)))
    high_52w = float(w252["High"].max())
    low_52w = float(w252["Low"].min())
    pct_above_52w_low = round((curr_price / max(low_52w, 1e-6) - 1.0) * 100.0, 1)
    pct_from_52w_high = round((curr_price / max(high_52w, 1e-6) - 1.0) * 100.0, 1)

    # =========================================================================
    # Mansfield 52-Week Relative Strength & Synthetic IBD RS Rating (1-99)
    # =========================================================================
    mansfield_series: List[float] = []
    mansfield_now = 0.0
    mansfield_rising = False
    if bench_weekly is not None and not bench_weekly.empty:
        s_wk = wk_closes.copy()
        b_wk = bench_weekly["Close"].copy()
        s_wk.index = s_wk.index.tz_localize(None) if s_wk.index.tz is not None else s_wk.index
        b_wk.index = b_wk.index.tz_localize(None) if b_wk.index.tz is not None else b_wk.index
        # Align by week period
        aligned = pd.concat([s_wk.resample("W").last(), b_wk.resample("W").last()], axis=1).dropna()
        aligned.columns = ["stock", "bench"]
        if len(aligned) >= 20:
            rs_ratio = aligned["stock"] / aligned["bench"]
            win_len = min(52, max(15, len(rs_ratio) - 2))
            rs_ma = rs_ratio.rolling(win_len).mean()
            mans = ((rs_ratio / rs_ma) - 1.0) * 100.0
            mans_clean = mans.dropna()
            if not mans_clean.empty:
                mansfield_now = round(float(mans_clean.iloc[-1]), 2)
                prev_m = float(mans_clean.iloc[-5]) if len(mans_clean) >= 5 else float(mans_clean.iloc[0])
                mansfield_rising = mansfield_now >= prev_m
                mansfield_series = [round(float(v), 2) for v in mans_clean.tail(104).tolist()]

    # Synthetic IBD RS Rating (1-99) based on weighted 3/6/9/12m relative return vs benchmark
    def _d_ret(df: pd.DataFrame, d: int) -> float:
        if df is None or df.empty or len(df) <= d:
            return 0.0
        return (float(df["Close"].iloc[-1]) / max(float(df["Close"].iloc[-1 - d]), 1e-6) - 1.0) * 100.0

    rs_stock_raw = 0.4 * _d_ret(daily, 63) + 0.2 * _d_ret(daily, 126) + 0.2 * _d_ret(daily, 189) + 0.2 * _d_ret(daily, min(250, len(daily) - 1))
    rs_bench_raw = 0.4 * _d_ret(bench_daily, 63) + 0.2 * _d_ret(bench_daily, 126) + 0.2 * _d_ret(bench_daily, 189) + 0.2 * _d_ret(bench_daily, min(250, max(1, len(bench_daily) - 1)))
    rs_alpha = rs_stock_raw - rs_bench_raw
    # Sigmoid mapping centered at 55 when matching index, 80 at +18% weighted alpha, 95 at +55% alpha
    ibd_rs_rating = int(np.clip(round(55.0 + 44.0 * math.tanh(rs_alpha / 32.0)), 1, 99))

    # =========================================================================
    # Weinstein 4-Stage Classifier, Base Counter & Overhead Supply Grade
    # =========================================================================
    if curr_price > sma50 > sma150 > sma200 and sma200_rising_1m:
        stage_num = 2
        stage_label = "Stage 2 上升推進期 (Advancing Phase)"
        stage_action = "多頭主升階段：可於標準突破樞紐或縮量回踩買入/續抱"
    elif curr_price > sma150 and curr_price > sma200 and sma150 >= sma200 * 0.99 and sma200_rising_1m:
        stage_num = 2
        stage_label = "Stage 1 → 2 轉折突破期 (Transition Phase)"
        stage_action = "底部翻多黃金買區：確認成交量放大 (>=2x 週均量) 與 Mansfield RS > 0"
    elif curr_price < sma50 < sma150 < sma200 and not sma200_rising_1m:
        stage_num = 4
        stage_label = "Stage 4 空頭下跌期 (Declining Phase)"
        stage_action = "嚴禁買入、嚴禁攤平！(教材鐵律：即使 P/E 極低亦不可接刀)"
    elif curr_price < sma200 and abs(sma30w_slope_pct) <= 2.5 and pct_from_52w_high <= -25.0:
        stage_num = 1
        stage_label = "Stage 1 底部築底期 (Neglect / Basing Phase)"
        stage_action = "資金效率低（Dead Money），列入觀察名單等待帶量突破 30週均線進入 Stage 2"
    else:
        stage_num = 3
        stage_label = "Stage 3 頭部震盪/減速期 (Topping / Distribution Phase)"
        stage_action = "均線走平纏繞：短線交易者應全數出場，長線投資者至少減碼 50% 並收緊停損"

    # Estimate Stage 2 Base Count over last 2 years
    base_count = 1
    if stage_num in (2, 3) and len(weekly) >= 40:
        wk2y = weekly.tail(min(104, len(weekly)))
        roll_hi = wk2y["High"].expanding().max()
        dd_s = (1.0 - wk2y["Low"] / roll_hi) * 100.0
        # Count distinct multi-week consolidations (6%-32% pullbacks followed by new highs)
        in_base = False
        b_cnt = 0
        for val in dd_s.tolist():
            if not in_base and 7.0 <= val <= 35.0:
                in_base = True
                b_cnt += 1
            elif in_base and val < 2.0:
                in_base = False
        base_count = max(1, min(b_cnt, 6))

    # Overhead Supply Audit (2.5-Year = 130W and 10-Year = 520W, 3.1 P.229-232)
    hi_2_5y = float(weekly.tail(min(130, len(weekly)))["High"].max())
    hi_10y = float(weekly["High"].max())
    below_2_5y_pct = round((1.0 - curr_price / max(hi_2_5y, 1e-6)) * 100.0, 1)
    below_10y_pct = round((1.0 - curr_price / max(hi_10y, 1e-6)) * 100.0, 1)
    if below_2_5y_pct <= 4.0 and below_10y_pct <= 4.0:
        oh_grade = "A+ (萬里無雲 Virgin Territory — 10年新高無套牢賣壓)"
    elif below_2_5y_pct <= 5.0:
        oh_grade = "A (近2.5年無套牢賣壓，僅有 >2年舊壓力已大幅鈍化)"
    elif below_2_5y_pct <= 18.0:
        oh_grade = f"B (上方距2.5年高點有 {below_2_5y_pct:.1f}% 潛在套牢區)"
    else:
        oh_grade = f"C (上方套牢賣壓沉重，距2.5年高點 -{below_2_5y_pct:.1f}%，易限制反彈)"

    # Minervini 8-Point Trend Template (3.1 P.343)
    minervini_checks = [
        {"id": 1, "rule": "股價 > 150MA 且 > 200MA", "passed": bool(curr_price > sma150 and curr_price > sma200), "detail": f"現價 {curr_price:.2f} vs 150MA {sma150:.2f} / 200MA {sma200:.2f}"},
        {"id": 2, "rule": "150MA > 200MA", "passed": bool(sma150 > sma200), "detail": f"{sma150:.2f} vs {sma200:.2f}"},
        {"id": 3, "rule": "200MA 向上揚升 >= 1個月 (理想 4-5個月+)", "passed": bool(sma200_rising_1m), "detail": "已連升 >4個月" if (sma200_rising_1m and sma200_rising_4m) else ("上升滿1個月" if sma200_rising_1m else "200MA 走平或下彎")},
        {"id": 4, "rule": "50MA > 150MA 且 > 200MA", "passed": bool(sma50 > sma150 and sma50 > sma200), "detail": f"50MA {sma50:.2f}"},
        {"id": 5, "rule": "股價 > 50MA", "passed": bool(curr_price > sma50), "detail": f"{curr_price:.2f} vs 50MA {sma50:.2f}"},
        {"id": 6, "rule": "股價高於 52週低點至少 +30%", "passed": bool(pct_above_52w_low >= 30.0), "detail": f"+{pct_above_52w_low:.1f}% (52W低 {low_52w:.2f})"},
        {"id": 7, "rule": "股價距離 52週高點 25% 以內 (理想 10% 內)", "passed": bool(pct_from_52w_high >= -25.0), "detail": f"{pct_from_52w_high:.1f}% (52W高 {high_52w:.2f})"},
        {"id": 8, "rule": "相對強弱評級 RS Rating >= 70 (理想 >= 80)", "passed": bool(ibd_rs_rating >= 70), "detail": f"RS = {ibd_rs_rating} / 99"},
    ]
    minervini_pass_count = sum(1 for c in minervini_checks if c["passed"])

    # =========================================================================
    # CAN SLIM + Finviz + "The Code 33" + Forensic Fundamentals
    # =========================================================================
    q_rev = _get_stmt_row(q_inc, ["Total Revenue", "Operating Revenue"])
    q_ni = _get_stmt_row(q_inc, ["Net Income Common Stockholders", "Diluted NI Availto Com Stockholders", "Net Income", "Net Income From Continuing Operation Net Minority Interest"])
    q_eps = _get_stmt_row(q_inc, ["Diluted EPS", "Basic EPS"])

    ann_rev = _get_stmt_row(ann_inc, ["Total Revenue", "Operating Revenue"])
    ann_ni = _get_stmt_row(ann_inc, ["Net Income Common Stockholders", "Net Income"])
    ann_eps = _get_stmt_row(ann_inc, ["Diluted EPS", "Basic EPS"])
    ann_ocf = _get_stmt_row(ann_cf, ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities"])
    ann_ar = _get_stmt_row(ann_bs, ["Accounts Receivable", "Receivables"])
    ann_shares = _get_stmt_row(ann_bs, ["Ordinary Shares Number", "Share Issued"])

    # Compute quarterly series (YoY if >=5 quarters, else sequential / info fallback)
    q_series_chart: List[Dict[str, Any]] = []
    q_eps_yoy_list: List[float] = []
    q_rev_yoy_list: List[float] = []
    q_npm_list: List[float] = []

    q_source = q_eps if len(q_eps) >= 4 else q_ni
    for i in range(len(q_source)):
        dt_lbl = str(q_source.index[i])[:10]
        val = float(q_source.iloc[i])
        rev_v = float(q_rev.loc[q_source.index[i]]) if (q_source.index[i] in q_rev.index) else None
        ni_v = float(q_ni.loc[q_source.index[i]]) if (q_source.index[i] in q_ni.index) else None
        npm_v = round(ni_v / rev_v * 100.0, 2) if (ni_v is not None and rev_v and rev_v > 0) else None
        if npm_v is not None:
            q_npm_list.append(npm_v)
        eps_yoy = None
        rev_yoy = None
        if i >= 4:
            prev_val = float(q_source.iloc[i - 4])
            if abs(prev_val) > 1e-6:
                eps_yoy = round((val - prev_val) / abs(prev_val) * 100.0, 1)
                q_eps_yoy_list.append(eps_yoy)
            if rev_v is not None and q_source.index[i - 4] in q_rev.index:
                prev_rev = float(q_rev.loc[q_source.index[i - 4]])
                if prev_rev > 0:
                    rev_yoy = round((rev_v - prev_rev) / prev_rev * 100.0, 1)
                    q_rev_yoy_list.append(rev_yoy)
        q_series_chart.append({
            "period": dt_lbl,
            "eps_or_ni": round(val, 3),
            "revenue": round(rev_v, 0) if rev_v is not None else None,
            "npm_pct": npm_v,
            "eps_yoy_pct": eps_yoy,
            "rev_yoy_pct": rev_yoy,
        })

    latest_q_eps_yoy = q_eps_yoy_list[-1] if q_eps_yoy_list else (
        round(_sf(info.get("earningsQuarterlyGrowth"), 0.0) * 100.0, 1) if info.get("earningsQuarterlyGrowth") is not None else None
    )
    latest_q_rev_yoy = q_rev_yoy_list[-1] if q_rev_yoy_list else (
        round(_sf(info.get("revenueGrowth"), 0.0) * 100.0, 1) if info.get("revenueGrowth") is not None else None
    )

    # "The Code 33" Check (3.1 P.264: 3 consecutive periods of EPS + Revenue + Net Margin acceleration)
    eps_accel = len(q_eps_yoy_list) >= 3 and (q_eps_yoy_list[-3] < q_eps_yoy_list[-2] < q_eps_yoy_list[-1])
    rev_accel = len(q_rev_yoy_list) >= 3 and (q_rev_yoy_list[-3] < q_rev_yoy_list[-2] < q_rev_yoy_list[-1])
    npm_accel = len(q_npm_list) >= 3 and (q_npm_list[-3] < q_npm_list[-2] < q_npm_list[-1])
    code_33_passed = bool(eps_accel and rev_accel and npm_accel)

    # Two-Quarter >= 2/3 EPS Deceleration Sell Alert (3.1 P.28, P.33)
    two_q_deceleration = False
    if len(q_eps_yoy_list) >= 3 and q_eps_yoy_list[-3] > 30.0:
        if q_eps_yoy_list[-1] <= q_eps_yoy_list[-3] * 0.333 and q_eps_yoy_list[-1] < q_eps_yoy_list[-2]:
            two_q_deceleration = True

    # 3-Year Annual Growth & CAGR ("A" — 3.1 P.40-43)
    ann_src = ann_eps if len(ann_eps) >= 3 else ann_ni
    eps_3y_cagr = None
    ann_3y_monotonic = False
    if len(ann_src) >= 3:
        v0 = float(ann_src.iloc[0])
        vn = float(ann_src.iloc[-1])
        yrs = max(1, len(ann_src) - 1)
        if v0 > 0 and vn > 0:
            eps_3y_cagr = round(((vn / v0) ** (1.0 / yrs) - 1.0) * 100.0, 1)
        vals = [float(x) for x in ann_src.tail(4).tolist()]
        ann_3y_monotonic = all(vals[i] < vals[i + 1] for i in range(len(vals) - 1))

    rev_2y_pct = None
    if len(ann_rev) >= 3 and float(ann_rev.iloc[-3]) > 0:
        rev_2y_pct = round((float(ann_rev.iloc[-1]) / float(ann_rev.iloc[-3]) - 1.0) * 100.0, 1)

    roe_pct = round((_sf(info.get("returnOnEquity")) or 0.0) * 100.0, 1) if info.get("returnOnEquity") is not None else None
    profit_margin_pct = round((_sf(info.get("profitMargins")) or 0.0) * 100.0, 1) if info.get("profitMargins") is not None else (q_npm_list[-1] if q_npm_list else None)
    de_raw = _sf(info.get("debtToEquity"))
    # yfinance reports debtToEquity as percentage (e.g. 42.5 = 42.5% = 0.425x)
    de_ratio = round(de_raw / 100.0, 2) if de_raw is not None else None

    inst_own_pct = round((_sf(info.get("heldPercentInstitutions")) or 0.0) * 100.0, 1) if info.get("heldPercentInstitutions") is not None else None
    float_shares_m = round((_sf(info.get("floatShares")) or 0.0) / 1e6, 1) if info.get("floatShares") else None
    mcap_b = round((_sf(info.get("marketCap")) or 0.0) / 1e9, 2) if info.get("marketCap") else None

    # Cash Flow Premium (OCF >= 1.20 * Net Income, 3.1 P.40) & AR Forensic Check (3.1 P.34)
    ocf_ni_ratio = None
    if not ann_ocf.empty and not ann_ni.empty and float(ann_ni.iloc[-1]) > 0:
        ocf_ni_ratio = round(float(ann_ocf.iloc[-1]) / float(ann_ni.iloc[-1]), 2)

    ar_red_flag = False
    if len(ann_ar) >= 2 and len(ann_rev) >= 2 and float(ann_ar.iloc[-2]) > 0 and float(ann_rev.iloc[-2]) > 0:
        ar_g = (float(ann_ar.iloc[-1]) / float(ann_ar.iloc[-2]) - 1.0) * 100.0
        rv_g = (float(ann_rev.iloc[-1]) / float(ann_rev.iloc[-2]) - 1.0) * 100.0
        if ar_g > rv_g + 15.0 and ar_g > 15.0:
            ar_red_flag = True

    share_change_yoy_pct = None
    if len(ann_shares) >= 2 and float(ann_shares.iloc[-2]) > 0:
        share_change_yoy_pct = round((float(ann_shares.iloc[-1]) / float(ann_shares.iloc[-2]) - 1.0) * 100.0, 2)

    # Synthetic IBD SMR Rating (A/B/C/D/E from Sales growth, Profit Margin, ROE)
    smr_pts = (
        (2 if (latest_q_rev_yoy or 0) >= 20 else (1 if (latest_q_rev_yoy or 0) >= 8 else 0))
        + (2 if (profit_margin_pct or 0) >= 18 else (1 if (profit_margin_pct or 0) >= 8 else 0))
        + (2 if (roe_pct or 0) >= 20 else (1 if (roe_pct or 0) >= 15 else 0))
    )
    smr_grade = "A" if smr_pts >= 5 else ("B" if smr_pts >= 4 else ("C" if smr_pts >= 2 else "D"))

    # =========================================================================
    # Module 3.0 Pt 1 Corporate Credit & LBO Solvency Red-Flag Scanner (P.78-85)
    # =========================================================================
    ebit_s = _get_stmt_row(ann_inc, ["EBIT", "Operating Income"])
    int_s = _get_stmt_row(ann_inc, ["Interest Expense", "Interest Expense Non Operating"])
    ocf_int_cov = None
    ebit_int_cov = None
    if not int_s.empty and abs(float(int_s.iloc[-1])) > 0:
        int_v = abs(float(int_s.iloc[-1]))
        if not ann_ocf.empty:
            ocf_int_cov = round(float(ann_ocf.iloc[-1]) / int_v, 2)
        if not ebit_s.empty:
            ebit_int_cov = round(float(ebit_s.iloc[-1]) / int_v, 2)

    lease_s = _get_stmt_row(ann_bs, ["Capital Lease Obligations", "Long Term Capital Lease Obligation"])
    ppe_s = _get_stmt_row(ann_bs, ["Net PPE"])
    sale_leaseback_flag = False
    if len(lease_s) >= 2 and len(ppe_s) >= 2 and float(lease_s.iloc[-2]) > 0:
        if float(lease_s.iloc[-1]) > float(lease_s.iloc[-2]) * 1.35 and float(ppe_s.iloc[-1]) < float(ppe_s.iloc[-2]) * 0.92:
            sale_leaseback_flag = True

    total_debt = _sf(info.get("totalDebt"), 0.0) or 0.0
    total_cash = _sf(info.get("totalCash"), 0.0) or 0.0
    ebitda = _sf(info.get("ebitda"))
    net_debt_ebitda = round((total_debt - total_cash) / ebitda, 2) if (ebitda and ebitda > 0) else None
    high_pd_flag = bool((ebit_int_cov is not None and ebit_int_cov < 1.5) or (net_debt_ebitda is not None and net_debt_ebitda > 5.0))

    credit_solvency = {
        "ocf_interest_coverage": ocf_int_cov,
        "ebit_interest_coverage": ebit_int_cov,
        "net_debt_to_ebitda": net_debt_ebitda,
        "sale_leaseback_warning": sale_leaseback_flag,
        "high_default_risk_pd_gt_8pct": high_pd_flag,
        "ar_outpacing_sales_warning": ar_red_flag,
        "status": "danger" if high_pd_flag else ("caution" if (net_debt_ebitda and net_debt_ebitda >= 3.0) else "healthy"),
    }

    # =========================================================================
    # Pattern Scanner, Post-Breakout Warnings & 19-Metric Bubble Engine
    # =========================================================================
    pattern_res = _scan_patterns_and_pivots(daily, weekly, stage_num)
    post_bo = _scan_post_breakout_and_exit_warnings(daily, sma20, sma50, sma200, base_count)
    bubble_res = _compute_bubble_19_metrics(
        info, daily, weekly, bench_weekly, ann_inc, ann_bs, ann_cf,
        latest_q_eps_yoy, rev_2y_pct, narrative_pts=narrative_pts, retail_flow_pts=retail_flow_pts,
    )

    # Stock Archetype Auto-Classifier (9 Course Archetypes, 3.1 P.27-185)
    is_htf = any("High Tight Flag" in p["name"] for p in pattern_res["patterns"])
    trail_pe = _sf(info.get("trailingPE"))
    if stage_num == 4:
        if trail_pe is not None and trail_pe <= 12.0:
            archetype = "低 P/E 價值陷阱 / 第四階段下跌股 (Low-P/E Value Trap — 教材嚴禁買入)"
        else:
            archetype = "第四階段空頭弱勢股 (Stage 4 Laggard — 觀望或空方標的)"
    elif is_htf:
        archetype = "PowerPlay / 高緊旗形動能飆股 (High Tight Flag Exception)"
    elif stage_num == 2 and (latest_q_eps_yoy or 0) >= 25.0 and (roe_pct or 0) >= 15.0 and ibd_rs_rating >= 80:
        archetype = "超級績效成長領袖股 (Superperformance Growth Leader)"
    elif not ann_3y_monotonic and (latest_q_eps_yoy or 0) >= 50.0 and (latest_q_rev_yoy or 0) > 5.0 and stage_num == 2:
        archetype = "基本面困境反轉股 (Turnaround Leader — 營收與獲利加速復甦)"
    elif (mcap_b or 0) >= 100.0 and currency == "USD" and 5.0 <= (eps_3y_cagr or 12.0) <= 18.0:
        archetype = "機構寵兒穩健大型藍籌 (Institutional Favorite Stalwart)"
    elif info.get("sector") in ("Energy", "Basic Materials"):
        archetype = "商品超級週期關聯股 (Commodity Supercycle Equity)"
    elif stage_num == 1:
        archetype = "第一階段築底觀察股 (Stage 1 Neglect / Basing)"
    else:
        archetype = "一般趨勢/產業輪動個股 (Standard Trend / Sector Play)"

    # Macro & Sector Rotation Alignment
    macro = build_macro_dashboard()
    bench_div_pct = (_sf(bench_tk.info.get("dividendYield")) or _sf(bench_tk.info.get("trailingAnnualDividendYield")))
    if bench_div_pct and bench_div_pct < 0.20:
        bench_div_pct = round(bench_div_pct * 100.0, 2)
    market_m = _compute_market_direction_m(bench_daily, bench_sym, bench_div_pct)

    sec_name = info.get("sector") or ""
    mapped_etf = SECTOR_TO_ETF.get(sec_name)
    sector_rank_info = None
    if mapped_etf:
        for idx, row in enumerate(macro["sector_rotation_engine"]["rankings"], start=1):
            if row["etf"] == mapped_etf:
                sector_rank_info = {"rank": idx, "total_sectors": 11, **row}
                break

    # =========================================================================
    # CAN SLIM + Finviz Checklist Table & Composite 0-100 Course Score
    # =========================================================================
    checklist = [
        {
            "code": "M",
            "title": "大盤方向與流動性 (Market & Liquidity)",
            "passed": market_m["state"] in ("CONFIRMED_UPTREND", "CAUTION_UPTREND"),
            "value": f"{market_m['state_zh']} | 流動性 {macro['china_hk_liquidity']['score']}/11" if mkt_ctx["liquidity_model"] == "CHINA_11PT" else f"{market_m['state_zh']} | 美股流動性 {macro['us_liquidity']['score']}/7",
            "rule": "指數站上30週線且近25日出貨日 <5 日（教材 1, 2.1, 3.1 P.59）",
        },
        {
            "code": "C",
            "title": "當季盈餘與營收成長 (Current Quarterly EPS & Sales)",
            "passed": bool((latest_q_eps_yoy or 0) >= 20.0 and (latest_q_rev_yoy or 0) >= 5.0 and not two_q_deceleration),
            "value": f"季EPS YoY: {f'{latest_q_eps_yoy:+.1f}%' if latest_q_eps_yoy is not None else 'N/A'} | 季營收 YoY: {f'{latest_q_rev_yoy:+.1f}%' if latest_q_rev_yoy is not None else 'N/A'}" + (" | ★Code 33 三重加速!" if code_33_passed else ""),
            "rule": "季 EPS >= +20~25% (超級股 >=70%)、季營收 >= +5~25%，且無連兩季減速 >=2/3（3.1 P.28, P.264）",
        },
        {
            "code": "A",
            "title": "年度成長、ROE 與現金流含金量 (Annual Growth & ROE)",
            "passed": bool(((roe_pct or 0) >= 15.0) and ((eps_3y_cagr or 0) >= 15.0 or (latest_q_eps_yoy or 0) >= 50.0)),
            "value": f"ROE: {f'{roe_pct:.1f}%' if roe_pct is not None else 'N/A'} | 3Y CAGR: {f'{eps_3y_cagr:+.1f}%' if eps_3y_cagr is not None else 'N/A'} | OCF/NI: {f'{ocf_ni_ratio:.2f}x' if ocf_ni_ratio is not None else 'N/A'} | SMR: {smr_grade}",
            "rule": "ROE >= 15% (領袖 >=25%)，3年 EPS 穩定成長 >=25%，營業現金流 >= 1.2x 淨利（3.1 P.40-42）",
        },
        {
            "code": "N",
            "title": "新高無套牢賣壓與催化劑 (New Highs & Overhead Supply)",
            "passed": bool(below_2_5y_pct <= 15.0),
            "value": oh_grade,
            "rule": "突破2.5年/10年套牢區（『買高賣更高』大悖論，上方越無壓力越好，3.1 P.46, P.230）",
        },
        {
            "code": "S",
            "title": "籌碼供需、低負債與回購 (Supply, Debt/Eq & Float)",
            "passed": bool((de_ratio is None or de_ratio < 0.50) and not high_pd_flag),
            "value": f"D/E: {f'{de_ratio:.2f}x' if de_ratio is not None else 'N/A'} | 流通股: {f'{float_shares_m:.0f}M' if float_shares_m else 'N/A'} | 股數年變動: {f'{share_change_yoy_pct:+.1f}%' if share_change_yoy_pct is not None else 'N/A'}",
            "rule": "Debt/Equity < 0.5 (<50%)，優先中小型流通盤或積極回購註銷股數，無 PIK/違約風險（3.1 P.48, 3.0 P.81）",
        },
        {
            "code": "L",
            "title": "相對強弱領袖地位 (Mansfield RS & IBD RS)",
            "passed": bool(ibd_rs_rating >= 70 and mansfield_now > 0 and mansfield_rising),
            "value": f"IBD RS: {ibd_rs_rating}/99 | Mansfield RS: {mansfield_now:+.2f} ({'上升' if mansfield_rising else '轉弱'})",
            "rule": "IBD RS >= 80 (淘汰 <70)，且週線 Mansfield RS > 0 並向上揚升（3.1 P.49, P.243）",
        },
        {
            "code": "I",
            "title": "機構贊助與異常派發監控 (Institutional Sponsorship)",
            "passed": bool((inst_own_pct is None or inst_own_pct >= 10.0) and not post_bo["material_change_in_behavior"]),
            "value": f"機構持股: {f'{inst_own_pct:.1f}%' if inst_own_pct is not None else 'N/A'} | 異常大量長黑: {'⚠️觸發!' if post_bo['material_change_in_behavior'] else '正常'}",
            "rule": "機構持股 > 10% 且無 Stage 2 以來最大單日爆量長黑（Material Change in Behavior，3.1 P.56-58）",
        },
        {
            "code": "STAGE",
            "title": "Weinstein 階段 + Minervini 8點趨勢模板",
            "passed": bool(stage_num == 2 and minervini_pass_count >= 7),
            "value": f"{stage_label} (Base #{base_count}) | 趨勢模板 {minervini_pass_count}/8 達標",
            "rule": "必須處於 Stage 2 且符合 Minervini 8點模板；圖表永遠優先於基本面（3.1 P.266, P.343）",
        },
    ]

    # Weighted 0-100 Course Readiness Score
    tech_pts = (minervini_pass_count / 8.0) * 35.0 + (10.0 if (mansfield_now > 0 and mansfield_rising) else 0.0) + (5.0 if below_2_5y_pct <= 8.0 else 0.0)
    fund_pts = (
        (12.0 if (latest_q_eps_yoy or 0) >= 25 else (6.0 if (latest_q_eps_yoy or 0) > 0 else 0.0))
        + (8.0 if (roe_pct or 0) >= 15 else 0.0)
        + (5.0 if (de_ratio is None or de_ratio < 0.5) else 0.0)
        + (5.0 if code_33_passed else (3.0 if (latest_q_rev_yoy or 0) >= 15 else 0.0))
    )
    mkt_pts = (12.0 if market_m["state"] == "CONFIRMED_UPTREND" else (6.0 if market_m["state"] != "MARKET_IN_CORRECTION" else 0.0)) + (
        8.0 if (sector_rank_info and sector_rank_info["rank"] <= 5) else 4.0
    )
    penalty = (25.0 if stage_num == 4 else (10.0 if stage_num == 3 else 0.0)) + (10.0 if post_bo["material_change_in_behavior"] else 0.0) + (8.0 if high_pd_flag else 0.0)
    course_score = int(np.clip(round(tech_pts + fund_pts + mkt_pts - penalty), 0, 100))

    tp = pattern_res["trade_plan"]
    if stage_num == 4 or high_pd_flag:
        master_verdict = {
            "action": "AVOID / SELL (迴避或出清 — 第四階段/信用警示)",
            "level": "bearish",
            "summary": "教材鐵律：股價處於第四階段空頭或財務槓桿危險區，不論估值看似多便宜皆不可買入或攤平。",
        }
    elif post_bo["material_change_in_behavior"] or len(post_bo["climax_top_warnings"]) >= 2 or bubble_res["score"] >= 25:
        master_verdict = {
            "action": "TAKE PROFIT / TIGHTEN STOP (高潮/泡沫警戒 — 分批獲利收緊停損)",
            "level": "caution",
            "summary": "偵測到後期噴出高潮、爆量異常長黑或泡沫評分 >=25，建議依 50MA / Swing Target 鎖定獲利。",
        }
    elif stage_num == 2 and minervini_pass_count >= 7 and mansfield_now > 0 and 0.0 <= tp["current_vs_pivot_pct"] <= 5.0 and market_m["state"] != "MARKET_IN_CORRECTION":
        master_verdict = {
            "action": "BUY IN PIVOT ZONE (符合教材買點 — 樞紐 +5% 內標準進場區)",
            "level": "bullish",
            "summary": f"處於 Stage 2 多頭、趨勢模板 {minervini_pass_count}/8、Mansfield RS > 0，現價位於樞紐 ${tp['pivot_buy_point']} 的 +5% 安全買區內，建議嚴設停損 ${tp['recommended_stop']}。",
        }
    elif stage_num == 2 and minervini_pass_count >= 6 and tp["current_vs_pivot_pct"] > 5.0:
        master_verdict = {
            "action": "HOLD / DO NOT CHASE (強勢領袖惟已超出樞紐 +5% — 續抱勿追高)",
            "level": "neutral",
            "summary": f"個股技術與基本面強勢，但現價高出突破樞紐 +{tp['current_vs_pivot_pct']:.1f}%（超過 O'Neil +5% 追價上限），持倉者可依 50MA/30W 線續抱，空手者等待新箱型或縮量拉回。",
        }
    elif stage_num in (1, 2) and (minervini_pass_count >= 5 or (roe_pct or 0) >= 15.0):
        master_verdict = {
            "action": "WATCHLIST — WAIT FOR PIVOT (列入觀察名單 — 等待帶量突破樞紐)",
            "level": "neutral",
            "summary": f"具備基本面或築底潛力，依教材『基本面選股、技術面進場』原則，設定突破警示於 ${tp['pivot_buy_point']}（需配合 >=1.5x~2x 放量）。",
        }
    else:
        master_verdict = {
            "action": "NEUTRAL / PASS (暫不符超級股條件 — 優先選擇更強勢領袖)",
            "level": "caution",
            "summary": "相對強弱或趨勢結構尚未進入領先群（教材強調只買最強勢產業的前 1~3 名領袖股）。",
        }

    # Prepare compact 180-bar daily chart payload for interactive Canvas rendering
    chart_df = daily.tail(180).copy()
    chart_df["sma20"] = closes.rolling(20).mean().tail(180)
    chart_df["sma50"] = closes.rolling(50).mean().tail(180)
    chart_df["sma150"] = closes.rolling(150).mean().tail(180)
    chart_df["sma200"] = closes.rolling(200).mean().tail(180)

    chart_bars = []
    for dt_idx, r in chart_df.iterrows():
        chart_bars.append({
            "d": str(dt_idx)[:10],
            "o": round(float(r["Open"]), 3),
            "h": round(float(r["High"]), 3),
            "l": round(float(r["Low"]), 3),
            "c": round(float(r["Close"]), 3),
            "v": int(r["Volume"]) if not pd.isna(r["Volume"]) else 0,
            "ma20": round(float(r["sma20"]), 3) if not pd.isna(r["sma20"]) else None,
            "ma50": round(float(r["sma50"]), 3) if not pd.isna(r["sma50"]) else None,
            "ma150": round(float(r["sma150"]), 3) if not pd.isna(r["sma150"]) else None,
            "ma200": round(float(r["sma200"]), 3) if not pd.isna(r["sma200"]) else None,
        })

    result = {
        "updated_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
        "symbol": symbol,
        "name": info.get("longName") or info.get("shortName") or symbol,
        "sector": info.get("sector") or "N/A",
        "industry": info.get("industry") or "N/A",
        "currency": currency,
        "market_context": mkt_ctx,
        "price": {
            "current": curr_price,
            "day_change_pct": day_chg_pct,
            "high_52w": round(high_52w, 3),
            "low_52w": round(low_52w, 3),
            "pct_above_52w_low": pct_above_52w_low,
            "pct_from_52w_high": pct_from_52w_high,
            "market_cap_b": mcap_b,
            "float_shares_m": float_shares_m,
            "trailing_pe": round(trail_pe, 2) if trail_pe else None,
            "forward_pe": round(_sf(info.get("forwardPE")), 2) if _sf(info.get("forwardPE")) else None,
            "dividend_yield_pct": round((_sf(info.get("dividendYield")) or 0.0) * (100.0 if (_sf(info.get("dividendYield")) or 0) < 0.25 else 1.0), 2) if info.get("dividendYield") else None,
        },
        "course_score": course_score,
        "archetype": archetype,
        "master_verdict": master_verdict,
        "market_direction_m": market_m,
        "sector_rotation_alignment": sector_rank_info,
        "stage_and_trend": {
            "stage_num": stage_num,
            "stage_label": stage_label,
            "stage_action": stage_action,
            "base_count": base_count,
            "late_stage_base_warning": base_count >= 4,
            "sma20": round(sma20, 2),
            "sma50": round(sma50, 2),
            "sma150": round(sma150, 2),
            "sma200": round(sma200, 2),
            "sma30w": round(sma30w, 2),
            "sma30w_slope_pct": sma30w_slope_pct,
            "ibd_rs_rating": ibd_rs_rating,
            "mansfield_rs": mansfield_now,
            "mansfield_rising": mansfield_rising,
            "mansfield_weekly_series": mansfield_series,
            "overhead_supply_grade": oh_grade,
            "below_2_5y_high_pct": below_2_5y_pct,
            "below_10y_high_pct": below_10y_pct,
            "minervini_pass_count": minervini_pass_count,
            "minervini_checks": minervini_checks,
        },
        "fundamentals": {
            "latest_q_eps_yoy_pct": latest_q_eps_yoy,
            "latest_q_rev_yoy_pct": latest_q_rev_yoy,
            "code_33_triple_acceleration": code_33_passed,
            "two_quarter_deceleration_warning": two_q_deceleration,
            "eps_3y_cagr_pct": eps_3y_cagr,
            "ann_3y_monotonic_up": ann_3y_monotonic,
            "roe_pct": roe_pct,
            "profit_margin_pct": profit_margin_pct,
            "debt_to_equity": de_ratio,
            "ocf_to_ni_ratio": ocf_ni_ratio,
            "share_change_yoy_pct": share_change_yoy_pct,
            "institutional_ownership_pct": inst_own_pct,
            "smr_grade": smr_grade,
            "quarterly_series": q_series_chart[-8:],
        },
        "credit_solvency": credit_solvency,
        "patterns_and_trade_plan": pattern_res,
        "post_breakout_and_exits": post_bo,
        "bubble_monitor_19": bubble_res,
        "canslim_checklist": checklist,
        "chart_daily_180": chart_bars,
    }

    _STOCK_CACHE[cache_key] = (now, result)
    return result
