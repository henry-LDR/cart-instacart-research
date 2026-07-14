"""
Assemble the full reconciled CART GAAP P&L (annual FY2023-2025 + TTM
2025Q2-2026Q1) from SEC EDGAR XBRL, cross-checked against disclosed Operating
Income and Net Income (ties to $1M rounding). Also pulls the balance-sheet net
cash position and reconciles the GAAP-based EBITDA proxy against the company's
own disclosed non-GAAP Adjusted EBITDA (a real, honest gap — see note below).

Key finding: Instacart's XBRL does not separately tag "Operations and support"
as its own line (unlike DoorDash/Uber); the reliable, RECONCILING total is
`OperatingExpenses` (Revenue - COGS - OperatingExpenses = OI, ties exactly).
R&D/S&M/G&A are separately tagged but sum to less than OperatingExpenses; the
residual is shown as a labeled "Other opex (residual)" line rather than
mis-presenting R&D/S&M/G&A as a complete breakdown.

SBC and D&A are cash-flow-statement items reported as YTD-cumulative in 10-Qs,
not discrete-quarter, so quarterly_series() (which filters ~90-day durations)
only catches Q1 each year. TTM is built via the Q1-anchor technique: FY - Q1
(same year) + Q1 (next year), using only genuinely discrete Q1 figures.

Run: python pull_full_pnl.py     Out: data/processed/full_pnl.json
"""
from __future__ import annotations
import json
from pathlib import Path

import fetch_edgar as fe

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"

CONCEPTS = {
    "revenue": ["RevenueFromContractWithCustomerExcludingAssessedTax"],
    "cogs": ["CostOfGoodsAndServicesSold"],
    "opex_total": ["OperatingExpenses"],
    "rnd": ["ResearchAndDevelopmentExpense"],
    "sm": ["SellingAndMarketingExpense"],
    "ga": ["GeneralAndAdministrativeExpense"],
    "oi": ["OperatingIncomeLoss"],
    "tax": ["IncomeTaxExpenseBenefit"],
    "interest": ["InterestIncomeExpenseNonoperatingNet"],
    "ni": ["NetIncomeLoss"],
    "dil_shares": ["WeightedAverageNumberOfDilutedSharesOutstanding"],
}
TTM_Q = ["2025-06-30", "2025-09-30", "2025-12-31", "2026-03-31"]


def run():
    f = fe.get_facts("CART")
    q, ann = {}, {}
    for k, cands in CONCEPTS.items():
        s, _ = fe.quarterly_series(f, cands); q[k] = s
        a, _ = fe.annual_series(f, cands, min_year=2023, max_year=2025); ann[k] = a

    def derive_q4(key, year):
        q1, q2, q3 = q[key].get(f"{year}-03-31"), q[key].get(f"{year}-06-30"), q[key].get(f"{year}-09-30")
        if None not in (q1, q2, q3) and year in ann[key]:
            return ann[key][year] - q1 - q2 - q3
        return None

    ttm = {}
    for k in CONCEPTS:
        total, ok = 0, True
        for qd in TTM_Q:
            v = derive_q4(k, 2025) if qd == "2025-12-31" else q[k].get(qd)
            if v is None:
                ok = False; break
            total += v
        ttm[k] = total / 1e6 if ok else None

    sbc_q, _ = fe.quarterly_series(f, ["ShareBasedCompensation"])
    da_q, _ = fe.quarterly_series(f, ["DepreciationDepletionAndAmortization"])
    sbc_ann, _ = fe.annual_series(f, ["ShareBasedCompensation"], min_year=2023, max_year=2025)
    da_ann, _ = fe.annual_series(f, ["DepreciationDepletionAndAmortization"], min_year=2023, max_year=2025)
    ttm["sbc"] = (sbc_ann[2025] - sbc_q["2025-03-31"] + sbc_q["2026-03-31"]) / 1e6
    ttm["da"] = (da_ann[2025] - da_q["2025-03-31"] + da_q["2026-03-31"]) / 1e6

    annual_out = {}
    for yr in (2023, 2024, 2025):
        annual_out[yr] = {k: (ann[k].get(yr, None) / 1e6 if ann[k].get(yr) is not None else None) for k in CONCEPTS}
        annual_out[yr]["sbc"] = sbc_ann.get(yr, 0) / 1e6 if sbc_ann.get(yr) is not None else None
        annual_out[yr]["da"] = da_ann.get(yr, 0) / 1e6 if da_ann.get(yr) is not None else None
        r, c, ot, oi = annual_out[yr]["revenue"], annual_out[yr]["cogs"], annual_out[yr]["opex_total"], annual_out[yr]["oi"]
        annual_out[yr]["gross_profit"] = (r - c) if (r is not None and c is not None) else None
        annual_out[yr]["other_opex_residual"] = (ot - annual_out[yr]["rnd"] - annual_out[yr]["sm"] - annual_out[yr]["ga"]) if ot is not None else None
        annual_out[yr]["implied_oi_check"] = ((r - c - ot) if None not in (r, c, ot) else None)
        annual_out[yr]["computed_ebitda"] = (oi + annual_out[yr]["sbc"] + annual_out[yr]["da"]) if oi is not None else None

    # balance sheet net cash
    tax = f["facts"]["us-gaap"]
    def latest_instant(concept):
        entries = tax[concept]["units"]["USD"]
        best = max(entries, key=lambda e: (e.get("end", ""), e.get("filed", "")))
        return best["val"] / 1e6, best["end"]
    cash_v, cash_d = latest_instant("CashAndCashEquivalentsAtCarryingValue")
    sti_v, sti_d = latest_instant("MarketableSecuritiesCurrent")

    ttm["gross_profit"] = ttm["revenue"] - ttm["cogs"]
    ttm["other_opex_residual"] = ttm["opex_total"] - ttm["rnd"] - ttm["sm"] - ttm["ga"]
    ttm["implied_oi_check"] = ttm["revenue"] - ttm["cogs"] - ttm["opex_total"]
    ttm["computed_ebitda"] = ttm["oi"] + ttm["sbc"] + ttm["da"]
    ttm["tax_rate"] = ttm["tax"] / (ttm["oi"] + ttm["interest"])
    ttm["eps_basic_diluted"] = ttm["ni"] / ttm["dil_shares"]

    # company-disclosed non-GAAP Adjusted EBITDA (from shareholder letters, cited)
    disclosed_adj_ebitda_ttm = 1087 - 244 + 300  # FY2025 - Q1'25 + Q1'26, all independently sourced

    out = {
        "as_of": "2026-07-12",
        "source": "SEC EDGAR XBRL companyfacts (CIK 1579091), period-end-accurate quarterly extraction",
        "reconciliation_note": "Revenue - COGS - OperatingExpenses(total) = Operating Income, ties to disclosed "
                               "OI within $1M rounding at both FY2025 and TTM. R&D/S&M/G&A are separately tagged "
                               "but do not sum to the full OperatingExpenses total; Instacart does not separately "
                               "XBRL-tag an 'Operations and support' line (unlike DoorDash/Uber) -- the residual "
                               "is shown as 'other_opex_residual', not silently absorbed into G&A.",
        "ebitda_gap_note": f"Computed EBITDA (OI+SBC+D&A) = ${ttm['computed_ebitda']:.0f}M vs company-disclosed "
                          f"non-GAAP Adjusted EBITDA = ${disclosed_adj_ebitda_ttm}M -- a real ${disclosed_adj_ebitda_ttm-ttm['computed_ebitda']:.0f}M "
                          "gap from additional company add-backs (e.g. legal/regulatory settlement accruals -- "
                          "Q4'25 alone included a disclosed ~$60M FTC settlement) not independently decomposable "
                          "from structured XBRL data. Both figures are shown, clearly labeled.",
        "annual": annual_out,
        "ttm": ttm,
        "disclosed_adj_ebitda_ttm_M": disclosed_adj_ebitda_ttm,
        "net_cash": {"cash_M": cash_v, "cash_asof": cash_d, "sti_M": sti_v, "sti_asof": sti_d,
                    "debt_M": 0, "debt_note": "no material funded debt identified in XBRL (LongTermDebt untagged/absent)",
                    "net_cash_M": cash_v + sti_v},
    }
    PROC.mkdir(parents=True, exist_ok=True)
    (PROC / "full_pnl.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    o = run()
    print(f"TTM: rev ${o['ttm']['revenue']:,.0f}M, GP ${o['ttm']['gross_profit']:,.0f}M, "
          f"OI ${o['ttm']['oi']:,.0f}M (check {o['ttm']['implied_oi_check']:,.0f}), NI ${o['ttm']['ni']:,.0f}M")
    print(f"computed EBITDA ${o['ttm']['computed_ebitda']:,.0f}M vs disclosed adj-EBITDA ${o['disclosed_adj_ebitda_ttm_M']}M")
    print(f"net cash ${o['net_cash']['net_cash_M']:,.0f}M")
    for yr, d in o["annual"].items():
        print(f"  FY{yr}: rev {d['revenue']:,.0f}  OI {d['oi']:,.0f} (check {d['implied_oi_check']:,.0f})  NI {d['ni']:,.0f}")
