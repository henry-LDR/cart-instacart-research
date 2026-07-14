"""
WS1 — LEVER A: large-basket differentiation + GTV discorrelation (C1-C6).

Reads data/processed/panels.json. Company-wide AOV = GMV/orders (CART), GOV/orders
(DASH), Delivery-GB/trips (UBER) — explicitly a COMPANY-WIDE proxy, not grocery-
specific (grocery AOV for DASH/UBER is {unavailable}). Discorrelation (C6) is
tested on IDIOSYNCRATIC (residual) growth after removing a PCA common online-
grocery factor — raw correlation would be spuriously positive on the shared trend.
Event study on retailer non-exclusivity shocks (ALDI/Kroger) is descriptive
(short post-window; flagged). C1/C4 are disclosed/structural, stated as such.
"""
from __future__ import annotations
import json
from pathlib import Path

import numpy as np
import pandas as pd

import econ

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"


def _pidx(p):
    try:
        y, q = p.upper().split("Q"); return int(y) * 4 + int(q) - 1
    except Exception:
        return None


def _series(rows, field):
    d = {_pidx(r["period"]): r.get(field) for r in rows if _pidx(r.get("period", "")) is not None and r.get(field) is not None}
    return pd.Series({k: float(v) for k, v in d.items()}).sort_index()


def _lbl(pidx):
    return f"{pidx // 4}Q{pidx % 4 + 1}"


def run():
    panels = json.loads((PROC / "panels.json").read_text(encoding="utf-8"))

    def rows(t):
        v = panels.get(t, {})
        return v.get("quarters", []) if isinstance(v, dict) else (v or [])

    # ---- AOV (company-wide proxy) C2/C3 ----
    aov = {}
    for t in ["CART", "DASH", "UBER"]:
        r = rows(t)
        gmv = _series(r, "gmv_musd"); orders = _series(r, "orders_m")
        a = _series(r, "aov_usd")
        if len(a) >= 4:
            aov[t] = a
        elif len(gmv) and len(orders):
            aov[t] = (gmv / orders).dropna() * 1.0  # $M / M orders = $ per order
    aov_levels = {t: {"median_aov_usd": round(float(s.median()), 2), "latest": round(float(s.iloc[-1]), 2), "n": int(len(s))}
                  for t, s in aov.items()}
    gap_trend = {}
    if "CART" in aov:
        for comp in ["DASH", "UBER"]:
            if comp in aov:
                gap = (aov["CART"] - aov[comp]).dropna()
                if len(gap) >= 4:
                    b = np.polyfit(np.array(gap.index, float), gap.values, 1)
                    gap_trend[f"CART_minus_{comp}"] = {"median_gap_usd": round(float(gap.median()), 2),
                                                       "trend_usd_per_q": round(float(b[0]), 2), "n": int(len(gap))}

    # ---- CART GTV resilience C5 ----
    cart_gmv = _series(rows("CART"), "gmv_musd")
    cart_gtv_yoy = econ.yoy(cart_gmv)
    resil = {"gtv_yoy_by_q": {_lbl(k): round(float(v), 4) for k, v in cart_gtv_yoy.items()},
             "latest": round(float(cart_gtv_yoy.iloc[-1]), 4) if len(cart_gtv_yoy) else None,
             "trajectory": None}
    if len(cart_gtv_yoy) >= 3:
        b = np.polyfit(np.array(cart_gtv_yoy.index, float), cart_gtv_yoy.values, 1)[0]
        resil["trajectory"] = "accelerating" if b > 0.003 else ("decelerating" if b < -0.003 else "roughly flat")
        resil["yoy_trend_per_q"] = round(float(b), 4)

    # ---- discorrelation C6: idiosyncratic residual correlation ----
    growth = {}
    for t, fld in [("CART", "gmv_musd"), ("DASH", "gmv_musd"), ("UBER", "gmv_musd")]:
        g = econ.yoy(_series(rows(t), fld))
        if len(g) >= 5:
            growth[t] = g
    disc = {"note": "residual correlation after removing PCA common online-grocery factor"}
    if len(growth) >= 2:
        gdf = pd.DataFrame(growth).dropna()
        raw_corr = gdf.corr().round(3).to_dict()
        disc["raw_growth_corr"] = raw_corr
        disc["overlap_quarters"] = int(len(gdf))
        if len(gdf) >= 4 and gdf.shape[1] >= 2:
            pca = econ.pca_common_factor(gdf)
            if "residuals" in pca:
                rdf = pca["residuals"]
                disc["pc1_var_explained"] = round(pca["pc1_var_explained"], 3)
                disc["loadings"] = {k: round(v, 3) for k, v in pca["loadings"].items()}
                rc = {}
                cols = list(rdf.columns)
                for i in range(len(cols)):
                    for j in range(i + 1, len(cols)):
                        rc[f"{cols[i]}~{cols[j]}"] = round(float(rdf[cols[i]].corr(rdf[cols[j]])), 3)
                disc["residual_corr"] = rc

    # ---- event study C6b: ALDI/Kroger non-exclusivity shocks on CART GTV growth ----
    events = {}
    for name, per in [("Kroger_joins_DoorDash_2025Q4", "2025Q4"), ("ALDI_multi-platform_2024Q1", "2024Q1")]:
        pidx = _pidx(per)
        if pidx in cart_gtv_yoy.index:
            events[name] = econ.event_study(cart_gtv_yoy, pidx, k=3)
        else:
            events[name] = {"note": f"{per} not in CART GTV-growth window (data through ~2026Q1); underpowered"}

    out = {
        "workstream": "WS1_lever_A_large_basket_and_discorrelation", "as_of": "2026-07-12",
        "C1_large_basket_leadership": {"claim": ">70% share of digital-first baskets >$75; large baskets ~75% of online grocery",
                                       "status": "to be sourced from CART IR (disclosed point stat, not a regression); see provenance",
                                       "tier": "disclosed if sourced else unavailable"},
        "C2_C3_aov_company_wide_proxy": {"levels": aov_levels, "gap_trend": gap_trend,
                                         "caveat": "company-wide AOV (GMV/orders), NOT grocery-specific; grocery AOV for DASH/UBER is {unavailable}"},
        "C5_gtv_resilience": resil,
        "C6_discorrelation": disc,
        "C6b_event_study_nonexclusivity": events,
        "C4_1p_not_cross_platform": {"status": "structural/qualitative — Amazon/Walmart delivery is proprietary (own apps, own inventory), "
                                     "not a cross-retailer aggregator, so it does not list on CART; verify from product descriptions (not a regression)."},
    }
    (PROC / "ws1_results.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    o = run()
    print("WS1 — Lever A")
    print("  AOV (company-wide proxy):", {t: v["median_aov_usd"] for t, v in o["C2_C3_aov_company_wide_proxy"]["levels"].items()})
    print("  AOV gap trend:", o["C2_C3_aov_company_wide_proxy"]["gap_trend"])
    print("  CART GTV resilience:", o["C5_gtv_resilience"].get("trajectory"), "latest YoY", o["C5_gtv_resilience"].get("latest"))
    print("  raw growth corr:", o["C6_discorrelation"].get("raw_growth_corr"))
    print("  residual (idiosyncratic) corr:", o["C6_discorrelation"].get("residual_corr"))
    print("  events:", {k: (v.get("step") if "step" in v else v.get("note", "")) for k, v in o["C6b_event_study_nonexclusivity"].items()})
