---
name: omni-market-analyst
description: >-
  Institutional-grade, visual-first bilingual (中英双语) cross-asset & equity research workflow covering
  US and Bursa Malaysia (KLSE/MYX) stocks—with authentic TradingView multi-pane candlestick charts,
  deep Bursa Malaysia Quarter Report / Dividend / Debt / Cash-Flow / EPF S138 / Corporate Announcement
  extraction, Open-Universe Alpha Discovery across ALL liquid stocks, plus specialized playbooks for
  Semiconductors, Medical Devices (MedTech x Semicon crossover), Elon Musk / SpaceX / Starlink / xAI
  public proxies, AI Power/Data Centers, Gold (XAUUSD), Silver (XAGUSD), Crude Oil, Copper/Uranium,
  Forex (USD/MYR, DXY, USD/JPY, USD/CNH), and Crypto (BTCUSD, ETHUSD, SOL). Trigger whenever the user
  asks to analyze, discover, monitor, value, or visualize any stock, commodity, FX pair, crypto asset,
  财经报道, Bursa announcement, or Quarterly Report (季报 QR / 10-Q / 10-K).
---

# Omni-Market TradingView Chart & Deep Financial Analyst (`US + Bursa Malaysia + Macro`)

Deliver **institutional-grade, bilingual (`中文 + English`) market & financial-report intelligence** paired with **authentic TradingView multi-pane candlestick charts** and **clear educational explanations of both key financial metrics and hidden blind spots**.

---

## 1. Core Principles (核心铁律)

1. **Authentic Traditional TradingView Candlestick Charts (传统专业 K 线蜡烛图，拒绝简陋进度条卡片):**
   - Always render real **OHLCV Japanese Candlestick + `EMA 20` / `EMA 50` / `SMA 200` + `Volume` + `RSI(14)` / `MACD` 3-pane TradingView-style charts** via `scripts/chart_card.py` (for `.png` push to WhatsApp/Telegram) and interactive crosshair candlestick `<canvas>` charts (`generative_ui` skill) in chat/web!
2. **Deep Primary Bursa Report & Financial Anatomy + "Mentor Blind-Spot" Explanations (马股深度财报拆解 + 盲区教学):**
   - For any Malaysia (`MYX`) stock, ALWAYS run `scripts/bursa_report_analyzer.py` to pull **8 quarters of Bursa QR history**, **full recent Dividend history (`Ex-Date`, `Payment Date`, `Sen`, `Payout %`)**, **Cash vs. Total Debt (`Net Cash / Net Debt`, `Current Ratio`)**, **Operating Cash Flow (`CFO`) vs. `Capex` vs. `FCF`**, **full text of latest Bursa Corporate Announcements**, **`EPF` / `KWAP` / Insider shareholding changes**, **Shariah `[S]` status**, and **12–15+ EN/中文 news items**.
   - **Mentor Rule:** Never dump raw accounting numbers without explaining **what the metric means** AND **what retail investors miss** (e.g., why `CFO > 0` with `FCF < 0` during factory expansion is healthy growth Capex vs. fake profit; why you must buy before `Ex-Date`; why `USD/MYR` swings distort Headline PATAMI vs. **Core PATAMI**).
3. **Open-Universe Alpha Discovery (全市场动态掘金，绝不局限于固定名单):**
   - Treat user-mentioned tickers (`NVDA`, `AMD`, `INTC`, `TSLA`, `Gold`, `BTC`, etc.) as **Core Anchors**, NEVER blinders. Use `scripts/market_intel.py --discover ALL` to surface high-conviction breakouts and quality oversold setups across all liquid US and Bursa stocks.
4. **Private / Pre-IPO Ecosystem Proxy Mapping (未上市巨头生态映射):**
   - Map private leaders like **SpaceX / Starlink / xAI / OpenAI** to tradable public layers (`TSLA`, `RKLB`, `DXYZ` [check NAV premium!], `GOOGL`, `ASTS`, plus US/Bursa hardware & SiC/aerospace suppliers `NVDA`, `VRT`, `MYX:SAM`, `MYX:PENTA`, `MYX:MPI`, `MYX:GREATEC`).
5. **Deterministic Compute, LLM Narration ("代码算数，AI 解读"):**
   - All candlestick indicators, financial ratios, **Core PATAMI** bridges, **Sloan Accruals**, **Beneish M-Score**, and **Reverse/3-Scenario DCF** are computed by Python scripts—never mental math.

---

## 2. Execution Workflow

### Step 1 · Fetch Candlesticks, Deep Bursa/SEC Reports & Multi-Source News

```bash
# 1. Render Authentic 3-Pane TradingView Candlestick Chart (.png) + Export OHLCV/EMA/RSI Series JSON
python3 <skill_dir>/scripts/chart_card.py --symbol MYX:INARI,MYX:UWC,NASDAQ:NVDA --bars 110 --out-dir /tmp/charts --export-json /tmp/candles.json

# 2. Deep Bursa Malaysia Report, 8Q History, Dividends, Cash/Debt, EPF Flows, Full Announcements & 15 News Items
python3 <skill_dir>/scripts/bursa_report_analyzer.py --stock INARI --out /tmp/bursa_inari.json

# 3. Cross-Asset Macro Radar + Market-Wide Alpha Discovery + US SEC EDGAR Lookup
python3 <skill_dir>/scripts/market_intel.py --macro-radar --discover ALL --symbol NASDAQ:NVDA --news-keyword "NVIDIA" --sec-ticker NVDA --market US
```

### Step 2 · Load Specialized Reference Playbooks On Demand

- **1,147 Bursa Malaysia Stock Codes & Shariah `[S]` Directory:** `references/bursa_codes.json`
- **Bursa Malaysia (`KLSE`) QR Dissection (`Note B1–B11`), Core PATAMI FX Bridge & `EPF`/`KWAP` Flows:** `references/markets-my-bursa.md`
- **Semiconductors, MedTech × Semicon Crossover & AI Data Centers:** `references/sector-semicon-medtech.md`
- **Open-Universe Discovery & SpaceX/Elon Ecosystem Proxies:** `references/opportunity-discovery-and-themes.md`
- **Gold (`XAUUSD`), Silver (`XAGUSD`), Crude Oil, Copper, Forex (`USD/MYR`) & Crypto (`BTCUSD`):** `references/macro-commodities-fx-crypto.md`
- **Quarter Report Forensics (`Grade A–D` Buy-Veto) & Output Templates:** `references/earnings-and-forensics.md`

### Step 3 · Run Accounting Forensics & Valuation (`scripts/forensics_valuation.py`)

When evaluating a quarterly report or valuation target, run `python3 <skill_dir>/scripts/forensics_valuation.py --input <json>` and present:
1. **TradingView Candlestick Chart** (highlighting `EMA 20/50`, `SMA 200`, Support/Resistance, Volume, and `RSI`/`MACD`).
2. **5-Pillar Financial & Bursa Report Breakdown** (`Revenue & Margins`, `Cash vs. Debt`, `CFO vs. Capex/FCF`, `Dividends & Ex-Date`, `EPF/KWAP S138 + Bursa Corporate Exercises`) with **bilingual "Why It Matters & Blind-Spot" callouts**.
3. **Expanded Catalysts & News Digest** + **Bear Pre-Mortem Risk**.

---

## 3. Bundled Resources Index

- `scripts/chart_card.py` — TradingView WebSocket OHLCV fetcher + 3-pane TradingView Dark-Theme Candlestick/Volume/RSI/MACD PNG renderer.
- `scripts/bursa_report_analyzer.py` — Deep Bursa Malaysia 8Q results, dividends, cash/debt, cash-flow quality, full announcement reader, EPF/insider tracker, 15-item news aggregator, and investor mentor guide.
- `scripts/market_intel.py` — Multi-market TradingView scanner + `--discover` + `--theme` + SEC EDGAR + macro radar.
- `scripts/forensics_valuation.py` — Core PATAMI bridge, Sloan accruals, Beneish M-Score, Reverse DCF, and Through-Cycle P/E calculator.
- `references/bursa_codes.json` — Complete 1,147 Bursa Malaysia ticker/code/Shariah directory.
- `references/markets-my-bursa.md`, `references/sector-semicon-medtech.md`, `references/opportunity-discovery-and-themes.md`, `references/macro-commodities-fx-crypto.md`, `references/earnings-and-forensics.md`.
