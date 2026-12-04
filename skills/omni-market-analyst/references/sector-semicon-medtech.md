# Sector Playbook: Semiconductors, MedTech × Semicon Crossover & AI Infrastructure

Read this handbook whenever analyzing **Technology, Semiconductors, Medical Devices (especially Semicon/Sensor-enabled MedTech), Precision Engineering, or AI Power/Data Center Infrastructure** across the **US** and **Bursa Malaysia (`MYX`)**.

---

## 1. Semiconductor Value-Chain Playbook (US + Malaysia Penang/Kulim Cluster)

Never apply one generic template to "Semiconductors." First classify the company's exact node in the value chain:

| Value-Chain Node | US Representative Tickers | Malaysia (`MYX`) Representative Tickers | Primary Value Drivers & Cycle KPIs |
| :--- | :--- | :--- | :--- |
| **Fabless / AI Compute / Analog** | `NVDA`, `AMD`, `AVGO`, `MRVL`, `QCOM`, `TXN`, `ADI` | `OPPSTAR` (`0275`, IC design) | Compute/watt, software lock-in (`CUDA`), ASP + content-per-system, hyperscaler Capex, CoWoS/HBM allocation |
| **WFE Equipment / EDA / Inspection** | `ASML`, `AMAT`, `LRCX`, `KLAC`, `SNPS`, `CDNS` | `VITROX` (`0097`), `PENTA` (`7160`), `GREATEC` (`0208`), `MI` (`5286`), `MMSV` | Book-to-bill ratio, executable backlog quality, customer fab utilization, installed-base service revenue |
| **Foundry & Memory** | `TSM`, `INTC`, `MU` | — | Wafer starts, node yield, HBM bit shipment vs ASP, cross-cycle ROIC, Capex-to-depreciation bridge |
| **OSAT (Packaging & Testing)** | `AMKR`, `ASX` | `INARI` (`0166`), `MPI` (`3867`), `UNISEM` (`5005`), `KESM` | RF/Optoelectronics/Advanced packaging utilization %, smartphone/AI server cycle, `USD/MYR` FX sensitivity, customer concentration (e.g., Broadcom/Skyworks/Infineon) |
| **Front-End Precision / Cleanroom / Gases / EMS** | `ENTG`, `FLEX`, `JBL`, `SMCI` | `FRONTKN` (`0128`), `UWC` (`5292`), `SAM` (`9822`), `KGB` (`0151`), `NATGATE` (`0270`), `VSI` (`6963`), `PIE` (`7095`) | Leading-edge fab wafer-cleaning demand (`FRONTKN` TSMC tie-in), ultra-high-purity gas backlog (`KGB`), AI server assembly (`NATGATE`), sheet-metal/mechatronic qualification |

### Mandatory Semiconductor Rules
1. **3-Layer Inventory Verification (三层库存交叉验证):** Never look at company inventory days (`DIO`) alone. Cross-check:
   - **Layer 1:** Company `DIO` & `DSO` QoQ/YoY direction.
   - **Layer 2:** Downstream customer inventory & Hyperscaler/Auto/Industrial Capex guidance.
   - **Layer 3:** Industry shipments/pricing (`WSTS`, `SEMI` billings, `SOX` / `SMH` relative strength).
2. **Ban on Peak-Earnings Multiples (严禁峰值利润套中枢倍数):** Cyclical semiconductors look "cheapest" on trailing `P/E` at the top of the cycle and "most expensive" at the trough. Always run `scripts/forensics_valuation.py` with `normalized_cycle_eps` to check **Through-Cycle P/E**.
3. **Geopolitics & AI Diffusion Rules:** Explicitly assess US `BIS` export controls, tariff routing ("China+1" / "Taiwan+1" beneficiary orders flowing into Penang/Kulim/Johor), and data-center GPU compliance rules.

---

## 2. Medical Devices × Semiconductor Crossover ("Bio-Silicon & Precision MedTech")

This hybrid vertical—where **semiconductors, MEMS/optical sensors, mixed-signal ASICs, and precision mechatronics meet regulated medical devices**—offers superior downside protection compared to pure consumer electronics.

### Ecosystem Map
- **US Bio-Silicon & MedTech Leaders:**
  - **Robotic, Cardiac & Connected Devices:** `ISRG` (Intuitive Surgical), `DXCM` (Dexcom CGM biosensors), `ABT` (Abbott FreeStyle Libre / structural heart), `BSX` (Boston Scientific pulsed-field ablation), `EW` (Edwards Lifesciences), `SYK` (Stryker), `MDT` (Medtronic), `GEHC` (GE HealthCare photon-counting CT / AI imaging).
  - **Medical-Grade Semiconductor Enablers:** `TXN` (Texas Instruments), `ADI` (Analog Devices — clinical vital-sign AFE/optical/ultrasound chips), `STM`, `ON` (implantable ultra-low-power chips & image sensors).
- **Malaysia (`MYX`) Penang MedTech × Semicon Crossover:**
  - **`UWC` (`5292`):** Dual engine across back-end semiconductor testers and life-science/DNA sequencing/virus-testing precision subsystems.
  - **`PENTA` (`7160` / Pentamaster Medical):** Automated inspection/ATE for semiconductors + sterile single-use medical device assembly automation.
  - **`SCOMNET` (`0001` — Supercomnet):** High-margin FDA/CE Class II & III medical cables/catheters for global MedTech OEMs (e.g., Edwards Lifesciences, Merit Medical, Ambu).
  - **`SAM` (`9822`) & `VITROX` (`0097`):** Precision aerospace/semicon/life-science equipment & high-precision 3D X-ray/optical inspection.
  - **Pure MY MedTech/Consumables:** `UMC` (`0256` UMediC), `OPTIMAX`, `IHH` (`5225`), `KPJ` (`5878`), `HARTA` (`5168`), `KOSSAN` (`7153`).

### Why MedTech × Semicon Has a Structural Moat (Must Evaluate)
1. **Regulatory Switching Wall (`FDA 510(k)` / `PMA` / `CE MDR` / `ISO 13485`):** Once a custom ASIC, sensor, cable, or precision subsystem is validated inside an FDA-approved Class II/III device, switching suppliers requires costly regulatory re-validation (1–3+ years). Verify whether the company holds **`ISO 13485`** certification and **`FDA` establishment registration**.
2. **Razor-and-Blade Recurring Revenue (装机基数 + 高毛利耗材闭环):** Separate one-time **Capital Equipment (`Installed Base`)** from recurring **Consumables / Sensors / Catheters / Service (`Attach Rate`)**. Rising installed base + stable/rising utilization per system = compounding cash flow.
3. **MedTech Red Flags:**
   - **FDA `MAUDE` Adverse Events / Class I Recalls / Warning Letters** (can instantly freeze hospital orders or imports).
   - **CMS / Insurance Reimbursement Cuts** or GLP-1/drug substitution narratives (always verify actual procedure volume vs. headline fear).
   - **OEM Inventory Destocking:** Post-surge medical OEM destocking lasts 2–4 quarters; track OEM order visibility in Bursa Note B3 / US earnings calls.

---

## 3. High-Synergy Adjacent Sector: AI Power, Grid & Malaysia Data Center Boom

Because AI semiconductors cannot operate without gigawatts of power, liquid cooling, and grid substations:
- **US Plays:** `VRT` (Vertiv thermal/power), `GEV` (GE Vernova turbines/grid), `ETN` (Eaton electrical), `CEG` / `VST` (nuclear/baseload IPPs).
- **Malaysia (`MYX`) Johor / Cyberjaya Data Center Value Chain:**
  - **Power & Utilities:** `TENAGA` (`5347` national grid Capex beneficiary), `YTLPOWR` (`6742` AI DC + power).
  - **Hyperscale DC Construction & M&E:** `GAMUDA` (`5398` fast-track IBS DC build), `SUNCON` (`5263`), `IJM` (`3336`), `MNHD` (`0245` underground utilities & DC substations), `KGB` (`0151` industrial gas/cooling).
