#!/usr/bin/env python3
"""Generate PNG App Icons and fresh docs/data.json for the iPhone & Android PWA."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.macro_engine import build_macro_dashboard
from backend.stock_engine import analyze_stock

DOCS_DIR = ROOT / "docs"
DOCS_DIR.mkdir(parents=True, exist_ok=True)

SYMBOLS = [
    "PLTR", "AVGO", "AAPL", "MSFT", "NVDA", "GOOGL", "AMZN", "META", "TSLA", "AMD",
    "WDC", "NEM", "MOS", "BRK-B",
    "0700.HK", "9988.HK", "3690.HK", "1810.HK", "1211.HK", "0005.HK", "0388.HK", "1299.HK",
    "2330.TW", "2454.TW",
]


def make_icon(size: int, out_path: Path) -> None:
    img = Image.new("RGBA", (size, size), (19, 83, 153, 255))
    draw = ImageDraw.Draw(img)
    # Subtle inner card frame
    pad = int(size * 0.12)
    # Draw 3 candlesticks (red, green, tall breakout green)
    w_bar = max(6, int(size * 0.11))
    # Bar 1
    x1 = int(size * 0.25)
    draw.line([(x1, int(size * 0.42)), (x1, int(size * 0.76))], fill=(244, 63, 94, 255), width=max(2, size // 42))
    draw.rectangle([x1 - w_bar // 2, int(size * 0.50), x1 + w_bar // 2, int(size * 0.68)], fill=(244, 63, 94, 255))
    # Bar 2
    x2 = int(size * 0.50)
    draw.line([(x2, int(size * 0.34)), (x2, int(size * 0.70))], fill=(56, 189, 248, 255), width=max(2, size // 42))
    draw.rectangle([x2 - w_bar // 2, int(size * 0.42), x2 + w_bar // 2, int(size * 0.60)], fill=(56, 189, 248, 255))
    # Bar 3 (Stage 2 Breakout)
    x3 = int(size * 0.75)
    draw.line([(x3, int(size * 0.18)), (x3, int(size * 0.60))], fill=(16, 185, 129, 255), width=max(2, size // 42))
    draw.rectangle([x3 - w_bar // 2, int(size * 0.24), x3 + w_bar // 2, int(size * 0.52)], fill=(16, 185, 129, 255))
    # Pivot dashed line
    piv_y = int(size * 0.38)
    for px in range(pad, size - pad, max(8, size // 16)):
        draw.line([(px, piv_y), (min(px + max(4, size // 30), size - pad), piv_y)], fill=(250, 204, 21, 230), width=max(2, size // 64))
    img.save(out_path, "PNG")


def main() -> None:
    make_icon(180, DOCS_DIR / "icon-180.png")
    make_icon(192, DOCS_DIR / "icon-192.png")
    make_icon(512, DOCS_DIR / "icon-512.png")
    print("Generated PNG icons in", DOCS_DIR)

    macro = build_macro_dashboard()
    stocks = []
    for sym in SYMBOLS:
        try:
            d = analyze_stock(sym)
            # Keep 90 daily candlestick bars for crisp mobile canvas rendering
            d["chart_daily_180"] = d["chart_daily_180"][-90:]
            stocks.append(d)
            print(f"  OK {d['symbol']:8s} score={d['course_score']}")
        except Exception as e:
            print(f"  WARN skip {sym}: {e}")

    payload = {"macro": macro, "stocks": stocks}
    out_json = DOCS_DIR / "data.json"
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
    print(f"Wrote {out_json} ({os.path.getsize(out_json) / 1024:.1f} KB, {len(stocks)} stocks)")


if __name__ == "__main__":
    main()
