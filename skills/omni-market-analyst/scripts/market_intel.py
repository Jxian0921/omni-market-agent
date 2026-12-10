#!/usr/bin/env python3
"""
Omni-Market Intelligence & Dynamic Alpha Discovery Engine (Python 3.12 Stdlib)
Supports:
  1. Cross-Asset Macro Radar (--macro-radar): DXY, US10Y, USD/MYR, USD/JPY, Gold, Silver,
     XAU/XAG Ratio, Brent, WTI, Copper, BTC, ETH, SOL.
  2. Open-Universe Market-Wide Alpha Discovery (--discover ALL|US|MY): Dynamically scans
     ALL liquid US (NASDAQ/NYSE) and Bursa Malaysia (MYX) stocks for Volume Breakouts
     and Quality Growth Oversold Pullbacks — not restricted to any static watchlist!
  3. Curated Mega-Theme Baskets (--theme semicon|medtech|elon_space|metals_energy|fx_crypto|my_datacenter|all_core).
  4. Moomoo Bilingual News (type=1) & Official Bursa/Exchange Notices (type=2),
     MY/US Financial Media RSS, and Official US SEC EDGAR Filings (10-Q, 10-K, 8-K).

Examples:
  python3 scripts/market_intel.py --macro-radar --discover ALL --theme all_core
  python3 scripts/market_intel.py --symbol MYX:UWC --news-keyword "UWC" --market MY
  python3 scripts/market_intel.py --symbol NASDAQ:NVDA --news-keyword "NVIDIA" --sec-ticker NVDA --market US
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import sys
import threading
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from typing import Any


USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) OmniMarketAnalyst/2.0"
SEC_USER_AGENT = "OmniMarketAnalyst/2.0 (InstitutionalResearchWorkflow; contact@localhost)"

EQUITY_COLUMNS = [
    "name",
    "description",
    "sector",
    "industry",
    "currency",
    "close",
    "change",
    "Perf.W",
    "Perf.1M",
    "Perf.3M",
    "Perf.YTD",
    "volume",
    "relative_volume_10d_calc",
    "RSI",
    "MACD.macd",
    "MACD.signal",
    "EMA20",
    "EMA50",
    "SMA200",
    "Pivot.M.Classic.S1",
    "Pivot.M.Classic.R1",
    "price_52_week_high",
    "price_52_week_low",
    "Recommend.All",
    "market_cap_basic",
    "price_earnings_ttm",
    "price_book_fq",
    "return_on_equity",
    "debt_to_equity",
    "gross_margin",
    "operating_margin",
    "net_margin",
    "total_revenue_yoy_growth_fq",
    "earnings_per_share_diluted_yoy_growth_fq",
    "free_cash_flow_ttm",
    "dividends_yield_current",
]

MACRO_COLUMNS = [
    "name",
    "description",
    "close",
    "change",
    "Perf.W",
    "Perf.1M",
    "Perf.YTD",
    "RSI",
    "MACD.macd",
    "MACD.signal",
    "EMA20",
    "EMA50",
    "SMA200",
    "Pivot.M.Classic.S1",
    "Pivot.M.Classic.R1",
    "price_52_week_high",
    "price_52_week_low",
    "Recommend.All",
]

MACRO_RADAR_BASKET = {
    "global": [
        "TVC:DXY",
        "TVC:US10Y",
        "FX_IDC:USDMYR",
        "FX_IDC:SGDMYR",
        "FX_IDC:USDSGD",
        "FX:USDJPY",
        "FX:EURUSD",
        "FX:GBPUSD",
        "FX_IDC:USDCNH",
        "FX:USDCHF",
        "FX:AUDUSD",
        "TVC:GOLD",
        "TVC:SILVER",
        "TVC:UKOIL",
        "TVC:USOIL",
    ],
    "crypto": [
        "BINANCE:BTCUSDT",
        "BINANCE:ETHUSDT",
        "BINANCE:SOLUSDT",
    ],
    "america": [
        "NASDAQ:SMH",
        "NYSEARCA:XLV",
        "NYSEARCA:CPER",
    ],
}

THEME_BASKETS: dict[str, list[str]] = {
    "semicon": [
        "NASDAQ:NVDA",
        "NASDAQ:AMD",
        "NASDAQ:INTC",
        "NASDAQ:AVGO",
        "NYSE:TSM",
        "NASDAQ:ASML",
        "MYX:INARI",
        "MYX:VITROX",
        "MYX:MPI",
        "MYX:FRONTKN",
    ],
    "medtech": [
        "NASDAQ:ISRG",
        "NASDAQ:DXCM",
        "NYSE:ABT",
        "NYSE:BSX",
        "NASDAQ:ADI",
        "MYX:UWC",
        "MYX:PENTA",
        "MYX:SCOMNET",
    ],
    "elon_space": [
        "NASDAQ:TSLA",
        "NYSE:DXYZ",
        "NASDAQ:RKLB",
        "NASDAQ:ASTS",
        "NASDAQ:SATS",
        "NASDAQ:GOOGL",
        "MYX:SAM",
        "MYX:GREATEC",
    ],
    "metals_energy": [
        "TVC:GOLD",
        "TVC:SILVER",
        "TVC:UKOIL",
        "TVC:USOIL",
        "NYSEARCA:CPER",
        "NYSE:CCJ",
        "MYX:PMETAL",
        "MYX:DIALOG",
    ],
    "fx_crypto": [
        "TVC:DXY",
        "FX_IDC:USDMYR",
        "FX_IDC:SGDMYR",
        "FX_IDC:USDSGD",
        "FX:USDJPY",
        "FX:EURUSD",
        "FX:GBPUSD",
        "FX_IDC:USDCNH",
        "BINANCE:BTCUSDT",
        "BINANCE:ETHUSDT",
        "BINANCE:SOLUSDT",
        "NASDAQ:MSTR",
        "NASDAQ:IREN",
    ],
    "my_datacenter": [
        "MYX:TENAGA",
        "MYX:YTLPOWR",
        "MYX:GAMUDA",
        "MYX:SUNCON",
        "MYX:MNHD",
        "MYX:KGB",
        "NYSE:VRT",
        "NYSE:GEV",
    ],
}


def _http_json(url: str, payload: dict[str, Any] | None = None, headers: dict[str, str] | None = None, timeout: int = 10) -> Any:
    hdrs = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if headers:
        hdrs.update(headers)
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    if data is not None:
        hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _clean_html(raw: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", raw)).strip() if raw else ""


def _detect_tv_endpoint(symbol: str) -> str:
    prefix = symbol.split(":")[0].upper() if ":" in symbol else ""
    if prefix == "MYX":
        return "malaysia"
    if prefix in ("NASDAQ", "NYSE", "AMEX", "NYSEARCA", "BATS"):
        return "america"
    if prefix in ("BINANCE", "COINBASE", "BYBIT", "OKX", "CRYPTOCAP", "BITSTAMP"):
        return "crypto"
    return "global"


def _interpret_technicals(row: dict[str, Any]) -> dict[str, Any]:
    close = row.get("close")
    ema20 = row.get("EMA20")
    ema50 = row.get("EMA50")
    sma200 = row.get("SMA200")
    rsi = row.get("RSI")
    macd = row.get("MACD.macd")
    macd_sig = row.get("MACD.signal")
    rec = row.get("Recommend.All")

    signals: dict[str, Any] = {}
    if all(isinstance(v, (int, float)) for v in (close, ema20, ema50, sma200)):
        if close > ema20 > ema50 > sma200:
            signals["trend_regime"] = "STRONG_UPTREND"
            signals["trend_zh"] = "多头排列强势上涨"
        elif close > sma200 and close < ema20:
            signals["trend_regime"] = "PULLBACK_IN_UPTREND"
            signals["trend_zh"] = "长牛趋势中短线回调"
        elif close < ema20 < ema50 < sma200:
            signals["trend_regime"] = "STRONG_DOWNTREND"
            signals["trend_zh"] = "空头排列弱势探底"
        elif close < sma200 and close > ema20:
            signals["trend_regime"] = "RELIEF_BOUNCE"
            signals["trend_zh"] = "弱势区间超跌反弹"
        else:
            signals["trend_regime"] = "CONSOLIDATION"
            signals["trend_zh"] = "均线交织震荡蓄势"

    if isinstance(rsi, (int, float)):
        if rsi >= 70:
            signals["rsi_state"] = f"OVERBOUGHT ({rsi:.1f})"
        elif rsi <= 30:
            signals["rsi_state"] = f"OVERSOLD ({rsi:.1f})"
        elif rsi >= 55:
            signals["rsi_state"] = f"BULLISH ({rsi:.1f})"
        elif rsi <= 45:
            signals["rsi_state"] = f"BEARISH ({rsi:.1f})"
        else:
            signals["rsi_state"] = f"NEUTRAL ({rsi:.1f})"

    if isinstance(macd, (int, float)) and isinstance(macd_sig, (int, float)):
        signals["macd_state"] = "BULLISH_CROSS" if (macd - macd_sig) > 0 else "BEARISH_CROSS"

    if isinstance(rec, (int, float)):
        if rec >= 0.5:
            signals["tv_consensus"] = f"STRONG_BUY ({rec:.2f})"
        elif rec >= 0.1:
            signals["tv_consensus"] = f"BUY ({rec:.2f})"
        elif rec <= -0.5:
            signals["tv_consensus"] = f"STRONG_SELL ({rec:.2f})"
        elif rec <= -0.1:
            signals["tv_consensus"] = f"SELL ({rec:.2f})"
        else:
            signals["tv_consensus"] = f"NEUTRAL ({rec:.2f})"

    return signals


def fetch_tv_quotes(tickers: list[str], is_equity: bool = True) -> list[dict[str, Any]]:
    grouped: dict[str, list[str]] = {}
    for t in tickers:
        ep = _detect_tv_endpoint(t)
        grouped.setdefault(ep, []).append(t)

    results_by_sym: dict[str, dict[str, Any]] = {}
    for ep, sym_list in grouped.items():
        use_cols = EQUITY_COLUMNS if (is_equity and ep in ("malaysia", "america")) else MACRO_COLUMNS
        url = f"https://scanner.tradingview.com/{ep}/scan"
        payload = {"symbols": {"tickers": sym_list, "query": {"types": []}}, "columns": use_cols}
        try:
            resp = _http_json(url, payload=payload)
            for item in resp.get("data", []):
                vals = item.get("d", [])
                mapped = {"symbol": item.get("s")}
                for k, v in zip(use_cols, vals):
                    mapped[k] = round(v, 4) if isinstance(v, float) else v
                mapped["derived_signals"] = _interpret_technicals(mapped)
                results_by_sym[item.get("s")] = mapped
        except Exception as exc:
            for s in sym_list:
                results_by_sym[s] = {"symbol": s, "error": str(exc)}
    return [results_by_sym[t] for t in tickers if t in results_by_sym]


def discover_opportunities(scope: str = "ALL", limit_per_bucket: int = 5) -> dict[str, Any]:
    """
    Scans the entire liquid US (NASDAQ/NYSE) and Bursa Malaysia (MYX) markets
    for high-conviction Volume Breakouts and Quality Growth Oversold Pullbacks.
    """
    def _run_screen(market: str, exchanges: list[str] | None, min_mcap: float, min_vol: float, style: str) -> list[dict[str, Any]]:
        url = f"https://scanner.tradingview.com/{market}/scan"
        flt: list[dict[str, Any]] = [
            {"left": "market_cap_basic", "operation": "egreater", "right": min_mcap},
            {"left": "average_volume_10d_calc", "operation": "egreater", "right": min_vol},
        ]
        if exchanges:
            flt.append({"left": "exchange", "operation": "in_range", "right": exchanges})

        if style == "breakout_momentum":
            flt.extend(
                [
                    {"left": "relative_volume_10d_calc", "operation": "egreater", "right": 1.35},
                    {"left": "change", "operation": "greater", "right": 1.5},
                    {"left": "Recommend.All", "operation": "greater", "right": 0.1},
                ]
            )
            sort_by, sort_order = "relative_volume_10d_calc", "desc"
        else:  # quality_oversold
            flt.extend(
                [
                    {"left": "RSI", "operation": "less", "right": 42},
                    {"left": "total_revenue_yoy_growth_fq", "operation": "greater", "right": 10},
                    {"left": "return_on_equity", "operation": "greater", "right": 8},
                ]
            )
            sort_by, sort_order = "RSI", "asc"

        payload = {
            "filter": flt,
            "options": {"lang": "en"},
            "symbols": {"query": {"types": ["stock"]}},
            "columns": EQUITY_COLUMNS,
            "sort": {"sortBy": sort_by, "sortOrder": sort_order},
            "range": [0, limit_per_bucket],
        }
        try:
            resp = _http_json(url, payload=payload)
            rows = []
            for item in resp.get("data", []):
                vals = item.get("d", [])
                mapped = {"symbol": item.get("s"), "discovery_bucket": style}
                for k, v in zip(EQUITY_COLUMNS, vals):
                    mapped[k] = round(v, 4) if isinstance(v, float) else v
                mapped["derived_signals"] = _interpret_technicals(mapped)
                rows.append(mapped)
            return rows
        except Exception as exc:
            return [{"error": str(exc)}]

    out: dict[str, Any] = {}
    if scope in ("ALL", "US"):
        out["us_breakout_momentum"] = _run_screen("america", ["NASDAQ", "NYSE"], 5e9, 1e6, "breakout_momentum")
        out["us_quality_oversold"] = _run_screen("america", ["NASDAQ", "NYSE"], 8e9, 1e6, "quality_oversold")
    if scope in ("ALL", "MY"):
        out["my_bursa_breakout_momentum"] = _run_screen("malaysia", None, 4e8, 3e5, "breakout_momentum")
        out["my_bursa_quality_oversold"] = _run_screen("malaysia", None, 4e8, 2e5, "quality_oversold")
    return out


def fetch_macro_radar() -> dict[str, Any]:
    all_rows: dict[str, dict[str, Any]] = {}
    for ep, syms in MACRO_RADAR_BASKET.items():
        url = f"https://scanner.tradingview.com/{ep}/scan"
        payload = {"symbols": {"tickers": syms, "query": {"types": []}}, "columns": MACRO_COLUMNS}
        try:
            resp = _http_json(url, payload=payload)
            for item in resp.get("data", []):
                vals = item.get("d", [])
                mapped = {"symbol": item.get("s")}
                for k, v in zip(MACRO_COLUMNS, vals):
                    mapped[k] = round(v, 4) if isinstance(v, float) else v
                mapped["derived_signals"] = _interpret_technicals(mapped)
                all_rows[item.get("s")] = mapped
        except Exception as exc:
            all_rows[f"error_{ep}"] = {"error": str(exc)}

    cross_diagnostics: dict[str, Any] = {}
    gold_px = all_rows.get("TVC:GOLD", {}).get("close")
    silver_px = all_rows.get("TVC:SILVER", {}).get("close")
    if isinstance(gold_px, (int, float)) and isinstance(silver_px, (int, float)) and silver_px > 0:
        gsr = round(gold_px / silver_px, 2)
        cross_diagnostics["gold_silver_ratio"] = {
            "value": gsr,
            "interpretation": (
                "HIGH (>85): Monetary fear dominating; Silver cheap vs Gold (高金银比：避险主导，白银相对低估)"
                if gsr > 85
                else "LOW (<75): Industrial/solar/semicon silver outperforming (低金银比：工业与半导体需求领涨)"
                if gsr < 75
                else "NEUTRAL_BAND (75-85): Balanced precious + industrial regime (中性区间：贵金属与工业属性均衡)"
            ),
        }

    usdmyr = all_rows.get("FX_IDC:USDMYR", {})
    if usdmyr.get("close"):
        cross_diagnostics["usd_myr_bursa_transmission"] = {
            "spot": usdmyr.get("close"),
            "daily_change_pct": usdmyr.get("change") or 0.0,
            "bursa_exporter_impact": (
                "STRONG_USD_TAILWIND: Positive USD revenue translation for Penang Semicon/MedTech exporters (美元走强利好大马科技/医疗出口股汇兑)"
                if (usdmyr.get("RSI") or 50) > 55
                else "STRONG_MYR_FLOW_TAILWIND: Watch exporter FX drag, but bullish Foreign Fund inflows into KLCI/Banks (马币走强吸引外资流入蓝筹，留意出口股账面汇损)"
                if (usdmyr.get("RSI") or 50) < 45
                else "NEUTRAL_FX_REGIME (汇率中性震荡)"
            ),
        }

    fx_matrix: dict[str, Any] = {}
    for fx_sym, fx_label in (
        ("TVC:DXY", "DXY (美元权重指数)"),
        ("FX_IDC:USDMYR", "USD/MYR (美元/马币)"),
        ("FX_IDC:SGDMYR", "SGD/MYR (新币/马币)"),
        ("FX_IDC:USDSGD", "USD/SGD (美元/新币)"),
        ("FX:USDJPY", "USD/JPY (美元/日元)"),
        ("FX:EURUSD", "EUR/USD (欧元/美元)"),
        ("FX:GBPUSD", "GBP/USD (英镑/美元)"),
        ("FX_IDC:USDCNH", "USD/CNH (美元/离岸人民币)"),
    ):
        fx_row = all_rows.get(fx_sym, {})
        if fx_row.get("close") is not None:
            fx_matrix[fx_label] = {
                "spot": fx_row.get("close"),
                "change_pct": round(fx_row.get("change") or 0.0, 3),
                "RSI": fx_row.get("RSI"),
            }
    if fx_matrix:
        cross_diagnostics["weighted_major_fx_matrix"] = fx_matrix

    return {
        "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "cross_asset_diagnostics": cross_diagnostics,
        "assets": all_rows,
    }


_MOOMOO_LOCK = threading.Lock()


SMART_NEWS_KEYWORDS: dict[str, tuple[str, str]] = {
    "BTCUSDT": ("Bitcoin", "比特币"),
    "BTCUSD": ("Bitcoin", "比特币"),
    "BTC": ("Bitcoin", "比特币"),
    "ETHUSDT": ("Ethereum", "以太坊"),
    "ETHUSD": ("Ethereum", "以太坊"),
    "ETH": ("Ethereum", "以太坊"),
    "SOLUSDT": ("Solana", "Solana 索拉纳"),
    "SOLUSD": ("Solana", "Solana 索拉纳"),
    "SOL": ("Solana", "Solana 索拉纳"),
    "GOLD": ("spot gold XAUUSD Fed CPI", "现货黄金 金价 美联储"),
    "XAUUSD": ("spot gold XAUUSD Fed CPI", "现货黄金 金价 美联储"),
    "SILVER": ("spot silver XAGUSD precious metals", "现货白银 银价"),
    "XAGUSD": ("spot silver XAGUSD precious metals", "现货白银 银价"),
    "USOIL": ("Crude Oil WTI OPEC", "原油 油价"),
    "UKOIL": ("Brent Crude Oil OPEC", "布伦特原油 油价"),
    "COPPER": ("Copper price", "铜价"),
    "USDMYR": ("Malaysia Ringgit MYR BNM", "马币 令吉 汇率"),
    "SGDMYR": ("Singapore Dollar SGD Malaysia Ringgit MAS", "新币 马币 汇率 新加坡金管局"),
    "USDSGD": ("Singapore Dollar SGD MAS", "新币 美元 新加坡金管局"),
    "DXY": ("US Dollar Fed interest rate", "美元指数 美联储"),
    "USDJPY": ("Japanese Yen BOJ", "日元 日本央行 汇率"),
    "EURUSD": ("Euro ECB interest rate", "欧元 欧洲央行 汇率"),
    "GBPUSD": ("British Pound Bank of England", "英镑 英国央行"),
    "USDCNH": ("Chinese Yuan PBOC", "人民币 离岸人民币 汇率"),
    "USDCHF": ("Swiss Franc SNB", "瑞士法郎 瑞士央行"),
    "AUDUSD": ("Australian Dollar RBA", "澳元 澳洲联储"),
    "EURMYR": ("Euro Malaysia Ringgit ECB BNM", "欧元 马币 汇率"),
    "JPYMYR": ("Japanese Yen Malaysia Ringgit BOJ", "日元 马币 汇率"),
    "NVDA": ("NVIDIA", "英伟达"),
    "AMD": ("AMD", "AMD 超威"),
    "INTC": ("Intel", "英特尔"),
    "AVGO": ("Broadcom", "博通"),
    "TSM": ("TSMC", "台积电"),
    "TSLA": ("Tesla SpaceX", "特斯拉 马斯克"),
    "RKLB": ("Rocket Lab", "Rocket Lab 火箭实验室"),
    "GOOGL": ("Google Alphabet", "谷歌"),
    "ISRG": ("Intuitive Surgical", "直觉外科 达芬奇手术机器人"),
    "ABT": ("Abbott Laboratories", "雅培"),
}


def resolve_news_keywords(raw_kw: str, symbol: str = "") -> tuple[str, str]:
    short = symbol.split(":")[-1].upper() if symbol else raw_kw.strip().upper()
    if short in SMART_NEWS_KEYWORDS:
        return SMART_NEWS_KEYWORDS[short]
    rk = raw_kw.strip().upper()
    if rk in SMART_NEWS_KEYWORDS:
        return SMART_NEWS_KEYWORDS[rk]
    return (raw_kw.strip() or short, raw_kw.strip() or short)


def fetch_moomoo_feed(keyword: str, news_type: int = 1, lang: str = "en", size: int = 8) -> list[dict[str, Any]]:
    params = urllib.parse.urlencode(
        {"keyword": keyword, "size": str(size), "news_type": str(news_type), "lang": lang, "sort_type": "2"}
    )
    url = f"https://ai-news-search.moomoo.com/news_search?{params}"
    last_err = ""
    for attempt in range(3):
        try:
            with _MOOMOO_LOCK:
                if attempt > 0:
                    time.sleep(0.8 * attempt)
                resp = _http_json(url, headers={"User-Agent": "moomoo-stock-digest/0.0.4 (Skill)"})
                time.sleep(0.4)
            if resp.get("code") != 0:
                return [{"error": resp.get("message", "Non-zero status code")}]
            out = []
            for item in resp.get("data") or []:
                ts = item.get("publish_time")
                iso_time = (
                    dt.datetime.fromtimestamp(int(ts), tz=dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
                    if ts and str(ts).isdigit()
                    else str(ts)
                )
                out.append({"published_utc": iso_time, "title": _clean_html(item.get("title", "")), "url": item.get("url", "")})
            return out
        except Exception as exc:
            last_err = str(exc)
            time.sleep(0.6 * (attempt + 1))
    return [{"error": last_err}]


def fetch_crypto_deep_rss(keyword: str, limit: int = 8) -> list[dict[str, Any]]:
    """Fetches authoritative CoinDesk & Cointelegraph RSS with full <description> analyst takeaways."""
    kw_l = keyword.lower()
    terms = [kw_l]
    if "bitcoin" in kw_l or "btc" in kw_l:
        terms.extend(["bitcoin", "btc", "saylor", "crypto", "quantum"])
    elif "ethereum" in kw_l or "eth" in kw_l:
        terms.extend(["ethereum", "eth", "crypto"])
    elif "solana" in kw_l or "sol" in kw_l:
        terms.extend(["solana", "sol", "crypto"])

    items_out: list[dict[str, Any]] = []
    for src_name, rss_url in (
        ("CoinDesk", "https://www.coindesk.com/arc/outboundfeeds/rss/"),
        ("Cointelegraph", "https://cointelegraph.com/rss"),
    ):
        try:
            req = urllib.request.Request(rss_url, headers={"User-Agent": USER_AGENT})
            xml_b = urllib.request.urlopen(req, timeout=8).read()
            root = ET.fromstring(xml_b)
            for node in root.findall(".//item")[:20]:
                title = _clean_html(node.findtext("title") or "")
                desc = _clean_html(node.findtext("description") or "")[:360]
                pub = (node.findtext("pubDate") or "")[:22]
                combined_l = f"{title} {desc}".lower()
                if any(t in combined_l for t in terms):
                    items_out.append({"source": src_name, "published": pub, "title": title, "summary_analysis": desc})
                    if len(items_out) >= limit:
                        return items_out
        except Exception:
            pass
    return items_out


def fetch_media_rss(keyword: str, market: str = "US", limit: int = 8) -> list[dict[str, Any]]:
    if market.upper() == "MY":
        site_filter = (
            f"{keyword} (site:theedgemalaysia.com OR site:thestar.com.my "
            f"OR site:enanyang.my OR site:sinchew.com.my OR site:orientaldaily.com.my OR site:nst.com.my) when:7d"
        )
        hl, gl, ceid = "en-MY", "MY", "MY:en"
    else:
        site_filter = f"{keyword} when:3d"
        hl, gl, ceid = "en-US", "US", "US:en"

    q = urllib.parse.quote(site_filter)
    url = f"https://news.google.com/rss/search?q={q}&hl={hl}&gl={gl}&ceid={ceid}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=10) as resp:
            xml_bytes = resp.read()
        root = ET.fromstring(xml_bytes)
        return [
            {
                "title": _clean_html(node.findtext("title") or ""),
                "published": (node.findtext("pubDate") or "")[:22],
                "source": node.findtext("source") or "",
            }
            for node in root.findall(".//item")[:limit]
        ]
    except Exception as exc:
        return [{"error": str(exc)}]


_MACRO_NOISE_WORDS = (
    "drill", "assay", "intersection", "mineralization", "mineral", "exploration",
    "shareholders' meeting", "暂停申购", "lof", "mining corp", "gold mines", "patagonia gold", "aya gold",
)


def fetch_macro_live_wire(limit: int = 14) -> list[dict[str, str]]:
    """Fetches ultra-fresh (<2h) real-time Gold (XAUUSD), US CPI/NFP/Fed, and Major FX breaking wire headlines."""
    feeds = (
        (
            "BreakingWire-ZH",
            "https://news.google.com/rss/search?q=%E7%8E%B0%E8%B4%A7%E9%BB%84%E9%87%91+OR+%E9%87%91%E4%BB%B7+OR+%E7%BE%8E%E5%9B%BDCPI+OR+%E9%9D%9E%E5%86%9C+OR+%E7%BE%8E%E8%81%94%E5%82%A8+OR+%E7%BE%8E%E5%85%83%E6%8C%87%E6%95%B0+when:2h&hl=zh-CN&gl=CN&ceid=CN:zh-Hans",
        ),
        (
            "BreakingWire-EN",
            "https://news.google.com/rss/search?q=%22gold+price%22+OR+XAUUSD+OR+%22U.S.+CPI%22+OR+%22Federal+Reserve%22+OR+%22nonfarm+payrolls%22+when:2h&hl=en-US&gl=US&ceid=US:en",
        ),
        (
            "CNBC-Macro",
            "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=20910258",
        ),
        (
            "Investing-FX",
            "https://www.investing.com/rss/news_1.rss",
        ),
        (
            "Investing-Commodities",
            "https://www.investing.com/rss/news_11.rss",
        ),
    )
    out: list[dict[str, str]] = []
    seen_t: set[str] = set()
    for src_tag, furl in feeds:
        try:
            req = urllib.request.Request(furl, headers={"User-Agent": USER_AGENT})
            raw = urllib.request.urlopen(req, timeout=7).read()
            root = ET.fromstring(raw)
            for node in root.findall(".//item")[:5]:
                title = _clean_html(node.findtext("title") or "")
                desc = _clean_html(node.findtext("description") or "")[:240]
                pub = (node.findtext("pubDate") or "")[:25]
                src = node.findtext("source") or src_tag
                t_low = title.lower()
                if not title or any(nw in t_low for nw in _MACRO_NOISE_WORDS):
                    continue
                key = t_low[:48]
                if key in seen_t:
                    continue
                seen_t.add(key)
                out.append({"source": src, "published": pub, "title": title, "summary": desc})
                if len(out) >= limit:
                    return out
        except Exception:
            pass
    return out


def fetch_sec_filings(ticker: str, limit: int = 6) -> dict[str, Any]:
    try:
        tickers_map = _http_json("https://www.sec.gov/files/company_tickers.json", headers={"User-Agent": SEC_USER_AGENT})
        cik_int, title = None, None
        target = ticker.upper().strip()
        for entry in tickers_map.values():
            if entry.get("ticker", "").upper() == target:
                cik_int = entry.get("cik_str")
                title = entry.get("title")
                break
        if cik_int is None:
            return {"error": f"Ticker {ticker} not found in SEC EDGAR"}

        cik_padded = str(cik_int).zfill(10)
        sub = _http_json(f"https://data.sec.gov/submissions/CIK{cik_padded}.json", headers={"User-Agent": SEC_USER_AGENT})
        recent = sub.get("filings", {}).get("recent", {})
        filings = []
        for form, fdate, acc, doc, desc in zip(
            recent.get("form", []),
            recent.get("filingDate", []),
            recent.get("accessionNumber", []),
            recent.get("primaryDocument", []),
            recent.get("primaryDocDescription", []),
        ):
            if form in ("10-Q", "10-K", "8-K", "20-F", "6-K"):
                acc_clean = acc.replace("-", "")
                filings.append(
                    {
                        "form": form,
                        "filing_date": fdate,
                        "description": desc,
                        "url": f"https://www.sec.gov/Archives/edgar/data/{int(cik_int)}/{acc_clean}/{doc}",
                    }
                )
                if len(filings) >= limit:
                    break
        return {"company": title, "cik": cik_padded, "recent_filings": filings}
    except Exception as exc:
        return {"error": str(exc)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Omni-Market Intelligence & Dynamic Alpha Discovery Engine")
    parser.add_argument("--macro-radar", action="store_true", help="Fetch Cross-Asset Macro Radar")
    parser.add_argument("--discover", type=str, choices=["ALL", "US", "MY"], help="Scan ALL liquid US/MY stocks for high-value setups")
    parser.add_argument(
        "--theme",
        type=str,
        choices=list(THEME_BASKETS.keys()) + ["all_core"],
        help="Fetch curated cross-market theme basket (e.g. semicon, medtech, elon_space, all_core)",
    )
    parser.add_argument("--symbol", type=str, help="Comma-separated TradingView symbols, e.g. MYX:INARI,NASDAQ:NVDA")
    parser.add_argument("--news-keyword", type=str, help="Keyword for Moomoo News/Notices & Media RSS")
    parser.add_argument("--sec-ticker", type=str, help="US Ticker for SEC EDGAR 10-Q/10-K/8-K lookup")
    parser.add_argument("--market", type=str, default="US", choices=["US", "MY", "MACRO", "CRYPTO"], help="Market context")
    parser.add_argument("--out", type=str, help="Optional JSON file output path")
    args = parser.parse_args()

    if not any([args.macro_radar, args.discover, args.theme, args.symbol, args.news_keyword, args.sec_ticker]):
        parser.print_help()
        sys.exit(1)

    output: dict[str, Any] = {
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "market_context": args.market,
    }

    primary_sym = (args.symbol or "").split(",")[0].strip()
    kw_en, kw_zh = resolve_news_keywords(args.news_keyword or "", primary_sym)

    with ThreadPoolExecutor(max_workers=8) as pool:
        futures: dict[str, Any] = {}
        if args.macro_radar:
            futures["macro_radar"] = pool.submit(fetch_macro_radar)
        if args.discover:
            futures["alpha_discovery"] = pool.submit(discover_opportunities, args.discover, 5)
        if args.theme:
            if args.theme == "all_core":
                for th_name, th_syms in THEME_BASKETS.items():
                    futures[f"theme_{th_name}"] = pool.submit(fetch_tv_quotes, th_syms, True)
            else:
                futures[f"theme_{args.theme}"] = pool.submit(fetch_tv_quotes, THEME_BASKETS[args.theme], True)
        if args.symbol:
            syms = [s.strip() for s in args.symbol.split(",") if s.strip()]
            futures["quotes_and_technicals"] = pool.submit(fetch_tv_quotes, syms, args.market in ("US", "MY"))
        if args.news_keyword or primary_sym:
            futures["moomoo_news_en"] = pool.submit(fetch_moomoo_feed, kw_en, 1, "en", 10)
            futures["moomoo_news_zh"] = pool.submit(fetch_moomoo_feed, kw_zh, 1, "zh-CN", 10)
            futures["exchange_notices"] = pool.submit(fetch_moomoo_feed, kw_en, 2, "en", 6)
            futures["media_rss"] = pool.submit(fetch_media_rss, kw_en, args.market, 10)
            if args.market == "MACRO" or primary_sym.startswith(("TVC:", "FX:", "FX_IDC:", "OANDA:", "NYMEX:")):
                futures["macro_breaking_wire"] = pool.submit(fetch_macro_live_wire, 14)
            if args.market == "CRYPTO" or primary_sym.startswith("BINANCE:") or any(c in primary_sym for c in ("BTC", "ETH", "SOL")):
                futures["crypto_deep_news"] = pool.submit(fetch_crypto_deep_rss, kw_en, 8)
        if args.sec_ticker:
            futures["sec_edgar_filings"] = pool.submit(fetch_sec_filings, args.sec_ticker, 6)

        for key, fut in futures.items():
            output[key] = fut.result()

    serialized = json.dumps(output, ensure_ascii=False, indent=2)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(serialized)
    else:
        print(serialized)


if __name__ == "__main__":
    main()
