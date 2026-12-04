# Open-Universe Opportunity Discovery, Private/SpaceX Proxy Mapping & Visual-First Rules

Read this handbook whenever the user asks to **discover high-conviction stocks**, **scan markets beyond a fixed watchlist**, **analyze private/pre-IPO ecosystems (e.g., SpaceX, Starlink, xAI, OpenAI)**, or **deliver interactive visual/diagram responses**.

---

## 1. Open-Universe Philosophy (不局限于固定自选股 — 全市场异动与价值雷达)

**Golden Rule:** User-provided tickers (`NVDA`, `AMD`, `INTC`, `TSLA`, `Gold`, `BTC`, etc.) are **Core Anchors**, NEVER blinders. Every broad market scan MUST also run **Market-Wide Alpha Discovery (`--discover ALL`)** across all liquid **US (`NASDAQ` / `NYSE`)** and **Bursa Malaysia (`MYX`)** equities to catch emerging winners the user has not yet heard of!

### Three High-Conviction Discovery Screens (`market_intel.py --discover`)
1. **🔥 Volume Breakout & Trend Ignition (`breakout_momentum` — 放量趋势突破):**
   - Filters liquid stocks (`US Market Cap >= $5B`, `MY Market Cap >= RM 500M`) where **10-day Relative Volume `>= 1.35x`**, daily price gain `> +1.5%`, and multi-indicator technical consensus is positive (`Recommend.All > 0.1`).
   - *Goal:* Catch institutional accumulation, earnings breakouts, and new sector leaders on Day 1.
2. **💎 Quality Growth Oversold Pullback (`quality_oversold` — 优质高增回调"黄金坑"):**
   - Filters profitable, growing businesses (**Quarterly Revenue YoY `> 10%`**, **`ROE > 8%`**, positive net margin) whose short-term **`RSI (14) < 42`** has pulled back into oversold territory.
   - *Goal:* Buy strong secular compounders when short-term macro panic puts them on sale.
3. **⚡ Catalyst / Filing Driven Inflection (公告与季报异动):**
   - Cross-check newly surfaced discovery tickers with `exchange_notices` (Bursa QR / `EPF` & `KWAP` Section 138 buys / US `8-K` & `10-Q`) to verify *why* volume spiked before recommending attention.

---

## 2. Private Mega-Tech & "Elon Musk / SpaceX" Ecosystem Proxy Matrix

When a user asks to track **private / pre-IPO giants** (such as **SpaceX / Starlink**, **xAI**, **Neuralink**, **OpenAI**, **Anduril**), never say *"it's private so we can't track it."* Automatically map the theme into **4 Tradable Public Layers**:

### Case Study: Elon Musk / SpaceX / Starlink / xAI / Optimus Ecosystem
| Exposure Layer | Public Tickers (`US` & `MYX`) | Exact Economic Link & What to Monitor |
| :--- | :--- | :--- |
| **1. Direct Public Flagship** | `NASDAQ:TSLA` (Tesla) | EV cash cow + **FSD autonomous robotaxi** + **Optimus humanoid robotics** (actuators/AI vision) + **Megapack grid storage** (powers AI data centers!). |
| **2. Direct Private-Stake Holders** | `NYSE:DXYZ` (Destiny Tech100), `NASDAQ:GOOGL` (Alphabet), `NYSE:BX` / `ARKX` | `DXYZ` is a listed closed-end fund holding SpaceX/OpenAI stakes *(WARNING: always calculate premium-to-NAV before buying!)*; `GOOGL` holds a major early equity stake (~7%) in SpaceX. |
| **3. Public Space & Direct-to-Cell Peers / Partners** | `NASDAQ:RKLB` (Rocket Lab), `NASDAQ:ASTS` (AST SpaceMobile), `NASDAQ:SATS` (EchoStar), `NYSE:PL` | `RKLB` is the #2 commercial launch & spacecraft leader behind SpaceX; `ASTS` & `SATS` trade directly on satellite-to-smartphone spectrum & Starlink competition/partnerships; `TMUS` (T-Mobile Starlink Direct-to-Cell partner). |
| **4. xAI / EV / Aerospace Hardware Supply Chain (`US` + `MYX`)** | **US:** `NVDA`, `DELL`, `SMCI`, `VRT`, `ON`, `STM`<br>**Bursa (`MYX`):** `SAM` (`9822`), `PENTA` (`7160`), `MPI` (`3867`), `GREATEC` (`0208`), `INARI` (`0166`) | `NVDA`/`DELL`/`VRT` build xAI's *Colossus* GPU supercluster; `ON`/`STM` + Bursa's **`PENTA` / `MPI` / `GREATEC`** supply **Silicon Carbide (`SiC`) EV power module testing/packaging & battery automation**; **`SAM Engineering`** manufactures precision aerospace nacelles/structures. |

*(Apply the same 4-layer proxy mapping to **Neuralink / Brain-Computer Interface** $\rightarrow$ MedTech neuromodulation peers `MDT`, `BSX`, `ABT`; and **OpenAI / Anthropic** $\rightarrow$ `MSFT`, `AMZN`, `GOOGL`, `NVDA`, `AVGO`, `VRT`, `TENAGA`, `YTLPOWR`.)*

---

## 3. Visual-First & Bilingual Interaction Mandate ("Vision + Words, Never Text Walls")

Users lose focus quickly when handed long paragraphs of plain text. Enforce **Visual + Interactive Bilingual Delivery**:

1. **In Chat / Web Workspace (`generative_ui` + Mermaid):**
   - Render **interactive HTML artifacts/widgets** (clickable tabs, visual `52W` & `Pivot S1–R1` range bars, `EMA 20/50/200` alignment ladders, `RSI` gauges, and bilingual `中文 / EN` cards) + **Mermaid flowcharts** showing macro-to-stock causal chains.
2. **In WhatsApp / Telegram Push (`scripts/chart_card.py`):**
   - Always generate a **Dark-Mode Visual Infographic PNG Card** via `scripts/chart_card.py` and attach it as an image (`sendPhoto` / WhatsApp media message) paired with **at most 5–7 punchy Bilingual (`中文 + English`) bullet lines**!
3. **Bilingual Style Rules (中英双语规范):**
   - Keep standard institutional metrics in crisp English (`RSI`, `EMA20/50`, `SMA200`, `Core PATAMI`, `QoQ/YoY`, `Support S1 / Resistance R1`, `Backwardation`) while explaining **why it matters & the catalyst logic** in clear, natural **中文 + English**.
