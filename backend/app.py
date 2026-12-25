"""FastAPI Web Server for the #Born2BeatLife All-Stock Course Analysis Platform."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend.macro_engine import build_macro_dashboard
from backend.search_resolver import PRESET_STOCKS, search_tickers
from backend.stock_engine import analyze_stock

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(
    title="Born2BeatLife 全教材股票實戰分析系統",
    description="涵蓋流動性評分、利率與債券四項緊急指標、板塊輪動、19項泡沫偵測及 CAN SLIM / VCP / Weinstein 階段選股模型",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class MacroOverrideRequest(BaseModel):
    us_m2_yoy: float = 4.2
    us_m1_yoy: float = 2.6
    cn_overrides: Optional[Dict[str, Any]] = None


@app.get("/api/health")
def api_health() -> Dict[str, str]:
    return {"status": "ok"}


@app.get("/api/presets")
def api_presets() -> Dict[str, Any]:
    return {"presets": PRESET_STOCKS}


@app.get("/api/search")
def api_search(q: str = Query("", description="Ticker symbol, numeric code, or Chinese/English name")) -> Dict[str, Any]:
    return {"results": search_tickers(q, limit=10)}


@app.get("/api/macro")
def api_macro_get(
    us_m2_yoy: float = Query(4.2),
    us_m1_yoy: float = Query(2.6),
) -> Dict[str, Any]:
    return build_macro_dashboard(us_m2_yoy=us_m2_yoy, us_m1_yoy=us_m1_yoy)


@app.post("/api/macro")
def api_macro_post(req: MacroOverrideRequest) -> Dict[str, Any]:
    return build_macro_dashboard(
        us_m2_yoy=req.us_m2_yoy,
        us_m1_yoy=req.us_m1_yoy,
        cn_overrides=req.cn_overrides,
    )


@app.get("/api/stock/{query:path}")
def api_analyze_stock(
    query: str,
    narrative_pts: int = Query(0, ge=0, le=2),
    retail_flow_pts: int = Query(0, ge=0, le=2),
) -> Dict[str, Any]:
    try:
        return analyze_stock(query, narrative_pts=narrative_pts, retail_flow_pts=retail_flow_pts)
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve)) from ve
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"分析 {query} 時發生錯誤: {exc}") from exc


@app.get("/api/compare")
def api_compare_stocks(
    symbols: str = Query("NVDA,AAPL,0700.HK,2330.TW,WDC,NEM", description="Comma-separated list of symbols"),
) -> Dict[str, Any]:
    raw_list = [s.strip() for s in symbols.split(",") if s.strip()][:10]

    def _fetch_one(sym: str) -> Optional[Dict[str, Any]]:
        last_err = None
        for attempt in range(2):
            try:
                r = analyze_stock(sym)
                st = r["stage_and_trend"]
                tp = r["patterns_and_trade_plan"]["trade_plan"]
                bb = r["bubble_monitor_19"]
                fd = r["fundamentals"]
                return {
                    "symbol": r["symbol"],
                    "name": r["name"],
                    "market": r["market_context"]["market"],
                    "currency": r["currency"],
                    "price": r["price"]["current"],
                    "day_change_pct": r["price"]["day_change_pct"],
                    "course_score": r["course_score"],
                    "stage_num": st["stage_num"],
                    "stage_label": st["stage_label"],
                    "base_count": st["base_count"],
                    "minervini_pass": f"{st['minervini_pass_count']}/8",
                    "ibd_rs": st["ibd_rs_rating"],
                    "mansfield_rs": st["mansfield_rs"],
                    "q_eps_yoy": fd["latest_q_eps_yoy_pct"],
                    "roe_pct": fd["roe_pct"],
                    "bubble_score": bb["score"],
                    "bubble_band": bb["band"],
                    "pattern": r["patterns_and_trade_plan"]["primary_pattern"],
                    "pivot": tp["pivot_buy_point"],
                    "stop": tp["recommended_stop"],
                    "swing_target": tp["swing_rule_target"],
                    "rr_ratio": tp["reward_to_risk"],
                    "verdict": r["master_verdict"]["action"],
                    "verdict_level": r["master_verdict"]["level"],
                }
            except Exception as e:
                last_err = e
        return {"symbol": sym, "error": str(last_err)}

    with ThreadPoolExecutor(max_workers=2) as pool:
        rows = [x for x in pool.map(_fetch_one, raw_list) if x is not None]

    return {"rows": rows}


if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/")
def serve_index() -> FileResponse:
    return FileResponse(str(FRONTEND_DIR / "index.html"))
