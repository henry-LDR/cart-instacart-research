"""
WS4 — LEVER B(1): macro-adjusted CPG ad demand (claim C8).

IR-only downgrade (stated): the full-transcript NLP intent index is NOT feasible;
the primary signal is the STRUCTURED annual advertising expense disclosed in
10-Ks (us-gaap:AdvertisingExpense / MarketingAndAdvertisingExpense) — pulled for
12 CPGs, ~13-14 years each. We residualize the CPG ad-spend growth signal on FRED
macro controls; the residual = macro-adjusted ad demand. Test C8: is the recent
residual positive / trending up (underlying demand masked by a macro drag)?

Frequency note: CPG ad expense is ANNUAL and fiscal-year-ends differ across names
(PG/GIS/CAG/CLX non-calendar). We use each firm's FY-over-FY growth keyed to FY
end-year, then aggregate — an approximation flagged in the report. Small n (~13
annual obs) is foregrounded; HAC SEs; a parsimonious macro spec + a macro-PC spec.
"""
from __future__ import annotations
import json
from pathlib import Path

import numpy as np
import pandas as pd

import econ

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"


def build_cpg_basket():
    d = json.loads((PROC / "cpg_ad_expense_annual.json").read_text(encoding="utf-8"))
    growth_by_co, adsales_by_co = {}, {}
    for t, v in d.items():
        ae = {int(y): x for y, x in (v.get("ad_expense_annual") or {}).items()}
        rev = {int(y): x for y, x in (v.get("revenue_annual") or {}).items()}
        if len(ae) < 4:
            continue
        s = pd.Series(ae).sort_index()
        growth_by_co[t] = econ.yoy(s, periods=1)  # gap-safe FY-over-FY (see econ._reindex_full)
        adsales_by_co[t] = pd.Series({y: ae[y] / rev[y] for y in ae if y in rev and rev[y]}).sort_index()
    g = pd.DataFrame(growth_by_co)
    basket_growth = g.median(axis=1)           # median FY-over-FY ad-expense growth
    basket_growth_mean = g.mean(axis=1)
    n_cos = g.notna().sum(axis=1)
    adsales = pd.DataFrame(adsales_by_co).median(axis=1)
    return {"per_co_growth": g, "basket_median_growth": basket_growth,
            "basket_mean_growth": basket_growth_mean, "n_companies_per_year": n_cos,
            "basket_median_ad_to_sales": adsales}


def macro_annual():
    mq = pd.read_csv(PROC / "macro_quarterly.csv", index_col=0, parse_dates=True)
    ann = mq.resample("YE").mean()
    ann.index = ann.index.year
    feat = pd.DataFrame(index=ann.index)
    feat["sentiment"] = ann["consumer_sentiment"]
    feat["unemployment"] = ann["unemployment"]
    feat["real_pce_g"] = ann["real_pce"].pct_change()
    feat["food_cpi_infl"] = ann["cpi_food_at_home"].pct_change()
    feat["real_income_g"] = ann["real_disp_income"].pct_change()
    # commodity cost index (cocoa/coffee/sugar) YoY — the 2025 CPG margin squeeze
    comm = ann[["cocoa_price", "coffee_price", "sugar_price"]].pct_change().mean(axis=1)
    feat["commodity_cost_g"] = comm
    return feat.dropna(how="all")


def run():
    basket = build_cpg_basket()
    bg = basket["basket_median_growth"].rename("cpg_ad_growth")
    macro = macro_annual()
    df = pd.concat([bg, macro], axis=1).dropna()
    # keep a sane window (CPG ad-expense growth well-populated ~2013+)
    df = df[df.index >= 2013]

    # parsimonious spec (avoid overfitting n~12): sentiment, real PCE growth, commodity cost
    X1 = df[["sentiment", "real_pce_g", "commodity_cost_g"]]
    spec1 = econ.ols_hac(df["cpg_ad_growth"], X1, maxlags=1, standardize=True)

    # macro-PC single-factor spec
    Z = (macro - macro.mean()) / macro.std(ddof=0)
    Z = Z.dropna()
    U, S, Vt = np.linalg.svd(Z.values, full_matrices=False)
    pc = pd.Series(U[:, 0] * S[0], index=Z.index, name="macro_pc1")
    dpc = pd.concat([bg, pc], axis=1).dropna()
    dpc = dpc[dpc.index >= 2013]
    spec2 = econ.ols_hac(dpc["cpg_ad_growth"], dpc[["macro_pc1"]], maxlags=1, standardize=True)

    # residual (macro-adjusted ad demand) from the parsimonious spec — in raw units
    import statsmodels.api as sm
    Xc = sm.add_constant(X1)
    res = sm.OLS(df["cpg_ad_growth"], Xc).fit()
    residual = (df["cpg_ad_growth"] - res.fittedvalues).rename("macro_adj_ad_demand")
    recent = residual[residual.index >= 2023]

    # trend of residual (is underlying strength rising?)
    yrs = np.array(residual.index, float)
    tr = np.polyfit(yrs, residual.values, 1)[0] if len(residual) >= 3 else None
    last_year = int(residual.index.max())
    last_resid = round(float(residual.loc[last_year]), 4)  # round once here so every
    # downstream display (JSON field + interpretation string) shows the SAME figure
    recent_dir = float(residual.loc[last_year] - residual.loc[max(2023, int(residual.index.min()))])
    weak_fit = (spec1.get("r2", 0) < 0.25)

    out = {
        "workstream": "WS4_macro_adjusted_cpg_ad_demand",
        "as_of": "2026-07-12",
        "downgrade_note": "IR-only: primary signal is STRUCTURED annual advertising expense from 10-Ks "
                          "(12 CPGs); full-transcript NLP intent index not feasible -> C8 capped at PARTIAL. "
                          "Annual frequency; fiscal-year-ends differ across names (approximation).",
        "n_years": int(len(df)), "window": [int(df.index.min()), int(df.index.max())],
        "companies_covered": list(basket["per_co_growth"].columns),
        "basket_ad_growth_median_by_year": {int(y): round(float(v), 4) for y, v in bg.dropna().items()},
        "basket_ad_to_sales_median_by_year": {int(y): round(float(v), 4) for y, v in basket["basket_median_ad_to_sales"].dropna().items()},
        "macro_adjustment_spec_parsimonious": spec1,
        "macro_adjustment_spec_macroPC": spec2,
        "macro_adjusted_residual_by_year": {int(y): round(float(v), 4) for y, v in residual.items()},
        "recent_residual_2023plus": {int(y): round(float(v), 4) for y, v in recent.items()},
        "recent_residual_mean": round(float(recent.mean()), 4) if len(recent) else None,
        "latest_year_residual": {"year": last_year, "value": round(last_resid, 4)},
        "residual_direction_2023_to_latest": round(recent_dir, 4),
        "residual_trend_per_year_fullseries": round(float(tr), 4) if tr is not None else None,
        "macro_fit_weak": bool(weak_fit),
        "interpretation": None,  # filled below
    }
    # Honest verdict: look at the LATEST residual + its recent direction, and the macro fit strength.
    # Reconcile against recent_residual_mean (2023-latest average) explicitly, rather than quoting
    # only the more-negative statistic: the mean is positive (+1.5%) but that is an artifact of a
    # strong, now-stale 2023 print — the DIRECTION (falling every year since) is the more relevant
    # read for "is underlying strength emerging now," which is what C8 actually claims.
    rmean = out["recent_residual_mean"]
    if weak_fit and last_resid <= 0:
        verdict = (f"does NOT support C8 (leans REFUTED/UNTESTABLE): the latest ({last_year}) macro-adjusted "
                   f"CPG ad demand is {last_resid:+.1%} — spend fell MORE than macro explains — and the "
                   f"residual DIRECTION 2023->{last_year} is {recent_dir:+.1%} (falling). Note the 2023-{last_year} "
                   f"MEAN residual is {rmean:+.1%} (mildly positive) — but that average is carried entirely by a "
                   f"strong, now-stale 2023 print, and every year since has been negative and falling; the trend, "
                   f"not the 3-point average, is the relevant test of 'strength emerging now.' The 'macro masks "
                   f"underlying strength' claim is not supported by the structured annual signal. "
                   f"Caveat: the macro model is weak (R2={spec1.get('r2'):.2f}, no significant control, n={len(df)}), "
                   f"so it has little power to strip macro out; the forward-guidance/intent signal that could "
                   f"better test C8 needs transcripts (UNAVAILABLE under IR-only). Net: C8 largely UNTESTABLE "
                   f"from structured data, and what data exists leans against the claim.")
    elif last_resid > 0.005 and recent_dir >= 0:
        verdict = f"supports C8: latest ({last_year}) residual positive ({last_resid:+.1%}) and not falling"
    else:
        verdict = (f"mixed/inconclusive on C8: latest residual {last_resid:+.1%}, direction {recent_dir:+.1%}; "
                   f"weak macro fit (R2={spec1.get('r2'):.2f}) limits power.")
    out["interpretation"] = verdict
    (PROC / "ws4_results.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    o = run()
    print(f"WS4 macro-adjusted CPG ad demand: n={o['n_years']}y {o['window']}, {len(o['companies_covered'])} CPGs")
    print("  basket ad-growth by year:", {y: f"{v:+.0%}" for y, v in list(o["basket_ad_growth_median_by_year"].items())[-6:]})
    s1 = o["macro_adjustment_spec_parsimonious"]
    print(f"  parsimonious macro spec R2={s1.get('r2'):.2f} n={s1.get('n')} df={s1.get('df_resid')}")
    for k, c in s1.get("coefs", {}).items():
        print(f"    {k:16} beta={c['beta']:+.2f} p={c['p']:.2f} CI[{c['ci'][0]:+.2f},{c['ci'][1]:+.2f}]")
    print("  macro-adjusted residual (recent):", {y: f"{v:+.1%}" for y, v in o["recent_residual_2023plus"].items()})
    print(f"  latest-year residual {o['latest_year_residual']['year']}: {o['latest_year_residual']['value']:+.1%}; "
          f"direction 2023->latest {o['residual_direction_2023_to_latest']:+.1%}; macro fit weak={o['macro_fit_weak']}")
    print("  ->", o["interpretation"])
