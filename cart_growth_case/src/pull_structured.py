"""
Deterministic structured pulls (the reliable backbone): FRED macro + EDGAR
companyfacts quarterly revenue for every name + CPG annual advertising expense.
Narrative metrics (GMV/GOV/GMS, ad-revenue $, advertiser counts) are NOT reliably
in flat companyfacts and are filled by the IR-extraction workflow. This module
writes data/processed/*.json and a coverage manifest.
"""
from __future__ import annotations
import json
from pathlib import Path

import pandas as pd

import fetch_edgar as fe
import fetch_fred as ff

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
PROC.mkdir(parents=True, exist_ok=True)

COMMERCE = ["CART", "DASH", "UBER", "ETSY", "EBAY", "MELI", "AMZN", "WMT", "PINS", "SNAP", "ROKU"]
CPG = ["PG", "MDLZ", "PEP", "KO", "GIS", "KHC", "CL", "KMB", "CLX", "CHD", "CAG", "KVUE"]
REV = ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues",
       "RevenueFromContractWithCustomerIncludingAssessedTax"]
AD_REV = ["AdvertisingRevenue", "RevenuesFromAdvertising"]  # rarely tagged flat
AD_EXP = ["AdvertisingExpense", "MarketingAndAdvertisingExpense",
          "AdvertisingAndPromotionExpense", "MarketingExpense"]


def main():
    manifest = {"as_of": "2026-07-12", "fred": {}, "companies": {}}

    # ---- FRED macro ----
    print("FRED macro ...")
    macro = ff.fetch_all(manifest["fred"])
    macro.to_csv(PROC / "macro_monthly.csv")
    macroQ = macro.resample("QE").mean()
    macroQ.to_csv(PROC / "macro_quarterly.csv")
    print(f"  macro monthly {macro.shape}, quarterly {macroQ.shape}")

    # ---- commerce quarterly revenue + (rare) tagged ad revenue ----
    rev_q, adrev_q = {}, {}
    for t in COMMERCE:
        try:
            f = fe.get_facts(t)
        except Exception as e:  # noqa: BLE001
            manifest["companies"][t] = {"error": f"{type(e).__name__}"}
            continue
        rs, rc = fe.quarterly_series(f, REV)
        rev_q[t] = rs
        ars, arc = fe.quarterly_series(f, AD_REV)
        if ars:
            adrev_q[t] = ars
        manifest["companies"][t] = {
            "quarterly_revenue_concept": rc, "quarterly_revenue_n": len(rs),
            "quarterly_revenue_last": (list(rs.items())[-1] if rs else None),
            "ad_revenue_tagged_flat": arc, "ad_revenue_n": len(ars),
        }
        print(f"  {t:5} rev via {rc} ({len(rs)}q); ad-rev tagged: {arc or 'NO (narrative -> IR workflow)'}")
    (PROC / "revenue_quarterly.json").write_text(json.dumps(rev_q, indent=2), encoding="utf-8")
    (PROC / "ad_revenue_quarterly_tagged.json").write_text(json.dumps(adrev_q, indent=2), encoding="utf-8")

    # ---- CPG annual advertising expense (primary WS4 signal, reliably in 10-K) ----
    cpg_ad = {}
    for t in CPG:
        try:
            f = fe.get_facts(t)
        except Exception as e:  # noqa: BLE001
            manifest["companies"][t] = {"error": f"{type(e).__name__}"}
            continue
        ann, concept = fe.annual_series(f, AD_EXP, min_year=2012, max_year=2025)
        revann, _ = fe.annual_series(f, REV, min_year=2012, max_year=2025)
        cpg_ad[t] = {"ad_expense_concept": concept, "ad_expense_annual": ann,
                     "revenue_annual": revann}
        manifest["companies"][t] = {"cpg_ad_expense_concept": concept,
                                    "cpg_ad_expense_years": sorted(ann.keys()) if ann else []}
        print(f"  {t:5} CPG ad-exp via {concept or 'NONE'} ({len(ann)}y)")
    (PROC / "cpg_ad_expense_annual.json").write_text(json.dumps(cpg_ad, indent=2), encoding="utf-8")

    (PROC / "structured_coverage.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    ntagged = sum(1 for t in COMMERCE if adrev_q.get(t))
    ncpg = sum(1 for t in CPG if cpg_ad.get(t, {}).get("ad_expense_annual"))
    print(f"\nDONE. Commerce rev series: {len(rev_q)}; ad-rev tagged-flat: {ntagged}/{len(COMMERCE)}; "
          f"CPG ad-expense: {ncpg}/{len(CPG)}. Narrative gaps -> IR workflow.")


if __name__ == "__main__":
    main()
