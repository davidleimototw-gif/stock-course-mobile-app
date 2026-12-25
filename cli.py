#!/usr/bin/env python3
"""Command-Line Stock Analyzer for the #Born2BeatLife 5-Module Course System.

Usage examples:
  python3 cli.py NVDA
  python3 cli.py 0700.HK
  python3 cli.py 騰訊
  python3 cli.py 台積電
  python3 cli.py WDC --macro
"""

from __future__ import annotations

import argparse
import sys

from backend.macro_engine import build_macro_dashboard
from backend.stock_engine import analyze_stock


def main() -> int:
    parser = argparse.ArgumentParser(description="全教材股票實戰分析 CLI (支援美股/港股/台股/全球股票代號或中文名稱)")
    parser.add_argument("query", nargs="?", default="NVDA", help="股票代號或名稱，例如 NVDA, AAPL, 0700.HK, 700, 騰訊, 2330, 台積電")
    parser.add_argument("--macro", action="store_true", help="同時輸出全球美港陸流動性與債券四項緊急指標摘要")
    args = parser.parse_args()

    if args.macro:
        m = build_macro_dashboard()
        us = m["us_liquidity"]
        cn = m["china_hk_liquidity"]
        br = m["bonds_and_rates"]
        sr = m["sector_rotation_engine"]
        print("=" * 76)
        print(f"【全球流動性與總經雷達】 更新時間: {m['updated_at']}")
        print(f"  • 美股 7分制流動性 : {us['score']}/7 -> {us['verdict']['band']} (Fed淨流動性 ${us['net_fed_liquidity_trillions']}T)")
        print(f"  • 港陸 11分制流動性: {cn['score']}/11 -> {cn['verdict']['band']} (M2-M1差距 {cn['spread_m2_minus_m1']}%)")
        print(f"  • 美債殖利率利差   : 10Y-3M = {br['spread_10y_3m']}% | 10Y-2Y = {br['spread_10y_2y']}% | EFFR = {br['effr']}% | SOFR = {br['sofr']}%")
        print(f"  • 板塊輪動週期     : {sr['active_cycle_zh']} | 崩盤Kill-Switch: {'觸發!' if sr['crash_kill_switch_triggered'] else '正常'}")
        top3 = ", ".join(f"{x['zh']}({x['total_score']})" for x in sr["rankings"][:3])
        print(f"  • 前三強勢板塊     : {top3}")

    d = analyze_stock(args.query)
    st = d["stage_and_trend"]
    tp = d["patterns_and_trade_plan"]["trade_plan"]
    bb = d["bubble_monitor_19"]
    fd = d["fundamentals"]

    print("=" * 76)
    print(f"【{d['symbol']}】 {d['name']}  ({d['market_context']['market_zh']} | 貨幣: {d['currency']})")
    print(f"  現價: {d['price']['current']} ({d['price']['day_change_pct']:+.2f}%) | 教材綜合評分: {d['course_score']}/100 | 19項泡沫分: {bb['score']}/38")
    print(f"  類型判定: {d['archetype']}")
    print(f"  總體結論: {d['master_verdict']['action']}")
    print(f"  說明    : {d['master_verdict']['summary']}")
    print("-" * 76)
    print(f"  • Weinstein 階段 : {st['stage_label']} (Base #{st['base_count']}) | 上方套牢評級: {st['overhead_supply_grade']}")
    print(f"  • Minervini 模板 : {st['minervini_pass_count']}/8 達標 | IBD RS: {st['ibd_rs_rating']}/99 | Mansfield RS: {st['mansfield_rs']:+.2f}")
    print(f"  • 基本面核心     : 季EPS YoY={fd['latest_q_eps_yoy_pct']}% | 季營收 YoY={fd['latest_q_rev_yoy_pct']}% | ROE={fd['roe_pct']}% | D/E={fd['debt_to_equity']} | Code33={fd['code_33_triple_acceleration']}")
    print(f"  • 型態與進出場   : {d['patterns_and_trade_plan']['primary_pattern']}")
    print(f"    - 突破樞紐買點 : {tp['pivot_buy_point']} (+5%追高上限: {tp['max_buy_price_5pct']}) [{tp['buy_zone_status']}]")
    print(f"    - 建議停損價   : {tp['recommended_stop']} (-{tp['recommended_risk_pct']}%) | Swing目標價(2A-B): {tp['swing_rule_target']} | 風報比 R:R = {tp['reward_to_risk']}:1")
    print(f"  • 泡沫五階段定位 : {bb['band']} — {bb['lifecycle_stage']}")
    print("=" * 76)
    return 0


if __name__ == "__main__":
    sys.exit(main())
