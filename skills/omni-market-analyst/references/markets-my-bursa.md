# Bursa Malaysia (`KLSE` / `MYX`) Official Filings, Quarter Reports & Market Handbook

Read this handbook whenever analyzing any **Malaysia-listed stock (`MYX:<NAME>` / 4-digit Bursa code)** or dissecting a **Bursa Malaysia Quarterly Report (QR)** or corporate announcement.

---

## 1. Bursa Ticker & Exchange Conventions
- **Bursa Stock Codes:** Every Bursa stock has BOTH a **4-digit numeric code** and a **short name** (e.g., `0166` / `INARI`, `0097` / `VITROX`, `5292` / `UWC`, `7160` / `PENTA`, `0001` / `SCOMNET`, `5347` / `TENAGA`, `1155` / `MAYBANK`).
- **TradingView Scanner Format:** Use `MYX:<SHORT_NAME>` (e.g., `MYX:INARI`, `MYX:VITROX`, `MYX:UWC`, `MYX:TENAGA`) in `scripts/market_intel.py`.
- **Trading Hours (`MYT` / `UTC+8`):** Morning session `09:00–12:30`, Afternoon session `14:30–17:00` (Quarterly reports & material announcements typically drop during the `12:30–14:30` lunch break or `17:00–19:00` post-close window!).

---

## 2. Dissecting a Bursa Malaysia Quarterly Report (季报 QR 必查结构)

Every Bursa Malaysia Quarterly Report follows **MFRS 134** + **Bursa Listing Requirements Appendix 9B**. Do NOT stop at the summary table on Page 1 — always check:

### Part A: Explanatory Notes to MFRS 134
- **Condensed Income Statement, Balance Sheet, Cash Flow:**
  - Check **Cumulative vs. Individual Quarter** columns! Always compute single-quarter **YoY (同比)** AND **QoQ (环比)** changes.
  - Check **Operating Cash Flow (`CFO`) vs. PATAMI** and **Cash & Short-Term Funds vs. Total Borrowings (Net Cash / Net Gearing)**.
- **Segmental Reporting:** Breakdown by geography (US, Europe, China, Malaysia, Singapore) and business division (e.g., Semicon vs. Life Science/Medical).

### Part B: Bursa Malaysia Listing Requirements Mandatory Notes (黄金信息区)
- **Note B1 · Review of Performance (YoY & Cumulative):** Management's explanation of revenue and PBT drivers by segment.
- **Note B2 · Variation of Results Against Immediate Preceding Quarter (QoQ):** Crucial for spotting **inflection points** (order recovery, utilization ramp, or margin squeeze) 1–2 quarters before YoY numbers turn!
- **Note B3 · Prospects / Commentary on Current Year:** Management's forward guidance, **unbilled orderbook (在手订单)**, tenderbook size, new factory (`Plant X`) floor space ramp, and customer qualification status.
- **Note B5 · Taxation (MIDA Pioneer Status / ITA Tax Cliff Check!):**
  - Many Penang semiconductor, ATE, and MedTech companies enjoy **0%–5% effective tax** under **MIDA Pioneer Status** or **Investment Tax Allowance (ITA)** vs. Malaysia's **24% statutory corporate tax rate** (and 15% Global Minimum Tax / Pillar Two for large MNCs).
  - Always flag when effective tax is `<10%` and check whether Pioneer Status renewal or expiry poses an earnings cliff.
- **Note B9 · Group Borrowings & Debt Securities:** Check USD vs. MYR debt denomination.
- **Note B11 / B12 · Dividends & Earnings Per Share.**

---

## 3. Core PATAMI Reconciliation (马股核心净利还原 — 必做排雷)

Malaysian export-oriented Tech, Semicon, MedTech, Glove, and Commodity companies experience massive swings in **Headline Net Profit (`PATAMI`)** due to **`USD/MYR` currency translation**.
- **Rule:** NEVER judge a Bursa exporter's quarter on Headline PATAMI! Run `scripts/forensics_valuation.py` or manually strip out:
  1. **Unrealized & Realized Foreign Exchange Gain / Loss (外汇盈亏)** — usually disclosed in the Income Statement notes or Cash Flow operating adjustments.
  2. **Fair Value Gain/Loss on Derivatives / Forward Contracts / Investment Properties.**
  3. **Gain/Loss on Disposal of PPE, Subsidiaries, or Quoted Shares.**
  4. **Allowance / Reversal of Impairment on Receivables or Inventory Write-downs/Write-backs.**
- **Interpretation:** If Headline PATAMI dropped `-25% YoY` solely because of a `RM 15m unrealized FX loss` during a sudden Ringgit rally while **Revenue (`in USD`) and Core PATAMI before FX grew `+18%`**, that is a **fundamental beat masked by accounting FX noise** (a classic institutional buying opportunity!). Conversely, a beat driven purely by FX gain while core operating profit shrank is a **low-quality beat**.

---

## 4. Malaysia-Specific Institutional & Structural Signals

1. **Section 138 Substantial Shareholder Filings (`EPF` / `KWAP` / `PNB` / `Khazanah`):**
   - `scripts/market_intel.py --news-keyword <NAME> --market MY` pulls `exchange_notices` (`news_type=2`), which captures official Bursa filings!
   - Watch persistent net accumulation vs. distribution by Malaysia's GLICs ("Smart Money" anchors):
     - **`EMPLOYEES PROVIDENT FUND BOARD (EPF / KWSP 公积金局)`**
     - **`KUMPULAN WANG PERSARAAN (KWAP 公务员退休基金)`**
     - **`PERMODALAN NASIONAL BERHAD (PNB / Amanah Saham)`**
     - **`LEMBAGA TABUNG HAJI`**
2. **SC Shariah-Compliant Status (`[S]`):**
   - Updated twice a year (May & November) by the Securities Commission Malaysia (`SAC`).
   - Financial ratio thresholds: **Cash placed in conventional accounts / Total Assets `< 33%`** AND **Conventional Debt / Total Assets `< 33%`**.
   - If a cash-rich Penang tech/MedTech stock parks too much cash in non-Islamic accounts or takes conventional debt `>= 33%`, losing `[S]` status forces Islamic funds to sell! Always note `[S]` compliance risk if conventional debt/cash nears `30–33%`.
3. **Corporate Exercises Common on Bursa:**
   - **Bonus Issue of Shares / Free Warrants:** Boosts retail liquidity, zero change to intrinsic enterprise value.
   - **Private Placement (私下配售):** Check dilution % (`10%` mandate vs. larger) and whether proceeds fund high-ROIC factory expansion or plug working-capital holes.
4. **Authoritative Local Sources Hierarchy:**
   - **Tier 1:** Official Bursa Malaysia Company Announcements & QR PDFs.
   - **Tier 2:** Licensed Malaysian IB Research (*Maybank IB, CGS International, RHB, Kenanga, Hong Leong IB, PublicInvest, MIDF/MBSB*) + *MyBURSA CBRS*.
   - **Tier 3:** *The Edge Malaysia* (`theedgemalaysia.com`), *StarBiz*, *南洋商报 eNanyang*, *星洲财经 Sin Chew*, *东方财经 Oriental Daily*, *财今 Caijin*.
