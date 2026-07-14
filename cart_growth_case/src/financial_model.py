"""
Topline (revenue) and bottom-line (EBITDA) effect of the tested two-lever
thesis — the "so what" of the claims ledger, expressed as a 5-year projection.

GOVERNING PRINCIPLE: scenario PATHS are set by what was actually TESTED, not by
the original bull assumptions:
  - GTV growth (topline substrate): anchored to C5 (SUPPORTED — accelerating,
    latest TTM ~+14% YoY through 2026Q1) with a realistic fade, not indefinite
    acceleration. {modeled}, informed by {disclosed} history.
  - Ad take-rate (the bottom-line swing lever): anchored to what was actually
    found — C7 REFUTED on CART's own data (take-rate flat ~2.7-3.1% for 6
    straight quarters) but C9 SUPPORTED in comps (ad/GMV decoupling is real
    elsewhere, beta=0.48<1). So the FLOOR path holds take-rate flat (the
    empirically-supported near-term case) and the BULL path assumes the
    comp-proven mechanism finally shows up on CART's own books, reaching
    management's disclosed 4-5% long-term target.

MARGIN CALIBRATION: a direct empirical test was run first (regress CART's own
quarterly GAAP operating margin on ad-revenue mix, n=10, excluding the 2023Q3
IPO-related one-time SBC charge) — result: beta=-0.85pp, R2=0.05, p=0.52,
STATISTICALLY NULL. Too noisy (opex volatility, seasonality) to hang a 5-year
forecast on. So the segment-margin split used here is a CALIBRATED STRUCTURAL
assumption (ads near-100% incremental; transaction segment thin), solved so
combined EBITDA ties to the disclosed TTM figure — labeled {modeled}, not
{disclosed} or econometrically estimated. This is stated plainly, not hidden.

Run: python financial_model.py     Out: data/processed/financial_model.json
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_edgar as fe  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
FIG = ROOT / "figures"
YEARS = list(range(2026, 2031))  # 5-year projection FY2026E-FY2030E


def ttm_actuals():
    """Disclosed TTM (2025Q2-2026Q1) base, from the validated CART panel + a
    direct quarterly-margin regression test (empirical, reported honestly)."""
    panels = json.loads((PROC / "panels.json").read_text(encoding="utf-8"))["CART"]["quarters"]
    ttm_q = [r for r in panels if r["period"] in ("2025Q2", "2025Q3", "2025Q4", "2026Q1")]
    gtv = sum(r["gmv_musd"] for r in ttm_q)
    ad_rev = sum(r["ad_revenue_musd"] for r in ttm_q)
    total_rev = sum(r["gmv_musd"] * r["take_rate_pct"] / 100 for r in ttm_q)
    txn_rev = total_rev - ad_rev

    # disclosed adjusted EBITDA (non-GAAP, company-defined) — TTM = FY2025 - Q1'25 + Q1'26,
    # all four points independently sourced from SEC-hosted shareholder letters/press releases
    adj_ebitda_ttm = 1087 - 244 + 300  # $M: FY2025 - Q1'25 + Q1'26
    disclosed_adj_ebitda = {
        "Q1_2025": {"value": 244, "pct_gtv": 0.027, "pct_rev": 0.27,
                    "source": "Instacart Q1 2025 Shareholder Letter (8-K Ex.99.2), sec.gov"},
        "Q4_2025": {"value": 303, "pct_gtv": 0.031, "pct_rev": 0.31,
                    "source": "Instacart Q4/FY2025 Shareholder Letter (8-K Ex.99.2), sec.gov"},
        "FY_2025": {"value": 1087, "pct_gtv": 0.029, "pct_rev": 0.29,
                    "source": "Instacart Q4/FY2025 Shareholder Letter (8-K Ex.99.2), sec.gov"},
        "Q1_2026": {"value": 300, "pct_gtv": 0.029, "pct_rev": 0.29,
                    "source": "Instacart Q1 2026 press release (8-K Ex.99.1), sec.gov"},
    }

    # GAAP cross-check: operating income + net income, TTM, from XBRL (period-end-accurate,
    # Q4 derived as FY minus Q1-Q3). Excludes nothing; includes the volatile 2023Q3 SBC quarter
    # only in the full quarterly series used for the margin regression below, not in this TTM sum.
    f = fe.get_facts("CART")
    oi_q, _ = fe.quarterly_series(f, ["OperatingIncomeLoss"])
    ni_q, _ = fe.quarterly_series(f, ["NetIncomeLoss", "ProfitLoss"])
    ann_oi, _ = fe.annual_series(f, ["OperatingIncomeLoss"], min_year=2023, max_year=2025)
    ann_ni, _ = fe.annual_series(f, ["NetIncomeLoss", "ProfitLoss"], min_year=2023, max_year=2025)
    q4_25_oi = ann_oi[2025] - oi_q["2025-03-31"] - oi_q["2025-06-30"] - oi_q["2025-09-30"]
    q4_25_ni = ann_ni[2025] - ni_q["2025-03-31"] - ni_q["2025-06-30"] - ni_q["2025-09-30"]
    ttm_oi = (oi_q["2025-06-30"] + oi_q["2025-09-30"] + q4_25_oi + oi_q["2026-03-31"]) / 1e6
    ttm_ni = (ni_q["2025-06-30"] + ni_q["2025-09-30"] + q4_25_ni + ni_q["2026-03-31"]) / 1e6

    return {
        "period": "TTM 2025Q2-2026Q1", "gtv_M": gtv, "total_revenue_M": round(total_rev, 1),
        "ad_revenue_M": ad_rev, "txn_revenue_M": round(txn_rev, 1),
        "ad_take_rate": round(ad_rev / gtv, 4), "txn_take_rate": round(txn_rev / gtv, 4),
        "adj_ebitda_M": adj_ebitda_ttm, "adj_ebitda_margin": round(adj_ebitda_ttm / total_rev, 4),
        "adj_ebitda_pct_gtv": round(adj_ebitda_ttm / gtv, 4),
        "gaap_operating_income_M": round(ttm_oi, 1), "gaap_operating_margin": round(ttm_oi / total_rev, 4),
        "gaap_net_income_M": round(ttm_ni, 1), "gaap_net_margin": round(ttm_ni / total_rev, 4),
        "disclosed_adj_ebitda_quarters": disclosed_adj_ebitda,
        "tier": "disclosed (GTV/ad-rev/take-rate from IR panel; adj-EBITDA from 4 independently-sourced "
               "shareholder letters/press releases; GAAP OI/NI from XBRL companyfacts)",
    }


def margin_mix_regression_test():
    """The empirical test run FIRST, before falling back to a calibrated
    assumption: does CART's own quarterly data show a margin~ad-mix relationship?
    Answer: no (reported honestly). Excludes 2023Q3 (disclosed one-time
    IPO-related RSU/SBC vesting charge -> OI margin -321%, a known one-off, not
    a structural feature; including it would let a single outlier drive the fit)."""
    panels = json.loads((PROC / "panels.json").read_text(encoding="utf-8"))["CART"]["quarters"]
    f = fe.get_facts("CART")
    oi_q, _ = fe.quarterly_series(f, ["OperatingIncomeLoss"])
    ann_oi, _ = fe.annual_series(f, ["OperatingIncomeLoss"], min_year=2023, max_year=2025)
    rows = []
    for r in panels:
        y, q = int(r["period"][:4]), int(r["period"][5])
        qend = {1: "03-31", 2: "06-30", 3: "09-30", 4: "12-31"}[q]
        key = f"{y}-{qend}"
        total_rev = r["gmv_musd"] * r["take_rate_pct"] / 100
        ad_mix = r["ad_revenue_musd"] / total_rev
        if key in oi_q:
            oi = oi_q[key] / 1e6
        elif q == 4 and y in ann_oi:
            q1, q2, q3 = oi_q.get(f"{y}-03-31"), oi_q.get(f"{y}-06-30"), oi_q.get(f"{y}-09-30")
            oi = (ann_oi[y] - q1 - q2 - q3) / 1e6 if all(v is not None for v in (q1, q2, q3)) else None
        else:
            oi = None
        if oi is not None:
            rows.append((r["period"], ad_mix, oi / total_rev))
    excl = [r for r in rows if r[0] != "2023Q3"]
    x = np.array([r[1] for r in excl]); y = np.array([r[2] for r in excl])
    b = np.polyfit(x, y, 1)
    corr = float(np.corrcoef(x, y)[0, 1])
    import statsmodels.api as sm
    res = sm.OLS(y, sm.add_constant(x)).fit(cov_type="HAC", cov_kwds={"maxlags": 1})
    return {
        "n": int(len(excl)), "excluded": "2023Q3 (disclosed one-time IPO-related RSU/SBC vesting charge, OI margin -321%)",
        "slope_margin_per_admix_pt": round(float(b[0]), 3), "r2": round(float(res.rsquared), 3),
        "p_value": round(float(res.pvalues[1]), 3), "corr": round(corr, 3),
        "verdict": "STATISTICALLY NULL (R2=%.2f, p=%.2f) — too noisy (opex volatility/seasonality) to "
                   "estimate segment margins from CART's own quarter-to-quarter data; consistent with C7 "
                   "(take-rate hasn't moved yet, so there is little ad-mix variation to identify a slope "
                   "from in the first place). Falls back to a calibrated structural assumption below, "
                   "clearly flagged {modeled}." % (res.rsquared, res.pvalues[1]),
    }


# ---- structural margin calibration (modeled, tied to disclosed TTM) -------
AD_MARGIN_CENTRAL = 0.90   # near-100% incremental; central case
AD_MARGIN_BOUNDS = (0.85, 0.95)


def calibrate_segment_margins(base):
    ad_rev, txn_rev, ebitda = base["ad_revenue_M"], base["txn_revenue_M"], base["adj_ebitda_M"]
    out = {}
    for label, am in [("low", AD_MARGIN_BOUNDS[0]), ("central", AD_MARGIN_CENTRAL), ("high", AD_MARGIN_BOUNDS[1])]:
        ad_ebitda = ad_rev * am
        txn_ebitda = ebitda - ad_ebitda
        out[label] = {"ad_margin": am, "implied_txn_margin": round(txn_ebitda / txn_rev, 4),
                     "ad_ebitda_M": round(ad_ebitda, 1), "txn_ebitda_M": round(txn_ebitda, 1)}
    return out


# ---- scenario paths, anchored to the tested claims ------------------------
# GTV growth path (C5 SUPPORTED: accelerating, latest +12.8%; fades toward a
# durable secular rate as GTV scales — realistic, not indefinite acceleration)
GTV_GROWTH_PATH = {
    "floor": [0.09, 0.075, 0.065, 0.06, 0.055],   # faster deceleration (conservative, not a "bear")
    "base":  [0.11, 0.10, 0.095, 0.09, 0.085],    # continued resilience per C5, gentle fade
    "bull":  [0.13, 0.125, 0.12, 0.115, 0.11],    # Lever A fully persists (large-basket share gains)
}
# Ad take-rate path (the tested swing lever): C7 REFUTED on CART's own data (flat
# 2.7-3.1% for 6 quarters) => FLOOR holds it flat. C9 SUPPORTED in comps => BULL
# assumes the comp-proven mechanism shows up on CART's own books, reaching
# management's disclosed 4-5% long-term target. BASE = partial realization.
AD_TAKE_2030 = {"floor": None, "base": 0.035, "bull": 0.048}  # None = stays at TTM level
TXN_TAKE = 0.0719  # held flat all scenarios (no tested claim of change; stable historical range)


def project(scenario: str, base: dict, margins: dict):
    gtv = base["gtv_M"]; ad_take0 = base["ad_take_rate"]
    ad_take_end = AD_TAKE_2030[scenario] if AD_TAKE_2030[scenario] is not None else ad_take0
    am = margins["central"]["ad_margin"]; tm = margins["central"]["implied_txn_margin"]
    rows = []
    for i, (yr, g) in enumerate(zip(YEARS, GTV_GROWTH_PATH[scenario]), 1):
        gtv *= (1 + g)
        ad_take = ad_take0 + (ad_take_end - ad_take0) * i / len(YEARS)
        ad_rev = gtv * ad_take
        txn_rev = gtv * TXN_TAKE
        total_rev = ad_rev + txn_rev
        ebitda = ad_rev * am + txn_rev * tm
        rows.append({"year": yr, "gtv_M": round(gtv), "ad_take_rate": round(ad_take, 4),
                     "ad_revenue_M": round(ad_rev), "txn_revenue_M": round(txn_rev),
                     "total_revenue_M": round(total_rev), "adj_ebitda_M": round(ebitda),
                     "adj_ebitda_margin": round(ebitda / total_rev, 4)})
    return rows


def decompose_bull_vs_floor(base, margins):
    """How much of the Bull-vs-Floor bottom-line gap in the terminal year is
    GTV (topline/volume) vs take-rate/mix (margin) — the two-lever attribution."""
    am = margins["central"]["ad_margin"]; tm = margins["central"]["implied_txn_margin"]
    gtv = base["gtv_M"]; ad_take0 = base["ad_take_rate"]

    def path_gtv(scenario):
        g = gtv
        for gr in GTV_GROWTH_PATH[scenario]:
            g *= (1 + gr)
        return g

    gtv_floor, gtv_bull = path_gtv("floor"), path_gtv("bull")
    # counterfactual: Bull GTV path but FLOOR take-rate (isolates the GTV/volume effect)
    ad_take_bull_end = AD_TAKE_2030["bull"]
    ebitda_floor = gtv_floor * ad_take0 * am + gtv_floor * TXN_TAKE * tm
    ebitda_bull_gtv_only = gtv_bull * ad_take0 * am + gtv_bull * TXN_TAKE * tm  # bull GTV, floor take-rate
    ebitda_bull_full = gtv_bull * ad_take_bull_end * am + gtv_bull * TXN_TAKE * tm  # bull GTV + bull take-rate
    gtv_effect = ebitda_bull_gtv_only - ebitda_floor
    take_rate_effect = ebitda_bull_full - ebitda_bull_gtv_only
    total_gap = ebitda_bull_full - ebitda_floor
    return {
        "terminal_year": YEARS[-1],
        "ebitda_floor_M": round(ebitda_floor), "ebitda_bull_M": round(ebitda_bull_full),
        "total_gap_M": round(total_gap),
        "gtv_lever_contribution_M": round(gtv_effect), "gtv_lever_share": round(gtv_effect / total_gap, 3),
        "take_rate_lever_contribution_M": round(take_rate_effect), "take_rate_lever_share": round(take_rate_effect / total_gap, 3),
        "note": "Isolates each lever's $ contribution to the Bull-vs-Floor EBITDA gap in the terminal year: "
               "GTV/volume effect (Lever A, tested SUPPORTED) vs take-rate/mix effect (Lever B, tested "
               "REFUTED-on-CART's-own-data-so-far but SUPPORTED-in-comps). Because ad EBITDA margin (90%) "
               "vastly exceeds transaction margin (~5%), the take-rate lever is disproportionately powerful "
               "per point of GTV — this is the mechanical reason Lever B, though unproven on CART today, "
               "dominates the bottom-line upside case if it materializes.",
    }


def run():
    base = ttm_actuals()
    regtest = margin_mix_regression_test()
    margins = calibrate_segment_margins(base)
    scenarios = {s: project(s, base, margins) for s in ["floor", "base", "bull"]}
    decomp = decompose_bull_vs_floor(base, margins)

    out = {
        "as_of": "2026-07-12", "model": "topline_bottomline_5yr_projection",
        "basis": "TTM (2025Q2-2026Q1) disclosed actuals, projected FY2026E-FY2030E under 3 scenarios "
                "whose PATHS are anchored to the tested claims ledger (C5 for GTV, C7/C9 for ad take-rate), "
                "not to the original bull assumptions.",
        "ttm_actuals": base,
        "margin_mix_regression_test": regtest,
        "segment_margin_calibration": {
            "method": "STRUCTURAL, calibrated to tie to disclosed TTM adj EBITDA (the direct empirical "
                     "regression above was null-powered, see margin_mix_regression_test). ad_margin range "
                     f"{AD_MARGIN_BOUNDS} (central {AD_MARGIN_CENTRAL}) reflects near-100%-incremental-margin "
                     "advertising; implied transaction-segment margin solved as the residual.",
            "scenarios": margins, "tier": "modeled",
        },
        "scenario_paths": {"gtv_growth": GTV_GROWTH_PATH, "ad_take_rate_2030_target": AD_TAKE_2030,
                           "txn_take_rate_held_flat": TXN_TAKE},
        "projection": scenarios,
        "bull_vs_floor_decomposition": decomp,
    }
    PROC.mkdir(parents=True, exist_ok=True)
    (PROC / "financial_model.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    o = run()
    b = o["ttm_actuals"]
    print(f"TTM base (2025Q2-2026Q1, disclosed): GTV ${b['gtv_M']:,}M, total rev ${b['total_revenue_M']:,.0f}M "
          f"(ad ${b['ad_revenue_M']:,}M @ {b['ad_take_rate']:.2%} take, txn ${b['txn_revenue_M']:,.0f}M @ {b['txn_take_rate']:.2%})")
    print(f"  Adj EBITDA (non-GAAP, disclosed): ${b['adj_ebitda_M']:,}M ({b['adj_ebitda_margin']:.1%} margin)")
    print(f"  GAAP operating income (XBRL): ${b['gaap_operating_income_M']:,.0f}M ({b['gaap_operating_margin']:.1%} margin)")
    print(f"  GAAP net income (XBRL): ${b['gaap_net_income_M']:,.0f}M ({b['gaap_net_margin']:.1%} margin)")
    r = o["margin_mix_regression_test"]
    print(f"\nMargin~ad-mix regression (n={r['n']}, excl. 2023Q3 outlier): R2={r['r2']}, p={r['p_value']} -> {r['verdict'][:90]}...")
    m = o["segment_margin_calibration"]["scenarios"]["central"]
    print(f"\nCalibrated (modeled) segment margins: ad EBITDA margin {m['ad_margin']:.0%}, implied transaction margin {m['implied_txn_margin']:.1%}")
    print("\n5-YEAR PROJECTION (Topline = Total Revenue; Bottom line = Adj EBITDA):")
    for s in ["floor", "base", "bull"]:
        print(f"\n  --- {s.upper()} ---")
        for row in o["projection"][s]:
            print(f"    {row['year']}  Rev ${row['total_revenue_M']:>6,}M  "
                  f"(ad take {row['ad_take_rate']:.2%})  Adj EBITDA ${row['adj_ebitda_M']:>6,}M ({row['adj_ebitda_margin']:.1%})")
    d = o["bull_vs_floor_decomposition"]
    print(f"\nBULL vs FLOOR gap in {d['terminal_year']} EBITDA: ${d['total_gap_M']:,}M "
          f"(Floor ${d['ebitda_floor_M']:,}M -> Bull ${d['ebitda_bull_M']:,}M)")
    print(f"  Lever A (GTV/volume) contributes: ${d['gtv_lever_contribution_M']:,}M ({d['gtv_lever_share']:.0%})")
    print(f"  Lever B (take-rate/mix) contributes: ${d['take_rate_lever_contribution_M']:,}M ({d['take_rate_lever_share']:.0%})")
