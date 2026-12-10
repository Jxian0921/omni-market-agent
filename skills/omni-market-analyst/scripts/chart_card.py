#!/usr/bin/env python3
"""
Authentic TradingView-Style Candlestick, Volume, EMA/SMA & RSI/MACD Chart Generator
Fetches real historical OHLCV candlesticks directly from TradingView's chart stream
(Zero Yahoo Finance, Zero External Pip Dependencies beyond Pillow) and renders a
classic 3-pane TradingView Dark-Theme Technical Chart (.png) + optional JSON series.

Usage:
  python3 scripts/chart_card.py --symbol MYX:UWC --interval 1D --bars 120 --out ./uwc_tv_chart.png
  python3 scripts/chart_card.py --symbol MYX:INARI,MYX:UWC,NASDAQ:NVDA --out-dir ./charts --export-json ./candles.json
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import math
import os
import random
import re
import socket
import ssl
import string
from typing import Any
from PIL import Image, ImageDraw, ImageFont


FONT_SANS = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]
FONT_MONO = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
]
FONT_MONO_BOLD = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
]

# Authentic TradingView Dark Palette
TV_BG = (19, 23, 34)          # #131722
TV_PANE_BG = (19, 23, 34)     # #131722
TV_GRID = (36, 41, 56)        # #242938
TV_BORDER = (54, 60, 78)      # #363c4e
TV_TEXT = (209, 212, 220)     # #d1d4dc
TV_MUTED = (120, 123, 134)    # #787b86
TV_UP = (38, 166, 154)        # #26a69a (TradingView Teal Green)
TV_DOWN = (239, 83, 80)       # #ef5350 (TradingView Coral Red)
TV_UP_VOL = (38, 166, 154)
TV_DOWN_VOL = (239, 83, 80)
TV_EMA20 = (41, 98, 255)      # #2962ff (TV Blue)
TV_EMA50 = (255, 152, 0)      # #ff9800 (TV Orange)
TV_SMA200 = (171, 71, 188)    # #ab47bc (TV Purple)
TV_RSI = (179, 157, 219)      # #b39ddb (TV RSI Violet)
TV_RSI_BAND = (35, 32, 56)


def _load_font(paths: list[str], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in paths:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def fetch_tv_ohlcv(symbol: str, interval: str = "1D", bars: int = 260) -> list[dict[str, Any]]:
    for attempt in range(2):
        try:
            return _fetch_tv_ohlcv_once(symbol, interval, bars)
        except Exception:
            if attempt == 1:
                raise


def _fetch_tv_ohlcv_once(symbol: str, interval: str = "1D", bars: int = 260) -> list[dict[str, Any]]:
    """
    Connects directly to TradingView chart WebSocket and pulls `bars` OHLCV candles.
    Fetches extra warmup bars (~260) so SMA200, EMA50, RSI14, MACD are accurate on visible candles.
    """
    host = "data.tradingview.com"
    path = "/socket.io/websocket?from=chart%2F&type=chart"
    key = base64.b64encode(os.urandom(16)).decode("ascii")
    ctx = ssl.create_default_context()
    raw = socket.create_connection((host, 443), timeout=12)
    sock = ctx.wrap_socket(raw, server_hostname=host)
    sock.settimeout(10)

    handshake = (
        f"GET {path} HTTP/1.1\r\n"
        f"Host: {host}\r\n"
        f"Upgrade: websocket\r\n"
        f"Connection: Upgrade\r\n"
        f"Origin: https://www.tradingview.com\r\n"
        f"Sec-WebSocket-Key: {key}\r\n"
        f"Sec-WebSocket-Version: 13\r\n"
        f"User-Agent: Mozilla/5.0\r\n\r\n"
    )
    sock.sendall(handshake.encode("utf-8"))
    hdr = b""
    while b"\r\n\r\n" not in hdr:
        chunk = sock.recv(1024)
        if not chunk:
            break
        hdr += chunk

    def ws_send(text: str) -> None:
        payload = text.encode("utf-8")
        mask = os.urandom(4)
        frame = bytearray([0x81])
        n = len(payload)
        if n < 126:
            frame.append(0x80 | n)
        elif n < 65536:
            frame.append(0x80 | 126)
            frame.extend(n.to_bytes(2, "big"))
        else:
            frame.append(0x80 | 127)
            frame.extend(n.to_bytes(8, "big"))
        frame.extend(mask)
        frame.extend(bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))
        sock.sendall(bytes(frame))

    def ws_recv() -> str:
        head = sock.recv(2)
        if len(head) < 2:
            return ""
        length = head[1] & 0x7F
        if length == 126:
            length = int.from_bytes(sock.recv(2), "big")
        elif length == 127:
            length = int.from_bytes(sock.recv(8), "big")
        buf = bytearray()
        while len(buf) < length:
            c = sock.recv(length - len(buf))
            if not c:
                break
            buf.extend(c)
        return buf.decode("utf-8", errors="ignore")

    def pack(method: str, params: list[Any]) -> str:
        s = json.dumps({"m": method, "p": params}, separators=(",", ":"))
        return f"~m~{len(s)}~m~{s}"

    cs = "cs_" + "".join(random.choices(string.ascii_lowercase, k=12))
    ws_recv()
    ws_send(pack("set_auth_token", ["unauthorized_user_token"]))
    ws_send(pack("chart_create_session", [cs, ""]))
    ws_send(pack("resolve_symbol", [cs, "sds_sym_1", f'={{"symbol":"{symbol}","adjustment":"splits"}}']))
    ws_send(pack("create_series", [cs, "sds_1", "s1", "sds_sym_1", interval, bars, ""]))

    raw_bars: list[list[float]] = []
    try:
        for _ in range(35):
            msg = ws_recv()
            if not msg:
                break
            if "~h~" in msg:
                for h in re.findall(r"~m~\d+~m~(~h~\d+)", msg):
                    ws_send(f"~m~{len(h)}~m~{h}")
            if '"timescale_update"' in msg:
                for part in re.split(r"~m~\d+~m~", msg):
                    if '"timescale_update"' in part and '"s":[' in part:
                        obj = json.loads(part)
                        series = obj["p"][1].get("sds_1", {}).get("s", [])
                        raw_bars = [x["v"] for x in series if len(x.get("v", [])) >= 5]
                        break
            if raw_bars:
                break
    finally:
        sock.close()

    candles = []
    for row in raw_bars:
        ts, o, h, l, c = row[0], row[1], row[2], row[3], row[4]
        raw_v = row[5] if len(row) > 5 else 0.0
        vol = float(raw_v) if isinstance(raw_v, (int, float)) and raw_v > 0 else 0.0
        date_str = dt.datetime.fromtimestamp(int(ts), tz=dt.timezone.utc).strftime("%Y-%m-%d")
        candles.append({"ts": int(ts), "date": date_str, "o": o, "h": h, "l": l, "c": c, "v": vol})
    return candles


def enrich_indicators(candles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    closes = [x["c"] for x in candles]
    vols = [x["v"] for x in candles]

    def calc_ema(vals: list[float], period: int) -> list[float | None]:
        out: list[float | None] = [None] * len(vals)
        if len(vals) < period:
            return out
        k = 2.0 / (period + 1)
        ema = sum(vals[:period]) / period
        out[period - 1] = ema
        for i in range(period, len(vals)):
            ema = vals[i] * k + ema * (1.0 - k)
            out[i] = ema
        return out

    def calc_sma(vals: list[float], period: int) -> list[float | None]:
        out: list[float | None] = [None] * len(vals)
        for i in range(period - 1, len(vals)):
            out[i] = sum(vals[i - period + 1 : i + 1]) / period
        return out

    def calc_rsi(vals: list[float], period: int = 14) -> list[float | None]:
        out: list[float | None] = [None] * len(vals)
        if len(vals) <= period:
            return out
        gains, losses = [], []
        for i in range(1, period + 1):
            d = vals[i] - vals[i - 1]
            gains.append(max(d, 0.0))
            losses.append(max(-d, 0.0))
        avg_g = sum(gains) / period
        avg_l = sum(losses) / period
        out[period] = 100.0 if avg_l == 0 else 100.0 - (100.0 / (1.0 + avg_g / avg_l))
        for i in range(period + 1, len(vals)):
            d = vals[i] - vals[i - 1]
            avg_g = (avg_g * (period - 1) + max(d, 0.0)) / period
            avg_l = (avg_l * (period - 1) + max(-d, 0.0)) / period
            out[i] = 100.0 if avg_l == 0 else 100.0 - (100.0 / (1.0 + avg_g / avg_l))
        return out

    ema20 = calc_ema(closes, 20)
    ema50 = calc_ema(closes, 50)
    sma200 = calc_sma(closes, 200)
    vol_ma20 = calc_sma(vols, 20)
    rsi14 = calc_rsi(closes, 14)

    ema12 = calc_ema(closes, 12)
    ema26 = calc_ema(closes, 26)
    macd_line: list[float | None] = [
        (a - b) if (a is not None and b is not None) else None for a, b in zip(ema12, ema26)
    ]
    valid_macd = [x for x in macd_line if x is not None]
    sig_valid = calc_ema(valid_macd, 9)
    sig_line: list[float | None] = [None] * len(closes)
    offset = len(closes) - len(valid_macd)
    for idx_v, sv in enumerate(sig_valid):
        sig_line[offset + idx_v] = sv

    for i, c in enumerate(candles):
        c["ema20"] = round(ema20[i], 4) if ema20[i] is not None else None
        c["ema50"] = round(ema50[i], 4) if ema50[i] is not None else None
        c["sma200"] = round(sma200[i], 4) if sma200[i] is not None else None
        c["vol_ma20"] = round(vol_ma20[i], 1) if vol_ma20[i] is not None else None
        c["rsi"] = round(rsi14[i], 2) if rsi14[i] is not None else None
        m_v, s_v = macd_line[i], sig_line[i]
        c["macd_hist"] = round(m_v - s_v, 4) if (m_v is not None and s_v is not None) else None
    return candles


def _fmt_px(v: float, is_fx: bool = False) -> str:
    if abs(v) >= 1000:
        return f"{v:,.2f}"
    if is_fx:
        if abs(v) >= 20:
            return f"{v:.3f}"
        if abs(v) < 0.1:
            return f"{v:.5f}"
        return f"{v:.4f}"
    if abs(v) >= 10:
        return f"{v:.2f}"
    return f"{v:.3f}"


def _fmt_vol(v: float) -> str:
    if v >= 1e9:
        return f"{v/1e9:.2f}B"
    if v >= 1e6:
        return f"{v/1e6:.2f}M"
    if v >= 1e3:
        return f"{v/1e3:.1f}K"
    return f"{v:.0f}"


def _draw_dashed_hline(draw: ImageDraw.ImageDraw, x0: int, x1: int, y: int, color: tuple[int, int, int], dash: int = 6, gap: int = 5) -> None:
    x = x0
    while x < x1:
        draw.line((x, y, min(x + dash, x1), y), fill=color, width=1)
        x += dash + gap


def render_tradingview_chart(symbol: str, all_candles: list[dict[str, Any]], visible_bars: int, out_path: str, interval: str = "1D") -> str:
    bars = all_candles[-visible_bars:] if len(all_candles) > visible_bars else all_candles
    if not bars:
        raise ValueError(f"No candle data returned for {symbol}")

    W, H = 1440, 920
    img = Image.new("RGB", (W, H), TV_BG)
    draw = ImageDraw.Draw(img)

    f_title = _load_font(FONT_SANS, 21)
    f_legend = _load_font(FONT_MONO_BOLD, 14)
    f_axis = _load_font(FONT_MONO, 13)
    f_tag = _load_font(FONT_MONO_BOLD, 13)

    # Layout coordinates (classic TradingView 3-pane layout + right Y-axis + bottom time axis)
    LEFT = 24
    RIGHT = W - 108     # 108px right price scale gutter
    TOP_HDR = 56
    P1_TOP, P1_BOT = TOP_HDR + 8, 560       # Main Candlestick + EMA/SMA Pane
    P2_TOP, P2_BOT = 568, 698               # Volume Pane
    P3_TOP, P3_BOT = 706, 868               # RSI(14) + Momentum Pane
    TIME_Y = 878

    # Borders & pane separators
    draw.rectangle((LEFT, P1_TOP, RIGHT, P3_BOT), outline=TV_BORDER, width=1)
    draw.line((LEFT, P2_TOP - 4, RIGHT, P2_TOP - 4), fill=TV_BORDER, width=1)
    draw.line((LEFT, P3_TOP - 4, RIGHT, P3_TOP - 4), fill=TV_BORDER, width=1)
    draw.line((RIGHT, P1_TOP, RIGHT, P3_BOT), fill=TV_BORDER, width=1)

    n = len(bars)
    plot_w = (RIGHT - LEFT) - 28
    step_x = plot_w / max(n, 1)
    candle_w = max(3, min(11, int(step_x * 0.68)))

    def idx_to_x(i: int) -> int:
        return int(LEFT + 14 + (i + 0.5) * step_x)

    # Vertical date gridlines & bottom X-axis labels
    is_intraday = str(interval).isdigit()
    tick_every = max(1, n // (7 if is_intraday else 8))
    for i in range(0, n, tick_every):
        cx = idx_to_x(i)
        draw.line((cx, P1_TOP, cx, P3_BOT), fill=TV_GRID, width=1)
        if is_intraday and "ts" in bars[i]:
            myt_dt = dt.datetime.fromtimestamp(int(bars[i]["ts"]), tz=dt.timezone.utc) + dt.timedelta(hours=8)
            d_lbl = myt_dt.strftime("%m-%d %H:%M")
            draw.text((cx - 38, TIME_Y), d_lbl, font=f_axis, fill=TV_MUTED)
        else:
            d_lbl = bars[i]["date"][2:]  # YY-MM-DD
            draw.text((cx - 28, TIME_Y), d_lbl, font=f_axis, fill=TV_MUTED)

    # --- PANE 1: Price Range (include EMAs & SMA200 if reasonably close so lines stay visible) ---
    lows = [b["l"] for b in bars]
    highs = [b["h"] for b in bars]
    for b in bars:
        for k in ("ema20", "ema50", "sma200"):
            val = b.get(k)
            if isinstance(val, (int, float)):
                lows.append(val)
                highs.append(val)
    p_min = min(lows)
    p_max = max(highs)
    is_fx = symbol.upper().startswith(("FX:", "FX_IDC:", "OANDA:"))
    pad = max((p_max - p_min) * 0.07, p_max * (0.0015 if is_fx else 0.01))
    p_lo, p_hi = p_min - pad, p_max + pad

    def price_to_y(p: float) -> int:
        return int(P1_BOT - ((p - p_lo) / max(p_hi - p_lo, 1e-9)) * (P1_BOT - P1_TOP))

    # Horizontal price gridlines + Right Y-axis ticks
    for step_i in range(7):
        pv = p_lo + (p_hi - p_lo) * (step_i / 6.0)
        py = price_to_y(pv)
        draw.line((LEFT, py, RIGHT, py), fill=TV_GRID, width=1)
        draw.text((RIGHT + 8, py - 7), _fmt_px(pv, is_fx), font=f_axis, fill=TV_MUTED)

    # Key Swing Support & Resistance dashed lines (60-bar swing high & low)
    recent_window = bars[-60:] if len(bars) >= 60 else bars
    swing_hi = max(b["h"] for b in recent_window)
    swing_lo = min(b["l"] for b in recent_window)
    y_res = price_to_y(swing_hi)
    y_sup = price_to_y(swing_lo)
    _draw_dashed_hline(draw, LEFT, RIGHT, y_res, (239, 83, 80))
    _draw_dashed_hline(draw, LEFT, RIGHT, y_sup, (38, 166, 154))
    draw.text((RIGHT - 165, max(P1_TOP + 6, y_res - 18)), f"Resist: {_fmt_px(swing_hi, is_fx)}", font=f_axis, fill=TV_DOWN)
    draw.text((RIGHT - 165, min(P1_BOT - 18, y_sup + 4)), f"Support: {_fmt_px(swing_lo, is_fx)}", font=f_axis, fill=TV_UP)

    # Draw Candlesticks (Wicks + Bodies)
    half_w = max(1, candle_w // 2)
    for i, b in enumerate(bars):
        cx = idx_to_x(i)
        yo = price_to_y(b["o"])
        yc = price_to_y(b["c"])
        yh = price_to_y(b["h"])
        yl = price_to_y(b["l"])
        is_up = b["c"] >= b["o"]
        col = TV_UP if is_up else TV_DOWN
        draw.line((cx, yh, cx, yl), fill=col, width=1)
        top_b, bot_b = min(yo, yc), max(yo, yc)
        if bot_b - top_b < 2:
            bot_b = top_b + 2
        draw.rectangle((cx - half_w, top_b, cx + half_w, bot_b), fill=col, outline=col)

    # Draw Moving Average Curves (SMA200, EMA50, EMA20)
    def _draw_curve(field: str, color: tuple[int, int, int], width: int = 2) -> None:
        pts: list[tuple[int, int]] = []
        for i, b in enumerate(bars):
            v = b.get(field)
            if isinstance(v, (int, float)):
                pts.append((idx_to_x(i), price_to_y(v)))
        if len(pts) >= 2:
            draw.line(pts, fill=color, width=width)

    _draw_curve("sma200", TV_SMA200, 2)
    _draw_curve("ema50", TV_EMA50, 2)
    _draw_curve("ema20", TV_EMA20, 2)

    # Right-axis Colored Price Pills (SMA200, EMA20, Last Close — authentic TradingView style!)
    last = bars[-1]
    prev = bars[-2] if len(bars) >= 2 else last
    chg_abs = last["c"] - prev["c"]
    chg_pct = (chg_abs / prev["c"] * 100.0) if prev["c"] else 0.0
    last_col = TV_UP if chg_abs >= 0 else TV_DOWN

    def _draw_axis_pill(val: float | None, bg_col: tuple[int, int, int]) -> None:
        if not isinstance(val, (int, float)):
            return
        py = max(P1_TOP + 10, min(P1_BOT - 10, price_to_y(val)))
        draw.rounded_rectangle((RIGHT + 2, py - 10, W - 6, py + 10), radius=4, fill=bg_col)
        draw.text((RIGHT + 7, py - 7), _fmt_px(val, is_fx), font=f_tag, fill=(255, 255, 255))

    _draw_axis_pill(last.get("sma200"), TV_SMA200)
    _draw_axis_pill(last.get("ema50"), TV_EMA50)
    _draw_axis_pill(last.get("ema20"), TV_EMA20)
    # Dotted current-price line across chart + live price pill on top
    y_last = price_to_y(last["c"])
    _draw_dashed_hline(draw, LEFT, RIGHT, y_last, last_col, dash=3, gap=3)
    _draw_axis_pill(last["c"], last_col)

    # --- PANE 2: Volume Histogram + Vol MA(20) (or Daily Range Volatility for OTC Spot Gold/FX) ---
    raw_max_vol = max((b["v"] for b in bars), default=0.0)
    has_real_vol = raw_max_vol > 0
    if has_real_vol:
        p2_series = [max(0.0, b["v"]) for b in bars]
        p2_ma = [b.get("vol_ma20") for b in bars]
    else:
        p2_series = [max(0.0, float(b["h"] - b["l"])) for b in bars]
        p2_ma = [
            (sum(p2_series[max(0, idx - 19) : idx + 1]) / len(p2_series[max(0, idx - 19) : idx + 1]))
            for idx in range(len(p2_series))
        ]
    max_vol = max(p2_series, default=1.0) or 1.0

    def vol_to_y(v: float) -> int:
        raw_y = int(P2_BOT - (max(0.0, v) / (max_vol * 1.12)) * (P2_BOT - P2_TOP))
        return min(P2_BOT - 1, max(P2_TOP + 2, raw_y))

    if has_real_vol:
        p2_hdr = f"Volume: {_fmt_vol(last['v'])}   MA(20): {_fmt_vol(last.get('vol_ma20') or 0)}"
        p2_max_lbl = _fmt_vol(max_vol)
    else:
        p2_hdr = f"Daily Range Volatility (H-L): {_fmt_px(p2_series[-1], is_fx)}   ATR/MA(20): {_fmt_px(p2_ma[-1] or 0.0, is_fx)}"
        p2_max_lbl = _fmt_px(max_vol, is_fx)

    draw.text((LEFT + 10, P2_TOP + 6), p2_hdr, font=f_legend, fill=TV_TEXT)
    draw.text((RIGHT + 8, P2_TOP + 8), p2_max_lbl, font=f_axis, fill=TV_MUTED)
    for i, b in enumerate(bars):
        cx = idx_to_x(i)
        vy = vol_to_y(p2_series[i])
        vcol = (26, 110, 102) if b["c"] >= b["o"] else (150, 52, 50)
        draw.rectangle((cx - half_w, min(vy, P2_BOT - 1), cx + half_w, P2_BOT - 1), fill=vcol)

    vma_pts = [(idx_to_x(i), vol_to_y(mv)) for i, mv in enumerate(p2_ma) if isinstance(mv, (int, float))]
    if len(vma_pts) >= 2:
        draw.line(vma_pts, fill=(255, 193, 7), width=2)

    # --- PANE 3: RSI(14) Curve with TradingView 30-70 Shaded Channel + MACD Histogram ---
    def rsi_to_y(r: float) -> int:
        r_clamped = max(10.0, min(90.0, r))
        return int(P3_BOT - ((r_clamped - 10.0) / 80.0) * (P3_BOT - P3_TOP))

    y70, y50, y30 = rsi_to_y(70), rsi_to_y(50), rsi_to_y(30)
    draw.rectangle((LEFT + 1, y70, RIGHT - 1, y30), fill=TV_RSI_BAND)
    _draw_dashed_hline(draw, LEFT, RIGHT, y70, (120, 123, 134))
    _draw_dashed_hline(draw, LEFT, RIGHT, y50, (65, 70, 86))
    _draw_dashed_hline(draw, LEFT, RIGHT, y30, (120, 123, 134))
    draw.text((RIGHT + 8, y70 - 7), "70.0", font=f_axis, fill=TV_MUTED)
    draw.text((RIGHT + 8, y50 - 7), "50.0", font=f_axis, fill=TV_MUTED)
    draw.text((RIGHT + 8, y30 - 7), "30.0", font=f_axis, fill=TV_MUTED)

    # Subtle centered MACD histogram around y50
    hist_vals = [abs(b["macd_hist"]) for b in bars if isinstance(b.get("macd_hist"), (int, float))]
    max_hist = max(hist_vals) if hist_vals else 1.0
    for i, b in enumerate(bars):
        mh = b.get("macd_hist")
        if isinstance(mh, (int, float)) and max_hist > 0:
            cx = idx_to_x(i)
            bar_h = int((mh / max_hist) * 28)
            hcol = (38, 166, 154) if mh >= 0 else (239, 83, 80)
            y_top, y_bot = min(y50, y50 - bar_h), max(y50, y50 - bar_h)
            draw.rectangle((cx - max(1, half_w - 1), y_top, cx + max(1, half_w - 1), max(y_top + 1, y_bot)), fill=hcol)

    rsi_pts = [(idx_to_x(i), rsi_to_y(b["rsi"])) for i, b in enumerate(bars) if isinstance(b.get("rsi"), (int, float))]
    if len(rsi_pts) >= 2:
        draw.line(rsi_pts, fill=TV_RSI, width=2)
    last_rsi = last.get("rsi")
    if isinstance(last_rsi, (int, float)):
        ry = rsi_to_y(last_rsi)
        draw.rounded_rectangle((RIGHT + 2, ry - 9, W - 26, ry + 9), radius=4, fill=(103, 58, 183))
        draw.text((RIGHT + 7, ry - 7), f"{last_rsi:.1f}", font=f_tag, fill=(255, 255, 255))

    draw.text(
        (LEFT + 10, P3_TOP + 6),
        f"RSI(14): {last_rsi:.1f}   |   MACD Hist: {last.get('macd_hist') or 0:+.4f}" if isinstance(last_rsi, (int, float)) else "RSI(14) & MACD",
        font=f_legend,
        fill=TV_RSI,
    )

    # --- TOP TRADINGVIEW HEADER & INDICATOR LEGEND ---
    draw.text((LEFT, 16), f"{symbol}  •  {interval}  •  TradingView Chart", font=f_title, fill=TV_TEXT)
    chg_abs_str = f"{chg_abs:+.4f}" if (is_fx and abs(last["c"]) < 20) else (f"{chg_abs:+.3f}" if is_fx else f"{chg_abs:+.2f}")
    ohlc_str = (
        f"O {_fmt_px(last['o'], is_fx)}   H {_fmt_px(last['h'], is_fx)}   L {_fmt_px(last['l'], is_fx)}   "
        f"C {_fmt_px(last['c'], is_fx)}   ({chg_abs_str} / {chg_pct:+.2f}%)"
    )
    draw.text((470, 20), ohlc_str, font=f_legend, fill=last_col)

    # Overlay MA Legend inside top-left of Pane 1 (just like TradingView!)
    e20_s = _fmt_px(last["ema20"], is_fx) if isinstance(last.get("ema20"), (int, float)) else "N/A"
    e50_s = _fmt_px(last["ema50"], is_fx) if isinstance(last.get("ema50"), (int, float)) else "N/A"
    s200_s = _fmt_px(last["sma200"], is_fx) if isinstance(last.get("sma200"), (int, float)) else "N/A"
    draw.text((LEFT + 10, P1_TOP + 8), f"EMA 20: {e20_s}", font=f_legend, fill=TV_EMA20)
    draw.text((LEFT + 175, P1_TOP + 8), f"EMA 50: {e50_s}", font=f_legend, fill=TV_EMA50)
    draw.text((LEFT + 340, P1_TOP + 8), f"SMA 200: {s200_s}", font=f_legend, fill=TV_SMA200)

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    img.save(out_path, "PNG")
    return out_path


def main() -> None:
    parser = argparse.ArgumentParser(description="TradingView Multi-Pane Candlestick Chart Renderer")
    parser.add_argument("--symbol", help="Comma-separated TradingView symbols, e.g. MYX:UWC,MYX:INARI,NASDAQ:NVDA")
    parser.add_argument("--input", help="Optional market_intel.py JSON file to extract symbols from")
    parser.add_argument("--interval", default="1D", help="Timeframe: 1D, 1W, 240 (4H), 60 (1H)")
    parser.add_argument("--bars", type=int, default=120, help="Number of visible candlesticks to plot")
    parser.add_argument("--out", help="Exact output PNG path (when rendering single symbol)")
    parser.add_argument("--out-dir", default="./outputs", help="Directory for rendered PNG charts")
    parser.add_argument("--export-json", help="Optional JSON output of enriched candlestick series")
    args = parser.parse_args()

    symbols: list[str] = []
    if args.symbol:
        symbols = [s.strip() for s in args.symbol.split(",") if s.strip()]
    elif args.input and os.path.exists(args.input):
        snap = json.load(open(args.input, encoding="utf-8"))
        for row in snap.get("quotes_and_technicals", [])[:4]:
            if row.get("symbol"):
                symbols.append(row["symbol"])
        if not symbols:
            symbols = ["MYX:UWC", "NASDAQ:NVDA"]
    else:
        parser.print_help()
        return

    generated: list[str] = []
    exported_series: dict[str, list[dict[str, Any]]] = {}

    for sym in symbols:
        warmup = max(260, args.bars + 205)
        candles = enrich_indicators(fetch_tv_ohlcv(sym, args.interval, warmup))
        exported_series[sym] = candles[-args.bars :]
        if args.out and len(symbols) == 1:
            target_png = args.out
        else:
            safe = sym.replace(":", "_").lower()
            target_png = os.path.join(args.out_dir, f"tv_chart_{safe}.png")
        generated.append(render_tradingview_chart(sym, candles, args.bars, target_png, args.interval))

    if args.export_json:
        os.makedirs(os.path.dirname(os.path.abspath(args.export_json)), exist_ok=True)
        with open(args.export_json, "w", encoding="utf-8") as fh:
            json.dump(exported_series, fh, ensure_ascii=False)

    print(json.dumps({"generated_images": generated}, indent=2))


if __name__ == "__main__":
    main()
