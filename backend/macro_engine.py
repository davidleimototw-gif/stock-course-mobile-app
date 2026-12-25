"""Live Macro Liquidity, Monetary Policy, Bonds, Sector Rotation & Supercycle Engine.

Encodes Charles Chan (#Born2BeatLife) Modules 1, 2.0, 2.1, and 3.0 (Parts 1 & 2):
- Module 1: US 7-Point Liquidity Score (S&P 500 / Nasdaq / Dow) & China/HK 11-Point Score (HSI / CSI 300)
- Module 2.0: Fed Dual Mandate, Rate Hike/Cut Crash Rules & Sector Rotation Playbook
- Module 2.1: Yield Curve Inversions (10Y-3M, 10Y-2Y), Stock-Bond Correlation Regime,
              Credit Spread Channel (HYG vs LQD), and 4 Emergency Rate-Cut Dials
- Module 3.0 Pt 1: 8-Pillar Market Health, Mag-7 Leadership Breakdown Check, RSP/SPY Breadth,
                   USD/JPY Yen Carry Monitor, 11-GICS Quantitative 40/30/20/10 Sector Rotation Engine,
                   and Master Rotation-vs-Crash Kill-Switch Filter (P.135-P.136)
- Module 3.0 Pt 2: 4-Phase Commodity Supercycle (Gold/Silver -> Copper -> Energy -> Agriculture),
                   Silver 9-Week Streak & >20% ATH Retrace rules, Physical Top Leads (IYT).
"""

from __future__ import annotations

import time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
import requests
import yfinance as yf

HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) StockCourseAnalyzer/1.0"}

_MACRO_CACHE: Dict[str, Any] = {"ts": 0.0, "data": None}
MACRO_TTL_SECONDS = 600  # 10 minutes cache

GICS_SECTORS = [
    {"etf": "XLK", "sector": "Technology", "zh": "科技 (XLK)", "early": 60, "mid": 100, "late": 50, "contraction": 30, "policy_score": 90},
    {"etf": "XLF", "sector": "Financial Services", "zh": "金融 (XLF)", "early": 100, "mid": 70, "late": 50, "contraction": 20, "policy_score": 85},
    {"etf": "XLY", "sector": "Consumer Cyclical", "zh": "非必需消費 (XLY)", "early": 100, "mid": 75, "late": 35, "contraction": 20, "policy_score": 60},
    {"etf": "XLI", "sector": "Industrials", "zh": "工業/基建軍工 (XLI)", "early": 95, "mid": 95, "late": 55, "contraction": 30, "policy_score": 90},
    {"etf": "XLB", "sector": "Basic Materials", "zh": "原材料/金屬 (XLB)", "early": 65, "mid": 85, "late": 95, "contraction": 25, "policy_score": 75},
    {"etf": "XLE", "sector": "Energy", "zh": "傳統能源 (XLE)", "early": 40, "mid": 65, "late": 100, "contraction": 45, "policy_score": 85},
    {"etf": "XLP", "sector": "Consumer Defensive", "zh": "必需消費 (XLP)", "early": 35, "mid": 45, "late": 85, "contraction": 95, "policy_score": 55},
    {"etf": "XLV", "sector": "Healthcare", "zh": "醫療保健/生技 (XLV)", "early": 45, "mid": 55, "late": 75, "contraction": 100, "policy_score": 75},
    {"etf": "XLU", "sector": "Utilities", "zh": "公用事業/電力網 (XLU)", "early": 35, "mid": 50, "late": 75, "contraction": 100, "policy_score": 85},
    {"etf": "XLRE", "sector": "Real Estate", "zh": "房地產/REITs (XLRE)", "early": 85, "mid": 60, "late": 35, "contraction": 40, "policy_score": 50},
    {"etf": "XLC", "sector": "Communication Services", "zh": "通訊服務 (XLC)", "early": 70, "mid": 90, "late": 50, "contraction": 35, "policy_score": 75},
]

MAG7_TICKERS = ["AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA"]


def _safe_float(val: Any, default: Optional[float] = None) -> Optional[float]:
    try:
        if val is None or val == "" or val == "null":
            return default
        f = float(val)
        if np.isnan(f) or np.isinf(f):
            return default
        return f
    except Exception:
        return default


def fetch_nyfed_rates_and_soma() -> Dict[str, Any]:
    """Fetch live EFFR, SOFR, ON RRP, and SOMA Balance Sheet from NY Fed official API."""
    out: Dict[str, Any] = {
        "effr": None,
        "effr_date": None,
        "sofr": None,
        "sofr_date": None,
        "rrp_billions": None,
        "rrp_date": None,
        "rrp_history": [],
        "soma_trillions": None,
        "soma_prev_3m_trillions": None,
        "soma_trend": "stable",
        "soma_date": None,
    }
    try:
        r = requests.get(
            "https://markets.newyorkfed.org/api/rates/unsecured/effr/last/10.json",
            headers=HEADERS,
            timeout=6,
        )
        if r.ok:
            rates = r.json().get("refRates", [])
            if rates:
                out["effr"] = _safe_float(rates[0].get("percentRate"))
                out["effr_date"] = rates[0].get("effectiveDate")
    except Exception:
        pass

    try:
        r = requests.get(
            "https://markets.newyorkfed.org/api/rates/secured/sofr/last/10.json",
            headers=HEADERS,
            timeout=6,
        )
        if r.ok:
            rates = r.json().get("refRates", [])
            if rates:
                out["sofr"] = _safe_float(rates[0].get("percentRate"))
                out["sofr_date"] = rates[0].get("effectiveDate")
    except Exception:
        pass

    try:
        start_dt = (datetime.utcnow() - timedelta(days=60)).strftime("%Y-%m-%d")
        r = requests.get(
            f"https://markets.newyorkfed.org/api/rp/reverserepo/propositions/search.json?startDate={start_dt}",
            headers=HEADERS,
            timeout=6,
        )
        if r.ok:
            ops = r.json().get("repo", {}).get("operations", [])
            rrp_rows = []
            for op in ops:
                if "Reverse Repo" in str(op.get("operationType", "")):
                    amt = _safe_float(op.get("totalAmtAccepted"))
                    if amt is not None:
                        amt_b = amt / 1e9 if amt > 1e6 else amt
                        rrp_rows.append({"date": op.get("operationDate"), "billions": round(amt_b, 2)})
            rrp_rows.sort(key=lambda x: x["date"] or "")
            if rrp_rows:
                out["rrp_billions"] = rrp_rows[-1]["billions"]
                out["rrp_date"] = rrp_rows[-1]["date"]
                out["rrp_history"] = rrp_rows[-25:]
    except Exception:
        pass

    try:
        r = requests.get(
            "https://markets.newyorkfed.org/api/soma/summary.json",
            headers=HEADERS,
            timeout=8,
        )
        if r.ok:
            summaries = r.json().get("soma", {}).get("summary", [])
            if summaries:
                summaries.sort(key=lambda x: x.get("asOfDate", ""))

                def _total_soma_trillions(item: Dict[str, Any]) -> float:
                    total = 0.0
                    for k in ("bills", "notesbonds", "frn", "tips", "tipsInflationCompensation", "mbs", "cmbs", "agencies"):
                        v = _safe_float(item.get(k), 0.0) or 0.0
                        total += v
                    return round(total / 1e12, 3)

                latest = summaries[-1]
                prev_12w = summaries[-13] if len(summaries) >= 13 else summaries[0]
                t_now = _total_soma_trillions(latest)
                t_prev = _total_soma_trillions(prev_12w)
                out["soma_trillions"] = t_now
                out["soma_prev_3m_trillions"] = t_prev
                out["soma_date"] = latest.get("asOfDate")
                diff_pct = ((t_now - t_prev) / t_prev * 100.0) if t_prev > 0 else 0.0
                if diff_pct > 0.8:
                    out["soma_trend"] = "growing"
                elif diff_pct < -0.8:
                    out["soma_trend"] = "shrinking"
                else:
                    out["soma_trend"] = "stable"
                out["soma_change_3m_pct"] = round(diff_pct, 2)
    except Exception:
        pass

    return out


def fetch_treasury_tga_and_yield_curve() -> Dict[str, Any]:
    """Fetch live Treasury General Account (TGA) and full US Treasury Yield Curve."""
    out: Dict[str, Any] = {
        "tga_billions": None,
        "tga_date": None,
        "tga_history": [],
        "yield_curve": {},
        "yield_curve_date": None,
    }
    try:
        r = requests.get(
            "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/operating_cash_balance?sort=-record_date&page[size]=40",
            headers=HEADERS,
            timeout=6,
        )
        if r.ok:
            rows = r.json().get("data", [])
            tga_series = []
            for row in rows:
                acct = str(row.get("account_type", ""))
                if "TGA" in acct or "Operating" in acct or "Closing" in acct:
                    val_m = _safe_float(row.get("open_today_bal")) or _safe_float(row.get("close_today_bal"))
                    if val_m is not None:
                        tga_series.append({
                            "date": row.get("record_date"),
                            "billions": round(val_m / 1000.0, 2),
                        })
            seen = {}
            for item in reversed(tga_series):
                seen[item["date"]] = item["billions"]
            clean_hist = [{"date": d, "billions": seen[d]} for d in sorted(seen.keys())]
            if clean_hist:
                out["tga_billions"] = clean_hist[-1]["billions"]
                out["tga_date"] = clean_hist[-1]["date"]
                out["tga_history"] = clean_hist[-20:]
    except Exception:
        pass

    try:
        yr = datetime.utcnow().year
        r = requests.get(
            f"https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml?data=daily_treasury_yield_curve&field_tdr_date_value={yr}",
            headers=HEADERS,
            timeout=8,
        )
        if r.ok and "<entry>" in r.text:
            root = ET.fromstring(r.content)
            ns = {
                "atom": "http://www.w3.org/2005/Atom",
                "m": "http://schemas.microsoft.com/ado/2007/08/dataservices/metadata",
                "d": "http://schemas.microsoft.com/ado/2007/08/dataservices",
            }
            entries = root.findall(".//m:properties", ns)
            if entries:
                last_prop = entries[-1]
                dt_el = last_prop.find("d:NEW_DATE", ns)
                if dt_el is not None and dt_el.text:
                    out["yield_curve_date"] = dt_el.text[:10]
                tag_map = {
                    "1M": "BC_1MONTH",
                    "2M": "BC_2MONTH",
                    "3M": "BC_3MONTH",
                    "6M": "BC_6MONTH",
                    "1Y": "BC_1YEAR",
                    "2Y": "BC_2YEAR",
                    "3Y": "BC_3YEAR",
                    "5Y": "BC_5YEAR",
                    "7Y": "BC_7YEAR",
                    "10Y": "BC_10YEAR",
                    "20Y": "BC_20YEAR",
                    "30Y": "BC_30YEAR",
                }
                yc = {}
                for label, tag in tag_map.items():
                    el = last_prop.find(f"d:{tag}", ns)
                    if el is not None and el.text:
                        v = _safe_float(el.text)
                        if v is not None:
                            yc[label] = round(v, 3)
                out["yield_curve"] = yc
    except Exception:
        pass

    return out


def fetch_market_cross_assets() -> Dict[str, Any]:
    """Fetch cross-asset prices, GICS 11 sectors, and Mag-7 leadership breadth via yfinance."""
    sector_etfs = [g["etf"] for g in GICS_SECTORS]
    tickers = list(dict.fromkeys([
        "SPY", "RSP", "QQQ", "^VIX", "DX-Y.NYB", "USDJPY=X",
        "HYG", "LQD", "TLT", "GLD", "SLV", "HG=F", "CL=F", "DBA", "MOS", "IYT", "^HSI",
        "^IRX", "^FVX", "^TNX", "^TYX", "BTC-USD",
        *sector_etfs,
        *MAG7_TICKERS,
    ]))
    data = yf.download(tickers, period="1y", interval="1d", progress=False, auto_adjust=True, threads=False)
    closes = data["Close"] if "Close" in data else data
    # Retry any occasionally dropped ticker individually
    missing = [sym for sym in tickers if (sym not in closes or closes[sym].dropna().empty)]
    if missing:
        retry_data = yf.download(missing, period="1y", interval="1d", progress=False, auto_adjust=True, threads=False)
        r_closes = retry_data["Close"] if "Close" in retry_data else retry_data
        if isinstance(r_closes, pd.Series) and len(missing) == 1:
            closes[missing[0]] = r_closes
        elif isinstance(r_closes, pd.DataFrame):
            for m_sym in missing:
                if m_sym in r_closes and not r_closes[m_sym].dropna().empty:
                    closes[m_sym] = r_closes[m_sym]

    def _stats(sym: str) -> Dict[str, Any]:
        if sym not in closes or closes[sym].dropna().empty:
            return {
                "last": None, "ret_1m": None, "ret_6w": None, "ret_3m": None, "ret_6m": None, "ret_1y": None,
                "dd_from_high": None, "above_50ma": None, "above_200ma": None, "weekly_up_streak": 0,
            }
        s = closes[sym].dropna()
        last = float(s.iloc[-1])

        def _ret_days(d_back: int) -> Optional[float]:
            if len(s) > d_back and float(s.iloc[-1 - d_back]) > 0:
                return round((last / float(s.iloc[-1 - d_back]) - 1.0) * 100.0, 2)
            return None

        ma50 = float(s.iloc[-50:].mean()) if len(s) >= 50 else float(s.mean())
        ma200 = float(s.iloc[-200:].mean()) if len(s) >= 200 else float(s.mean())
        peak = float(s.max())
        dd = round((last / peak - 1.0) * 100.0, 2) if peak > 0 else 0.0

        # Weekly resample for Silver 9-week up streak rule (P.185)
        wk = s.resample("W").last().dropna()
        w_diffs = wk.diff().dropna()
        up_streak = 0
        for d in reversed(w_diffs.tolist()):
            if d > 0:
                up_streak += 1
            else:
                break

        return {
            "last": round(last, 3),
            "ret_1m": _ret_days(21),
            "ret_6w": _ret_days(30),
            "ret_3m": _ret_days(63),
            "ret_6m": _ret_days(126),
            "ret_1y": _ret_days(min(251, len(s) - 1)) if len(s) > 30 else None,
            "dd_from_high": dd,
            "above_50ma": bool(last >= ma50),
            "above_200ma": bool(last >= ma200),
            "ma50": round(ma50, 2),
            "ma200": round(ma200, 2),
            "weekly_up_streak": up_streak,
        }

    return {sym: _stats(sym) for sym in tickers}


def build_macro_dashboard(
    us_m2_yoy: float = 4.2,
    us_m1_yoy: float = 2.6,
    cn_overrides: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Assemble full live Macro Liquidity, Bonds, Sector Rotation & Supercycle payload."""
    now = time.time()
    is_default = (cn_overrides is None and abs(us_m2_yoy - 4.2) < 1e-6 and abs(us_m1_yoy - 2.6) < 1e-6)
    if is_default and _MACRO_CACHE["data"] is not None and (now - _MACRO_CACHE["ts"] < MACRO_TTL_SECONDS):
        return _MACRO_CACHE["data"]

    nyfed = fetch_nyfed_rates_and_soma()
    treas = fetch_treasury_tga_and_yield_curve()
    mkt = fetch_market_cross_assets()

    yc = dict(treas.get("yield_curve") or {})
    if "3M" not in yc and mkt.get("^IRX", {}).get("last") is not None:
        yc["3M"] = mkt["^IRX"]["last"]
    if "5Y" not in yc and mkt.get("^FVX", {}).get("last") is not None:
        yc["5Y"] = mkt["^FVX"]["last"]
    if "10Y" not in yc and mkt.get("^TNX", {}).get("last") is not None:
        yc["10Y"] = mkt["^TNX"]["last"]
    if "30Y" not in yc and mkt.get("^TYX", {}).get("last") is not None:
        yc["30Y"] = mkt["^TYX"]["last"]

    y_3m = yc.get("3M")
    y_1y = yc.get("1Y")
    y_2y = yc.get("2Y")
    y_10y = yc.get("10Y")
    y_30y = yc.get("30Y")

    effr = nyfed.get("effr")
    sofr = nyfed.get("sofr")
    rrp_b = nyfed.get("rrp_billions")
    tga_b = treas.get("tga_billions")
    soma_t = nyfed.get("soma_trillions")
    soma_trend = nyfed.get("soma_trend", "stable")

    net_fed_liq_t = None
    if soma_t is not None:
        net_fed_liq_t = round(
            soma_t - ((tga_b or 0.0) / 1000.0) - ((rrp_b or 0.0) / 1000.0),
            3,
        )

    # =========================================================================
    # MODULE 1: US 7-Point Liquidity Scoring System (Exact P.34, P.44-P.45 specs)
    # =========================================================================
    us_spread = round(abs(us_m2_yoy - us_m1_yoy), 2)
    us_items: List[Dict[str, Any]] = []
    us_score = 0

    # 1. US M2 YoY (> 5.0% Bullish, 3-5% Neutral, < 3.0% Bearish)
    m2_pass = us_m2_yoy > 5.0
    us_score += int(m2_pass)
    us_items.append({
        "id": "us_m2",
        "metric": "1. US M2 YoY 廣義貨幣增速",
        "value": f"{us_m2_yoy:.2f}%",
        "bull_rule": "> 5.0%",
        "bear_rule": "< 3.0%",
        "passed": m2_pass,
        "status": "bullish" if m2_pass else ("neutral" if us_m2_yoy >= 3.0 else "bearish"),
        "note": "M2 領先股市 6-12 個月（BTC 相關性 0.85+，領先 3-6 個月，教材 P.14, P.44）",
    })

    # 2. US M1 YoY (> 5.0% Bullish, 0-5% Neutral, < 0.0% Bearish)
    m1_pass = us_m1_yoy > 5.0
    us_score += int(m1_pass)
    us_items.append({
        "id": "us_m1",
        "metric": "2. US M1 YoY 狹義貨幣增速",
        "value": f"{us_m1_yoy:.2f}%",
        "bull_rule": "> 5.0%",
        "bear_rule": "< 0.0%",
        "passed": m1_pass,
        "status": "bullish" if m1_pass else ("neutral" if us_m1_yoy >= 0.0 else "bearish"),
        "note": "M1 領先經濟週期 3-6 個月（教材 P.14, P.44）",
    })

    # 3. US M1-M2 Spread (> 2.0% Wide = Bullish; < 1.0% Tight = Bearish)
    sp_pass = us_spread > 2.0
    us_score += int(sp_pass)
    us_items.append({
        "id": "us_spread",
        "metric": "3. US M1-M2 差距 (|M2 - M1|)",
        "value": f"{us_spread:.2f}%",
        "bull_rule": "> 2.0% (寬鬆信貸啟動)",
        "bear_rule": "< 1.0% (企業保守囤現)",
        "passed": sp_pass,
        "status": "bullish" if sp_pass else ("neutral" if us_spread >= 1.0 else "bearish"),
        "note": "美股與中國相反：美國差距擴大 (>2%) 代表信貸寬鬆企業借貸投資；<0.5% 為極度緊縮警訊（P.17, P.35）",
    })

    # 4. Fed Balance Sheet (Growing QE or Stable QT-stopped = +1 pt; Shrinking QT = 0 pt)
    bs_pass = soma_trend in ("growing", "stable")
    us_score += int(bs_pass)
    us_items.append({
        "id": "fed_bs",
        "metric": "4. Fed 資產負債表 (SOMA)",
        "value": f"${soma_t:.2f}T ({soma_trend})" if soma_t is not None else "N/A",
        "bull_rule": "擴表 (QE) 或 穩定暫停縮表",
        "bear_rule": "主動縮表 (QT)",
        "passed": bs_pass,
        "status": "bullish" if soma_trend == "growing" else ("neutral" if soma_trend == "stable" else "bearish"),
        "note": f"NY Fed SOMA 即時持倉 ({nyfed.get('soma_date')})，近3個月變動 {nyfed.get('soma_change_3m_pct', 0):+.2f}%",
    })

    # 5. Fed Funds Rate (<= 2.5% Bullish, 2.5-3.5% Neutral, > 3.5% Tight/Bearish)
    ff_pass = (effr is not None and effr <= 2.5)
    us_score += int(ff_pass)
    us_items.append({
        "id": "fed_funds",
        "metric": "5. 聯邦基金有效利率 (EFFR)",
        "value": f"{effr:.2f}%" if effr is not None else "N/A",
        "bull_rule": "<= 2.5% (寬鬆低息)",
        "bear_rule": "> 3.5% (限制性高息)",
        "passed": ff_pass,
        "status": "bullish" if ff_pass else ("neutral" if (effr is not None and effr <= 3.5) else "bearish"),
        "note": f"NY Fed 即時 EFFR ({nyfed.get('effr_date')})（教材 P.34, P.44）",
    })

    # 6. ON RRP (< $500B Healthy = +1 pt; > $1.5T Critical Warning)
    rrp_pass = (rrp_b is not None and rrp_b < 500.0)
    us_score += int(rrp_pass)
    rrp_status = "bullish" if rrp_pass else ("neutral" if (rrp_b is not None and rrp_b < 1000.0) else "bearish")
    us_items.append({
        "id": "on_rrp",
        "metric": "6. 隔夜逆回購餘額 (ON RRP)",
        "value": f"${rrp_b:.1f}B" if rrp_b is not None else "N/A",
        "bull_rule": "< $500B (銀行資金已投入實體/市場)",
        "bear_rule": "> $1,500B (資金滯留央行/流動性枯竭前兆)",
        "passed": rrp_pass,
        "status": rrp_status,
        "note": f"NY Fed 即時逆回購 ({nyfed.get('rrp_date')})；>$1.5T 通常領先市場見頂 3-6 週（教材 P.36, P.44）",
    })

    # 7. TGA (< $300B Stimulus = +1 pt; $300-$500B Normal; > $500B Hoarding/Bearish)
    tga_pass = (tga_b is not None and tga_b < 300.0)
    us_score += int(tga_pass)
    tga_status = "bullish" if tga_pass else ("neutral" if (tga_b is not None and tga_b <= 500.0) else "bearish")
    us_items.append({
        "id": "tga",
        "metric": "7. 美國財政部現金帳戶 (TGA)",
        "value": f"${tga_b:.1f}B" if tga_b is not None else "N/A",
        "bull_rule": "< $300B (政府釋放財政支出)",
        "bear_rule": "> $500B (政府發債抽水囤現)",
        "passed": tga_pass,
        "status": tga_status,
        "note": f"美國財政部即時 TGA ({treas.get('tga_date')})；>$500B 領先見頂 4-8 週（教材 P.34, P.44）",
    })

    if us_score >= 5:
        us_verdict = {"band": f"{us_score}/7 STRONG BUY (強力買入)", "sp500_outlook": "+20% 至 +30% (6-12m)", "nasdaq_outlook": "+30% 至 +50% (首選超配)", "action": "積極加倉，Nasdaq 對流動性相關係數最高 (0.95，領先 1-2 週)", "level": "bullish"}
    elif us_score == 4:
        us_verdict = {"band": "4/7 PARTIAL BUY (分批買入)", "sp500_outlook": "+10% 至 +20%", "nasdaq_outlook": "+15% 至 +30%", "action": "確認升勢，逢回調分批佈局優質股", "level": "bullish"}
    elif us_score == 3:
        us_verdict = {"band": "3/7 CAUTION BUY / SETUP (謹慎觀察佈局)", "sp500_outlook": "+5% 至 +15% (分化震盪)", "nasdaq_outlook": "偏多但留意 TGA/RRP 壓力", "action": "持有核心部位，僅於急跌小注買入，嚴防跌回 2/7", "level": "neutral"}
    elif us_score == 2:
        us_verdict = {"band": "2/7 HOLD / REDUCE (領先見頂 4-6 週減倉訊號)", "sp500_outlook": "持平至 -10%", "nasdaq_outlook": "-5% 至 -10% (率先轉弱)", "action": "降低高估值成長股倉位，鎖定利潤", "level": "caution"}
    else:
        us_verdict = {"band": f"{us_score}/7 SELL / HEDGE (全面避險訊號)", "sp500_outlook": "-15% 至 -30% 下行風險", "nasdaq_outlook": "-25% 至 -45% 重災區", "action": "撤出高 Beta 部位並配置對沖（黃金/短債/防守股）", "level": "bearish"}

    # =========================================================================
    # MODULE 1: China / HK 11-Point Liquidity System (P.15-P.17, P.29-P.33)
    # =========================================================================
    cn = {
        "m2_yoy": 7.5,
        "m1_yoy": 3.8,
        "loan_growth_yoy": 7.3,
        "rrr_cutting": True,
        "mlf_billions_cny": 500.0,
        "rrp_billions_cny": 150.0,
        "new_loans_billions_cny": 2600.0,
        "pboc_assets_growing": True,
        "bank_bs_above_450t": True,
        "lpr_1y": 3.00,
    }
    if cn_overrides:
        cn.update(cn_overrides)
    cn_spread = round(cn["m2_yoy"] - cn["m1_yoy"], 2)
    cn_checks = [
        ("1. China M2 YoY > 8.0%", f"{cn['m2_yoy']:.1f}%", cn["m2_yoy"] > 8.0),
        ("2. China M1 YoY > 6.0%", f"{cn['m1_yoy']:.1f}%", cn["m1_yoy"] > 6.0),
        ("3. M1-M2 差距 < 2.0% (企業活期資金積極支出)", f"{cn_spread:.1f}%", abs(cn_spread) < 2.0),
        ("4. 貸款增速 Loan Growth YoY > 7.0%", f"{cn['loan_growth_yoy']:.1f}%", cn["loan_growth_yoy"] > 7.0),
        ("5. 存款準備金率 RRR 處於降準週期", "降準中" if cn["rrr_cutting"] else "未降準", bool(cn["rrr_cutting"])),
        ("6. MLF 投放 > 500B CNY/月", f"{cn['mlf_billions_cny']:.0f}B", cn["mlf_billions_cny"] >= 500.0),
        ("7. 逆回購投放 > 100B CNY/月", f"{cn['rrp_billions_cny']:.0f}B", cn["rrp_billions_cny"] > 100.0),
        ("8. 新增人民幣貸款 > 4,000B CNY", f"{cn['new_loans_billions_cny']:.0f}B", cn["new_loans_billions_cny"] > 4000.0),
        ("9. 人行資產負債表 YoY 擴張", "擴張" if cn["pboc_assets_growing"] else "收縮", bool(cn["pboc_assets_growing"])),
        ("10. 商業銀行總資產 > 450萬億 CNY", "達標" if cn["bank_bs_above_450t"] else "未達標", bool(cn["bank_bs_above_450t"])),
        ("11. 1年期 LPR <= 3.0%", f"{cn['lpr_1y']:.2f}%", cn["lpr_1y"] <= 3.0),
    ]
    cn_score = sum(1 for _, _, ok in cn_checks if ok)
    extreme_bottom = (1 <= cn_score <= 3 and cn_spread > 7.0)
    if extreme_bottom:
        cn_verdict = {"band": f"{cn_score}/11 EXTREME BOTTOM (極度恐慌逆向抄底訊號!)", "hsi_outlook": "最高勝率底部買點 (+30% 至 +60%，如 2022年11月 Spread 8.35%)", "level": "bullish"}
    elif cn_score >= 10:
        cn_verdict = {"band": f"{cn_score}/11 STRONG BUY (港陸股強力買入)", "hsi_outlook": "HSI +30% 至 +60% / CSI300 +30% 至 +80% (CSI 領先 HSI 1-2 週)", "level": "bullish"}
    elif cn_score >= 7:
        cn_verdict = {"band": f"{cn_score}/11 CAUTION BUY (港陸股偏多分批佈局)", "hsi_outlook": "HSI +10% 至 +25%，觀察 M1-M2 差距是否收窄至 <2%", "level": "neutral"}
    elif cn_score >= 4:
        cn_verdict = {"band": f"{cn_score}/11 HOLD / REDUCE (見頂前 2-3 個月減倉區)", "hsi_outlook": "HSI 持平至 -10%", "level": "caution"}
    else:
        cn_verdict = {"band": f"{cn_score}/11 SELL (見頂前 30-60 日撤退警訊)", "hsi_outlook": "HSI -20% 至 -35% 風險", "level": "bearish"}

    # =========================================================================
    # MODULE 2.0 & 2.1: Bonds, Credit Spread 6-Week Rule & 4 Emergency Dials
    # =========================================================================
    spread_10y_3m = round(y_10y - y_3m, 3) if (y_10y is not None and y_3m is not None) else None
    spread_10y_2y = round(y_10y - y_2y, 3) if (y_10y is not None and y_2y is not None) else None
    tb3smffm = round(y_3m - effr, 3) if (y_3m is not None and effr is not None) else None
    sofr_effr_bps = round((sofr - effr) * 100.0, 1) if (sofr is not None and effr is not None) else None

    near_term_fwd_spread = None
    if y_2y is not None and y_3m is not None:
        y1 = y_1y if y_1y is not None else (y_3m + y_2y) / 2.0
        implied_18m = (2.0 * y_2y - 0.5 * y1) / 1.5
        near_term_fwd_spread = round(implied_18m - y_3m, 3)

    # Module 3.0 Pt 1 P.86-P.88: 6-Week High Yield Credit Spread Regime via HYG vs LQD 6-Week Delta
    hyg_6w = mkt.get("HYG", {}).get("ret_6w")
    lqd_6w = mkt.get("LQD", {}).get("ret_6w")
    credit_6w_rel = round((hyg_6w or 0.0) - (lqd_6w or 0.0), 2) if (hyg_6w is not None and lqd_6w is not None) else None
    credit_spread_tightening = (credit_6w_rel is not None and credit_6w_rel >= -0.5)

    emergency_dials = [
        {
            "name": "Dial 1: 3M 國債減聯邦基金利率 (TB3SMFFM)",
            "value": f"{tb3smffm:+.2f}%" if tb3smffm is not None else "N/A",
            "status": "warning" if (tb3smffm is not None and tb3smffm <= -0.30) else "normal",
            "rule": "持續 < -0.30% 至 -1.0% 代表債市定價 Fed 過緊、逼近緊急降息（2007 GFC -0.82%~-1.35%，2020 COVID -0.34%，P.26-P.30）",
        },
        {
            "name": "Dial 2: 高收益信用利差 6 週趨勢 (HYG vs LQD 6W)",
            "value": f"{credit_6w_rel:+.2f}% ({'利差收窄/穩定 → S&P年化+17.4%環境' if credit_spread_tightening else '利差擴大 → S&P年化-2.92%避險環境'})" if credit_6w_rel is not None else "N/A",
            "status": "normal" if credit_spread_tightening else "warning",
            "rule": "教材 P.86-88 實證：6週信用利差收窄期 S&P 年化 +17.40%，擴大期年化 -2.92%；利差停止擴大並轉收窄即股市見底訊號（2.1 P.8）",
        },
        {
            "name": "Dial 3: 回購準備金稀缺度 (SOFR - EFFR 利差)",
            "value": f"{sofr_effr_bps:+.1f} bps" if sofr_effr_bps is not None else "N/A",
            "status": "warning" if (sofr_effr_bps is not None and abs(sofr_effr_bps) >= 15.0) else "normal",
            "rule": "非季末持續擴大 (>15 bps) 代表銀行準備金稀缺或隔夜融資壓力，迫使 Fed 注資或降息（2.1 P.29, P.32）",
        },
        {
            "name": "Dial 4: 鮑威爾首選衰退指標 (Near-Term Forward Spread)",
            "value": f"{near_term_fwd_spread:+.2f}%" if near_term_fwd_spread is not None else "N/A",
            "status": "warning" if (near_term_fwd_spread is not None and near_term_fwd_spread < 0.0) else "normal",
            "rule": "18個月隱含遠期3M利率減當前3M利率；轉負倒掛代表市場定價近期衰退與激進降息（2.1 P.29, P.33）",
        },
    ]

    # =========================================================================
    # MODULE 3.0 Pt 1: 11-GICS Quantitative 40/30/20/10 Sector Rotation & Kill-Switch
    # =========================================================================
    # Determine active cycle phase from Yield Curve, Credit Spreads & Rates
    if not credit_spread_tightening and (tb3smffm is not None and tb3smffm < -0.25):
        active_cycle = "contraction"
        active_cycle_zh = "收縮避險期 (Contraction)"
    elif spread_10y_3m is not None and spread_10y_3m < 0:
        active_cycle = "late"
        active_cycle_zh = "景氣循環末期 (Late Cycle — 殖利率倒掛)"
    elif effr is not None and effr <= 3.25:
        active_cycle = "early"
        active_cycle_zh = "復甦初期 (Early Recovery)"
    else:
        active_cycle = "mid"
        active_cycle_zh = "擴張中期 (Mid-Expansion)"

    spy_1m = mkt.get("SPY", {}).get("ret_1m") or 0.0
    spy_3m = mkt.get("SPY", {}).get("ret_3m") or 0.0

    sector_rows: List[Dict[str, Any]] = []
    sectors_up_1m = 0
    sectors_above_50ma = 0
    sectors_beating_spy_1m = 0

    for g in GICS_SECTORS:
        etf = g["etf"]
        st = mkt.get(etf, {})
        r1m = st.get("ret_1m") or 0.0
        r3m = st.get("ret_3m") or 0.0
        rs_1m = round(r1m - spy_1m, 2)
        rs_3m = round(r3m - spy_3m, 2)
        if r1m >= 0:
            sectors_up_1m += 1
        if st.get("above_50ma"):
            sectors_above_50ma += 1
        if rs_1m > 0:
            sectors_beating_spy_1m += 1

        cycle_sub = float(g[active_cycle])
        # RS Momentum sub-score (0-100) from 1M & 3M relative strength vs SPY
        rs_raw = 50.0 + (rs_1m * 4.5) + (rs_3m * 2.5)
        rs_sub = round(float(np.clip(rs_raw, 0.0, 100.0)), 1)
        policy_sub = float(g["policy_score"])
        # Contrarian positioning proxy (oversold near 200MA turning up vs overextended)
        cot_sub = 75.0 if (st.get("above_200ma") and rs_1m > 0 and rs_3m < 8.0) else (45.0 if rs_3m > 12.0 else 60.0)

        total_rot_score = round(0.40 * cycle_sub + 0.30 * rs_sub + 0.20 * policy_sub + 0.10 * cot_sub, 1)
        sector_rows.append({
            "etf": etf,
            "sector": g["sector"],
            "zh": g["zh"],
            "last": st.get("last"),
            "ret_1m": r1m,
            "ret_3m": r3m,
            "rs_1m_vs_spy": rs_1m,
            "rs_3m_vs_spy": rs_3m,
            "above_50ma": st.get("above_50ma"),
            "above_200ma": st.get("above_200ma"),
            "cycle_score_40": cycle_sub,
            "rs_score_30": rs_sub,
            "policy_score_20": policy_sub,
            "cot_score_10": cot_sub,
            "total_score": total_rot_score,
        })

    sector_rows.sort(key=lambda x: x["total_score"], reverse=True)
    sector_breadth_50ma_pct = round(sectors_above_50ma / len(GICS_SECTORS) * 100.0, 1)

    # Mag-7 Leadership Breakdown Check (3.0 Pt 1 P.105-P.111: Mag 7 = 28-30% of S&P 500)
    mag7_status = []
    mag7_above_50 = 0
    mag7_above_200 = 0
    for sym in MAG7_TICKERS:
        st = mkt.get(sym, {})
        if st.get("above_50ma"):
            mag7_above_50 += 1
        if st.get("above_200ma"):
            mag7_above_200 += 1
        mag7_status.append({
            "symbol": sym,
            "last": st.get("last"),
            "ret_1m": st.get("ret_1m"),
            "above_50ma": st.get("above_50ma"),
            "above_200ma": st.get("above_200ma"),
        })

    # Master Rotation vs. Crash Kill-Switch Rule (3.0 Pt 1 P.136):
    # IF (<3 sectors beat SPY / top 3 negative) AND (Breadth % > 50MA < 40%) -> CRASH FILTER ALERT!
    crash_kill_switch = (sectors_beating_spy_1m < 3 and sector_breadth_50ma_pct < 40.0) or (
        sectors_up_1m <= 2 and not (mkt.get("XLU", {}).get("ret_1m") or 0 > 0)
    )

    rsp_1m = mkt.get("RSP", {}).get("ret_1m")
    rsp_vs_spy_1m = round((rsp_1m or 0.0) - spy_1m, 2) if rsp_1m is not None else None

    # =========================================================================
    # MODULE 3.0 Pt 2: 4-Phase Commodity Supercycle & Market Health Warnings
    # =========================================================================
    slv_stats = mkt.get("SLV", {})
    silver_alert = []
    if (slv_stats.get("weekly_up_streak") or 0) >= 9:
        silver_alert.append("白銀連升 >= 9 週：教材統計均值回歸回調機率極高（平均回調 10%-17%，P.185）")
    if (slv_stats.get("dd_from_high") or 0) <= -20.0:
        silver_alert.append(f"白銀自高點回撤 {slv_stats.get('dd_from_high')}% (超過 -20% 警戒線，留意週期見頂風險，P.186)")

    supercycle_phases = [
        {
            "phase": "Phase 1: 貨幣金屬 (Gold & Silver)",
            "tickers": "GLD / SLV / NEM",
            "ret_3m": mkt.get("GLD", {}).get("ret_3m"),
            "ret_6m": mkt.get("GLD", {}).get("ret_6m"),
            "ret_1y": mkt.get("GLD", {}).get("ret_1y"),
            "silver_ret_6m": slv_stats.get("ret_6m"),
            "silver_up_streak_weeks": slv_stats.get("weekly_up_streak"),
            "notes": "超級週期第一棒：央行購金與去美元化驅動；金礦股具固定成本營運槓桿，白銀滯後時具高 Beta 補漲效應（P.178, P.274）",
        },
        {
            "phase": "Phase 2: 工業金屬 (Copper & Metals)",
            "tickers": "HG=F / FCX / COPX",
            "ret_3m": mkt.get("HG=F", {}).get("ret_3m"),
            "ret_6m": mkt.get("HG=F", {}).get("ret_6m"),
            "ret_1y": mkt.get("HG=F", {}).get("ret_1y"),
            "notes": "超級週期第二棒：綠能轉型 + AI 數據中心電力網擴建推升銅需求（Copper/Gold 比值走升確認景氣擴張，P.135, P.189）",
        },
        {
            "phase": "Phase 3: 能源 (Oil, LNG & Coal)",
            "tickers": "CL=F / XLE / OIH",
            "ret_3m": mkt.get("CL=F", {}).get("ret_3m"),
            "ret_6m": mkt.get("CL=F", {}).get("ret_6m"),
            "ret_1y": mkt.get("CL=F", {}).get("ret_1y"),
            "notes": "超級週期第三棒：上游資本開支不足與荷姆茲海峽供應依賴；非季節性油金同步急升屬股市通脹衝擊警訊（P.193, P.274）",
        },
        {
            "phase": "Phase 4: 農業與糧食通脹 (Fertilizers First -> Grains)",
            "tickers": "MOS / CF / NTR -> DBA",
            "ret_3m": mkt.get("DBA", {}).get("ret_3m"),
            "ret_6m": mkt.get("DBA", {}).get("ret_6m"),
            "ret_1y": mkt.get("DBA", {}).get("ret_1y"),
            "fertilizer_ret_6m": mkt.get("MOS", {}).get("ret_6m"),
            "notes": "超級週期第四棒：全球穀物庫存消費比 <20% 為供應緊缺爆發區；教材強調必須先買化肥股 (CF/MOS/NTR) 再買穀物 ETF（P.202-P.204）",
        },
    ]

    payload = {
        "updated_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
        "us_liquidity": {
            "score": us_score,
            "max_score": 7,
            "verdict": us_verdict,
            "net_fed_liquidity_trillions": net_fed_liq_t,
            "items": us_items,
            "rrp_history": nyfed.get("rrp_history", []),
            "tga_history": treas.get("tga_history", []),
        },
        "china_hk_liquidity": {
            "score": cn_score,
            "max_score": 11,
            "spread_m2_minus_m1": cn_spread,
            "extreme_bottom_triggered": extreme_bottom,
            "verdict": cn_verdict,
            "items": [{"metric": m, "value": v, "passed": ok} for m, v, ok in cn_checks],
            "inputs": cn,
        },
        "bonds_and_rates": {
            "yield_curve_date": treas.get("yield_curve_date"),
            "yield_curve": yc,
            "spread_10y_3m": spread_10y_3m,
            "spread_10y_2y": spread_10y_2y,
            "curve_inverted": bool((spread_10y_3m is not None and spread_10y_3m < 0) or (spread_10y_2y is not None and spread_10y_2y < 0)),
            "effr": effr,
            "sofr": sofr,
            "credit_6w_hyg_vs_lqd": credit_6w_rel,
            "credit_regime_bullish": credit_spread_tightening,
            "emergency_dials": emergency_dials,
            "sector_rotation_rules": {
                "rising_rates_favor": ["Banks/Financials (淨息差擴大)", "Energy (能源)", "Utilities (公用事業)", "Consumer Staples (必需消費)", "Telecoms (電訊)"],
                "rising_rates_avoid": ["Tech (高估值科技)", "Real Estate (REITs)", "Consumer Discretionary (非必需消費)", "Industrials/Materials/Healthcare"],
                "falling_rates_favor": ["Tech (科技成長)", "Consumer Discretionary (非必需消費)", "Real Estate (房地產)", "Small Caps (Russell 2000)"],
                "falling_rates_lag": ["Banks (息差收窄)", "Energy (若需求放緩)"],
            },
        },
        "sector_rotation_engine": {
            "active_cycle": active_cycle,
            "active_cycle_zh": active_cycle_zh,
            "crash_kill_switch_triggered": crash_kill_switch,
            "sector_breadth_above_50ma_pct": sector_breadth_50ma_pct,
            "sectors_beating_spy_1m": sectors_beating_spy_1m,
            "rsp_vs_spy_1m": rsp_vs_spy_1m,
            "rankings": sector_rows,
            "mag7_leadership": {
                "above_50ma_count": mag7_above_50,
                "above_200ma_count": mag7_above_200,
                "total": len(MAG7_TICKERS),
                "stocks": mag7_status,
            },
        },
        "market_health_and_supercycle": {
            "vix": mkt.get("^VIX", {}).get("last"),
            "dxy": mkt.get("DX-Y.NYB", {}).get("last"),
            "usdjpy": mkt.get("USDJPY=X", {}),
            "spy": mkt.get("SPY", {}),
            "qqq": mkt.get("QQQ", {}),
            "hsi": mkt.get("^HSI", {}),
            "iyt_transports": mkt.get("IYT", {}),
            "hyg": mkt.get("HYG", {}),
            "lqd": mkt.get("LQD", {}),
            "silver_alerts": silver_alert,
            "supercycle_phases": supercycle_phases,
        },
    }

    if is_default:
        _MACRO_CACHE["ts"] = now
        _MACRO_CACHE["data"] = payload
    return payload
