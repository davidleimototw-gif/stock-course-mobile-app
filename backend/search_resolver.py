"""Smart Global Stock Ticker Resolver & Search Autocomplete.

Supports:
- Direct US tickers (AAPL, NVDA, BRK-B, SNDK, WDC, PLTR)
- Hong Kong numeric codes (700 -> 0700.HK, 9988 -> 9988.HK, 5 -> 0005.HK, 0700.HK)
- Taiwan numeric codes (2330.TW, 2317.TW, or via Yahoo search for 4-digit TW vs HK disambiguation)
- Traditional Chinese / Cantonese & English company names (騰訊, 台積電, 輝達, 英偉達, 蘋果, 匯豐, 比亞迪, 小米, 美團, 阿里...)
- Live Yahoo Finance autocomplete search fallback.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List

import requests

HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) StockCourseAnalyzer/1.0"}

# Curated Cantonese / Traditional Chinese & Popular Global Stock Aliases
CHINESE_ALIAS_MAP: Dict[str, Dict[str, str]] = {
    # Hong Kong Leaders
    "騰訊": {"symbol": "0700.HK", "name": "騰訊控股 (Tencent)", "market": "HK"},
    "騰訊控股": {"symbol": "0700.HK", "name": "騰訊控股 (Tencent)", "market": "HK"},
    "阿里": {"symbol": "9988.HK", "name": "阿里巴巴-W (Alibaba HK)", "market": "HK"},
    "阿里巴巴": {"symbol": "9988.HK", "name": "阿里巴巴-W (Alibaba HK)", "market": "HK"},
    "美團": {"symbol": "3690.HK", "name": "美團-W (Meituan)", "market": "HK"},
    "小米": {"symbol": "1810.HK", "name": "小米集團-W (Xiaomi)", "market": "HK"},
    "比亞迪": {"symbol": "1211.HK", "name": "比亞迪股份 (BYD)", "market": "HK"},
    "滙豐": {"symbol": "0005.HK", "name": "滙豐控股 (HSBC)", "market": "HK"},
    "匯豐": {"symbol": "0005.HK", "name": "滙豐控股 (HSBC)", "market": "HK"},
    "港交所": {"symbol": "0388.HK", "name": "香港交易所 (HKEX)", "market": "HK"},
    "友邦": {"symbol": "1299.HK", "name": "友邦保險 (AIA)", "market": "HK"},
    "中移動": {"symbol": "0941.HK", "name": "中國移動 (China Mobile)", "market": "HK"},
    "中海油": {"symbol": "0883.HK", "name": "中國海洋石油 (CNOOC)", "market": "HK"},
    "京東": {"symbol": "9618.HK", "name": "京東集團-SW (JD.com)", "market": "HK"},
    "網易": {"symbol": "9999.HK", "name": "網易-S (NetEase)", "market": "HK"},
    "泡泡瑪特": {"symbol": "9992.HK", "name": "泡泡瑪特 (Pop Mart)", "market": "HK"},
    "中芯": {"symbol": "0981.HK", "name": "中芯國際 (SMIC)", "market": "HK"},
    "攜程": {"symbol": "9961.HK", "name": "攜程集團-S (Trip.com)", "market": "HK"},
    # Taiwan Leaders
    "台積電": {"symbol": "2330.TW", "name": "台積電 (TSMC)", "market": "TW"},
    "鴻海": {"symbol": "2317.TW", "name": "鴻海精密 (Foxconn)", "market": "TW"},
    "聯發科": {"symbol": "2454.TW", "name": "聯發科 (MediaTek)", "market": "TW"},
    "廣達": {"symbol": "2382.TW", "name": "廣達電腦 (Quanta)", "market": "TW"},
    "台達電": {"symbol": "2308.TW", "name": "台達電 (Delta Electronics)", "market": "TW"},
    "富邦金": {"symbol": "2881.TW", "name": "富邦金控 (Fubon Financial)", "market": "TW"},
    "長榮": {"symbol": "2603.TW", "name": "長榮海運 (Evergreen Marine)", "market": "TW"},
    # US Superperformance & Mega-Cap Leaders
    "輝達": {"symbol": "NVDA", "name": "NVIDIA Corp.", "market": "US"},
    "英偉達": {"symbol": "NVDA", "name": "NVIDIA Corp.", "market": "US"},
    "蘋果": {"symbol": "AAPL", "name": "Apple Inc.", "market": "US"},
    "微軟": {"symbol": "MSFT", "name": "Microsoft Corp.", "market": "US"},
    "特斯拉": {"symbol": "TSLA", "name": "Tesla Inc.", "market": "US"},
    "谷歌": {"symbol": "GOOGL", "name": "Alphabet Inc.", "market": "US"},
    "亞馬遜": {"symbol": "AMZN", "name": "Amazon.com Inc.", "market": "US"},
    "博通": {"symbol": "AVGO", "name": "Broadcom Inc.", "market": "US"},
    "超微": {"symbol": "AMD", "name": "Advanced Micro Devices", "market": "US"},
    "美光": {"symbol": "MU", "name": "Micron Technology", "market": "US"},
    "甲骨文": {"symbol": "ORCL", "name": "Oracle Corp.", "market": "US"},
    "網飛": {"symbol": "NFLX", "name": "Netflix Inc.", "market": "US"},
    "巴菲特": {"symbol": "BRK-B", "name": "Berkshire Hathaway B", "market": "US"},
    "波克夏": {"symbol": "BRK-B", "name": "Berkshire Hathaway B", "market": "US"},
}

PRESET_STOCKS: List[Dict[str, str]] = [
    {"symbol": "NVDA", "label": "NVDA 輝達", "group": "美股 AI 領袖"},
    {"symbol": "AAPL", "label": "AAPL 蘋果", "group": "美股巨頭"},
    {"symbol": "MSFT", "label": "MSFT 微軟", "group": "美股巨頭"},
    {"symbol": "TSLA", "label": "TSLA 特斯拉", "group": "美股高彈性"},
    {"symbol": "AVGO", "label": "AVGO 博通", "group": "美股 AI 晶片"},
    {"symbol": "PLTR", "label": "PLTR Palantir", "group": "美股 AI 軟件"},
    {"symbol": "WDC", "label": "WDC 西部數據", "group": "教材案例 (VCP/泡沫)"},
    {"symbol": "NEM", "label": "NEM 紐蒙特金礦", "group": "教材商品週期 Phase 1"},
    {"symbol": "MOS", "label": "MOS 美盛化肥", "group": "教材商品週期 Phase 4"},
    {"symbol": "0700.HK", "label": "0700.HK 騰訊", "group": "港股核心"},
    {"symbol": "9988.HK", "label": "9988.HK 阿里巴巴", "group": "港股核心"},
    {"symbol": "1810.HK", "label": "1810.HK 小米", "group": "港股成長"},
    {"symbol": "1211.HK", "label": "1211.HK 比亞迪", "group": "港股電車"},
    {"symbol": "0005.HK", "label": "0005.HK 滙豐控股", "group": "港股高息金融"},
    {"symbol": "2330.TW", "label": "2330.TW 台積電", "group": "台股權王"},
    {"symbol": "2454.TW", "label": "2454.TW 聯發科", "group": "台股 IC 設計"},
]


def search_tickers(query: str, limit: int = 8) -> List[Dict[str, Any]]:
    """Search global equities & ETFs matching user input (Chinese, numeric, or English ticker)."""
    q = (query or "").strip()
    if not q:
        return PRESET_STOCKS[:limit]

    results: List[Dict[str, Any]] = []
    seen = set()

    # 1. Exact or substring match in Chinese alias map
    for zh_key, meta in CHINESE_ALIAS_MAP.items():
        if q.lower() in zh_key.lower() or zh_key in q:
            sym = meta["symbol"]
            if sym not in seen:
                seen.add(sym)
                results.append({
                    "symbol": sym,
                    "shortname": meta["name"],
                    "exchange": meta["market"],
                    "quoteType": "EQUITY",
                })

    # 2. Numeric HK / TW convenience candidates
    if re.fullmatch(r"\d{1,5}", q):
        num = int(q)
        # Common Taiwan 4-digit codes (2330, 2317, 2454, 2308, 2382, 2603, 2881, 2882, 0050)
        hk_code = f"{num:04d}.HK" if num < 10000 else f"{num}.HK"
        if num in (2330, 2317, 2454, 2308, 2382, 2603, 2881, 2882, 2303, 3711, 3008, 6669):
            tw_code = f"{num}.TW"
            if tw_code not in seen:
                seen.add(tw_code)
                results.append({"symbol": tw_code, "shortname": f"台股 {tw_code}", "exchange": "TAI", "quoteType": "EQUITY"})
        if hk_code not in seen:
            seen.add(hk_code)
            results.append({"symbol": hk_code, "shortname": f"港股 {hk_code}", "exchange": "HKG", "quoteType": "EQUITY"})

    # 3. Live Yahoo Finance search
    try:
        r = requests.get(
            "https://query2.finance.yahoo.com/v1/finance/search",
            params={"q": q, "quotesCount": 10, "newsCount": 0},
            headers=HEADERS,
            timeout=5,
        )
        if r.ok:
            for item in r.json().get("quotes", []):
                qtype = item.get("quoteType", "")
                sym = item.get("symbol", "")
                if qtype in ("EQUITY", "ETF") and sym and sym not in seen:
                    seen.add(sym)
                    results.append({
                        "symbol": sym,
                        "shortname": item.get("longname") or item.get("shortname") or sym,
                        "exchange": item.get("exchDisp") or item.get("exchange") or "",
                        "quoteType": qtype,
                    })
    except Exception:
        pass

    return results[:limit]


def resolve_symbol(query: str) -> str:
    """Resolve an arbitrary user query ('700', '台積電', 'nvda', 'BRK.B') into a valid yfinance symbol."""
    q = (query or "").strip()
    if not q:
        return "NVDA"
    if q in CHINESE_ALIAS_MAP:
        return CHINESE_ALIAS_MAP[q]["symbol"]
    q_upper = q.upper()
    # NormalizeHK suffix like 700.HK -> 0700.HK
    m_hk = re.fullmatch(r"(\d{1,4})\.HK", q_upper)
    if m_hk:
        return f"{int(m_hk.group(1)):04d}.HK"
    # Pure digits
    if re.fullmatch(r"\d{1,4}", q_upper):
        num = int(q_upper)
        if num in (2330, 2317, 2454, 2308, 2382, 2603, 2881, 2882, 2303, 3711, 6669):
            return f"{num}.TW"
        return f"{num:04d}.HK"
    # Direct ticker format (letters, dots, hyphens)
    if re.fullmatch(r"[A-Z0-9\^\-]{1,10}(\.[A-Z]{1,3})?", q_upper):
        # Convert US class shares like BRK.B -> BRK-B (keep .HK, .TW, .TWO, .T, .L, .SS, .SZ, .TO, .AX, .DE, .PA)
        known_suffixes = {".HK", ".TW", ".TWO", ".T", ".L", ".SS", ".SZ", ".TO", ".AX", ".DE", ".PA", ".SI", ".KS", ".KQ"}
        dot_idx = q_upper.rfind(".")
        if dot_idx != -1 and q_upper[dot_idx:] not in known_suffixes and len(q_upper[dot_idx:]) == 2:
            return q_upper[:dot_idx] + "-" + q_upper[dot_idx + 1:]
        return q_upper

    hits = search_tickers(q, limit=3)
    if hits:
        return hits[0]["symbol"]
    return q_upper
