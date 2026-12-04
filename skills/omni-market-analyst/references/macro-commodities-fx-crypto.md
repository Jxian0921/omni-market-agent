# Cross-Asset Playbook: Gold, Silver, Crude Oil, Strategic Metals, Forex & Crypto

Read this handbook whenever analyzing **Gold, Silver, Crude Oil, Copper/Uranium, Forex (`USD/MYR`, `DXY`, `USD/JPY`), or Crypto (`BTC`, `ETH`, `SOL`)**, OR when running a **Cross-Asset Macro Overlay** for US/Malaysia equities.

> **Core Discipline:** Never force equity DCF formulas onto non-cash-flow assets (Gold, FX, BTC). Each asset class obeys its own institutional supply-demand, carry, liquidity, and term-structure physics. Always run `python3 scripts/market_intel.py --macro-radar` first to anchor live cross-asset levels.

---

## 1. The Global Macro "Master Valve" (跨资产流动性总阀门)

Before analyzing any individual stock, commodity, FX pair, or crypto token, read the **4 Master Gauges**:
1. **`DXY` (US Dollar Index) & `US10Y` Yield:** Rising `DXY` + spiking real yields tighten global USD liquidity $\rightarrow$ headwind for Tech multiples, emerging markets, Gold/Silver, and Crypto.
2. **US Real Yield (`10Y Nominal - 10Y Breakeven Inflation`):** Real cost of capital.
3. **`USD/JPY` (Global Carry-Trade Stress Meter):** Sharp, violent drops in `USD/JPY` (Yen surging on BoJ hikes / US growth scare) trigger forced de-leveraging across `NASDAQ` AI tech, Bursa momentum tech, and `BTC`.
4. **Cross-Asset Spillover to Malaysia (`MYR` & `KLCI`):**
   - **Higher `USD/MYR` (Weak Ringgit):** Boosts Ringgit-translated revenue/margins for Penang Semicon & MedTech exporters (`INARI`, `VITROX`, `UWC`, `MPI`, `SCOMNET`), *provided* raw materials/debt are hedged.
   - **Lower `USD/MYR` (Strong Ringgit):** Attracts foreign institutional inflows into Bursa large-caps (`MAYBANK`, `CIMB`, `TENAGA`, `GAMUDA`), while causing temporary unrealized FX translation drag on export tech QRs.

---

## 2. Precious & Industrial-Tech Metals: Gold (`XAU`) & Silver (`XAG`)

### Gold (`TVC:GOLD` / `XAUUSD`)
- **Primary Drivers:**
  1. **US Real Yields & Fed Rate Path** (traditional inverse anchor).
  2. **Sovereign / Central Bank Physical Accumulation** (PBOC, EM central banks de-dollarizing reserves — explains why Gold can rise *even when* `US10Y` stays elevated!).
  3. **Fiscal Deficit / Monetary Debasement Hedge & Geopolitical Tail Risk.**
- **Equity Transmission:** US/Global miners (`NEM`, `AEM`, `WPM` streaming) & Bursa gold retail/mining proxies (`POHKONG 5080`, `TOMEI 7230`) — check **AISC (All-In Sustaining Cost)** margin expansion vs. retail gold inventory revaluation gains.

### Silver (`TVC:SILVER` / `XAGUSD`) — The Monetary × Semiconductor/Solar Hybrid!
- **Dual Identity:** ~50%+ of global silver demand is **high-tech industrial** (highest electrical/thermal conductivity of any metal — essential for **semiconductor die-attach/packaging paste, AI server switches/connectors, EV electronics, and TOPCon/HJT solar PV cells**!).
- **Mandatory Ratio Check — Gold/Silver Ratio (`XAU / XAG`, auto-computed by `--macro-radar`):**
  - **`> 85`:** Defensive/monetary fear dominates; Silver is historically undervalued relative to Gold (watch for explosive catch-up once industrial/ISM PMI bottoms).
  - **`< 70`:** Late-stage reflationary / industrial squeeze regime; Silver outperforming Gold on physical solar/electronics deficit.

---

## 3. Energy & Strategic Infrastructure Metals: Crude Oil (`Brent` / `WTI`) & Copper

### Crude Oil (`TVC:UKOIL` Brent / `TVC:USOIL` WTI)
- **4 Mandatory Institutional Checks:**
  1. **Futures Term Structure (`Backwardation` vs. `Contango`):** Front-month > deferred-month (`Backwardation`) proves **real physical tightness**; `Contango` warns of physical oversupply regardless of bullish headlines.
  2. **Supply Side:** `OPEC+` spare capacity & quota compliance vs. non-OPEC supply growth (US Permian rig productivity, Guyana, Brazil).
  3. **Demand & Refining Margins:** US `EIA` weekly commercial crude + distillate/gasoline inventories vs. 5-year seasonal average, China crude import quotas, and **3-2-1 Crack Spreads** (if crude rises while refinery crack spreads collapse, the rally lacks end-product demand!).
  4. **Geopolitical Risk Premium vs. Fundamental Floor:** Separate Strait of Hormuz / Middle East / Russia supply-disruption spikes from structural balance.
- **Malaysia Macro & Bursa Link:** Malaysia is a net LNG & hydrocarbon exporter (`Petronas`). Sustained Brent `$75–$90+` supports Malaysian government petroleum revenue, `MYR` trade balance, and Bursa O&G services (`DIALOG 7277`, `YINSON 7293` FPSO, `DAYANG 5141` offshore maintenance, `HIBISCS 5199` upstream E&P).

### Suggested Adjacent Metal: Copper (`CPER` / `HG`) & Uranium (`URA` / `CCJ`)
- **Copper ("Dr. Copper" + AI Grid Bottleneck):** Every hyperscale AI data center, EV, and grid transformer (`TENAGA` / `GEV`) requires massive copper tonnage; also track Bursa `PMETAL` (`8869`, low-carbon hydro aluminium smelter in Sarawak).

---

## 4. Forex (`USD/MYR`, `DXY`, `USD/JPY`, `USD/CNH`)

When analyzing any FX pair, structure the analysis around **4 Pillars**:
1. **Rate Differential & Central Bank Policy Divergence:**
   - For **`USD/MYR`**: Compare **US Fed Funds path (`CME FedWatch`)** vs. **Bank Negara Malaysia (`BNM`) Overnight Policy Rate (`OPR`)**. Narrowing Fed–BNM spread (Fed cutting while BNM holds steady) is structurally bullish `MYR` (bearish `USD/MYR`).
2. **Balance of Payments, Trade & FDI Flows:**
   - Malaysia's **Electrical & Electronics (`E&E` / Penang Semicon) export cycle**, **Brent Oil / LNG & Palm Oil (`FCPO`) terms of trade**, **Hyperscale Data Center FDI inflows** (AWS, Microsoft, Google, Oracle, ByteDance building in Johor/Klang Valley), and BNM encouragement of GLC/exporter foreign-currency repatriation.
3. **Regional Anchor Correlation (`USD/CNH`):** The Ringgit has one of Asia's highest betas to the offshore Chinese Yuan (`CNH`) due to China being Malaysia's largest trading partner. Never analyze `USD/MYR` without checking `USD/CNH`!
4. **Technical Structure (`EMA 20/50/200`, `RSI` extremes `>70` / `<30`, Multi-month Support/Resistance zones).**

---

## 5. Crypto Assets (`BTC`, `ETH`, `SOL` & Crypto-AI Equities)

Analyze Crypto as a **Global Liquidity + Network Adoption + Leverage Structure** asset class:
1. **Macro Liquidity & Institutional Flows:**
   - Global central bank liquidity / `DXY` direction + **US Spot `BTC` / `ETH` ETF daily net inflows/outflows** (institutional bid vs. retail).
   - **Stablecoin Supply Velocity (`USDT` + `USDC` total market cap):** Expanding stablecoin supply = fresh dry powder entering on-chain markets.
2. **Derivatives & Leverage Positioning (排雷指标):**
   - **Perpetual Funding Rates & Open Interest (`OI`):** High positive funding (`>0.03%/8h`) + record OI while spot stalls = crowded long leverage flush risk! Negative funding after a liquidation cascade = high-probability contrarian bottom setup.
3. **Cycle & Rotation Structure:**
   - **`BTC` Dominance (`BTC.D`):** Rising `BTC.D` = risk-off or early-bull institutional `BTC`-only phase; falling `BTC.D` with rising `ETH/BTC` = broad altcoin/DeFi risk-on rotation.
   - **On-Chain Fundamentals (`ETH` / `SOL`):** L1/L2 active addresses, DEX volume, fee burn / staking yield, Real-World Asset (`RWA`) tokenization growth.
4. **Crypto × AI Semiconductor Equity Crossover:** Track Bitcoin miners pivoting megawatt power capacity to **AI/HPC GPU cloud hosting** (`IREN`, `CORZ`, `CIFR`, `WULF`) alongside `COIN` and `MSTR`.
