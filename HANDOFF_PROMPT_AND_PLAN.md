# Omni-Market 24/7 Autonomous Analyst — Master Prompt & Handoff Blueprint

Copy and paste everything below into any new AI chat / coding agent to recreate, extend, or deploy this exact system from scratch without losing any design decisions or domain rules.

---

## 🎯 1. Core Mission & Non-Negotiable User Preferences

Build and run a **24/7 Proactive Autonomous Market, News & Financial-Report Analyst Agent** delivered via **Telegram Bot (`--listen-telegram`)**, written in **bilingual `中文 + standard English financial terms`**.

### Strict Rules (DO NOT VIOLATE):
1. **Proactive 24/7 Push ("Whenever, Anytime") — NOT a Passive Q&A Bot:**
   - The bot MUST run a continuous background sentinel loop (every **5 minutes**, 24/7) that **automatically pushes** alerts to Telegram (`TELEGRAM_CHAT_ID`) whenever material news, official exchange filings, abnormal volume/price breakouts, or scheduled market-close briefings occur—**without waiting for the user to ask**.
   - Also run a concurrent interactive Telegram listener thread (`getUpdates`) supporting 1-tap menu buttons, `/sentinel`, `/watch <ticker>`, `/unwatch <ticker>`, `/watchlist`, `/pause`, `/resume`, and on-demand ticker lookups.
2. **News-First Causal Attribution (NEVER Dump Bare Technical Parameters!):**
   - **Strictly forbidden:** Replying with cold parameter lists (`Price, RSI, EMA20, SMA200`) without explaining **WHY** the asset moved today!
   - Every single alert and analysis MUST follow this 3-part institutional structure:
     1. **📰 今日异动真凶 / 核心新闻深度归因 (What Happened & Why It Moved):** Synthesize multi-source EN + 中文 breaking news and official filings to explain the exact 2–3 catalysts driving today's move.
     2. **🧠 首席逻辑研判：真利空还是情绪错杀 (Structural Impact vs. Emotional FUD):** Give a clear analytical verdict—is fundamental value impaired, or is the market overreacting? Identify hidden short-term mechanical supply/demand pressures (e.g., loan collateral selling, leveraged liquidations, dividend ex-date, share placements, lockup expiry).
     3. **📊 结合蜡烛图的实战观察锚点 (Chart & Key Levels):** Tie the thesis to EMA20/50/SMA200, Volume, RSI/MACD, and Support/Resistance (`S1`/`R1`)—framed strictly as analytical scenarios, never brokerage order execution.
3. **Authentic Traditional TradingView Candlestick Charts ONLY:**
   - **Strictly forbidden:** Dashboard summary cards, progress bars, or gauge graphics.
   - Render **1440×920 Dark-Theme (`#131722`) 3-Pane Japanese Candlestick Charts** (`PNG`):
     - **Pane 1 (Main Price, ~62% height):** Green (`#089981`) / Red (`#F23645`) OHLC wicks + bodies, overlaid with `EMA 20` (yellow), `EMA 50` (cyan), `SMA 200` (purple), dashed current-price line + right-axis price tags.
     - **Pane 2 (Volume, ~16% height):** Colored volume histogram bars.
     - **Pane 3 (Momentum, ~22% height):** `RSI(14)` with `30`/`70` shaded bands + `MACD(12,26,9)` histogram.
   - Use CJK-safe fonts (`NotoSansCJK` if CJK text is drawn, or English technical labels on axes so `□□□` tofu boxes never appear).
4. **NO Yahoo Finance (`yfinance`):**
   - **Strictly forbidden:** Do NOT use `yfinance`. Use direct/professional feeds listed in Section 3 below.
5. **Deep Bursa Malaysia (`KLSE` / `MYX`) Financial Report + Investor Mentor Explanations:**
   - Whenever analyzing a Bursa Malaysia stock, extract and explain **both the numbers AND why each metric matters + hidden beginner blind spots**:
     - **8-Quarter Financial History:** Revenue, Net Profit, EPS, DPS, NTA, ROE, plus `QoQ %` and `YoY %` trajectory (and flag Core PATAMI vs. one-off FX translation gains/losses when `USD/MYR` moves).
     - **Balance Sheet & Solvency:** Total Cash vs. Total Debt (`Net Cash` vs. `Net Debt` safety cushion), Current Ratio, Debt/Equity.
     - **Cash Flow Quality:** Operating Cash Flow (`CFO`) vs. `Capex` vs. Free Cash Flow (`FCF`)—flag if reported profit is not backed by real cash (`CFO < Net Profit` receivables/inventory bloat).
     - **Dividends:** Full dividend table (`Announced Date`, `Ex-Date 除权日`, `Payment Date 派息日`, `sen` per share, `Yield %`, `Payout Ratio %`).
     - **Big-Money & Corporate Filings:** Track **EPF (`Employees Provident Fund` 公积金局)**, **KWAP**, **PNB** Section 138 substantial shareholding changes, insider director dealings, private placements, bonus issues, MIDA Pioneer tax status, and Shariah `[S]` compliance.
6. **Open-Universe Coverage + Core Thematic Domains:**
   - **Cross-Asset:** US Equities (`NASDAQ`/`NYSE`), Bursa Malaysia (`MYX`, all 1,147 listed stocks mapped by 4-digit code & short name), Gold (`TVC:GOLD`), Silver (`TVC:SILVER`), Crude Oil (`TVC:USOIL`/`UKOIL`), Forex (`FX_IDC:USDMYR`, `TVC:DXY`, `FX:USDJPY`), Crypto (`BINANCE:BTCUSDT`, `ETHUSDT`, `SOLUSDT`).
   - **Core Themes:** US + Penang Semiconductors (`NVDA`, `AMD`, `INTC`, `AVGO`, `TSM`, `INARI`, `VITROX`, `MPI`, `FRONTKN`, `PENTA`), MedTech × Semicon Crossover (`ISRG`, `SYK`, `ABT`, `MYX:UWC`, `MYX:UMC`—highlighting `FDA`/`ISO 13485` sticky margins), Elon Musk / SpaceX 4-Layer Public Proxy Ecosystem (`TSLA`, `RKLB`, `DXYZ`, `GOOGL`, `ASTS`, `MYX:SAM`, `MYX:GREATEC`), Malaysia AI Power & Data Centers (`TENAGA`, `GAMUDA`, `YTLPOWR`, `SUNCON`).
   - **Open-Universe Discovery:** Dynamically scan ALL liquid US and Bursa stocks every 15 minutes for abnormal volume breakouts (`RelVol >= 2.8x`, `Change >= +5%`) and high-ROE oversold pullbacks—never limit discovery only to preset tickers.

---

## 🌐 2. Validated Zero-Auth Data Sources & Known Pitfalls

Use these proven endpoints (zero paid API keys required beyond Gemini + Telegram):

1. **Real-Time Quotes, Fundamentals & Market-Wide Screening:**
   - TradingView Scanner POST `https://scanner.tradingview.com/{malaysia|america|global|crypto}/scan`
2. **Real Historical OHLCV Daily/Intraday Candles (260+ bars for Candlestick Renderer):**
   - TradingView WebSocket `wss://data.tradingview.com/socket.io/websocket` (`chart_create_session` -> `resolve_symbol` -> `create_series`), with 2-attempt reconnect retry.
3. **Bursa Malaysia Deep Financials, Dividends, EPF S138 & Live Market-Wide Filings:**
   - ⚠️ **Pitfall:** `bursamalaysia.com/api/...` and `disclosure.bursamalaysia.com` are blocked by Cloudflare (`HTTP 403`). Do NOT scrape or bypass them.
   - ✅ **Validated Primary Feed 1 (Single Stock 8Q QR + Dividends + EPF S138 + Full Announcement Text):** `https://www.klsescreener.com/v2/stocks/view/{4_digit_code}` + `/v2/announcements/view/{id}` + `/v2/news/stock/{4_digit_code}`
   - ✅ **Validated Primary Feed 2 (Live Market-Wide Bursa Filings Across ALL 1,147 Companies):** `https://www.klsescreener.com/v2/announcements` (poll every 5 mins!)
4. **Multi-Language Breaking News & Exchange Notices:**
   - Moomoo News/Notices API: `https://ai-news-search.moomoo.com/news_search?keyword={kw}&size=10&news_type={1_or_2}&lang={en_or_zh-CN}&sort_type=2` (Header: `User-Agent: moomoo-stock-digest/0.0.4 (Skill)`; enforce `0.4s` request spacing + lock to avoid `HTTP 429`).
   - ⚠️ **Crucial Keyword Mapping Pitfall:** Never search news APIs with raw pair codes like `"BTCUSDT"`, `"USOIL"`, or `"USDMYR"`! Map symbols to dual EN + 中文 natural search terms (e.g., `BINANCE:BTCUSDT` -> `("Bitcoin", "比特币")`, `TVC:GOLD` -> `("Gold price XAU", "黄金 金价")`, `FX_IDC:USDMYR` -> `("Malaysia Ringgit MYR", "马币 令吉")`).
   - **Crypto Deep Summaries:** CoinDesk RSS (`https://www.coindesk.com/arc/outboundfeeds/rss/`) + Cointelegraph RSS (`https://cointelegraph.com/rss`) — parse both `<title>` AND `<description>` analyst takeaways!
   - **Fresh Media RSS:** Google News RSS with `when:3d` freshness filter (`theedgemalaysia.com`, `thestar.com.my`, `enanyang.my`, `sinchew.com.my` for MY; global financial press for US/Macro).
   - **US SEC Filings:** SEC EDGAR `https://data.sec.gov/submissions/CIK{10_digit_cik}.json` (`10-Q`, `10-K`, `8-K`, with compliant `User-Agent`).

---

## 🤖 3. Gemini API & Telegram Delivery Architecture

1. **Gemini Model & Anti-`503` Resilience:**
   - Use `gemini-3-flash-preview` via REST `v1beta/models/gemini-3-flash-preview:generateContent` with `"thinkingConfig": {"thinkingBudget": 0}`.
   - ⚠️ **Pitfall:** Do NOT attach large base64 PNG images inside the Gemini prompt on free-tier keys (triggers multimodal queue `HTTP 503`); pass structured JSON (`1_LATEST_NEWS_AND_CATALYSTS` placed FIRST, followed by `2_BURSA_DEEP_REPORT` and `3_PRICE_AND_TECHNICALS`, capped around `~7,500` chars) with **4-attempt exponential backoff (`2s, 3.8s, 5.6s`)**, plus a News-First deterministic fallback if all retries fail.
2. **Uncut Long-Form Telegram Delivery:**
   - Telegram `sendPhoto` captions truncate at `1,024` chars. Whenever the generated News-Attribution & Fundamental report exceeds `980` chars, automatically:
     1. Send the **3-Pane TradingView Candlestick PNG** (`sendPhoto`) with a concise title banner;
     2. Immediately send the **full uncut analysis (`up to 4,000 chars`)** via `sendMessage` with the interactive inline keyboard attached.

---

## 🛠️ 4. Modular Project Structure to Implement

```text
omni-market-agent/
├── .env.example                 # GEMINI_API_KEY, GEMINI_MODEL=gemini-3-flash-preview, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
├── agent.py                     # Dual-thread 24/7 Autonomous Push Sentinel (5-min loop) + Interactive Telegram Bot
├── requirements.txt             # pillow (everything else uses Python 3.11+ stdlib!)
├── .github/workflows/
│   └── daily_omni_pulse.yml     # Optional GitHub Actions scheduled cloud runner
└── skills/omni-market-analyst/
    ├── SKILL.md                 # Master workflow & guardrails
    ├── references/
    │   ├── bursa_codes.json     # All 1,147 Bursa Malaysia stocks (code, short_name, full_name, shariah)
    │   ├── markets-my-bursa.md  # Bursa QR Notes, Core PATAMI FX stripping, MIDA tax, EPF S138
    │   └── sector-semicon-medtech.md
    └── scripts/
        ├── market_intel.py      # TradingView scanner, Open-Universe discovery, EN/ZH news, CoinDesk & SEC EDGAR
        ├── bursa_report_analyzer.py # 8Q Bursa QR, Dividends, Debt/Cash/FCF, EPF S138, 5-Pillar Mentor Guide
        ├── chart_card.py        # TradingView WebSocket OHLCV + 3-Pane Candlestick/EMA/Vol/RSI-MACD PNG renderer
        └── forensics_valuation.py   # Core PATAMI bridge, Beneish M-Score, Sloan accruals & 3-Scenario DCF
```

## 🚀 5. Step-by-Step Execution Checklist for the Agent

1. **Step 1 — Environment & Secrets:** Read `.env` (`GEMINI_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`). Never hardcode or commit `.env` secrets to git.
2. **Step 2 — Data & Chart Engines:** Build and verify `chart_card.py` (3-pane TradingView candlestick PNG), `bursa_report_analyzer.py` (8Q Bursa QR + Dividends + EPF + Mentor Guide), and `market_intel.py` (bilingual smart-keyword news + CoinDesk RSS + TradingView scanner).
3. **Step 3 — 24/7 Sentinel & Interactive Bot (`agent.py`):** Implement the 5-minute autonomous sentinel loop covering:
   - Live market-wide Bursa announcements (`klsescreener.com/v2/announcements` across all 1,147 stocks);
   - Breaking news & SEC notices across Crypto, Gold/Oil/FX, US Semicon/SpaceX/MedTech, and Bursa watchlist;
   - Intraday price/volume/RSI extremes (with 6-hour per-symbol anti-spam cooldown);
   - 15-minute Open-Universe breakout discovery;
   - `08:30 MYT` (post-US close) & `17:15 MYT` (post-Bursa close) daily briefings.
4. **Step 4 — Live End-to-End Verification:** Run `python3 -u agent.py --listen-telegram`, verify zero `503`/truncation errors, and confirm that a 3-pane TradingView Candlestick chart + full News-First causal report is delivered to Telegram.
