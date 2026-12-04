# Quarterly Report Forensics, Bull/Bear Debate & Output Templates

Read this handbook when executing **Mode B (Quarter Report / Filing Forensics)** or **Mode C (Institutional Deep Dive)**, and apply its **Source & Anti-Hallucination Discipline** across all modes.

---

## 1. Golden Rules ("Translate, Verify, Never Guess")

1. **Deterministic Compute, LLM Narration:**
   - Run `scripts/market_intel.py` for live quotes/technicals/news/filings and `scripts/forensics_valuation.py` for Core PATAMI bridges, Sloan accruals, Beneish M-Score, and Reverse/3-Scenario DCF.
   - **Never perform mental math** on growth rates, margins, or DCF discounting.
2. **Source + Timestamp Provenance:**
   - Every key figure must carry its primary source and date (e.g., *Bursa 1QFY27 QR filed 2026-11-22*, *SEC Form 10-Q*, *TradingView live scan*, *The Edge Malaysia*).
   - If a figure is unavailable, explicitly write **`Not obtained / 未获取到`** — never estimate from memory.
3. **Separate Value, 1–3 Month Path, and Action (决策三分法):**
   - A stock can be **fundamentally undervalued long-term** yet in a **strong technical downtrend (`Price < EMA20 < EMA50 < SMA200`)** short-term. Always state separately:
     1. **Intrinsic / Fundamental View (基本面与内在价值)**
     2. **1–3 Month Technical & Catalyst Path (短中期趋势与催化剂路径)**
     3. **Actionable Stance & Invalidation Level (操作观察点与证伪止损位)**

---

## 2. Mode A Template · `Pulse / Trend & News Update` (日常趋势 + 财经新闻联动简报)

Use for fast daily/watchlist updates across US/MY stocks, Gold, Silver, Oil, FX, or Crypto:

```markdown
## [Asset / Ticker] — Market Pulse & Catalyst Brief
> **As of:** YYYY-MM-DD HH:MM UTC | **Price:** XXX (+/-X.XX%) | **Regime:** [Strong Uptrend / Pullback / Consolidation / Downtrend]

### 1. Executive Takeaway (核心结论 — 决策三分法)
- **Directional Bias:** [Bullish / Neutral / Bearish]
- **Cross-Asset Macro Wind:** [How DXY / US10Y / USD-MYR / Sector ETF is helping or hurting right now]
- **Key Trigger & Invalidation:** [Breakout / pullback zone vs. hard invalidation level]

### 2. Technical & Quantitative Snapshot (技术面与关键价位)
| Metric | Value | Signal / Interpretation |
| :--- | ---: | :--- |
| **Price vs EMA20 / EMA50 / SMA200** | ... | ... |
| **RSI (14) & MACD** | ... | ... |
| **Relative Volume (10d)** | ... | [Institutional accumulation vs low-volume drift] |
| **Pivot Support (S1) / Resistance (R1)** | ... | ... |
| **Valuation / Growth Anchor** *(Equities)* | P/E, Rev YoY%, EPS YoY% | ... |

### 3. News, Filings & 财经报道 Synthesis (催化剂与公告拆解)
- **Official Filings / Bursa or SEC Notices:** [Highlight QR releases, EPF/KWAP S138 changes, 8-K/10-Q, contracts]
- **Authoritative Media (EN + 中文财经):** [Merge duplicate headlines; separate structural catalysts from noise]

### 4. Bull vs. Bear Watchlist Check (多空观察清单)
- **Bull Case Confirmation:** [Specific price + fundamental/news trigger]
- **Bear Case / Pre-Mortem Risk:** [What could go wrong first]
```

---

## 3. Mode B Template · `Quarter Report / Filing Forensics` (季报 QR / 10-Q 深度拆解模板)

Use whenever a US (`10-Q`/`10-K`/`8-K` + Earnings Call) or Malaysia (**Bursa QR PDF**) report is analyzed:

1. **Verdict Box & Earnings Credibility Gate (`Grade A / B / C / D`):**
   - Headline Revenue & Net Profit vs. **Core PATAMI / Non-GAAP Operating Profit** (`YoY %` and `QoQ %`).
   - **Expectation Gap:** Real operational beat, low-bar beat, or low-quality accounting/FX beat?
   - **Credibility Grade (`A–D` from `forensics_valuation.py`):** If Grade `C`, cap stance at *Hold/Watch*; if Grade `D`, mandatory *Avoid*.
2. **Revenue & Segment Quality Bridge (收入拆解与行业核心 KPI):**
   - Volume vs. ASP vs. Product Mix vs. FX translation (`USD/MYR` for Bursa exporters!).
   - Load mandatory KPIs from `sector-semicon-medtech.md` (e.g., Semicon 3-layer inventory + utilization; MedTech installed base + consumables attach rate).
3. **Profitability, Core Bridge & Forensic Check (利润率桥与排雷核查):**
   - Gross Margin & Operating Margin `YoY` / `QoQ` basis-point bridge.
   - Explicit reconciliation of **FX gains/losses**, **SBC (% of revenue)**, **MIDA Pioneer Tax rate (`<10%` cliff check)**, and recurring "one-offs".
   - **Working Capital & Cash Conversion:** `CFO / Net Profit`, `DSO` (receivable days vs. revenue growth), `DIO` (inventory build: restocking vs. demand stall), Net Cash / Gearing, Capex vs. Depreciation.
4. **Management Prospects, Orderbook & Tone Shift (管理层展望与电话会/Note B3 信号):**
   - Compare **current quarter guidance / Bursa Note B3** wording against the **previous quarter**: did orderbook visibility strengthen, or did management quietly add phrases like *"cautious customer ordering / macro headwinds / delayed ramp"*?
5. **Valuation Calibration & Post-Earnings Path (估值重算与未来 1–3 个月交易主线):**
   - Reverse DCF ("what growth does today's price imply?") + Through-Cycle P/E + 3 falsifiable monitoring checkpoints with dates/thresholds.

---

## 4. Mandatory Pre-Mortem / Counter-Thesis Check (反方论证 — 防 AI 盲目乐观)

Before finalizing any **Mode B** or **Mode C** analysis, run a **Bear-Agent Attack**:
- *"Assume it is 12 months from today and this trade lost `-25%`. What were the 3 most realistic fundamental, accounting, or macro/FX reasons?"*
- At least one risk must strike directly at the core bull thesis (e.g., customer double-ordering in Semicon, OEM destocking/FDA recall in MedTech, `USD/MYR` sharp reversal + MIDA tax expiry in Bursa Tech, or Contango glut in Oil).
