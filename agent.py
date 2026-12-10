#!/usr/bin/env python3
"""
Omni-Market 24/7 Autonomous Push Sentinel + Interactive Telegram Analyst

Architecture:
  1. AUTONOMOUS 24/7 PUSH SENTINEL (Thread A — zero user prompting needed!):
     Polls markets, filings, and news every 5 minutes around the clock and AUTOMATICALLY pushes
     a 3-Pane TradingView Candlestick Chart + Bilingual Deep Analysis whenever ANY of these happen:
       • [Trigger 1] New Official Bursa Malaysia Filing (Quarterly Report, Dividend Ex-Date, Placement,
         Contract, or EPF/KWAP Section 138 Big-Money Buying/Selling)
       • [Trigger 2] Breaking Material News / US SEC 8-K & 10-Q across Semicon, Elon/SpaceX, MedTech, Macro
       • [Trigger 3] Intraday Price Spike/Dump, Volume Surge (RelVol >= 2.2x), or Extreme RSI (<=28.5 / >=76)
         across Gold, Silver, Oil, USD/MYR, BTC, ETH, US Tech & Bursa Malaysia
       • [Trigger 4] Open-Universe Alpha Discovery: Any NEW liquid stock across ALL 1,147 Bursa or US
         markets breaking out on heavy volume or hitting high-ROE oversold territory
       • [Trigger 5] Automatic 08:30 MYT (Post-US Close) & 17:15 MYT (Post-Bursa Close) Daily Briefings
  2. INTERACTIVE ON-DEMAND ANALYST (Thread B):
     Still lets you tap menu buttons, check `/sentinel` status, `/pause` or `/resume` alerts, or query any ticker.
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import json
import mimetypes
import os
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import uuid
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parent
_LOCAL_SKILL = ROOT_DIR / "skills" / "omni-market-analyst"
SKILL_ROOT = _LOCAL_SKILL if _LOCAL_SKILL.exists() else Path("/home/antigravity/skills/omni-market-analyst")
SKILL_SCRIPTS = SKILL_ROOT / "scripts"
BURSA_CODES_FILE = SKILL_ROOT / "references" / "bursa_codes.json"
OUTPUT_DIR = ROOT_DIR / "outputs"
STATE_FILE = OUTPUT_DIR / "sentinel_state.json"

# Add skill scripts dir to sys.path so Sentinel can call fast Python functions directly
sys.path.insert(0, str(SKILL_SCRIPTS))
import chart_card as cc  # type: ignore
import impact_brain as ib  # type: ignore
import market_intel as mi  # type: ignore

FAST_FLASH_INTERVAL_SEC = 60   # High-speed 60-second intraday 5m whip-saw & macro wire radar (Gold/FX/CPI/Fed/BTC)
FULL_SCAN_EVERY_N_TICKS = 3    # Full Bursa 1,147-stock & equity discovery every 3 mins (3 * 60s)
MOVE_COOLDOWN_SEC = 3 * 3600   # 3h cooldown for daily-bar price/RSI alerts
FLASH_COOLDOWN_SEC = 20 * 60   # 20m cooldown for 5m intraday flash spikes (unless range expands >=1.6x)

# (symbol, label_zh, 5m_range_pct_thresh, 5m_body_pct_thresh, 15m_move_pct_thresh)
FAST_FLASH_TARGETS: tuple[tuple[str, str, float, float, float], ...] = (
    ("TVC:GOLD", "黄金 XAU/USD", 0.40, 0.30, 0.46),
    ("TVC:SILVER", "白银 XAG/USD", 0.80, 0.62, 0.95),
    ("TVC:DXY", "美元指数 DXY", 0.24, 0.18, 0.28),
    ("FX_IDC:USDMYR", "美元/马币 USD/MYR", 0.25, 0.20, 0.30),
    ("FX_IDC:SGDMYR", "新币/马币 SGD/MYR", 0.25, 0.20, 0.30),
    ("FX:USDJPY", "美元/日元 USD/JPY", 0.34, 0.26, 0.40),
    ("FX:EURUSD", "欧元/美元 EUR/USD", 0.26, 0.20, 0.32),
    ("BINANCE:BTCUSDT", "比特币 BTC/USD", 1.05, 0.85, 1.30),
)

# Strictly high-weight global reserve + regional anchor currencies only (excludes unweighted minor/exotic currencies)
ALLOWED_WEIGHTED_CURRENCIES = {"USD", "EUR", "JPY", "GBP", "SGD", "MYR", "CNH", "CNY", "CHF", "AUD", "CAD", "DXY"}

WEIGHTED_FX_BOARD = [
    ("TVC:DXY", "🇺🇸 DXY 美元权重指数"),
    ("FX_IDC:SGDMYR", "🇸🇬🇲🇾 SGD/MYR 新币/马币"),
    ("FX_IDC:USDMYR", "🇺🇸🇲🇾 USD/MYR 美元/马币"),
    ("FX_IDC:USDSGD", "🇺🇸🇸🇬 USD/SGD 美元/新币"),
    ("FX:USDJPY", "🇺🇸🇯🇵 USD/JPY 美元/日元"),
    ("FX:EURUSD", "🇪🇺🇺🇸 EUR/USD 欧元/美元"),
    ("FX:GBPUSD", "🇬🇧🇺🇸 GBP/USD 英镑/美元"),
    ("FX_IDC:USDCNH", "🇺🇸🇨🇳 USD/CNH 美元/离岸人民币"),
    ("FX:USDCHF", "🇺🇸🇨🇭 USD/CHF 美元/瑞郎"),
    ("FX:AUDUSD", "🇦🇺🇺🇸 AUD/USD 澳元/美元"),
]

CORE_WATCH_SYMBOLS = [
    # Macro, Metals, Oil, Weighted Major FX (USD/SGD/MYR/JPY/EUR/GBP/CNH) & Crypto (24/7)
    "TVC:GOLD", "TVC:SILVER", "TVC:USOIL",
    "TVC:DXY", "FX_IDC:SGDMYR", "FX_IDC:USDMYR", "FX_IDC:USDSGD", "FX:USDJPY", "FX:EURUSD", "FX:GBPUSD", "FX_IDC:USDCNH",
    "BINANCE:BTCUSDT", "BINANCE:ETHUSDT",
    # US Semiconductors, Elon/SpaceX Ecosystem & MedTech
    "NASDAQ:NVDA", "NASDAQ:AMD", "NASDAQ:INTC", "NASDAQ:AVGO", "NYSE:TSM",
    "NASDAQ:TSLA", "NASDAQ:RKLB", "NYSE:DXYZ", "NASDAQ:GOOGL", "NASDAQ:ISRG", "NYSE:ABT",
    # Bursa Malaysia Semicon, MedTech Crossover, AI Data Center & Blue Chips
    "MYX:INARI", "MYX:UWC", "MYX:VITROX", "MYX:PENTA", "MYX:FRONTKN", "MYX:MPI", "MYX:GAMUDA", "MYX:TENAGA", "MYX:MAYBANK",
]

NEWS_WATCH_TARGETS = [
    ("spot gold XAUUSD", "TVC:GOLD", "MACRO"),
    ("US Dollar Fed CPI", "TVC:DXY", "MACRO"),
    ("Malaysia Ringgit MYR BNM", "FX_IDC:USDMYR", "MACRO"),
    ("Singapore Dollar SGD MAS", "FX_IDC:SGDMYR", "MACRO"),
    ("Japanese Yen BOJ", "FX:USDJPY", "MACRO"),
    ("Euro ECB EURUSD", "FX:EURUSD", "MACRO"),
    ("Crude Oil WTI OPEC", "TVC:USOIL", "MACRO"),
    ("Bitcoin", "BINANCE:BTCUSDT", "CRYPTO"),
    ("Ethereum", "BINANCE:ETHUSDT", "CRYPTO"),
    ("Inari", "MYX:INARI", "MY"),
    ("UWC", "MYX:UWC", "MY"),
    ("Vitrox", "MYX:VITROX", "MY"),
    ("Gamuda", "MYX:GAMUDA", "MY"),
    ("NVIDIA", "NASDAQ:NVDA", "US"),
    ("AMD", "NASDAQ:AMD", "US"),
    ("Tesla SpaceX", "NASDAQ:TSLA", "US"),
]

MATERIAL_KEYWORDS = (
    "quarter", "result", "earnings", "10-q", "10-k", "8-k", "dividend", "interim", "ex-date",
    "placement", "bonus", "contract", "award", "mou", "fda", "approval", "recall", "export",
    "ban", "tariff", "spacex", "starlink", "optimus", "provident fund", "epf", "kwap",
    "upgrade", "downgrade", "price target", "buyback", "acquire", "merger", "surge", "plunge",
    "crash", "slid", "selloff", "warning", "quantum", "cryptography", "etf", "lender", "loan",
    "fed", "fomc", "boj", "ecb", "mas", "bnm", "cpi", "nonfarm", "intervention", "carry trade",
    "rate hike", "rate cut", "opec", "sanction", "hack", "liquidation",
    "季报", "业绩", "财报", "股息", "除权", "配售", "红股", "合约", "中标", "突破", "暴涨", "暴跌", "跳水",
    "警告", "抛售", "公积金", "目标价", "美联储", "央行", "加息", "降息", "干预", "非农", "新币", "日元", "欧元", "汇率",
)

MACRO_ALIASES: dict[str, str] = {
    "GOLD": "TVC:GOLD", "XAU": "TVC:GOLD", "XAUUSD": "TVC:GOLD", "黄金": "TVC:GOLD",
    "SILVER": "TVC:SILVER", "XAG": "TVC:SILVER", "XAGUSD": "TVC:SILVER", "白银": "TVC:SILVER",
    "OIL": "TVC:USOIL", "USOIL": "TVC:USOIL", "WTI": "TVC:USOIL", "原油": "TVC:USOIL",
    "BRENT": "TVC:UKOIL", "UKOIL": "TVC:UKOIL",
    # Weighted Major Currencies (USD, SGD, MYR, JPY, EUR, GBP, CNH, CHF, AUD)
    "USD": "TVC:DXY", "DXY": "TVC:DXY", "美元": "TVC:DXY", "美元指数": "TVC:DXY",
    "SGD": "FX_IDC:SGDMYR", "SGDMYR": "FX_IDC:SGDMYR", "新币": "FX_IDC:SGDMYR", "新加坡元": "FX_IDC:SGDMYR",
    "MYRSGD": "FX_IDC:SGDMYR",
    "USDSGD": "FX_IDC:USDSGD", "SGDUSD": "FX_IDC:USDSGD",
    "USDMYR": "FX_IDC:USDMYR", "MYR": "FX_IDC:USDMYR", "马币": "FX_IDC:USDMYR", "令吉": "FX_IDC:USDMYR",
    "JPY": "FX:USDJPY", "USDJPY": "FX:USDJPY", "日元": "FX:USDJPY",
    "JPYMYR": "FX_IDC:JPYMYR",
    "EUR": "FX:EURUSD", "EURUSD": "FX:EURUSD", "欧元": "FX:EURUSD",
    "EURMYR": "FX_IDC:EURMYR",
    "GBP": "FX:GBPUSD", "GBPUSD": "FX:GBPUSD", "英镑": "FX:GBPUSD",
    "CNH": "FX_IDC:USDCNH", "CNY": "FX_IDC:USDCNH", "USDCNH": "FX_IDC:USDCNH", "人民币": "FX_IDC:USDCNH",
    "CHF": "FX:USDCHF", "USDCHF": "FX:USDCHF", "瑞郎": "FX:USDCHF",
    "AUD": "FX:AUDUSD", "AUDUSD": "FX:AUDUSD", "澳元": "FX:AUDUSD",
    "BTC": "BINANCE:BTCUSDT", "BTCUSD": "BINANCE:BTCUSDT", "BTCUSDT": "BINANCE:BTCUSDT", "比特币": "BINANCE:BTCUSDT",
    "ETH": "BINANCE:ETHUSDT", "ETHUSD": "BINANCE:ETHUSDT", "ETHUSDT": "BINANCE:ETHUSDT",
    "SOL": "BINANCE:SOLUSDT", "SOLUSD": "BINANCE:SOLUSDT",
}

STATE_LOCK = threading.Lock()


def load_dotenv(env_path: Path) -> None:
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        val = v.strip().strip('"').strip("'")
        if val:
            os.environ[k.strip()] = val


def load_state() -> dict[str, Any]:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {
        "paused": False,
        "boot_demo_pushed": False,
        "scans_completed": 0,
        "alerts_pushed": 0,
        "last_scan_utc": "",
        "custom_watchlist": [],
        "seen_hashes": [],
        "symbol_cooldowns": {},
        "daily_briefs": [],
    }


def save_state(st: dict[str, Any]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    st["seen_hashes"] = st.get("seen_hashes", [])[-1000:]
    st["daily_briefs"] = st.get("daily_briefs", [])[-30:]
    STATE_FILE.write_text(json.dumps(st, ensure_ascii=False, indent=2), encoding="utf-8")


def _hash_item(text: str) -> str:
    return hashlib.sha1(text.strip().lower().encode("utf-8")).hexdigest()[:16]


def fetch_live_bursa_exchange_feed() -> list[dict[str, str]]:
    """Polls real-time market-wide Bursa Malaysia announcements across ALL 1,147 listed companies."""
    import html as _html
    import re as _re

    out: list[dict[str, str]] = []
    bmap: dict[str, Any] = {}
    if BURSA_CODES_FILE.exists():
        try:
            bmap = json.loads(BURSA_CODES_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    name_to_short = {v.get("full_name", "").upper().strip(): k for k, v in bmap.items() if v.get("full_name")}

    try:
        req = urllib.request.Request(
            "https://www.klsescreener.com/v2/announcements",
            headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/124.0 Safari/537.36"},
        )
        raw = urllib.request.urlopen(req, timeout=10).read().decode("utf-8", errors="ignore")
        blocks = _re.findall(r'<a href="(/v2/announcements/view/\d+)"[^>]*class="announcement-item">(.*?)</a>', raw, flags=_re.S)
        for path, body in blocks:
            comp_m = _re.search(r'class="company-label">(.*?)</span>', body, flags=_re.S)
            cat_m = _re.search(r'class="category-tag[^"]*">(.*?)</span>', body, flags=_re.S)
            time_m = _re.search(r'class="time-ago">(.*?)</span>', body, flags=_re.S)
            title_m = _re.search(r'class="title">(.*?)</div>', body, flags=_re.S)
            comp = _html.unescape(_re.sub(r"<[^>]+>", "", comp_m.group(1)).strip()) if comp_m else ""
            cat = _html.unescape(_re.sub(r"<[^>]+>", "", cat_m.group(1)).strip()) if cat_m else ""
            tm = _html.unescape(_re.sub(r"<[^>]+>", "", time_m.group(1)).strip()) if time_m else ""
            title = _html.unescape(_re.sub(r"\s+", " ", _re.sub(r"<[^>]+>", " ", title_m.group(1))).strip()) if title_m else ""
            short = name_to_short.get(comp.upper())
            if not short and comp:
                for full_u, sc in name_to_short.items():
                    if comp.upper() in full_u or full_u in comp.upper():
                        short = sc
                        break
            if comp and title:
                out.append({"id": path, "company": comp, "short_name": short or "", "category": cat, "time": tm, "title": title})
    except Exception as exc:
        print(f"[bursa live feed warn] {exc}", file=sys.stderr)
    return out


def _is_allowed_weighted_fx(sym: str) -> bool:
    """Returns True if non-FX or if both legs of an FX pair belong to ALLOWED_WEIGHTED_CURRENCIES."""
    u = sym.upper()
    if u == "TVC:DXY":
        return True
    if not u.startswith(("FX:", "FX_IDC:", "OANDA:")):
        return True
    pair = u.split(":", 1)[1]
    if len(pair) == 6:
        base, quote = pair[:3], pair[3:]
        return base in ALLOWED_WEIGHTED_CURRENCIES and quote in ALLOWED_WEIGHTED_CURRENCIES
    return False


def resolve_smart_symbol(raw_input: str) -> str:
    q = raw_input.strip().upper().lstrip("/").replace(".KL", "")
    q_compact = q.replace("/", "").replace("-", "").replace(" ", "")
    if q in MACRO_ALIASES:
        return MACRO_ALIASES[q]
    if q_compact in MACRO_ALIASES:
        return MACRO_ALIASES[q_compact]
    if len(q_compact) == 6 and q_compact[:3] in ALLOWED_WEIGHTED_CURRENCIES and q_compact[3:] in ALLOWED_WEIGHTED_CURRENCIES:
        fx_idc_set = {"USDMYR", "SGDMYR", "USDSGD", "USDCNH", "EURMYR", "JPYMYR", "GBPMYR", "AUDMYR"}
        return f"FX_IDC:{q_compact}" if q_compact in fx_idc_set else f"FX:{q_compact}"
    if ":" in q:
        prefix, code = q.split(":", 1)
        if prefix == "MYX" and BURSA_CODES_FILE.exists():
            bmap = json.loads(BURSA_CODES_FILE.read_text(encoding="utf-8"))
            if code in bmap:
                return f"MYX:{bmap[code]['short_name']}"
            for item in bmap.values():
                if item["code"] == code or item["code"].lstrip("0") == code.lstrip("0"):
                    return f"MYX:{item['short_name']}"
        return q

    if BURSA_CODES_FILE.exists():
        bmap = json.loads(BURSA_CODES_FILE.read_text(encoding="utf-8"))
        if q in bmap:
            return f"MYX:{bmap[q]['short_name']}"
        for item in bmap.values():
            if item["code"] == q or (q.isdigit() and item["code"].lstrip("0") == q.lstrip("0")):
                return f"MYX:{item['short_name']}"

    try:
        payload = json.dumps(
            {
                "filter": [
                    {"left": "name", "operation": "equal", "right": q},
                    {"left": "exchange", "operation": "in_range", "right": ["NASDAQ", "NYSE", "AMEX"]},
                ],
                "columns": ["name"],
                "range": [0, 1],
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            "https://scanner.tradingview.com/america/scan",
            data=payload,
            headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"},
        )
        with urllib.request.urlopen(req, timeout=6) as r:
            rows = json.loads(r.read().decode("utf-8")).get("data", [])
            if rows and rows[0].get("s"):
                return rows[0]["s"]
    except Exception:
        pass
    return f"NASDAQ:{q}"


def run_analysis_pipeline(mode: str, symbol: str = "MYX:INARI", keyword: str = "", bars: int = 105, interval: str = "1D") -> tuple[dict[str, Any], list[str]]:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    snap_path = OUTPUT_DIR / "latest_snapshot.json"

    if mode == "pulse":
        cmd = [sys.executable, str(SKILL_SCRIPTS / "market_intel.py"), "--out", str(snap_path), "--macro-radar", "--discover", "ALL", "--theme", "all_core"]
        subprocess.run(cmd, check=True)
        combined = json.loads(snap_path.read_text(encoding="utf-8"))
        chart_targets = "MYX:INARI"
    else:
        sym_resolved = resolve_smart_symbol(symbol)
        is_bursa = sym_resolved.startswith("MYX:")
        is_us_eq = sym_resolved.startswith(("NASDAQ:", "NYSE:", "AMEX:"))
        is_crypto = sym_resolved.startswith("BINANCE:") or any(x in sym_resolved for x in ("BTC", "ETH", "SOL"))
        market = "MY" if is_bursa else ("US" if is_us_eq else ("CRYPTO" if is_crypto else "MACRO"))
        short_code = sym_resolved.split(":")[-1]
        kw_en, _ = mi.resolve_news_keywords(keyword or short_code, sym_resolved)

        cmd = [sys.executable, str(SKILL_SCRIPTS / "market_intel.py"), "--out", str(snap_path), "--macro-radar", "--symbol", sym_resolved, "--market", market, "--news-keyword", kw_en]
        if is_us_eq:
            cmd.extend(["--sec-ticker", short_code])
        subprocess.run(cmd, check=True)
        combined = json.loads(snap_path.read_text(encoding="utf-8"))

        if is_bursa:
            bursa_path = OUTPUT_DIR / f"bursa_deep_{short_code.lower()}.json"
            subprocess.run(
                [sys.executable, str(SKILL_SCRIPTS / "bursa_report_analyzer.py"), "--stock", short_code, "--out", str(bursa_path)],
                check=True,
            )
            combined["bursa_deep_report"] = json.loads(bursa_path.read_text(encoding="utf-8"))
        chart_targets = sym_resolved

    card_out = subprocess.check_output(
        [sys.executable, str(SKILL_SCRIPTS / "chart_card.py"), "--symbol", chart_targets, "--interval", str(interval), "--bars", str(bars), "--out-dir", str(OUTPUT_DIR)],
        text=True,
    )
    images = json.loads(card_out).get("generated_images", [])
    return combined, images


def _build_priority_prompt_context(data: dict[str, Any]) -> dict[str, Any]:
    """Places breaking news, analyst summaries, and filings FIRST so Gemini never misses news drivers."""
    ctx: dict[str, Any] = {}
    news_bundle: dict[str, Any] = {}
    if data.get("macro_breaking_wire"):
        news_bundle["realtime_macro_gold_fx_wire_last_2h"] = data["macro_breaking_wire"][:10]
    if data.get("crypto_deep_news"):
        news_bundle["coindesk_cointelegraph_deep_summaries"] = data["crypto_deep_news"][:6]
    if data.get("moomoo_news_zh"):
        news_bundle["breaking_news_zh"] = [x for x in data["moomoo_news_zh"] if x.get("title")][:8]
    if data.get("moomoo_news_en"):
        news_bundle["breaking_news_en"] = [x for x in data["moomoo_news_en"] if x.get("title")][:8]
    if data.get("media_rss"):
        news_bundle["global_media_rss"] = [x for x in data["media_rss"] if x.get("title")][:8]
    if data.get("exchange_notices"):
        news_bundle["exchange_notices"] = [x for x in data["exchange_notices"] if x.get("title")][:5]
    if data.get("sec_edgar_filings"):
        news_bundle["sec_edgar_filings"] = data["sec_edgar_filings"]
    ctx["1_LATEST_NEWS_AND_CATALYSTS"] = news_bundle

    if "bursa_deep_report" in data:
        br = data["bursa_deep_report"]
        ctx["2_BURSA_MALAYSIA_DEEP_REPORT"] = {
            "company_profile": br.get("company_profile"),
            "investor_mentor_guide": br.get("investor_mentor_guide"),
            "quarterly_reports_8q": (br.get("quarterly_reports_8q") or [])[:4],
            "recent_dividends": (br.get("recent_dividends") or [])[:4],
            "official_bursa_announcements": (br.get("official_bursa_announcements") or [])[:4],
            "big_money_epf_insider_tracker": (br.get("big_money_epf_insider_tracker") or [])[:8],
            "expanded_news_feed": (br.get("expanded_news_feed") or [])[:8],
        }

    if data.get("quotes_and_technicals"):
        ctx["3_PRICE_AND_TECHNICALS"] = data["quotes_and_technicals"]
    if data.get("alpha_discovery"):
        ctx["3_ALPHA_DISCOVERY"] = data["alpha_discovery"]
    if data.get("macro_radar"):
        ctx["4_CROSS_ASSET_MACRO"] = data["macro_radar"].get("cross_asset_diagnostics", {})
    return ctx


GEMINI_MODEL_CASCADE = (
    "gemini-3-flash-preview",
    "gemini-3.5-flash-lite",
    "gemini-flash-lite-latest",
)


def generate_bilingual_report(data: dict[str, Any], image_path: str | None = None, alert_header: str = "") -> str:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    prefix_banner = f"{alert_header}\n\n" if alert_header else ""
    priority_ctx = _build_priority_prompt_context(data)

    if api_key:
        prompt = (
            "你是机构级跨市场首席情报分析师 (Omni-Market Chief Catalyst & Forensic Analyst)。\n"
            "【⚠️ 最高铁律：严禁只罗列冷冰冰的 RSI/EMA 技术参数！用户最核心的需求是搞懂：刚刚到底发生了什么新闻/宏观数据（如美国CPI/非农/美联储/央行政策/机构抛售）导致它剧烈波动？背后的真实博弈逻辑是什么？】\n"
            f"{'本次主动预警触发事件：' + alert_header if alert_header else ''}\n\n"
            "请仔细阅读下方 `1_LATEST_NEWS_AND_CATALYSTS`（尤其是 `realtime_macro_gold_fx_wire_last_2h` 与中英文突发快讯）以及价格技术面，用精炼犀利的中英双语（控制在 900–1300 字以内，分段清晰）回答：\n"
            "1️⃣ **📰 刚刚异动真凶 / 核心突发新闻深度归因 (What Just Happened & Why It Moved)**：\n"
            "   明确点出刚刚驱动行情的 2–3 条具体新闻或宏观数据（例如美国 CPI 通胀粘性、美联储利率表态、央行汇率干预、财报/公告等），讲清楚冲高回落或急涨急跌的因果链条！\n"
            "2️⃣ **🧠 首席逻辑研判：真趋势反转，还是数据公布后的流动性扫损/情绪错杀 (Stop-Hunt vs. Structural Shift)？**：\n"
            "   直接给出专业定性——市场是否在过度反应或扫止损？短期有没有真实的利率/流动性压制？普通散户最容易看漏的盲点是什么？（若是马股，拆解季报 QoQ/YoY、净现金 vs 债务、经营现金流 CFO、股息 Ex-Date 与 EPF 动向）。\n"
            "3️⃣ **📊 结合 TradingView 蜡烛图的实战应对策略 (Actionable Levels)**：\n"
            "   用 3–4 行结合上方三副图 K 线（EMA20/50/SMA200、波幅/成交量、RSI/MACD、关键支撑阻力）给出清晰的观察位与风控锚点（不构成买卖指令）。\n\n"
            f"DATA:\n{json.dumps(priority_ctx, ensure_ascii=False)[:8200]}"
        )
        parts: list[dict[str, Any]] = [{"text": prompt}]

        for idx, model_id in enumerate(GEMINI_MODEL_CASCADE):
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent?key={api_key}"
                cfg: dict[str, Any] = {"temperature": 0.25}
                if "gemini-3-flash" in model_id:
                    cfg["thinkingConfig"] = {"thinkingBudget": 0}
                req = urllib.request.Request(
                    url,
                    data=json.dumps({"contents": [{"parts": parts}], "generationConfig": cfg}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                )
                with urllib.request.urlopen(req, timeout=18) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                    txt = body["candidates"][0]["content"]["parts"][0]["text"].strip()
                    if len(txt) >= 120:
                        print(f"[Gemini Synthesis OK via {model_id} on try #{idx+1}, {len(txt)} chars]", flush=True)
                        return (prefix_banner + txt)[:3800]
            except Exception as exc:
                print(f"[{model_id} failover #{idx+1}] {exc}", file=sys.stderr, flush=True)
                time.sleep(0.3)

    # News-first deterministic emergency fallback (even if Google API has a global outage!)
    lines: list[str] = []
    if alert_header:
        lines.append(alert_header)
    if "bursa_deep_report" in data:
        br = data["bursa_deep_report"]
        prof = br.get("company_profile", {})
        tv = br.get("deep_financial_metrics", {})
        sh_tag = "[Shariah ✅]" if prof.get("shariah") else ""
        lines.append(f"🇲🇾 {prof.get('short_name')} ({prof.get('code')}) · RM {tv.get('close')} ({tv.get('change', 0):+.2f}%) {sh_tag}")
        lines.append("\n📰 【最新官方公告与财经新闻催化】")
        for ann in (br.get("official_bursa_announcements") or [])[:2]:
            lines.append(f"• [Bursa 公告] {ann.get('title')}: {(ann.get('detail_summary') or '')[:140]}")
        for nw in (br.get("expanded_news_feed") or [])[:4]:
            lines.append(f"• [{nw.get('source', 'News')}] {nw.get('title')}")
        lines.append("\n🧠 【核心基本面与排雷诊断】")
        for m in br.get("investor_mentor_guide", [])[:5]:
            lines.append(f"🔹 {m['pillar'].split('(')[0].strip()}: {m['snapshot']}")
    elif data.get("quotes_and_technicals"):
        q = data["quotes_and_technicals"][0]
        sig = q.get("derived_signals", {})
        lines.append(f"📈 {q.get('symbol')} · 现价 {q.get('close')} ({q.get('change', 0):+.2f}%)")
        lines.append("\n📰 【今日核心新闻与异动原因汇总】")
        for cd in (data.get("crypto_deep_news") or [])[:3]:
            lines.append(f"• [{cd.get('source')}] {cd.get('title')}\n  ↳ 摘要: {cd.get('summary_analysis', '')[:180]}")
        for nz in (data.get("moomoo_news_zh") or [])[:4]:
            if nz.get("title"):
                lines.append(f"• {nz['title']} ({nz.get('published_utc', '')[:16]})")
        for mr in (data.get("media_rss") or [])[:3]:
            if mr.get("title"):
                lines.append(f"• [{mr.get('source', 'Media')}] {mr['title']}")
        lines.append(f"\n📊 【K线关键位辅助】趋势: {sig.get('trend_zh', '')} | RSI(14)={q.get('RSI')} | EMA20={q.get('EMA20')} | S1={q.get('Pivot.M.Classic.S1')} | R1={q.get('Pivot.M.Classic.R1')}")
    else:
        lines.append("📡 全市场异动掘金扫描 (US + Bursa Malaysia)")
        disc = data.get("alpha_discovery", {})
        for lbl, key in (("🔥 美股放量突破", "us_breakout_momentum"), ("🔥 马股放量突破", "my_bursa_breakout_momentum"), ("💎 马股高ROE超卖", "my_bursa_quality_oversold"), ("💎 美股高增超卖", "us_quality_oversold")):
            items = [x for x in (disc.get(key) or []) if x.get("symbol")][:2]
            if items:
                s_txt = " , ".join(f"{it['symbol']} ({it.get('change',0):+.1f}%, RSI {it.get('RSI',0):.0f})" for it in items)
                lines.append(f"• {lbl}: {s_txt}")
    return "\n".join(lines)[:3800]


TG_MENU = {
    "inline_keyboard": [
        [
            {"text": "⚡ GOLD 5m分时", "callback_data": "TVC:GOLD|5"},
            {"text": "🥇 GOLD 日K", "callback_data": "TVC:GOLD"},
            {"text": "₿ BTC", "callback_data": "BINANCE:BTCUSDT"},
        ],
        [
            {"text": "🇸🇬🇲🇾 SGD/MYR", "callback_data": "FX_IDC:SGDMYR"},
            {"text": "🇺🇸🇲🇾 USD/MYR", "callback_data": "FX_IDC:USDMYR"},
            {"text": "🇯🇵 USD/JPY", "callback_data": "FX:USDJPY"},
            {"text": "🇪🇺 EUR/USD", "callback_data": "FX:EURUSD"},
        ],
        [{"text": "🇲🇾 INARI (深度季报)", "callback_data": "MYX:INARI"}, {"text": "🇲🇾 UWC (芯片×医疗)", "callback_data": "MYX:UWC"}],
        [{"text": "🇺🇸 NVDA", "callback_data": "NASDAQ:NVDA"}, {"text": "🚀 TSLA", "callback_data": "NASDAQ:TSLA"}, {"text": "🇲🇾 MAYBANK", "callback_data": "MYX:MAYBANK"}],
        [{"text": "💱 主流汇率看板", "callback_data": "FX_OVERVIEW"}, {"text": "🔥 全市场扫描", "callback_data": "PULSE"}, {"text": "🛰️ 哨兵状态", "callback_data": "SENTINEL_STATUS"}],
        [{"text": "👍 精准", "callback_data": "FB_GOOD"}, {"text": "🔇 太吵(自学习降权)", "callback_data": "FB_NOISY"}, {"text": "🧠 自学习大脑", "callback_data": "BRAIN_STATUS"}],
    ]
}


def send_telegram_text(chat_id: str, text: str, reply_markup: dict[str, Any] | None = None) -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token or not chat_id:
        return
    payload: dict[str, Any] = {"chat_id": chat_id, "text": text[:4050]}
    if reply_markup:
        payload["reply_markup"] = reply_markup
    try:
        req = urllib.request.Request(
            f"https://api.telegram.org/bot{token}/sendMessage",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        urllib.request.urlopen(req, timeout=15).read()
    except Exception as exc:
        print(f"[tg text warn] {exc}", file=sys.stderr)


def send_telegram_photo(image_path: str, caption: str, reply_markup: dict[str, Any] | None = None) -> dict[str, Any]:
    """
    Sends the 3-Pane TradingView Candlestick Chart PNG.
    If the deep news & fundamental analysis exceeds Telegram's 1024-char photo caption limit,
    sends the chart with a headline banner first AND immediately delivers the uncut full report below!
    """
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        return {"skipped": "TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID missing"}

    needs_followup = len(caption) > 980
    short_caption = (caption.splitlines()[0][:240] + "\n📊 传统 TradingView 三副图蜡烛图（完整新闻归因与深度拆解见下方 ⬇️）") if needs_followup else caption

    boundary = f"----OmniTG{uuid.uuid4().hex}"
    body = bytearray()

    def _field(k: str, v: str) -> None:
        body.extend(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode("utf-8"))

    _field("chat_id", chat_id)
    _field("caption", short_caption[:1020])
    if reply_markup and not needs_followup:
        _field("reply_markup", json.dumps(reply_markup))

    fn = os.path.basename(image_path)
    mime = mimetypes.guess_type(fn)[0] or "image/png"
    body.extend(f'--{boundary}\r\nContent-Disposition: form-data; name="photo"; filename="{fn}"\r\nContent-Type: {mime}\r\n\r\n'.encode("utf-8"))
    body.extend(Path(image_path).read_bytes())
    body.extend(f"\r\n--{boundary}--\r\n".encode("utf-8"))

    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendPhoto",
        data=bytes(body),
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    with urllib.request.urlopen(req, timeout=25) as r:
        photo_res = json.loads(r.read().decode("utf-8"))

    if needs_followup:
        send_telegram_text(chat_id, caption[:4000], reply_markup=reply_markup)

    return photo_res


def _push_proactive_alert(symbol: str, keyword: str, alert_banner: str, interval: str = "1D", bars: int = 105) -> bool:
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not chat_id:
        return False
    data: dict[str, Any] = {}
    try:
        data, imgs = run_analysis_pipeline("ticker", symbol=symbol, keyword=keyword, bars=bars, interval=interval)
        cap = generate_bilingual_report(data, imgs[0] if imgs else None, alert_header=alert_banner)
        if imgs:
            res = send_telegram_photo(imgs[0], cap, reply_markup=TG_MENU)
            if res.get("ok"):
                with STATE_LOCK:
                    st = load_state()
                    st["alerts_pushed"] = st.get("alerts_pushed", 0) + 1
                    save_state(st)
                print(f"[Sentinel PUSHED ({interval})] {alert_banner} ({symbol})", flush=True)
                return True
        send_telegram_text(chat_id, cap, reply_markup=TG_MENU)
        with STATE_LOCK:
            st = load_state()
            st["alerts_pushed"] = st.get("alerts_pushed", 0) + 1
            save_state(st)
        print(f"[Sentinel PUSHED TEXT-FALLBACK] {alert_banner} ({symbol})", flush=True)
        return True
    except Exception as exc:
        print(f"[Sentinel push warn {symbol}] {exc}", file=sys.stderr, flush=True)
        try:
            send_telegram_text(chat_id, f"{alert_banner}\n⚠️ 正在重连行情源，请点击下方按钮查看最新实时 K 线。", reply_markup=TG_MENU)
            return True
        except Exception:
            pass
    return False


_FAST_WIRE_TRIGGERS = (
    "cpi", "nonfarm", "payroll", "fomc", "powell", "rate hike", "rate cut", "tariff",
    "xauusd", "gold falls", "gold surges", "gold jumps", "gold drops", "gold tumbles", "gold slides", "selling pressure",
    "intervention", "boj", "ecb", "mas", "bnm",
    "现货黄金", "金价", "美国cpi", "非农", "美联储", "加息", "降息", "鲍威尔", "冲高回落", "跳水", "暴涨", "暴跌", "急跌", "拉升",
)

_MINING_NOISE = (
    "drill", "assay", "intersection", "mineralization", "exploration",
    "shareholders' meeting", "暂停申购", "lof", "mining corp", "patagonia gold", "aya gold",
)


def run_fast_intraday_flash_check() -> int:
    """
    High-efficiency 60-second radar gated by 3-Loop Self-Learning ImpactBrain:
      1. Updates learned 5m ATR% baseline per asset (Loop 2) and ONLY triggers on >= 3.1-Sigma outliers
         scoring >= adaptive threshold (e.g. 21:30 $65 Gold CPI candle = 7.1x Sigma -> 95/100!).
      2. Scores <2h macro breaking wire against real live intraday sigma BEFORE spending any Gemini quota,
         and locks each (symbol, topic) cluster for 3h so 10 outlets repeating the same news never spam!
      3. Pushes at most the #1 highest-impact event per cycle (respecting MAX_ALERTS_PER_HOUR = 2).
    """
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    with STATE_LOCK:
        st = load_state()
        paused = st.get("paused", False)
        wire_seeded = st.get("macro_wire_seeded", False)
    if not chat_id or paused:
        return 0

    now_ts = time.time()
    live_sigmas: dict[str, float] = {}
    live_closes: dict[str, float] = {}
    candidates: list[tuple[int, str, str, str, str, str, float]] = []
    # candidate tuple: (score, sym, kw, banner, interval, topic, price_now)

    # --- A. 5-Minute Intraday Candle Adaptive Sigma Detector (Loop 2 Online Volatility Learning) ---
    for sym, label_zh, _, _, _ in FAST_FLASH_TARGETS:
        try:
            bars5 = cc.fetch_tv_ohlcv(sym, "5", 7)
        except Exception:
            continue
        if len(bars5) < 3:
            continue

        live_closes[sym] = float(bars5[-1]["c"])
        with STATE_LOCK:
            st = load_state()
            base_atr = ib.update_learned_5m_atr(st, sym, bars5)
            save_state(st)

        recent_bars = [b for b in bars5[-2:] if 0 <= (now_ts - b["ts"]) <= 780]
        if not recent_bars:
            continue

        best_bar = max(recent_bars, key=lambda b: (b["h"] - b["l"]) / max(b["o"], 1e-9))
        o, h, l, c = best_bar["o"], best_bar["h"], best_bar["l"], best_bar["c"]
        if o <= 0:
            continue
        rng_abs = h - l
        body_abs = c - o
        rng_pct = (rng_abs / o) * 100.0
        body_pct = (abs(body_abs) / o) * 100.0

        ref_open_15m = bars5[-3]["o"]
        move15_abs = bars5[-1]["c"] - ref_open_15m
        move15_pct = (abs(move15_abs) / max(ref_open_15m, 1e-9)) * 100.0

        live_sigmas[sym] = round(max(rng_pct / max(base_atr, 0.04), move15_pct / max(base_atr * 1.6, 0.06)), 2)

        with STATE_LOCK:
            st = load_state()
            approved, score, sigma, _ = ib.evaluate_intraday_shock(st, sym, rng_pct, body_pct, move15_pct, base_atr, now_ts)
            save_state(st)
        if not approved:
            continue

        bar_myt = (dt.datetime.fromtimestamp(best_bar["ts"], tz=dt.timezone.utc) + dt.timedelta(hours=8)).strftime("%H:%M")
        is_fx = sym.startswith(("FX:", "FX_IDC:", "OANDA:"))
        px_fmt = (lambda v: f"{v:.4f}" if (is_fx and abs(v) < 20) else (f"{v:.3f}" if is_fx else f"{v:,.2f}"))
        if abs(body_abs) < rng_abs * 0.55:
            action_desc = f"冲高回落/双向巨震 ({sigma:.1f}σ)！5m振幅 {px_fmt(rng_abs)} ({rng_pct:.2f}%，高 {px_fmt(h)} → 低 {px_fmt(l)}，现报 {px_fmt(c)})"
        else:
            dir_lbl = "短线急拉 🚀" if (body_abs if body_pct >= move15_pct else move15_abs) > 0 else "短线急杀 ⚠️"
            delta_v = body_abs if body_pct >= move15_pct else move15_abs
            delta_p = (delta_v / o) * 100.0
            action_desc = f"{dir_lbl} ({sigma:.1f}σ · {delta_p:+.2f}% / 振幅 {px_fmt(rng_abs)}，现报 {px_fmt(c)})"

        flash_banner = f"⚡ 【自学习影响力 {score}/100 · {label_zh} ({bar_myt}) 异常巨震预警】\n🔥 {action_desc}"
        candidates.append((score, sym, sym.split(":")[-1], flash_banner, "5", "INTRADAY_SIGMA_SHOCK", c))

    # --- B. 60-Second Real-Time Macro Wire (MUST pass ImpactBrain + real market reaction check!) ---
    wire_items = mi.fetch_macro_live_wire(limit=10)
    if not wire_seeded:
        with STATE_LOCK:
            st = load_state()
            st["seen_hashes"] = list(set(st.get("seen_hashes", []) + [_hash_item(w["title"]) for w in wire_items if w.get("title")]))
            st["macro_wire_seeded"] = True
            save_state(st)
    else:
        for w in wire_items:
            title = (w.get("title") or "").strip()
            if not title:
                continue
            hw = _hash_item(title)
            with STATE_LOCK:
                st = load_state()
                if hw in st.get("seen_hashes", []):
                    continue
                st.setdefault("seen_hashes", []).append(hw)
                save_state(st)

            t_low = title.lower()
            if any(nw in t_low for nw in _MINING_NOISE) or not any(tr in t_low for tr in _FAST_WIRE_TRIGGERS):
                continue

            if any(j in t_low for j in ("yen", "boj", "jpy", "日元", "日本央行")):
                target_sym, target_kw, tf = "FX:USDJPY", "Japanese Yen BOJ", "15"
            elif any(e in t_low for e in ("euro", "ecb", "欧元", "欧洲央行")):
                target_sym, target_kw, tf = "FX:EURUSD", "Euro ECB", "15"
            elif any(s in t_low for s in ("singapore dollar", "mas", "新币")):
                target_sym, target_kw, tf = "FX_IDC:SGDMYR", "Singapore Dollar MAS", "15"
            elif any(m in t_low for m in ("ringgit", "bnm", "马币", "令吉")):
                target_sym, target_kw, tf = "FX_IDC:USDMYR", "Malaysia Ringgit BNM", "15"
            else:
                target_sym, target_kw, tf = "TVC:GOLD", "spot gold XAUUSD Fed CPI", "5"

            src_name = w.get("source", "LiveWire")
            with STATE_LOCK:
                st = load_state()
                approved, score, topic, _ = ib.evaluate_news_impact(
                    st,
                    title=title,
                    symbol=target_sym,
                    keyword=target_kw,
                    source=src_name,
                    is_official_filing=False,
                    intraday_sigma=live_sigmas.get(target_sym, 0.0),
                    now_ts=now_ts,
                )
                save_state(st)
            if approved:
                wire_banner = f"🚨 【自学习影响力 {score}/100 · 重磅宏观快讯 ({src_name})】\n📰 {title}"
                candidates.append((score, target_sym, target_kw, wire_banner, tf, topic, live_closes.get(target_sym, 0.0)))

    if not candidates:
        return 0

    # Push ONLY the single highest-scoring candidate to avoid bursts and save Gemini quota!
    candidates.sort(key=lambda x: x[0], reverse=True)
    best_score, best_sym, best_kw, best_banner, best_tf, best_topic, best_px = candidates[0]
    if _push_proactive_alert(best_sym, best_kw, best_banner, interval=best_tf, bars=84):
        with STATE_LOCK:
            st = load_state()
            ib.record_approved_push(st, best_sym, best_topic, "FlashRadar", best_score, best_px, now_ts)
            save_state(st)
        return 1
    return 0


def _seed_initial_state_if_needed(push_demo: bool = True) -> None:
    with STATE_LOCK:
        st = load_state()
        first_boot = not st.get("boot_demo_pushed", False)
    if not first_boot:
        return

    seed_hashes: list[str] = []
    for kw, _, _ in NEWS_WATCH_TARGETS[:6]:
        for ntype in (1, 2):
            for item in mi.fetch_moomoo_feed(kw, ntype, "en", 5):
                if item.get("title"):
                    seed_hashes.append(_hash_item(item["title"]))
    for w in mi.fetch_macro_live_wire(limit=12):
        if w.get("title"):
            seed_hashes.append(_hash_item(w["title"]))
    for bann in fetch_live_bursa_exchange_feed():
        seed_hashes.append(_hash_item(bann["id"]))
    with STATE_LOCK:
        st = load_state()
        st["seen_hashes"] = list(set(st.get("seen_hashes", []) + seed_hashes))
        st["boot_demo_pushed"] = True
        st["macro_wire_seeded"] = True
        ib.ensure_brain(st)
        save_state(st)

    if push_demo:
        _push_proactive_alert(
            "BINANCE:BTCUSDT",
            "Bitcoin",
            "🚨 【24/7 新闻归因哨兵 · 今日 BTC 异动深度复盘】",
        )


def run_single_sentinel_cycle(cycle: int = 3) -> int:
    """
    Executes market-wide Bursa/News/Price/Discovery/Briefing scan gated by ImpactBrain:
      • First fetches live batch quotes & runs Loop 1 autonomous 40m post-alert follow-through audits!
      • Scores every filing, news article, and breakout (0-100) using real price/volume confirmation.
      • Rejects low-impact chatter BEFORE calling Gemini (0 wasted quota), pushing at most 1 top event per cycle.
    """
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    with STATE_LOCK:
        st = load_state()
        st["scans_completed"] = st.get("scans_completed", 0) + 1
        st["last_scan_utc"] = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        paused = st.get("paused", False)
        custom_syms: list[str] = list(st.get("custom_watchlist", []))
        ib.ensure_brain(st)
        save_state(st)

    if not chat_id or paused:
        return 0

    now_ts = time.time()
    active_watch_symbols = list(dict.fromkeys(CORE_WATCH_SYMBOLS + custom_syms))

    # Fetch live quotes FIRST so news impact scoring can verify real price/volume reaction & run Loop 1 audits!
    quotes = mi.fetch_tv_quotes(active_watch_symbols, is_equity=True)
    quote_map: dict[str, dict[str, Any]] = {q["symbol"]: q for q in quotes if q.get("symbol")}
    live_price_map: dict[str, float] = {
        s: float(q["close"]) for s, q in quote_map.items() if isinstance(q.get("close"), (int, float))
    }

    with STATE_LOCK:
        st = load_state()
        audited_n = ib.run_autonomous_post_alert_audits(st, live_price_map, now_ts)
        if audited_n > 0:
            save_state(st)
            print(f"[ImpactBrain Loop-1] Audited {audited_n} past alerts against realized market follow-through.", flush=True)

    candidates: list[tuple[int, str, str, str, str, str, float]] = []
    # (score, symbol, keyword, banner, topic, source, current_price)

    # --- 0. Live Market-Wide Bursa Malaysia Official Announcements (ALL 1,147 Stocks) ---
    for bann in fetch_live_bursa_exchange_feed():
        h_b = _hash_item(bann["id"])
        with STATE_LOCK:
            st = load_state()
            if h_b in st.get("seen_hashes", []):
                continue
            st.setdefault("seen_hashes", []).append(h_b)
            save_state(st)
        if not bann.get("short_name"):
            continue
        short_b = bann["short_name"]
        sym_b = f"MYX:{short_b}"
        full_title = f"{bann['category']}: {bann['title']}"
        qb = quote_map.get(sym_b, {})
        with STATE_LOCK:
            st = load_state()
            approved, score, topic, _ = ib.evaluate_news_impact(
                st,
                title=full_title,
                symbol=sym_b,
                keyword=short_b,
                source="BursaFiling",
                is_official_filing=True,
                daily_change_pct=qb.get("change"),
                rel_vol=qb.get("relative_volume_10d_calc"),
                now_ts=now_ts,
            )
            save_state(st)
        if approved:
            banner_b = (
                f"🏛️ 【自学习影响力 {score}/100 · Bursa 马股重大官方公告 ({bann['time']})】\n"
                f"📌 {bann['company']} ({short_b}) · [{bann['category']}]\n📄 {bann['title']}"
            )
            candidates.append((score, sym_b, short_b, banner_b, topic, "BursaFiling", float(qb.get("close") or 0.0)))

    # --- 1. Breaking News & Official Notices (Verified Against Actual Stock/Asset Price & Volume Reaction!) ---
    for kw, sym, mkt_tag in NEWS_WATCH_TARGETS:
        items = mi.fetch_moomoo_feed(kw, 1, "en", 3)
        if mkt_tag == "MACRO":
            _, kw_zh = mi.resolve_news_keywords(kw, sym)
            items = mi.fetch_moomoo_feed(kw_zh, 1, "zh-CN", 3) + items
        else:
            items = mi.fetch_moomoo_feed(kw, 2, "en", 3) + items

        q_asset = quote_map.get(sym, {})
        for it in items:
            title = (it.get("title") or "").strip()
            if not title or "error" in it:
                continue
            h = _hash_item(title)
            with STATE_LOCK:
                st = load_state()
                if h in st.get("seen_hashes", []):
                    continue
                st.setdefault("seen_hashes", []).append(h)
                approved, score, topic, _ = ib.evaluate_news_impact(
                    st,
                    title=title,
                    symbol=sym,
                    keyword=kw,
                    source="MoomooWire",
                    is_official_filing=False,
                    daily_change_pct=q_asset.get("change"),
                    rel_vol=q_asset.get("relative_volume_10d_calc"),
                    now_ts=now_ts,
                )
                save_state(st)
            if approved:
                banner_n = f"🚨 【自学习影响力 {score}/100 · 市场验证高影响新闻】\n📰 {title}"
                candidates.append((score, sym, kw, banner_n, topic, "MoomooWire", float(q_asset.get("close") or 0.0)))
                break

    # --- 2. High-Conviction Daily Price / Volume Breakouts (Strict ImpactBrain Thresholds) ---
    for q in quotes:
        sym = q.get("symbol", "")
        chg = q.get("change")
        rsi = q.get("RSI")
        rvol = q.get("relative_volume_10d_calc")
        px_now = float(q.get("close") or 0.0)
        if not sym or not isinstance(chg, (int, float)) or not _is_allowed_weighted_fx(sym):
            continue

        is_fx = sym == "TVC:DXY" or sym.startswith(("FX_IDC:", "FX:", "OANDA:"))
        is_gold_silver = sym in ("TVC:GOLD", "TVC:SILVER")
        is_commodity = sym.startswith("TVC:") and not is_fx
        low_vol_fx = sym in ("TVC:DXY", "FX_IDC:USDMYR", "FX_IDC:SGDMYR", "FX_IDC:USDSGD", "FX:EURUSD", "FX_IDC:USDCNH")
        fx_move_thresh = 0.65 if low_vol_fx else 0.90

        raw_score = 0
        trigger_reason = ""
        if is_fx and abs(chg) >= fx_move_thresh:
            raw_score = min(94, int(76 + (abs(chg) - fx_move_thresh) * 18))
            direction = "显著走强 🚀" if chg > 0 else "急挫异动 ⚠️"
            trigger_reason = f"💱 【自学习影响力 {raw_score}/100 · 主流权重汇率大级别异动】{sym} 日内{direction} ({chg:+.2f}%)"
        elif is_gold_silver and abs(chg) >= 1.50:
            raw_score = min(95, int(77 + (abs(chg) - 1.50) * 8))
            direction = "强势拉升 🚀" if chg > 0 else "显著回落 ⚠️"
            trigger_reason = f"🥇 【自学习影响力 {raw_score}/100 · 贵金属大级别趋势异动】{sym} 日内{direction} ({chg:+.2f}%)"
        elif (is_commodity and abs(chg) >= 2.5) or (not is_fx and not is_commodity and abs(chg) >= 5.0):
            raw_score = min(94, int(77 + abs(chg) * 1.5))
            direction = "大幅拉升 🚀" if chg > 0 else "急跌异动 ⚠️"
            trigger_reason = f"⚡ 【自学习影响力 {raw_score}/100 · 大级别价格异动】{sym} 日内{direction} ({chg:+.2f}%)"
        elif not is_fx and isinstance(rvol, (int, float)) and rvol >= 2.8 and abs(chg) >= 3.5:
            raw_score = min(92, int(76 + rvol * 3))
            trigger_reason = f"🔥 【自学习影响力 {raw_score}/100 · 机构异常爆量异动】{sym} 量比达 10日均量 {rvol:.1f}x ({chg:+.2f}%)"
        elif isinstance(rsi, (int, float)) and (rsi <= 23.0 or rsi >= 80.0):
            raw_score = 78
            zone = "极端超卖区 (RSI<=23)" if rsi <= 23.0 else "极端超买区 (RSI>=80)"
            trigger_reason = f"📊 【自学习影响力 {raw_score}/100 · RSI 极端失衡信号】{sym} 进入{zone} (RSI {rsi:.1f})"

        if raw_score > 0:
            with STATE_LOCK:
                st = load_state()
                ok_gov, _ = ib.check_rate_governors(st, sym, "DAILY_PRICE_REGIME", raw_score, now_ts)
                if not ok_gov:
                    ib.ensure_brain(st)["stats"]["noise_intercepted"] += 1
                    save_state(st)
            if ok_gov:
                candidates.append((raw_score, sym, sym.split(":")[-1], trigger_reason, "DAILY_PRICE_REGIME", "PriceAction", px_now))

    # --- 3. Open-Universe Alpha Discovery (Only Top Institutional Volume Breakouts) ---
    if cycle % 4 == 0:
        disc = mi.discover_opportunities("ALL", limit_per_bucket=2)
        disc_cands = (disc.get("my_bursa_breakout_momentum") or []) + (disc.get("us_breakout_momentum") or [])
        for cand in disc_cands:
            csym = cand.get("symbol", "")
            crvol = cand.get("relative_volume_10d_calc") or 0
            cchg = cand.get("change") or 0
            if csym and crvol >= 3.5 and cchg >= 6.5:
                day_key = f"disc_{csym}_{dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d')}"
                h_disc = _hash_item(day_key)
                d_score = min(90, int(76 + crvol * 2))
                with STATE_LOCK:
                    st = load_state()
                    seen_d = h_disc in st.get("seen_hashes", [])
                    ok_gov, _ = ib.check_rate_governors(st, csym, "ALPHA_BREAKOUT", d_score, now_ts)
                    if not seen_d and ok_gov:
                        st.setdefault("seen_hashes", []).append(h_disc)
                        save_state(st)
                if not seen_d and ok_gov:
                    candidates.append((
                        d_score,
                        csym,
                        csym.split(":")[-1],
                        f"💎 【自学习影响力 {d_score}/100 · 全市场爆量黑马】{csym} 今日放量 {crvol:.1f}x 大涨 {cchg:+.2f}%！",
                        "ALPHA_BREAKOUT",
                        "Discovery",
                        float(cand.get("close") or 0.0),
                    ))
                    break

    alerts_this_cycle = 0
    if candidates:
        candidates.sort(key=lambda x: x[0], reverse=True)
        top_score, top_sym, top_kw, top_banner, top_topic, top_src, top_px = candidates[0]
        if _push_proactive_alert(top_sym, top_kw, top_banner):
            with STATE_LOCK:
                st = load_state()
                ib.record_approved_push(st, top_sym, top_topic, top_src, top_score, top_px, now_ts)
                save_state(st)
            alerts_this_cycle += 1

    # --- 4. Scheduled Daily Briefings (08:30 MYT & 17:15 MYT — Guaranteed Twice-Daily Anchors) ---
    now_myt = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=8)
    day_str = now_myt.strftime("%Y-%m-%d")
    slot = ""
    if (now_myt.hour == 8 and now_myt.minute >= 20) or (now_myt.hour == 9) or (now_myt.hour == 10 and now_myt.minute <= 30):
        slot = f"{day_str}_morning_us_close"
        banner = "🌅 【每日 08:30 早盘自动简报 · 美股收盘与开盘前瞻】"
    elif (now_myt.hour == 17 and now_myt.minute >= 10) or (now_myt.hour == 18):
        slot = f"{day_str}_evening_bursa_close"
        banner = "🌇 【每日 17:15 马股收盘自动复盘 · 全市场异动汇总】"

    if slot:
        with STATE_LOCK:
            st = load_state()
            already_sent = slot in st.get("daily_briefs", [])
        if not already_sent:
            pdata, pimgs = run_analysis_pipeline("pulse")
            if pimgs:
                pcap = generate_bilingual_report(pdata, pimgs[0], alert_header=banner)
                if send_telegram_photo(pimgs[0], pcap, reply_markup=TG_MENU).get("ok"):
                    with STATE_LOCK:
                        st = load_state()
                        st.setdefault("daily_briefs", []).append(slot)
                        save_state(st)
                    alerts_this_cycle += 1
    return alerts_this_cycle


def autonomous_sentinel_worker(push_boot_demo: bool = True) -> None:
    print("🛰️ 24/7 High-Speed Sentinel Thread STARTED (60s Intraday Flash Radar + 180s Full Market Scan)...", flush=True)
    _seed_initial_state_if_needed(push_demo=push_boot_demo)
    try:
        run_fast_intraday_flash_check()
        run_single_sentinel_cycle(cycle=3)
    except Exception as init_err:
        print(f"[Sentinel initial cycle warn] {init_err}", file=sys.stderr, flush=True)
    tick = 0
    while True:
        try:
            time.sleep(FAST_FLASH_INTERVAL_SEC)
            tick += 1
            run_fast_intraday_flash_check()
            if tick % FULL_SCAN_EVERY_N_TICKS == 0:
                run_single_sentinel_cycle(cycle=tick // FULL_SCAN_EVERY_N_TICKS)
        except Exception as loop_err:
            print(f"[Sentinel loop error] {loop_err}", file=sys.stderr, flush=True)
            time.sleep(10)


def _handle_single_telegram_update(u: dict[str, Any]) -> None:
    if "message" in u:
        chat_id = str(u["message"]["chat"]["id"])
        txt = (u["message"].get("text") or "").strip()
    elif "callback_query" in u:
        cq = u["callback_query"]
        chat_id = str(cq["message"]["chat"]["id"])
        txt = (cq.get("data") or "").strip()
        tok = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
        if tok and cq.get("id"):
            try:
                ack_req = urllib.request.Request(
                    f"https://api.telegram.org/bot{tok}/answerCallbackQuery",
                    data=json.dumps({"callback_query_id": cq["id"]}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                )
                urllib.request.urlopen(ack_req, timeout=5).read()
            except Exception:
                pass
    else:
        return
    if not txt:
        return

    allowed_owner = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if allowed_owner and chat_id != allowed_owner:
        return

    os.environ["TELEGRAM_CHAT_ID"] = chat_id
    with STATE_LOCK:
        st_bind = load_state()
        if st_bind.get("bound_chat_id") != chat_id:
            st_bind["bound_chat_id"] = chat_id
            save_state(st_bind)
    low = txt.lower().strip()

    if low in ("/start", "start", "/help", "help"):
        send_telegram_text(
            chat_id,
            "🛰️ Omni-Market 24/7 全自动监控哨兵已绑定你的手机！\n\n"
            "✅ 主动推送已开启（无需你提问，全天候自动巡检）：\n"
            "• 🏛️ 全马股 1,147 家公司实时官方季报 / 股息除权 / 重大合约 / EPF 大额买卖\n"
            "• 🇺🇸 美股 SEC 8-K/10-Q 与半导体/马斯克太空链/医疗突发新闻\n"
            "• ⚡ 黄金/白银/原油/马币/BTC 急涨急跌与新闻真凶深度归因\n"
            "• 🔥 全市场爆量黑马自动掘金 + 每日 08:30 & 17:15 早晚复盘\n\n"
            "🛠️ 实用控制指令：\n"
            "• `/sentinel` 查看哨兵状态 | `/watchlist` 查看重点盯盘池\n"
            "• `/watch 5292` 或 `/watch RKLB` 添加新股票进 24/7 盯盘\n"
            "• `/pause` 暂停打扰 | `/resume` 恢复自动推送",
            reply_markup=TG_MENU,
        )
        return

    if low.startswith("/watch ") or low.startswith("watch "):
        arg = txt.split(None, 1)[1].strip()
        resolved = resolve_smart_symbol(arg)
        if not _is_allowed_weighted_fx(resolved):
            send_telegram_text(
                chat_id,
                f"🚫 已自动过滤非权重小币种 `{resolved}`（系统仅覆盖 USD/EUR/JPY/GBP/SGD/MYR/CNH/CHF/AUD/CAD 核心权重货币）。",
                reply_markup=TG_MENU,
            )
            return
        with STATE_LOCK:
            st = load_state()
            cw = st.setdefault("custom_watchlist", [])
            if resolved not in cw:
                cw.append(resolved)
                save_state(st)
        send_telegram_text(chat_id, f"✅ 已将 `{resolved}` 加入 24/7 重点自动盯盘池！", reply_markup=TG_MENU)
        return

    if txt in ("/fx", "FX", "FX_OVERVIEW", "汇率"):
        fx_syms = [s for s, _ in WEIGHTED_FX_BOARD]
        fx_rows = {r.get("symbol"): r for r in mi.fetch_tv_quotes(fx_syms, is_equity=False)}
        board_lines = [
            "💱 【全球核心权重货币实时汇率看板】",
            "（仅保留 USD/SGD/MYR/JPY/EUR/GBP/CNH/CHF/AUD 主流权重币种，已剔除无权重小国货币）\n",
        ]
        for fsym, flbl in WEIGHTED_FX_BOARD:
            r = fx_rows.get(fsym, {})
            px = r.get("close")
            chg = r.get("change") or 0.0
            rsi = r.get("RSI")
            tr = (r.get("derived_signals") or {}).get("trend_zh", "")
            if isinstance(px, (int, float)):
                px_s = f"{px:.3f}" if px >= 20 else f"{px:.4f}"
                rsi_s = f"RSI {rsi:.0f}" if isinstance(rsi, (int, float)) else ""
                arrow = "🟢" if chg > 0 else ("🔴" if chg < 0 else "⚪")
                board_lines.append(f"{arrow} {flbl}: `{px_s}` ({chg:+.2f}%) · {rsi_s} {tr}")
        board_lines.append("\n👇 点击下方货币按钮或直接发 `SGD` / `USDSGD` / `JPY` / `EUR` / `GBP` / `CNH` 即可生成三副图 K 线与央行逻辑深度拆解：")
        send_telegram_text(chat_id, "\n".join(board_lines), reply_markup=TG_MENU)
        return

    if low.startswith("/unwatch "):
        arg = txt.split(None, 1)[1].strip()
        resolved = resolve_smart_symbol(arg)
        with STATE_LOCK:
            st = load_state()
            cw = st.get("custom_watchlist", [])
            st["custom_watchlist"] = [x for x in cw if x != resolved]
            save_state(st)
        send_telegram_text(chat_id, f"🗑️ 已从自定义盯盘池移除 `{resolved}`。")
        return

    if low == "/watchlist":
        with STATE_LOCK:
            st = load_state()
            cw = st.get("custom_watchlist", [])
        send_telegram_text(
            chat_id,
            "📋 【当前 24/7 实时盯盘覆盖】\n"
            f"• 全市场公告雷达：Bursa Malaysia 全部 1,147 家上市公司实时季报/派息/EPF/合约\n"
            f"• 核心盯盘池 ({len(CORE_WATCH_SYMBOLS)} 个)：{', '.join(CORE_WATCH_SYMBOLS)}\n"
            f"• 你的自定义加选 ({len(cw)} 个)：{', '.join(cw) if cw else '暂无（发 /watch 代码 即可添加）'}",
            reply_markup=TG_MENU,
        )
        return

    if txt in ("/sentinel", "SENTINEL_STATUS"):
        with STATE_LOCK:
            st = load_state()
        status_emoji = "⏸️ 已暂停" if st.get("paused") else "🟢 24/7 实时巡检运行中"
        cw = st.get("custom_watchlist", [])
        send_telegram_text(
            chat_id,
            f"🛰️ 【24/7 自动哨兵运行面板】\n"
            f"• 当前状态：{status_emoji}\n"
            f"• 已完成巡检：{st.get('scans_completed', 0)} 次\n"
            f"• 已主动推送：{st.get('alerts_pushed', 0)} 条重要提醒\n"
            f"• 最近巡检时间：{st.get('last_scan_utc') or '刚刚启动'}\n"
            f"• 监控覆盖：全马股 1,147 家实时公告 + {len(CORE_WATCH_SYMBOLS)+len(cw)} 只核心盯盘股 + 金银油汇币\n\n"
            f"指令：发 /watch 代码 加自选 | /pause 暂停 | /resume 恢复",
            reply_markup=TG_MENU,
        )
        return

    if txt in ("/brain", "BRAIN_STATUS", "大脑"):
        with STATE_LOCK:
            st = load_state()
            msg_b = ib.format_brain_report(st)
            save_state(st)
        send_telegram_text(chat_id, msg_b, reply_markup=TG_MENU)
        return

    if txt in ("FB_GOOD", "FB_NOISY"):
        with STATE_LOCK:
            st = load_state()
            fb_reply = ib.apply_user_feedback(st, is_positive=(txt == "FB_GOOD"))
            save_state(st)
        send_telegram_text(chat_id, fb_reply, reply_markup=TG_MENU)
        return

    if low in ("/strict", "/normal"):
        new_th = 82 if low == "/strict" else 76
        with STATE_LOCK:
            st = load_state()
            ib.ensure_brain(st)["global_min_score"] = new_th
            save_state(st)
        mode_lbl = "极致精选模式 (≥82/100 分重磅才推)" if new_th == 82 else "标准精选模式 (≥76/100 分高影响才推)"
        send_telegram_text(chat_id, f"🎯 已切换为 **{mode_lbl}**！低影响杂音将直接本地拦截，0 额度消耗。", reply_markup=TG_MENU)
        return

    if low == "/pause":
        with STATE_LOCK:
            st = load_state()
            st["paused"] = True
            save_state(st)
        send_telegram_text(chat_id, "⏸️ 已暂停主动推送（发 /resume 恢复 24/7 自动推送）。")
        return

    if low == "/resume":
        with STATE_LOCK:
            st = load_state()
            st["paused"] = False
            save_state(st)
        send_telegram_text(chat_id, "▶️ 已恢复 24/7 全天候主动监控推送！")
        return

    tf_req = "1D"
    sym_req = txt
    if "|" in txt:
        sym_req, tf_req = [p.strip() for p in txt.split("|", 1)]
    else:
        parts_q = txt.split()
        if len(parts_q) == 2 and parts_q[1].lower() in ("1m", "5m", "15m", "30m", "1h", "4h", "1d", "5", "15", "60", "240"):
            sym_req = parts_q[0]
            tf_map = {"1m": "1", "5m": "5", "15m": "15", "30m": "30", "1h": "60", "4h": "240", "1d": "1D"}
            tf_req = tf_map.get(parts_q[1].lower(), parts_q[1].upper())

    tf_lbl = f" ({tf_req}m 极速分时)" if tf_req.isdigit() else ""
    send_telegram_text(chat_id, f"⏳ 正在拉取 {sym_req}{tf_lbl} 的最新突发快讯、宏观真凶与 TradingView 蜡烛图...")
    try:
        if sym_req in ("/pulse", "PULSE"):
            data, imgs = run_analysis_pipeline("pulse")
        else:
            use_bars = 84 if tf_req.isdigit() else 105
            data, imgs = run_analysis_pipeline("ticker", symbol=sym_req, bars=use_bars, interval=tf_req)
        if imgs:
            cap = generate_bilingual_report(data, imgs[0])
            send_telegram_photo(imgs[0], cap, reply_markup=TG_MENU)
    except Exception as task_err:
        send_telegram_text(chat_id, f"⚠️ 未找到该标的或连接超时 ({task_err})，请试试输入如 GOLD 5m, XAUUSD, BTC, SGD, INARI, NVDA。", reply_markup=TG_MENU)


def drain_telegram_updates_once() -> None:
    """Processes any queued Telegram commands/button taps during serverless cloud cron runs."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        return
    with STATE_LOCK:
        st = load_state()
        offset = int(st.get("telegram_offset", 0))
    try:
        with urllib.request.urlopen(f"https://api.telegram.org/bot{token}/getUpdates?timeout=1&offset={offset}", timeout=8) as r:
            updates = json.loads(r.read().decode("utf-8")).get("result", [])
        for u in updates:
            offset = u["update_id"] + 1
            _handle_single_telegram_update(u)
        if updates:
            try:
                urllib.request.urlopen(f"https://api.telegram.org/bot{token}/getUpdates?timeout=0&offset={offset}", timeout=5).read()
            except Exception:
                pass
        with STATE_LOCK:
            st = load_state()
            st["telegram_offset"] = offset
            save_state(st)
    except Exception as exc:
        print(f"[drain tg warn] {exc}", file=sys.stderr)


def listen_telegram_bot(max_runtime_sec: int = 0) -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        print("Error: TELEGRAM_BOT_TOKEN missing in .env", file=sys.stderr)
        sys.exit(1)

    deadline = (time.monotonic() + max_runtime_sec) if max_runtime_sec > 0 else 0.0
    print(f"🤖 Interactive Telegram Listener READY (max_runtime={max_runtime_sec or 'infinite'}s)...", flush=True)
    with STATE_LOCK:
        offset = int(load_state().get("telegram_offset", 0))
    while True:
        if deadline and time.monotonic() >= deadline:
            print("🔄 Cloud shift max-runtime reached; exiting cleanly to save state & relay next shift.", flush=True)
            break
        poll_timeout = 25
        if deadline:
            poll_timeout = max(1, min(25, int(deadline - time.monotonic())))
        try:
            with urllib.request.urlopen(f"https://api.telegram.org/bot{token}/getUpdates?timeout={poll_timeout}&offset={offset}", timeout=poll_timeout + 8) as r:
                updates = json.loads(r.read().decode("utf-8")).get("result", [])
            for u in updates:
                offset = u["update_id"] + 1
                with STATE_LOCK:
                    st = load_state()
                    st["telegram_offset"] = offset
                    save_state(st)
                _handle_single_telegram_update(u)
            if updates:
                try:
                    urllib.request.urlopen(f"https://api.telegram.org/bot{token}/getUpdates?timeout=0&offset={offset}", timeout=5).read()
                except Exception:
                    pass
        except KeyboardInterrupt:
            break
        except Exception as exc:
            print(f"[poll retry] {exc}", file=sys.stderr, flush=True)
            time.sleep(3)


def _start_optional_healthcheck_server() -> None:
    """Starts a lightweight HTTP healthcheck endpoint if PORT is set (for Render/Railway/Koyeb/HF Spaces free cloud hosting)."""
    port_str = os.environ.get("PORT", "").strip()
    if not port_str.isdigit():
        return
    import http.server

    class _HealthHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "ok", "service": "omni-market-sentinel-24-7"}).encode("utf-8"))

        def log_message(self, format: str, *args: Any) -> None:
            return

    srv = http.server.ThreadingHTTPServer(("0.0.0.0", int(port_str)), _HealthHandler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    print(f"🌐 Cloud Healthcheck HTTP Server listening on port {port_str}", flush=True)


def main() -> None:
    load_dotenv(ROOT_DIR / ".env")
    if not os.environ.get("TELEGRAM_CHAT_ID", "").strip():
        cached_cid = str(load_state().get("bound_chat_id") or "").strip()
        if cached_cid:
            os.environ["TELEGRAM_CHAT_ID"] = cached_cid
    parser = argparse.ArgumentParser(description="Omni-Market 24/7 Autonomous Sentinel & Telegram Bot")
    parser.add_argument("--mode", choices=["ticker", "pulse"], default="ticker")
    parser.add_argument("--symbol", default="MYX:INARI")
    parser.add_argument("--keyword", default="")
    parser.add_argument("--bars", type=int, default=105)
    parser.add_argument("--interval", default="1D", help="Chart timeframe: 1D, 5, 15, 60, 240")
    parser.add_argument("--listen-telegram", action="store_true", help="Run persistent 24/7 Autonomous Push Sentinel + Interactive Bot")
    parser.add_argument("--max-runtime", type=int, default=0, help="Graceful max runtime in seconds for continuous cloud shifts (0 = infinite)")
    parser.add_argument("--sentinel-once", action="store_true", help="Run 1 stateless cloud Sentinel pass + drain Telegram queue")
    args = parser.parse_args()

    if args.sentinel_once:
        _seed_initial_state_if_needed(push_demo=False)
        drain_telegram_updates_once()
        run_fast_intraday_flash_check()
        pushed = run_single_sentinel_cycle(cycle=3)
        print(f"✅ Cloud Sentinel pass completed (alerts_pushed={pushed}).")
        return

    if args.listen_telegram:
        _start_optional_healthcheck_server()
        t_sentinel = threading.Thread(
            target=autonomous_sentinel_worker,
            kwargs={"push_boot_demo": args.max_runtime == 0},
            daemon=True,
        )
        t_sentinel.start()
        listen_telegram_bot(max_runtime_sec=args.max_runtime)
        return

    data, imgs = run_analysis_pipeline(args.mode, symbol=args.symbol, keyword=args.keyword, bars=args.bars, interval=args.interval)
    chart_png = imgs[0] if imgs else None
    report_text = generate_bilingual_report(data, chart_png)
    print(report_text)
    if chart_png:
        tg = send_telegram_photo(chart_png, report_text, reply_markup=TG_MENU)
        print("📲 Telegram Delivery:", json.dumps(tg, ensure_ascii=False))


if __name__ == "__main__":
    main()
