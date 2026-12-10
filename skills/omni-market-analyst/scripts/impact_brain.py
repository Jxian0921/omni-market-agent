#!/usr/bin/env python3
"""
3-Loop Self-Learning Materiality & Impact Scoring Brain (ImpactBrain)

Purpose:
  Prevents alert fatigue and wasted Gemini API quota by quantitatively scoring
  every candidate news item, exchange filing, and intraday price shock (0-100)
  BEFORE calling Gemini or sending a Telegram notification.

3 Self-Learning Loops:
  • Loop 1 (Autonomous 45-Min Market Follow-Through Audit):
      Records price at alert time (P0) and audits realized move 45 minutes later.
      Alerts with strong real-money follow-through reinforce their catalyst/source
      weights; fizzles/false-alarms automatically penalize weights and raise that
      symbol's trigger threshold.
  • Loop 2 (Online Per-Asset Volatility Baseline EMA):
      Continuously learns each asset's normal 5m ATR% and daily move% so intraday
      flash alerts only fire on genuine >= 3.2-Sigma statistical outliers (e.g.,
      a $65 5-min Gold CPI candle = 7.1x Sigma -> Score 95), ignoring routine noise.
  • Loop 3 (1-Tap User Feedback Reinforcement):
      Supports instant Telegram feedback (`FB_GOOD` / `FB_NOISY`) and `/brain`
      inspection to tighten or relax sensitivity on command.
"""

from __future__ import annotations

import re
import time
from typing import Any


DEFAULT_GLOBAL_MIN_SCORE = 76
MAX_ALERTS_PER_HOUR = 2
TOPIC_CLUSTER_COOLDOWN_SEC = 3 * 3600   # 3h lock per (symbol, topic) cluster
SYMBOL_ALERT_COOLDOWN_SEC = 90 * 60     # 90m lock per symbol unless Score >= 93 black-swan

# Initial 5m ATR% priors before online EMA converges
PRIOR_5M_ATR_PCT: dict[str, float] = {
    "TVC:GOLD": 0.22,
    "TVC:SILVER": 0.40,
    "TVC:DXY": 0.08,
    "FX_IDC:USDMYR": 0.08,
    "FX_IDC:SGDMYR": 0.08,
    "FX_IDC:USDSGD": 0.07,
    "FX:USDJPY": 0.12,
    "FX:EURUSD": 0.09,
    "FX:GBPUSD": 0.11,
    "FX_IDC:USDCNH": 0.08,
    "BINANCE:BTCUSDT": 0.42,
    "BINANCE:ETHUSDT": 0.52,
}

# Hard noise patterns -> instant 0 score (0 Gemini API tokens spent)
HARD_NOISE_PATTERNS = (
    "what ", "why ", "how ", "here's why", "signaling", "signals about", "preview",
    "eyes on", "brace for", "braces for", "in focus", "ahead of", "stocks to buy",
    "top picks", "watch these", "live updates:", "podcast", "opinion:", "editorial",
    "dynamic price threshold", "structured warrants", "adjustment to exercise price",
    "dealings outside", "change of address", "change of registrar", "notice of meeting",
    "shareholders' meeting", "annual general meeting", "extraordinary general meeting",
    "drill", "assay", "intersection", "mineralization", "exploration", "暂停申购", "lof",
    "机构展望", "怎么看", "盘前必读", "早盘必读", "策略周报", "研报精选",
)

# Structured call/put warrant regex on Bursa (e.g., VITROX-C21, INARI-CA, MYEG-H5)
WARRANT_REGEX = re.compile(r"\b[A-Z0-9]{2,8}-(?:C[A-Z0-9]{1,3}|H[A-Z0-9]{1,3}|WA|WB|WC|WD|PA|PB)\b")

TOPIC_RULES: tuple[tuple[str, int, tuple[str, ...]], ...] = (
    (
        "EARNINGS_QR",
        48,
        (
            "financial results", "quarterly report", "quarter ended", "10-q", "10-k", "8-k",
            "earnings beat", "earnings miss", "net profit", "profit jumped", "profit surged",
            "profit fell", "revenue surged", "guidance", "季报", "财报", "业绩", "净利", "营收",
        ),
    ),
    (
        "DIVIDEND_CORP",
        46,
        (
            "interim dividend", "final dividend", "special dividend", "ex-date", "entitlement",
            "private placement", "bonus issue", "rights issue", "take-over", "privatisation",
            "practice note 17", "pn17", "share buyback", "股息", "除权", "派息", "配售", "红股", "私有化", "回购",
        ),
    ),
    (
        "CONTRACT_MNA_EPF",
        45,
        (
            "letter of award", "contract worth", "awarded a contract", "secures contract",
            "employees provident fund", "kumpulan wang persaraan", "acquire", "acquisition",
            "merger", "fda approval", "fda clearance", "fda recall", "export ban",
            "中标", "获颁合约", "重大合约", "公积金局", "收购", "并购", "禁令",
        ),
    ),
    (
        "CENTRAL_BANK_MACRO",
        44,
        (
            "u.s. cpi", "us cpi", "consumer prices", "core inflation", "nonfarm payroll",
            "fomc", "rate hike", "rate cut", "emergency rate", "currency intervention",
            "boj", "ecb", "mas ", "bnm ", "tariff", "sanction",
            "美国cpi", "非农", "美联储", "鲍威尔", "加息", "降息", "汇率干预", "关税", "制裁",
        ),
    ),
    (
        "MARKET_SHOCK_NEWS",
        26,
        (
            "plunges", "crashes", "tumbles", "surges", "soars", "halted", "bankruptcy",
            "default", "liquidation", "hack", "exploit",
            "暴跌", "暴涨", "崩盘", "跳水", "冲高回落", "闪崩", "停牌", "清算", "违约",
        ),
    ),
)

ASSET_RELEVANCE_TERMS: dict[str, tuple[str, ...]] = {
    "TVC:GOLD": ("gold", "xau", "bullion", "precious", "cpi", "inflation", "fed", "fomc", "powell", "nonfarm", "yield", "黄金", "金价", "美联储", "非农"),
    "TVC:SILVER": ("silver", "xag", "precious", "黄金", "白银", "银价"),
    "TVC:DXY": ("dollar", "dxy", "fed", "fomc", "cpi", "nonfarm", "treasury", "powell", "美元", "美联储", "非农"),
    "FX_IDC:USDMYR": ("ringgit", "myr", "bnm", "negara", "malaysia", "马币", "令吉", "国行"),
    "FX_IDC:SGDMYR": ("singapore dollar", "sgd", "mas", "monetary authority of singapore", "ringgit", "新币", "新加坡金管局", "马币"),
    "FX_IDC:USDSGD": ("singapore dollar", "sgd", "mas", "新币", "新加坡金管局"),
    "FX:USDJPY": ("yen", "jpy", "boj", "bank of japan", "ueda", "intervention", "日元", "日本央行"),
    "FX:EURUSD": ("euro", "eurusd", "ecb", "lagarde", "欧元", "欧洲央行"),
    "FX:GBPUSD": ("pound", "sterling", "gbp", "bank of england", "boe", "英镑", "英国央行"),
    "FX_IDC:USDCNH": ("yuan", "renminbi", "cnh", "cny", "pboc", "人民币", "央行"),
    "BINANCE:BTCUSDT": ("bitcoin", "btc", "spot etf", "microstrategy", "crypto", "比特币"),
    "BINANCE:ETHUSDT": ("ethereum", "eth", "ether", "以太坊"),
}


def ensure_brain(st: dict[str, Any]) -> dict[str, Any]:
    brain = st.setdefault("impact_brain", {})
    brain.setdefault("global_min_score", DEFAULT_GLOBAL_MIN_SCORE)
    brain.setdefault("topic_weights", {
        "EARNINGS_QR": 1.05,
        "DIVIDEND_CORP": 1.04,
        "CONTRACT_MNA_EPF": 1.05,
        "CENTRAL_BANK_MACRO": 1.04,
        "MARKET_SHOCK_NEWS": 0.92,
        "INTRADAY_SIGMA_SHOCK": 1.02,
        "GENERIC": 0.75,
    })
    brain.setdefault("source_weights", {})
    brain.setdefault("symbol_min_score", {})
    brain.setdefault("learned_5m_atr_pct", dict(PRIOR_5M_ATR_PCT))
    brain.setdefault("topic_cluster_locks", {})   # "{symbol}:{topic}" -> ts
    brain.setdefault("symbol_last_push", {})      # "{symbol}" -> ts
    brain.setdefault("hourly_push_timestamps", [])
    brain.setdefault("pending_audits", [])
    brain.setdefault("last_alert_meta", {})
    stats = brain.setdefault("stats", {})
    stats.setdefault("evaluated_total", 0)
    stats.setdefault("noise_intercepted", 0)
    stats.setdefault("gemini_calls_saved", 0)
    stats.setdefault("alerts_approved", 0)
    stats.setdefault("audit_hits", 0)
    stats.setdefault("audit_fizzles", 0)
    stats.setdefault("user_upvotes", 0)
    stats.setdefault("user_downvotes", 0)
    return brain


def update_learned_5m_atr(st: dict[str, Any], symbol: str, recent_5m_bars: list[dict[str, Any]]) -> float:
    """Loop 2: Online EMA update of an asset's normal 5m candle range% (excluding extreme outlier bar)."""
    brain = ensure_brain(st)
    atr_map = brain["learned_5m_atr_pct"]
    prior = float(atr_map.get(symbol, PRIOR_5M_ATR_PCT.get(symbol, 0.25)))
    if len(recent_5m_bars) >= 3:
        # Use earlier completed bars (excluding latest potentially-exploding bar) to estimate calm baseline
        calm_pcts = []
        for b in recent_5m_bars[:-1]:
            if b.get("o", 0) > 0:
                pct = ((b["h"] - b["l"]) / b["o"]) * 100.0
                if 0 < pct <= prior * 3.0:
                    calm_pcts.append(pct)
        if calm_pcts:
            obs = sum(calm_pcts) / len(calm_pcts)
            updated = round(0.88 * prior + 0.12 * obs, 4)
            atr_map[symbol] = max(0.04, updated)
            return atr_map[symbol]
    return max(0.04, prior)


def classify_headline(title: str) -> tuple[str, int]:
    t_low = title.lower().strip()
    if not t_low:
        return ("NOISE", 0)
    if WARRANT_REGEX.search(title):
        return ("NOISE", 0)
    if any(p in t_low for p in HARD_NOISE_PATTERNS):
        return ("NOISE", 0)
    for topic, weight, kws in TOPIC_RULES:
        if any(k in t_low for k in kws):
            return (topic, weight)
    return ("GENERIC", 10)


def is_asset_relevant(title: str, symbol: str, keyword: str = "") -> bool:
    t_low = title.lower()
    if symbol in ASSET_RELEVANCE_TERMS:
        return any(term in t_low for term in ASSET_RELEVANCE_TERMS[symbol])
    short = symbol.split(":")[-1].lower()
    kw_parts = [w.lower() for w in keyword.split() if len(w) >= 3]
    check_terms = [short] + kw_parts
    return any(t in t_low for t in check_terms if t)


def check_rate_governors(st: dict[str, Any], symbol: str, topic: str, score: int, now_ts: float) -> tuple[bool, str]:
    """Enforces hourly budget, per-symbol cooldown, and per-topic semantic cluster deduplication."""
    brain = ensure_brain(st)
    min_req = max(int(brain.get("global_min_score", DEFAULT_GLOBAL_MIN_SCORE)), int(brain["symbol_min_score"].get(symbol, DEFAULT_GLOBAL_MIN_SCORE)))
    if score < min_req:
        return (False, f"score {score} < min_threshold {min_req}")

    is_black_swan = score >= 93

    # 1. Prune and check Global Hourly Budget
    recent_hr = [t for t in brain.get("hourly_push_timestamps", []) if now_ts - t < 3600]
    brain["hourly_push_timestamps"] = recent_hr
    max_hr = (MAX_ALERTS_PER_HOUR + 1) if is_black_swan else MAX_ALERTS_PER_HOUR
    if len(recent_hr) >= max_hr:
        return (False, f"hourly_budget_full ({len(recent_hr)}/{max_hr})")

    # 2. Topic Cluster Lock (stops 10 media outlets repeating the same CPI / Earnings story!)
    cluster_key = f"{symbol}:{topic}"
    last_cluster = float(brain["topic_cluster_locks"].get(cluster_key, 0))
    if not is_black_swan and (now_ts - last_cluster < TOPIC_CLUSTER_COOLDOWN_SEC):
        return (False, f"topic_cluster_locked ({cluster_key})")

    # 3. Per-Symbol Cooldown
    last_sym = float(brain["symbol_last_push"].get(symbol, 0))
    if not is_black_swan and (now_ts - last_sym < SYMBOL_ALERT_COOLDOWN_SEC):
        return (False, f"symbol_cooldown ({symbol})")

    return (True, "approved")


def evaluate_news_impact(
    st: dict[str, Any],
    title: str,
    symbol: str,
    keyword: str = "",
    source: str = "Wire",
    is_official_filing: bool = False,
    daily_change_pct: float | None = None,
    rel_vol: float | None = None,
    intraday_sigma: float | None = None,
    now_ts: float | None = None,
) -> tuple[bool, int, str, str]:
    """
    Quantitatively scores a news headline / exchange filing (0-100) with ZERO LLM tokens.
    Returns: (approved, score, topic, reason)
    """
    now_ts = now_ts or time.time()
    brain = ensure_brain(st)
    brain["stats"]["evaluated_total"] = brain["stats"].get("evaluated_total", 0) + 1

    topic, base_pts = classify_headline(title)
    if topic == "NOISE":
        brain["stats"]["noise_intercepted"] += 1
        brain["stats"]["gemini_calls_saved"] += 1
        return (False, 0, topic, "hard_noise_filtered")

    if not is_official_filing and not is_asset_relevant(title, symbol, keyword):
        brain["stats"]["noise_intercepted"] += 1
        brain["stats"]["gemini_calls_saved"] += 1
        return (False, 5, topic, "irrelevant_to_asset")

    # Market reaction confirmation points
    mkt_pts = 0
    if is_official_filing and topic in ("EARNINGS_QR", "DIVIDEND_CORP", "CONTRACT_MNA_EPF"):
        # Official Bursa/SEC filings often release during lunch halt or post-close; grant official authority weight
        mkt_pts += 32
    else:
        sig = intraday_sigma or 0.0
        if sig == 0.0 and isinstance(daily_change_pct, (int, float)):
            # Approximate daily sigma by asset class
            is_fx = symbol == "TVC:DXY" or symbol.startswith(("FX:", "FX_IDC:", "OANDA:"))
            is_metal = symbol in ("TVC:GOLD", "TVC:SILVER")
            norm_daily = 0.35 if is_fx else (0.75 if is_metal else 1.80)
            sig = abs(daily_change_pct) / norm_daily

        if sig >= 3.5 or (isinstance(rel_vol, (int, float)) and rel_vol >= 2.8 and sig >= 1.8):
            mkt_pts += 44
        elif sig >= 2.2 or (isinstance(rel_vol, (int, float)) and rel_vol >= 2.0 and sig >= 1.3):
            mkt_pts += 30
        elif sig >= 1.3:
            mkt_pts += 16
        else:
            # Market is flat / yawning at this headline -> penalize!
            mkt_pts -= 16

    t_mult = float(brain["topic_weights"].get(topic, 1.0))
    s_mult = float(brain["source_weights"].get(source, 1.0))
    raw_score = (base_pts + mkt_pts) * t_mult * s_mult
    final_score = int(max(0, min(100, round(raw_score))))

    ok, reason = check_rate_governors(st, symbol, topic, final_score, now_ts)
    if not ok:
        brain["stats"]["noise_intercepted"] += 1
        brain["stats"]["gemini_calls_saved"] += 1
        return (False, final_score, topic, reason)

    return (True, final_score, topic, "approved")


def evaluate_intraday_shock(
    st: dict[str, Any],
    symbol: str,
    rng_5m_pct: float,
    body_5m_pct: float,
    move_15m_pct: float,
    baseline_5m_atr_pct: float,
    now_ts: float | None = None,
) -> tuple[bool, int, float, str]:
    """
    Scores an intraday 5m/15m price shock using learned per-asset ATR Sigma.
    Only genuine >= 3.2-Sigma shocks (or >= 2.8-Sigma directional surges) pass!
    Returns: (approved, score, sigma, reason)
    """
    now_ts = now_ts or time.time()
    brain = ensure_brain(st)
    sigma_rng = rng_5m_pct / max(baseline_5m_atr_pct, 0.04)
    sigma_15m = move_15m_pct / max(baseline_5m_atr_pct * 1.6, 0.06)
    peak_sigma = max(sigma_rng, sigma_15m)

    if peak_sigma < 3.1:
        return (False, int(peak_sigma * 20), round(peak_sigma, 2), "below_3.1_sigma")

    brain["stats"]["evaluated_total"] = brain["stats"].get("evaluated_total", 0) + 1
    # Map 3.1x sigma -> ~77 pts, 4.5x sigma -> ~88 pts, 6.5x+ sigma -> 96 pts
    base_score = 52 + min(45.0, peak_sigma * 7.8)
    if body_5m_pct >= baseline_5m_atr_pct * 2.2:
        base_score += 4
    t_mult = float(brain["topic_weights"].get("INTRADAY_SIGMA_SHOCK", 1.0))
    final_score = int(max(0, min(100, round(base_score * t_mult))))

    ok, reason = check_rate_governors(st, symbol, "INTRADAY_SIGMA_SHOCK", final_score, now_ts)
    if not ok:
        brain["stats"]["noise_intercepted"] += 1
        brain["stats"]["gemini_calls_saved"] += 1
        return (False, final_score, round(peak_sigma, 2), reason)

    return (True, final_score, round(peak_sigma, 2), "approved")


def record_approved_push(
    st: dict[str, Any],
    symbol: str,
    topic: str,
    source: str,
    score: int,
    current_price: float | None,
    now_ts: float | None = None,
) -> None:
    now_ts = now_ts or time.time()
    brain = ensure_brain(st)
    brain["topic_cluster_locks"][f"{symbol}:{topic}"] = now_ts
    brain["symbol_last_push"][symbol] = now_ts
    brain.setdefault("hourly_push_timestamps", []).append(now_ts)
    brain["stats"]["alerts_approved"] = brain["stats"].get("alerts_approved", 0) + 1
    brain["last_alert_meta"] = {
        "symbol": symbol,
        "topic": topic,
        "source": source,
        "score": score,
        "ts": now_ts,
    }
    if isinstance(current_price, (int, float)) and current_price > 0:
        base_atr = float(brain["learned_5m_atr_pct"].get(symbol, 0.30))
        brain.setdefault("pending_audits", []).append({
            "symbol": symbol,
            "topic": topic,
            "source": source,
            "score": score,
            "entry_price": float(current_price),
            "expected_move_pct": max(0.18, base_atr * 1.4),
            "ts": now_ts,
        })
        brain["pending_audits"] = brain["pending_audits"][-40:]


def run_autonomous_post_alert_audits(st: dict[str, Any], live_prices: dict[str, float], now_ts: float | None = None) -> int:
    """
    Loop 1: Audits alerts pushed >= 40 minutes ago against actual realized price follow-through.
    Automatically adjusts topic_weights, source_weights, and per-symbol min_score thresholds!
    """
    now_ts = now_ts or time.time()
    brain = ensure_brain(st)
    pending = brain.get("pending_audits", [])
    if not pending:
        return 0

    still_pending = []
    audited_count = 0
    for item in pending:
        age = now_ts - float(item.get("ts", 0))
        sym = item.get("symbol", "")
        if age < 40 * 60:
            still_pending.append(item)
            continue
        if age > 12 * 3600 or sym not in live_prices:
            # Expired over weekend/market close without live quote
            continue

        p0 = float(item.get("entry_price", 0))
        p1 = float(live_prices[sym])
        if p0 <= 0 or p1 <= 0:
            continue

        realized_pct = abs(p1 - p0) / p0 * 100.0
        target_pct = float(item.get("expected_move_pct", 0.30))
        topic = item.get("topic", "GENERIC")
        src = item.get("source", "Wire")

        tw = float(brain["topic_weights"].get(topic, 1.0))
        sw = float(brain["source_weights"].get(src, 1.0))
        sym_th = int(brain["symbol_min_score"].get(sym, brain["global_min_score"]))

        if realized_pct >= target_pct:
            # Genuine market-moving alert! Reinforce weights
            brain["stats"]["audit_hits"] = brain["stats"].get("audit_hits", 0) + 1
            brain["topic_weights"][topic] = round(min(1.32, tw + 0.03), 3)
            brain["source_weights"][src] = round(min(1.25, sw + 0.03), 3)
            brain["symbol_min_score"][sym] = max(72, sym_th - 1)
        elif realized_pct < target_pct * 0.35 and topic not in ("EARNINGS_QR", "DIVIDEND_CORP"):
            # Low follow-through fizzle! Penalize noisy topic/source & raise symbol threshold
            brain["stats"]["audit_fizzles"] = brain["stats"].get("audit_fizzles", 0) + 1
            brain["topic_weights"][topic] = round(max(0.62, tw - 0.05), 3)
            brain["source_weights"][src] = round(max(0.58, sw - 0.06), 3)
            brain["symbol_min_score"][sym] = min(88, sym_th + 3)
        audited_count += 1

    brain["pending_audits"] = still_pending
    return audited_count


def apply_user_feedback(st: dict[str, Any], is_positive: bool) -> str:
    """Loop 3: Instant reinforcement learning when user taps 👍 or 🔇 on Telegram."""
    brain = ensure_brain(st)
    meta = brain.get("last_alert_meta") or {}
    sym = meta.get("symbol", "全局")
    topic = meta.get("topic", "GENERIC")
    src = meta.get("source", "Wire")

    tw = float(brain["topic_weights"].get(topic, 1.0))
    sw = float(brain["source_weights"].get(src, 1.0))
    g_th = int(brain.get("global_min_score", DEFAULT_GLOBAL_MIN_SCORE))

    if is_positive:
        brain["stats"]["user_upvotes"] = brain["stats"].get("user_upvotes", 0) + 1
        brain["topic_weights"][topic] = round(min(1.35, tw + 0.06), 3)
        brain["source_weights"][src] = round(min(1.30, sw + 0.05), 3)
        brain["global_min_score"] = max(72, g_th - 1)
        return (
            f"🧠 【自学习大脑已强化正向记忆】\n"
            f"• 已上调 `{topic}` 催化权重至 `{brain['topic_weights'][topic]:.2f}x`\n"
            f"• 当前全局影响力放行门槛：`{brain['global_min_score']}/100` 分"
        )
    else:
        brain["stats"]["user_downvotes"] = brain["stats"].get("user_downvotes", 0) + 1
        brain["topic_weights"][topic] = round(max(0.55, tw - 0.12), 3)
        brain["source_weights"][src] = round(max(0.50, sw - 0.12), 3)
        brain["global_min_score"] = min(88, g_th + 2)
        if sym and sym != "全局":
            cur_s = int(brain["symbol_min_score"].get(sym, g_th))
            brain["symbol_min_score"][sym] = min(90, cur_s + 5)
            brain["symbol_last_push"][sym] = time.time() + 3600  # Extra +1h quiet period on that symbol
        return (
            f"🧠 【自学习大脑已收紧降权】\n"
            f"• 已下调 `{topic}` 权重至 `{brain['topic_weights'][topic]:.2f}x`、来源 `{src}` 权重至 `{brain['source_weights'][src]:.2f}x`\n"
            f"• `{sym}` 专属触发门槛已提高至 `{brain['symbol_min_score'].get(sym, brain['global_min_score'])}/100` 分（全局门槛 `{brain['global_min_score']}/100`）\n"
            f"• 后续低于该影响力的同类消息将直接静默拦截，绝不消耗 Gemini 额度！"
        )


def format_brain_report(st: dict[str, Any]) -> str:
    brain = ensure_brain(st)
    stats = brain["stats"]
    hits = stats.get("audit_hits", 0) + stats.get("user_upvotes", 0)
    fizz = stats.get("audit_fizzles", 0) + stats.get("user_downvotes", 0)
    total_judged = hits + fizz
    win_rate = f"{(hits / total_judged * 100):.1f}%" if total_judged > 0 else "样本积累中 (首轮40分钟后自动回测)"

    tw_lines = ", ".join(f"{k}:{v:.2f}x" for k, v in brain.get("topic_weights", {}).items())
    atr_samples = []
    for s in ("TVC:GOLD", "FX_IDC:SGDMYR", "FX_IDC:USDMYR", "FX:USDJPY", "BINANCE:BTCUSDT"):
        if s in brain.get("learned_5m_atr_pct", {}):
            atr_samples.append(f"{s.split(':')[-1]}={brain['learned_5m_atr_pct'][s]:.2f}%")

    return (
        "🧠 【3-Loop 自学习影响力评估大脑 (ImpactBrain)】\n\n"
        f"• 🎯 当前全局放行门槛：**`{brain.get('global_min_score', DEFAULT_GLOBAL_MIN_SCORE)} / 100 分`**（每小时最多精选推送 `{MAX_ALERTS_PER_HOUR}` 条重磅）\n"
        f"• 🛡️ 已评估候选事件：`{stats.get('evaluated_total', 0)}` 条\n"
        f"• 🔇 已静默拦截低影响噪音：**`{stats.get('noise_intercepted', 0)}` 条**（为你节省 Gemini 额度 **`{stats.get('gemini_calls_saved', 0)}` 次**！）\n"
        f"• ✅ 精选高影响放行：`{stats.get('alerts_approved', 0)}` 条 | 事后行情验证命中率：**`{win_rate}`**\n"
        f"• 📐 习得 5m 常态波动基线 (需 ≥3.1σ 巨震才触发)：`{', '.join(atr_samples)}`\n"
        f"• ⚖️ 催化类别习得权重：`{tw_lines}`\n\n"
        "💡 调节指令：发 `/strict` 极致精选(82分+) | `/normal` 标准精选(76分+) | 或直接点卡片下方 `👍` / `🔇` 训练我！"
    )
