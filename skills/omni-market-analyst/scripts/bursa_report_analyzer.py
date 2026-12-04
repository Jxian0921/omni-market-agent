#!/usr/bin/env python3
"""
Deep Bursa Malaysia (KLSE) Financial Report, Dividend, Debt, Insider & News Analyzer
Extracts rich, primary-grade Bursa Malaysia intelligence AND auto-generates educational
"Why This Matters & Hidden Blind Spots" explanations for investors:

  1. 8-Quarter Bursa Quarterly Report History (Revenue, Net Profit, EPS, DPS, NTA, ROE, QoQ%, YoY%).
  2. Latest Official Bursa Quarter Report Summary verification.
  3. Deep Balance Sheet, Debt vs Cash, Cash Flow (CFO vs Capex vs FCF), Margins & Valuation.
  4. Full Recent Dividend History (Ex-Date 除权日, Payment Date 派息日, Sen per share, Yield %, Payout %).
  5. Full Text of Latest Official Bursa Corporate Announcements (Placements, Bonus Issues, Contracts, AGM).
  6. Big-Money Institutional & Insider Shareholding Tracker (EPF 公积金局, KWAP, PNB, Directors).
  7. Expanded Multi-Source News (KLSE Screener EN/中文 + Moomoo EN/中文 + The Edge / StarBiz / 中文财经).
  8. Automated Mentor Diagnostics ("What matters & what beginners miss").

Usage:
  python3 scripts/bursa_report_analyzer.py --stock UWC --out /tmp/bursa_uwc.json
  python3 scripts/bursa_report_analyzer.py --stock INARI --out /tmp/bursa_inari.json
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any


USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"
CODES_PATH = Path(__file__).resolve().parent.parent / "references" / "bursa_codes.json"

TV_DEEP_COLS = [
    "name",
    "description",
    "sector",
    "industry",
    "close",
    "change",
    "market_cap_basic",
    "total_revenue_ttm",
    "total_revenue_fq",
    "total_revenue_yoy_growth_fq",
    "total_revenue_qoq_growth_fq",
    "net_income_ttm",
    "net_income_fq",
    "net_income_yoy_growth_fq",
    "ebitda_ttm",
    "gross_margin_ttm",
    "operating_margin_ttm",
    "net_margin_ttm",
    "total_debt_fq",
    "net_debt_fq",
    "debt_to_equity_fq",
    "current_ratio_fq",
    "quick_ratio_fq",
    "cash_f_operating_activities_ttm",
    "capital_expenditures_ttm",
    "free_cash_flow_ttm",
    "return_on_equity_fq",
    "return_on_assets_fq",
    "return_on_invested_capital_fq",
    "dividends_yield_current",
    "dividend_payout_ratio_ttm",
    "price_earnings_ttm",
    "price_book_fq",
    "enterprise_value_ebitda_ttm",
    "earnings_release_next_date",
]


def _get(url: str, timeout: int = 12) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", errors="ignore")


def _strip_tags(s: str) -> str:
    clean = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", s, flags=re.S | re.I)
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", clean))).strip()


def resolve_bursa_stock(query: str) -> dict[str, Any]:
    q = query.upper().replace("MYX:", "").replace(".KL", "").strip()
    if CODES_PATH.exists():
        mapping = json.loads(CODES_PATH.read_text(encoding="utf-8"))
        if q in mapping:
            return mapping[q]
        for entry in mapping.values():
            if entry["code"] == q or entry["code"].lstrip("0") == q.lstrip("0"):
                return entry
    # Fallback numeric assume
    return {"code": q, "short_name": q, "full_name": q, "shariah": None}


def fetch_tv_deep_financials(short_name: str) -> dict[str, Any]:
    url = "https://scanner.tradingview.com/malaysia/scan"
    payload = json.dumps({"symbols": {"tickers": [f"MYX:{short_name}"]}, "columns": TV_DEEP_COLS}).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json", "User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=10) as r:
        resp = json.loads(r.read().decode("utf-8"))
    rows = resp.get("data", [])
    if not rows:
        return {}
    out = dict(zip(TV_DEEP_COLS, rows[0].get("d", [])))
    # Derive implied cash = total_debt - net_debt (since net_debt = total_debt - cash_and_short_term_investments)
    td = out.get("total_debt_fq")
    nd = out.get("net_debt_fq")
    if isinstance(td, (int, float)) and isinstance(nd, (int, float)):
        out["implied_cash_and_st_investments"] = round(td - nd, 2)
    for dt_key in ("earnings_release_next_date",):
        ts = out.get(dt_key)
        if isinstance(ts, (int, float)) and ts > 0:
            out[dt_key + "_iso"] = dt.datetime.fromtimestamp(int(ts), tz=dt.timezone.utc).strftime("%Y-%m-%d")
    return out


def parse_klsescreener_profile(code: str) -> dict[str, Any]:
    page = _get(f"https://www.klsescreener.com/v2/stocks/view/{code}")
    tables = re.findall(r"<table[^>]*>(.*?)</table>", page, flags=re.S)

    quarters: list[dict[str, Any]] = []
    annuals: list[dict[str, Any]] = []
    dividends: list[dict[str, Any]] = []
    shareholder_changes: list[dict[str, Any]] = []
    latest_qr_path: str | None = None

    for tbl in tables:
        headers = [_strip_tags(h) for h in re.findall(r"<th[^>]*>(.*?)</th>", tbl, flags=re.S)]
        rows = re.findall(r"<tr[^>]*>(.*?)</tr>", tbl, flags=re.S)

        # 1. Quarterly Reports Table
        if "QoQ%" in headers and "YoY%" in headers and "NTA" in headers:
            for r in rows[1:]:
                tds = [_strip_tags(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", r, flags=re.S)]
                links = re.findall(r'href=["\'](/v2/stock/financial-report/[^"\']+)["\']', r)
                if len(tds) >= 12:
                    if links and not latest_qr_path:
                        latest_qr_path = links[0]
                    quarters.append(
                        {
                            "eps_sen": tds[0],
                            "dps_sen": tds[1],
                            "nta_rm": tds[2],
                            "revenue": tds[3],
                            "net_profit": tds[4],
                            "quarter_no": tds[5],
                            "quarter_end": tds[6],
                            "financial_year": tds[7],
                            "announced_date": tds[8],
                            "roe": tds[9],
                            "qoq_pct": tds[10],
                            "yoy_pct": tds[11],
                            "report_url": f"https://www.klsescreener.com{links[0]}" if links else "",
                        }
                    )
                    if len(quarters) >= 8:
                        break

        # 2. Annual Summary Table
        elif "Financial Year" in headers and any("Revenue" in h for h in headers) and len(headers) >= 6 and not annuals:
            for r in rows[1:6]:
                tds = [_strip_tags(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", r, flags=re.S)]
                if len(tds) >= 6:
                    annuals.append(
                        {
                            "fy": tds[0],
                            "revenue_k": tds[1],
                            "net_profit_k": tds[2],
                            "eps_sen": tds[3],
                            "dividend_payout_pct": tds[4],
                            "net_margin_or_yoy": tds[5],
                        }
                    )

        # 3. Dividends Table
        elif "EX Date" in headers and "Payment Date" in headers and "Amount" in headers:
            for r in rows[1:]:
                tds = [_strip_tags(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", r, flags=re.S)]
                if len(tds) >= 6:
                    amt_rm = tds[5]
                    try:
                        sen = f"{float(amt_rm) * 100:.2f} sen"
                    except ValueError:
                        sen = amt_rm
                    dividends.append(
                        {
                            "announced": tds[0],
                            "fy": tds[1],
                            "subject": tds[2],
                            "ex_date": tds[3],
                            "payment_date": tds[4],
                            "amount_rm": amt_rm,
                            "amount_sen": sen,
                        }
                    )
                    if len(dividends) >= 8:
                        break

        # 4. Substantial Shareholder & Director Changes (EPF, KWAP, PNB, Insiders)
        elif headers[:5] == ["Announced", "Date Change", "Type", "Shares", "Name"]:
            for r in rows[1:16]:
                tds = [_strip_tags(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", r, flags=re.S)]
                if len(tds) >= 5:
                    shareholder_changes.append(
                        {
                            "announced": tds[0],
                            "date_change": tds[1],
                            "action": tds[2],
                            "shares": tds[3],
                            "holder_name": tds[4],
                        }
                    )

    # Extract Recent Bursa Announcements & fetch full body text of top 3!
    ann_links = re.findall(r'<a[^>]+href=["\'](/v2/announcements/view/\d+)["\'][^>]*>(.*?)</a>', page, flags=re.S)
    seen_ann = set()
    detailed_announcements: list[dict[str, Any]] = []
    for path, raw_title in ann_links:
        if path in seen_ann:
            continue
        title = _strip_tags(raw_title)
        if not title or title.lower() == "view":
            continue
        seen_ann.add(path)
        full_url = f"https://www.klsescreener.com{path}"
        body_excerpt = ""
        if len(detailed_announcements) < 4:
            try:
                ann_html = _get(full_url, timeout=8)
                txt = _strip_tags(ann_html)
                # Slice around Subject / Description / Announcement Info
                m = re.search(r"(Subject .*?)(?:View original announcement|© KLSE Screener)", txt)
                body_excerpt = (m.group(1) if m else txt[400:1800])[:1100]
            except Exception:
                body_excerpt = ""
        detailed_announcements.append({"title": title, "url": full_url, "detail_summary": body_excerpt})
        if len(detailed_announcements) >= 6:
            break

    # Fetch Official Bursa Summary Table from Latest Quarter Report page
    latest_qr_official_text = ""
    if latest_qr_path:
        try:
            qr_html = _get(f"https://www.klsescreener.com{latest_qr_path}", timeout=8)
            qr_txt = _strip_tags(qr_html)
            m = re.search(r"(SUMMARY OF KEY FINANCIAL INFORMATION.*?)(?:Definition of Subunit|View original report)", qr_txt)
            latest_qr_official_text = (m.group(1) if m else qr_txt[300:1600])[:1200]
        except Exception:
            pass

    # Extract KLSE Screener Local News (EN + 中文)
    news_items: list[dict[str, str]] = []
    try:
        n_html = _get(f"https://www.klsescreener.com/v2/news/stock/{code}", timeout=8)
        for n_path, n_title in re.findall(r'<a[^>]+href=["\'](/v2/news/view/[^"\']+)["\'][^>]*>(.*?)</a>', n_html, flags=re.S):
            t = _strip_tags(n_title)
            if len(t) > 12 and not any(x["title"] == t for x in news_items):
                news_items.append({"source": "KLSE Screener", "title": t, "url": f"https://www.klsescreener.com{n_path}"})
                if len(news_items) >= 8:
                    break
    except Exception:
        pass

    return {
        "quarterly_reports_history": quarters,
        "latest_qr_official_summary": latest_qr_official_text,
        "annual_history": annuals,
        "dividend_history": dividends,
        "bursa_announcements_detailed": detailed_announcements,
        "institutional_and_insider_trades": shareholder_changes,
        "klse_local_news": news_items,
    }


def fetch_extra_bursa_news(short_name: str, full_name: str) -> list[dict[str, str]]:
    combined: list[dict[str, str]] = []
    # 1. Moomoo EN + ZH News
    for lang in ("en", "zh-CN"):
        try:
            params = urllib.parse.urlencode({"keyword": short_name, "size": "6", "news_type": "1", "lang": lang, "sort_type": "2"})
            req = urllib.request.Request(
                f"https://ai-news-search.moomoo.com/news_search?{params}",
                headers={"User-Agent": "moomoo-stock-digest/0.0.4 (Skill)"},
            )
            with urllib.request.urlopen(req, timeout=8) as r:
                data = json.loads(r.read().decode("utf-8")).get("data") or []
            for it in data:
                ts = it.get("publish_time")
                dt_s = dt.datetime.fromtimestamp(int(ts), tz=dt.timezone.utc).strftime("%Y-%m-%d") if ts and str(ts).isdigit() else ""
                title = _strip_tags(it.get("title", ""))
                if title and not any(x["title"] == title for x in combined):
                    combined.append({"source": f"Moomoo ({lang})", "date": dt_s, "title": title, "url": it.get("url", "")})
            time.sleep(0.45)
        except Exception:
            pass

    # 2. Malaysian Business Media RSS (The Edge, StarBiz, eNanyang 南洋, Sin Chew 星洲, Oriental Daily 东方)
    q = urllib.parse.quote(
        f'"{short_name}" OR "{full_name.split()[0]}" (site:theedgemalaysia.com OR site:thestar.com.my OR site:enanyang.my OR site:sinchew.com.my OR site:orientaldaily.com.my)'
    )
    rss_url = f"https://news.google.com/rss/search?q={q}&hl=en-MY&gl=MY&ceid=MY:en"
    try:
        xml_b = urllib.request.urlopen(urllib.request.Request(rss_url, headers={"User-Agent": USER_AGENT}), timeout=8).read()
        root = ET.fromstring(xml_b)
        for item in root.findall(".//item")[:8]:
            t = _strip_tags(item.findtext("title") or "")
            if t and not any(x["title"] == t for x in combined):
                combined.append(
                    {
                        "source": item.findtext("source") or "MY Media",
                        "date": (item.findtext("pubDate") or "")[:16],
                        "title": t,
                        "url": item.findtext("link") or "",
                    }
                )
    except Exception:
        pass
    return combined


def build_investor_mentor_guide(meta: dict[str, Any], tv: dict[str, Any], klse: dict[str, Any]) -> list[dict[str, str]]:
    """
    Translates raw financial & Bursa report items into clear, actionable Bilingual lessons
    covering BOTH what the numbers say AND hidden blind spots beginners don't know to check!
    """
    insights: list[dict[str, str]] = []
    rev_yoy = tv.get("total_revenue_yoy_growth_fq")
    rev_qoq = tv.get("total_revenue_qoq_growth_fq")
    np_yoy = tv.get("net_income_yoy_growth_fq")
    gm = tv.get("gross_margin_ttm")
    nm = tv.get("net_margin_ttm")

    # 1. Revenue & Earnings Momentum (YoY vs QoQ + FX blindspot)
    if isinstance(rev_yoy, (int, float)):
        qoq_txt = f"{rev_qoq:+.1f}%" if isinstance(rev_qoq, (int, float)) else "N/A"
        np_txt = f"{np_yoy:+.1f}%" if isinstance(np_yoy, (int, float)) else "N/A"
        insights.append(
            {
                "pillar": "1. Revenue & Profit Quality (营业额与盈利含金量)",
                "snapshot": f"Rev YoY: {rev_yoy:+.1f}% | Rev QoQ: {qoq_txt} | Net Profit YoY: {np_txt} | Gross Margin: {gm or 0:.1f}% | Net Margin: {nm or 0:.1f}%",
                "what_it_means_zh_en": (
                    "【怎么看 / Why it matters】YoY (同比) 看长期大趋势，QoQ (环比对比上一季) 最能提前抓到订单拐点！"
                    "【新手盲区 / Blind Spot】大马出口科技/医疗股以美金结算，季报净利常被『未实现外汇盈亏 Unrealized FX Gain/Loss』扭曲——若营业额涨但净利跌，先查是不是马币升值造成的账面汇损，而非生意变差！"
                ),
            }
        )

    # 2. Debt vs Cash Fortress (Net Cash vs Net Debt + Current Ratio)
    td = tv.get("total_debt_fq") or 0.0
    nd = tv.get("net_debt_fq") or 0.0
    cash = tv.get("implied_cash_and_st_investments") or 0.0
    de = tv.get("debt_to_equity_fq")
    cr = tv.get("current_ratio_fq")
    is_net_cash = nd < 0
    net_pos_str = f"NET CASH 净现金 RM {abs(nd)/1e6:,.1f}M" if is_net_cash else f"NET DEBT 净负债 RM {nd/1e6:,.1f}M"
    insights.append(
        {
            "pillar": "2. Cash vs. Debt Safety (现金与债务安全垫)",
            "snapshot": f"{net_pos_str} (Cash: RM {cash/1e6:,.1f}M vs Debt: RM {td/1e6:,.1f}M) | Debt/Equity: {de or 0:.2f}x | Current Ratio: {cr or 0:.2f}x",
            "what_it_means_zh_en": (
                f"{'✅ 现金大于总借贷（净现金公司），高利率环境下不仅不怕利息压力，还能拿现金赚利息或派息！' if is_net_cash else '⚖️ 借款略高于现金，但负债率仅 ' + f'{de or 0:.2f}x' + '，只要流动比率 Current Ratio > 1.5x 就没有短期偿债危机。'} "
                "【新手盲区 / Blind Spot】千万别只看 Total Debt 绝对值！要看『Net Debt 净负债 = 总债务 - 总现金』以及『Current Ratio 流动比率 (<1.0x 危险，>2.0x 极安全)』。"
            ),
        }
    )

    # 3. Cash Flow Truth: Operating Cash Flow (CFO) vs Capex vs FCF
    cfo = tv.get("cash_f_operating_activities_ttm") or 0.0
    capex = tv.get("capital_expenditures_ttm") or 0.0
    fcf = tv.get("free_cash_flow_ttm") or 0.0
    np_ttm = tv.get("net_income_ttm") or 1.0
    conv = cfo / np_ttm if np_ttm > 0 else 0.0
    insights.append(
        {
            "pillar": "3. Real Cash Flow vs Capex (真金白银现金流 vs 扩产开支 — 最重要排雷项!)",
            "snapshot": f"Operating Cash Flow (CFO): RM {cfo/1e6:,.1f}M ({conv:.2f}x of Net Profit) | Capex: RM {capex/1e6:,.1f}M | Free Cash Flow (FCF): RM {fcf/1e6:,.1f}M",
            "what_it_means_zh_en": (
                "【怎么看 / Why it matters】账面利润可以靠会计调节，但『经营现金流 CFO』不会骗人（CFO / 净利 >= 0.8x 代表赚到真现金）。"
                f"{' 当前 CFO 为正 (+RM ' + f'{cfo/1e6:,.1f}M' + ')，FCF 之所以偏低/为负是因为公司砸了 RM ' + f'{abs(capex)/1e6:,.1f}M' + ' 买设备扩建新厂 (Growth Capex)，属于良性扩张，不是亏损烧钱！' if (cfo > 0 and fcf <= 0) else ' 当前扣除扩产开支后仍产生正自由现金流 (FCF)，造血能力极强！'}"
            ),
        }
    )

    # 4. Dividends, Ex-Date & Payout Sustainability
    dy = tv.get("dividends_yield_current") or 0.0
    payout = tv.get("dividend_payout_ratio_ttm") or 0.0
    divs = klse.get("dividend_history", [])
    last_div = f"{divs[0]['amount_sen']} (Ex-Date: {divs[0]['ex_date']}, Pay: {divs[0]['payment_date']})" if divs else "No recent dividend"
    insights.append(
        {
            "pillar": "4. Dividend & Ex-Date Rules (股息率、除权日与派息可持续性)",
            "snapshot": f"Trailing Yield: {dy:.2f}% | Payout Ratio: {payout:.1f}% | Latest: {last_div}",
            "what_it_means_zh_en": (
                "【怎么看 / Why it matters】想拿马股股息，必须在『Ex-Date (除权日)』前一天收盘持有股票；Ex-Date 当天买入没有当期股息！"
                f"{' 公司处于高速扩产期（不派息把钱投入高 ROE 新厂），投资逻辑看资本增值而非收息。' if dy == 0 else ' 留意派息率 Payout Ratio：若 >100%，必须像 Inari 一样手握巨额净现金才可持续，否则未来可能削减股息。'}"
            ),
        }
    )

    # 5. Institutional Smart Money (EPF / KWAP) + Shariah [S] + Corporate Exercise Check
    trades = klse.get("institutional_and_insider_trades", [])
    epf_buys = sum(1 for t in trades if "PROVIDENT" in t["holder_name"].upper() and "ACQUIRED" in t["action"].upper())
    epf_sells = sum(1 for t in trades if "PROVIDENT" in t["holder_name"].upper() and "DISPOSED" in t["action"].upper())
    shariah_str = "Shariah Compliant [S] ✅ (伊斯兰教义合规，大马机构/朝圣基金可买)" if meta.get("shariah") else "Non-Shariah ❌"
    insights.append(
        {
            "pillar": "5. Big-Money EPF Flows, Shariah [S] & Dilution Check (公积金局动向与配股排雷)",
            "snapshot": f"{shariah_str} | Recent S138 Filings: EPF Acquired ({epf_buys}x) vs Disposed ({epf_sells}x)",
            "what_it_means_zh_en": (
                "【高手盲区 / Pro Blind Spot】马股必看三大隐藏指标：① 公积金局 (EPF) 与退休基金 (KWAP) 的 Section 138 持续加仓还是减仓；"
                "② 是否有『Proposed Private Placement 私下配售新股』（会稀释每股盈利 EPS，需确认募资是建高毛利新厂还是补窟窿）；"
                "③ 槟城科技股常享 MIDA 先锋免税期 (有效税率 <10%)，到期后税率跳回 24% 会影响净利。"
            ),
        }
    )
    return insights


def analyze_bursa_stock(stock_query: str) -> dict[str, Any]:
    meta = resolve_bursa_stock(stock_query)
    code = meta["code"]
    short_name = meta["short_name"]

    tv_data = fetch_tv_deep_financials(short_name)
    klse_data = parse_klsescreener_profile(code)
    extra_news = fetch_extra_bursa_news(short_name, meta["full_name"])

    # Merge & deduplicate news (12-16 rich items!)
    all_news = list(klse_data.get("klse_local_news", []))
    for n in extra_news:
        if not any(existing["title"].lower() == n["title"].lower() for existing in all_news):
            all_news.append(n)

    mentor_guide = build_investor_mentor_guide(meta, tv_data, klse_data)

    return {
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "company_profile": meta,
        "deep_financial_metrics": tv_data,
        "investor_mentor_guide": mentor_guide,
        "quarterly_reports_8q": klse_data["quarterly_reports_history"],
        "latest_qr_official_bursa_summary": klse_data["latest_qr_official_summary"],
        "annual_financial_summary": klse_data["annual_history"],
        "dividend_history": klse_data["dividend_history"],
        "bursa_announcements_full_digest": klse_data["bursa_announcements_detailed"],
        "epf_kwap_insider_shareholding_changes": klse_data["institutional_and_insider_trades"],
        "expanded_news_feed": all_news[:15],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Deep Bursa Malaysia Report, Financial & News Analyzer")
    parser.add_argument("--stock", required=True, help="Bursa stock name or 4-digit code, e.g. UWC, INARI, 5292, 0166")
    parser.add_argument("--out", help="Optional JSON output path")
    args = parser.parse_args()

    result = analyze_bursa_stock(args.stock)
    txt = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        Path(args.out).write_text(txt, encoding="utf-8")
    else:
        print(txt)


if __name__ == "__main__":
    main()
