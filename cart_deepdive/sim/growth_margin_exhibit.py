"""
Growth-and-margin re-expression of the existing take-rate scenarios (NOT a
pipeline re-run). Reads the disclosed anchors + ad_decoupling output and
translates the ad take-rate paths into revenue-growth and adjusted-EBITDA-margin
trajectories, plus the advertiser-count x ARPU decomposition. Feeds the CART
growth-&-profitability case study (reports/CASE_STUDY.md).

Assumptions (stated inline in the case study too):
  * GTV growth fades 11% -> 8.5% over 2026-2030 (same in both paths; GTV is the substrate).
  * Ad EBITDA margin 90% (near-100% incremental; calibrated so ad+txn EBITDA ties the
    disclosed FY2025 adj-EBITDA of $1,087M -> implies transaction-segment EBITDA ~5%).
  * Transaction-segment EBITDA margin drifts 5.0% -> 6.0% (mild marketplace leverage).
  * Bull: ad take-rate (ad/GTV) 2.86% -> 4.5% by 2030; Floor: flat at 2.86%.
All illustrative; not investment advice.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import config  # noqa: E402

pri = config.load_priors(); disc = pri["disclosed"]
GTV25 = disc["cart_gtv_history_M"]["2025"]; TXN_TAKE = disc["cart_transaction_take_fy2025"]
AD = disc["cart_ad_rev_history_M"]; REV25 = 3742.0; EBITDA25 = disc["cart_adj_ebitda_fy2025_M"]
ADPCT25 = AD["2025"] / GTV25
GTV_G = [0.11, 0.10, 0.095, 0.09, 0.085]
AD_INCR = 0.90
TXN_M = [0.050, 0.052, 0.054, 0.056, 0.058, 0.060]


def project(adpct_2030):
    gtv, rows = GTV25, []
    for i, y in enumerate(range(2026, 2031)):
        gtv *= (1 + GTV_G[i])
        adpct = ADPCT25 + (adpct_2030 - ADPCT25) * (i + 1) / 5
        txn, adr = gtv * TXN_TAKE, gtv * adpct
        tot = txn + adr
        eb = adr * AD_INCR + txn * TXN_M[i + 1]
        rows.append({"year": y, "gtv": round(gtv), "ad_rev": round(adr), "ad_pct_gtv": round(adpct, 4),
                     "total_rev": round(tot), "adj_ebitda": round(eb), "ebitda_margin": round(eb / tot, 4)})
    return rows


def main():
    out = {
        "as_of": config.AS_OF, "basis": "re-expression of take-rate scenarios in growth/margin terms; illustrative",
        "fy2025_disclosed": {"gtv": GTV25, "total_rev": REV25, "ad_rev": AD["2025"],
                             "ad_pct_gtv": round(ADPCT25, 4), "adj_ebitda": EBITDA25,
                             "ebitda_margin": round(EBITDA25 / REV25, 4),
                             "note": "ad revenue $%dM ~= adj EBITDA $%dM: the ad business alone is ~the size of all profit" % (AD["2025"], EBITDA25)},
        "ad_decomposition": {"2024": {"advertisers": 7000, "arpu_usd": round(AD["2024"] * 1e6 / 7000), "ad_rev": AD["2024"]},
                             "2025": {"advertisers": 9000, "arpu_usd": round(AD["2025"] * 1e6 / 9000), "ad_rev": AD["2025"]},
                             "count_growth": round(9000 / 7000 - 1, 3), "arpu_growth": round((AD["2025"] / 9000) / (AD["2024"] / 7000) - 1, 3),
                             "ad_rev_growth": round(AD["2025"] / AD["2024"] - 1, 3),
                             "note": "FY2025 ad growth was carried by the count leg (+29%); ARPU fell (-14%) on mix shift to smaller advertisers -> take-rate flat in FY2025"},
        "bull_take_to_4_5pct": project(0.045),
        "floor_take_flat": project(0.029),
    }
    for k in ["bull_take_to_4_5pct", "floor_take_flat"]:
        r = out[k]; y30 = r[-1]
        out[k + "_summary"] = {"rev_cagr_25_30": round((y30["total_rev"] / REV25) ** (1 / 5) - 1, 3),
                               "ad_cagr_25_30": round((y30["ad_rev"] / AD["2025"]) ** (1 / 5) - 1, 3),
                               "ebitda_margin_2030": y30["ebitda_margin"]}
    Path(config.ROOT / "sim" / "out").mkdir(parents=True, exist_ok=True)
    (config.ROOT / "sim" / "out" / "growth_margin.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("wrote sim/out/growth_margin.json")
    for k in ["bull_take_to_4_5pct", "floor_take_flat"]:
        s = out[k + "_summary"]
        print(f"  {k:24} rev CAGR {s['rev_cagr_25_30']:.0%}  ad CAGR {s['ad_cagr_25_30']:.0%}  EBITDA margin 2030 {s['ebitda_margin_2030']:.0%}")


if __name__ == "__main__":
    main()
