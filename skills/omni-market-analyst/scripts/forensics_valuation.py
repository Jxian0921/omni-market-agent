#!/usr/bin/env python3
"""
Deterministic Quarterly Report Forensics, Core Earnings Bridge & Valuation Calculator
("Deterministic Compute, LLM Narration" — Never let the LLM do mental math)

Capabilities:
  1. Core Earnings / PATAMI Reconciliation (strips FX gains/losses, fair-value one-offs,
     disposal gains, impairment reversals, SBC, and flags Malaysia MIDA Pioneer Tax Cliff).
  2. Forensic Accounting Quality Check:
     - Sloan Total Accruals Ratio = (Net Income - CFO) / Total Assets
     - Cash Conversion Ratio = CFO / Net Income
     - Working Capital Divergence: Receivable Days (DSO) & Inventory Days (DIO) vs Revenue Growth
     - 8-Variable Beneish M-Score (when prior-period balance sheet fields are supplied)
     - Pre-registered Earnings Credibility Grade (A / B / C / D) with automatic Buy-Veto rule.
  3. Valuation Cross-Check:
     - Reverse DCF (solves implied 5Y FCF CAGR priced into current share price)
     - 3-Scenario Probability-Weighted DCF (Bear / Base / Bull)
     - Semiconductor / Cyclical Through-Cycle Normalized Earnings Multiple check

Usage:
  python3 scripts/forensics_valuation.py --demo
  python3 scripts/forensics_valuation.py --input path/to/quarter_data.json
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any


def compute_core_earnings_bridge(data: dict[str, Any]) -> dict[str, Any]:
    cur = data.get("current_quarter", {})
    yoy = data.get("yoy_quarter", {})
    qoq = data.get("qoq_quarter", {})

    rev = float(cur.get("revenue", 0.0))
    reported_np = float(cur.get("reported_net_profit", 0.0))

    # Non-operating / one-off adjustments (positive = gain to subtract; negative = loss to add back)
    fx_gain_loss = float(cur.get("fx_gain_or_loss", 0.0))
    disposal_or_fv_gain = float(cur.get("one_off_gains_or_losses", 0.0))
    impairment_reversal = float(cur.get("impairment_reversal_or_charge", 0.0))
    sbc_expense = float(cur.get("sbc_expense", 0.0))  # US tech SBC tracking

    core_patami = reported_np - fx_gain_loss - disposal_or_fv_gain - impairment_reversal

    def _pct_chg(now_val: float, prev_val: float | None) -> float | None:
        if prev_val is None or prev_val == 0:
            return None
        return round(((now_val - prev_val) / abs(prev_val)) * 100.0, 2)

    yoy_core = yoy.get("core_net_profit", yoy.get("reported_net_profit"))
    qoq_core = qoq.get("core_net_profit", qoq.get("reported_net_profit"))

    effective_tax_rate = None
    pbt = cur.get("profit_before_tax")
    tax = cur.get("tax_expense")
    if isinstance(pbt, (int, float)) and pbt > 0 and isinstance(tax, (int, float)):
        effective_tax_rate = round((abs(tax) / pbt) * 100.0, 2)

    flags: list[str] = []
    if reported_np > 0 and abs(fx_gain_loss) / max(abs(reported_np), 1e-9) >= 0.15:
        direction = "inflated by FX gain" if fx_gain_loss > 0 else "depressed by FX loss"
        flags.append(
            f"MATERIAL_FX_DISTORTION: Headline profit {direction} ({fx_gain_loss:,.2f}); judge strictly on Core PATAMI ({core_patami:,.2f})."
        )
    if data.get("market") == "MY" and effective_tax_rate is not None and effective_tax_rate < 10.0:
        flags.append(
            f"MIDA_PIONEER_TAX_CHECK: Effective tax rate is {effective_tax_rate}% (<10% vs 24% statutory MY corporate tax). Check Note B5 / Annual Report for Pioneer Status / ITA expiry cliff."
        )
    if rev > 0 and sbc_expense / rev > 0.12:
        flags.append(
            f"HIGH_SBC_DILUTION: Stock-based compensation is {round(sbc_expense / rev * 100, 1)}% of revenue; do not rely solely on Non-GAAP EPS."
        )

    return {
        "currency": data.get("currency", "USD"),
        "revenue": round(rev, 2),
        "revenue_yoy_pct": _pct_chg(rev, yoy.get("revenue")),
        "revenue_qoq_pct": _pct_chg(rev, qoq.get("revenue")),
        "reported_net_profit": round(reported_np, 2),
        "core_patami": round(core_patami, 2),
        "core_patami_margin_pct": round((core_patami / rev) * 100.0, 2) if rev > 0 else None,
        "core_patami_yoy_pct": _pct_chg(core_patami, yoy_core),
        "core_patami_qoq_pct": _pct_chg(core_patami, qoq_core),
        "effective_tax_rate_pct": effective_tax_rate,
        "bridge_flags": flags,
    }


def compute_forensics(data: dict[str, Any]) -> dict[str, Any]:
    cur = data.get("current_quarter", {})
    prev = data.get("yoy_quarter", {})

    np_val = float(cur.get("reported_net_profit", 0.0))
    cfo = cur.get("operating_cash_flow")
    assets = cur.get("total_assets")
    rev = float(cur.get("revenue", 0.0))
    cogs = float(cur.get("cogs", 0.0))
    rec = cur.get("receivables")
    inv = cur.get("inventory")

    red_flags: list[str] = []
    metrics: dict[str, Any] = {}

    if isinstance(cfo, (int, float)) and isinstance(assets, (int, float)) and assets > 0:
        accrual_ratio = (np_val - cfo) / assets
        metrics["sloan_total_accruals_pct"] = round(accrual_ratio * 100.0, 2)
        if accrual_ratio > 0.10:
            red_flags.append(f"HIGH_ACCRUALS_RED_FLAG: Sloan accruals {accrual_ratio*100:.1f}% (>10% threshold).")

    if isinstance(cfo, (int, float)) and np_val > 0:
        cash_conv = cfo / np_val
        metrics["cash_conversion_ratio"] = round(cash_conv, 2)
        if cash_conv < 0.75:
            red_flags.append(f"WEAK_CASH_CONVERSION: CFO/Net Profit = {cash_conv:.2f}x (<0.75x).")

    days_in_period = float(cur.get("days_in_period", 90.0))
    if isinstance(rec, (int, float)) and rev > 0:
        dso = (rec / rev) * days_in_period
        metrics["dso_days"] = round(dso, 1)
        if prev.get("receivables") and prev.get("revenue"):
            prev_dso = (float(prev["receivables"]) / float(prev["revenue"])) * days_in_period
            metrics["prev_dso_days"] = round(prev_dso, 1)
            if dso - prev_dso > 12:
                red_flags.append(
                    f"DSO_STRETCH_RED_FLAG: Receivable days jumped from {prev_dso:.1f}d to {dso:.1f}d (possible channel stuffing or relaxed credit)."
                )

    if isinstance(inv, (int, float)) and cogs > 0:
        dio = (inv / cogs) * days_in_period
        metrics["inventory_days_dio"] = round(dio, 1)
        if prev.get("inventory") and prev.get("cogs"):
            prev_dio = (float(prev["inventory"]) / float(prev["cogs"])) * days_in_period
            metrics["prev_inventory_days_dio"] = round(prev_dio, 1)
            if dio - prev_dio > 15:
                red_flags.append(
                    f"INVENTORY_BUILD_WARNING: Inventory days rose from {prev_dio:.1f}d to {dio:.1f}d — verify restocking vs end-demand slowdown."
                )

    # Optional 8-variable Beneish M-Score if full YoY fields exist
    beneish_fields = ("revenue", "receivables", "gross_profit", "current_assets", "ppe", "total_assets", "depreciation", "sga", "total_liabilities")
    if all(cur.get(k) is not None and prev.get(k) is not None for k in beneish_fields) and cfo is not None:
        try:
            dsri = (cur["receivables"] / cur["revenue"]) / (prev["receivables"] / prev["revenue"])
            gm_t = cur["gross_profit"] / cur["revenue"]
            gm_p = prev["gross_profit"] / prev["revenue"]
            gmi = gm_p / gm_t
            aqi_t = 1.0 - (cur["current_assets"] + cur["ppe"]) / cur["total_assets"]
            aqi_p = 1.0 - (prev["current_assets"] + prev["ppe"]) / prev["total_assets"]
            aqi = aqi_t / aqi_p if aqi_p != 0 else 1.0
            sgi = cur["revenue"] / prev["revenue"]
            dep_t = cur["depreciation"] / (cur["depreciation"] + cur["ppe"])
            dep_p = prev["depreciation"] / (prev["depreciation"] + prev["ppe"])
            depi = dep_p / dep_t
            sgai = (cur["sga"] / cur["revenue"]) / (prev["sga"] / prev["revenue"])
            lvgi = (cur["total_liabilities"] / cur["total_assets"]) / (prev["total_liabilities"] / prev["total_assets"])
            tata = (np_val - cfo) / cur["total_assets"]
            m_score = (
                -4.84
                + 0.920 * dsri
                + 0.528 * gmi
                + 0.404 * aqi
                + 0.892 * sgi
                + 0.115 * depi
                - 0.172 * sgai
                + 4.679 * tata
                - 0.327 * lvgi
            )
            metrics["beneish_m_score"] = round(m_score, 2)
            if m_score > -1.78:
                red_flags.append(f"BENEISH_M_SCORE_ALERT: M-Score {m_score:.2f} > -1.78 manipulation threshold.")
        except ZeroDivisionError:
            pass

    # Credibility Grade Calibration
    severe = sum(1 for f in red_flags if "BENEISH" in f or "HIGH_ACCRUALS" in f)
    if severe >= 2:
        grade = "D"
        rule = "AVOID (Credibility Veto — valuation discount may not override accounting risk)"
    elif severe == 1 or len(red_flags) >= 2:
        grade = "C"
        rule = "HOLD / WATCH MAX (Buy Veto active until cash conversion or working capital normalizes)"
    elif len(red_flags) == 1:
        grade = "B"
        rule = "ELIGIBLE (Monitor flagged working-capital item next quarter)"
    else:
        grade = "A"
        rule = "CLEAN (High cash-backed earnings credibility)"

    return {
        "credibility_grade": grade,
        "action_constraint": rule,
        "metrics": metrics,
        "red_flags": red_flags,
    }


def _dcf_equity_per_share(
    base_fcf: float,
    growth_5y: float,
    terminal_growth: float,
    wacc: float,
    net_cash: float,
    shares: float,
) -> float:
    pv = 0.0
    fcf = base_fcf
    for yr in range(1, 6):
        fcf = fcf * (1.0 + growth_5y)
        pv += fcf / ((1.0 + wacc) ** yr)
    term_fcf = fcf * (1.0 + terminal_growth)
    term_val = term_fcf / max(wacc - terminal_growth, 0.015)
    pv_term = term_val / ((1.0 + wacc) ** 5)
    eq_val = pv + pv_term + net_cash
    return eq_val / shares


def compute_valuation(data: dict[str, Any]) -> dict[str, Any]:
    val = data.get("valuation_inputs")
    if not val:
        return {"note": "No valuation_inputs supplied; skipped DCF."}

    price = float(val["share_price"])
    shares = float(val["diluted_shares"])
    base_fcf = float(val["ttm_fcf"])
    net_cash = float(val.get("net_cash", 0.0))
    wacc = float(val.get("wacc", 0.095))
    term_g = float(val.get("terminal_growth", 0.03))

    # 1. Reverse DCF binary search for implied 5Y FCF CAGR
    Implied_g = None
    if base_fcf > 0 and shares > 0:
        lo, hi = -0.30, 0.80
        for _ in range(50):
            mid = (lo + hi) / 2.0
            est = _dcf_equity_per_share(base_fcf, mid, term_g, wacc, net_cash, shares)
            if est < price:
                lo = mid
            else:
                hi = mid
        Implied_g = round(((lo + hi) / 2.0) * 100.0, 2)

    # 2. 3-Scenario Probability-Weighted DCF
    scenarios_out: dict[str, Any] = {}
    weighted_fv = 0.0
    prob_sum = 0.0
    for name, sc in val.get("scenarios", {}).items():
        g = float(sc["fcf_cagr_5y"])
        prob = float(sc["prob"])
        fv = _dcf_equity_per_share(base_fcf, g, term_g, wacc, net_cash, shares)
        scenarios_out[name] = {
            "fcf_cagr_5y_pct": round(g * 100.0, 2),
            "probability": prob,
            "fair_value_per_share": round(fv, 2),
            "upside_pct": round(((fv - price) / price) * 100.0, 2),
        }
        weighted_fv += fv * prob
        prob_sum += prob

    if prob_sum > 0:
        weighted_fv /= prob_sum

    # 3. Through-Cycle Normalized Earnings Check (crucial for Semicon / Cyclicals)
    through_cycle: dict[str, Any] = {}
    if val.get("normalized_cycle_eps") and val.get("warranted_cycle_pe"):
        norm_eps = float(val["normalized_cycle_eps"])
        norm_pe = float(val["warranted_cycle_pe"])
        norm_fv = norm_eps * norm_pe
        through_cycle = {
            "normalized_cycle_eps": norm_eps,
            "implied_ThroughCycle_PE_at_spot": round(price / norm_eps, 2) if norm_eps > 0 else None,
            "warranted_cycle_pe": norm_pe,
            "through_cycle_fair_value": round(norm_fv, 2),
        }

    return {
        "spot_price": price,
        "wacc_pct": round(wacc * 100.0, 2),
        "terminal_growth_pct": round(term_g * 100.0, 2),
        "reverse_dcf_implied_5y_fcf_cagr_pct": Implied_g,
        "probability_weighted_fair_value": round(weighted_fv, 2) if prob_sum > 0 else None,
        "expected_upside_pct": round(((weighted_fv - price) / price) * 100.0, 2) if prob_sum > 0 else None,
        "scenarios": scenarios_out,
        "through_cycle_check": through_cycle,
    }


DEMO_PAYLOAD = {
    "company": "Sample Penang Semicon-MedTech Berhad (MYX:DEMO)",
    "market": "MY",
    "currency": "MYR",
    "current_quarter": {
        "revenue": 185.4,
        "cogs": 132.0,
        "gross_profit": 53.4,
        "profit_before_tax": 38.2,
        "tax_expense": 2.3,
        "reported_net_profit": 35.9,
        "fx_gain_or_loss": 7.4,
        "one_off_gains_or_losses": 0.0,
        "impairment_reversal_or_charge": 0.0,
        "operating_cash_flow": 31.5,
        "receivables": 68.0,
        "inventory": 54.0,
        "current_assets": 310.0,
        "ppe": 195.0,
        "total_assets": 540.0,
        "depreciation": 9.2,
        "sga": 14.5,
        "total_liabilities": 110.0,
        "days_in_period": 90,
    },
    "yoy_quarter": {
        "revenue": 152.0,
        "cogs": 111.0,
        "gross_profit": 41.0,
        "reported_net_profit": 24.8,
        "core_net_profit": 25.5,
        "receivables": 51.0,
        "inventory": 44.0,
        "current_assets": 275.0,
        "ppe": 180.0,
        "total_assets": 485.0,
        "depreciation": 8.5,
        "sga": 12.2,
        "total_liabilities": 102.0,
    },
    "qoq_quarter": {
        "revenue": 171.0,
        "reported_net_profit": 27.2,
        "core_net_profit": 26.8,
    },
    "valuation_inputs": {
        "share_price": 3.40,
        "diluted_shares": 1100.0,
        "ttm_fcf": 108.0,
        "net_cash": 190.0,
        "wacc": 0.095,
        "terminal_growth": 0.03,
        "normalized_cycle_eps": 0.125,
        "warranted_cycle_pe": 28.0,
        "scenarios": {
            "bear": {"fcf_cagr_5y": 0.06, "prob": 0.25},
            "base": {"fcf_cagr_5y": 0.15, "prob": 0.50},
            "bull": {"fcf_cagr_5y": 0.24, "prob": 0.25},
        },
    },
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Deterministic Forensics & Valuation Calculator")
    parser.add_argument("--demo", action="store_true", help="Run built-in Penang Semicon-MedTech demo")
    parser.add_argument("--input", type=str, help="Path to JSON input file")
    args = parser.parse_args()

    if args.demo:
        payload = DEMO_PAYLOAD
    elif args.input:
        with open(args.input, "r", encoding="utf-8") as fh:
            payload = json.load(fh)
    else:
        parser.print_help()
        sys.exit(1)

    result = {
        "company": payload.get("company"),
        "core_earnings_bridge": compute_core_earnings_bridge(payload),
        "forensic_accounting": compute_forensics(payload),
        "valuation_cross_check": compute_valuation(payload),
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
