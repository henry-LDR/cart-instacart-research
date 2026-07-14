"""
WS3 — LEVER B(2) via comps: panel test of ad-vs-GMV decoupling (claim C9).
The strongest quantitative leg (pool comps to escape CART's small-n problem).

Reads data/processed/panels.json (assembled from the IR-extraction workflow).
Marketplaces with BOTH GMV and ad revenue: CART, DASH, UBER, ETSY, EBAY, MELI,
AMZN(proxy GMV), WMT(proxy). Steps: YoY/log-diff growth (gap-safe, see econ.yoy);
ADF+KPSS reported as a DIAGNOSTIC (not a pre-regression gate — PanelOLS runs on
all series regardless, with the stationarity readout reported as a caveat, same
as every quarterly time series in this small-n build); PanelOLS ad_growth ~
gmv_growth with entity+time FE and clustered SEs; per-company slope + decoupling
wedge (ad_g - gmv_g); map CART into the distribution. Multiple-comparisons
honesty: report ALL comps incl tightly-coupled ones.
"""
from __future__ import annotations
import json
from pathlib import Path

import numpy as np
import pandas as pd

import econ

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
MKT = ["CART", "DASH", "UBER", "ETSY", "EBAY", "MELI", "AMZN", "WMT"]


def _pidx(period: str):
    """'2025Q3' -> integer 2025*4+2 for sorting/lagging."""
    try:
        y, q = period.upper().split("Q")
        return int(y) * 4 + (int(q) - 1)
    except Exception:
        return None


def _series(rows, field):
    d = {}
    for r in rows:
        p = _pidx(r.get("period", ""))
        v = r.get(field)
        if p is not None and v is not None:
            d[p] = float(v)
    return pd.Series(d).sort_index()


def yoy_from_pidx(s: pd.Series) -> pd.Series:
    """Gap-safe YoY on an integer-quarter-index series (see econ._reindex_full —
    a plain .shift(4) shifts by row position, not by 4 quarters, and silently
    mislabels growth across a data gap)."""
    return econ.yoy(s, periods=4)


def run():
    panels = json.loads((PROC / "panels.json").read_text(encoding="utf-8"))
    long_rows, per_co, wedges = [], {}, {}
    adf_notes = {}
    for t in MKT:
        rows = panels.get(t, {}).get("quarters", []) if isinstance(panels.get(t), dict) else panels.get(t, [])
        if not rows:
            per_co[t] = {"status": "no data"}
            continue
        gmv = _series(rows, "gmv_musd"); ad = _series(rows, "ad_revenue_musd")
        gmv_g, ad_g = yoy_from_pidx(gmv), yoy_from_pidx(ad)
        both = pd.concat([ad_g.rename("ad_g"), gmv_g.rename("gmv_g")], axis=1).dropna()
        if len(both) < 3:
            per_co[t] = {"status": "insufficient overlap", "n": int(len(both)),
                         "ad_g_n": int(len(ad_g)), "gmv_g_n": int(len(gmv_g))}
            continue
        # per-company slope + wedge
        b = np.polyfit(both["gmv_g"], both["ad_g"], 1)
        wedge = (both["ad_g"] - both["gmv_g"])
        ads_grew_gmv_flat = int(((both["ad_g"] > 0.05) & (both["gmv_g"] < 0.02)).sum())
        per_co[t] = {"status": "ok", "n": int(len(both)),
                     "slope_ad_on_gmv": round(float(b[0]), 3),
                     "median_wedge_ad_minus_gmv": round(float(wedge.median()), 3),
                     "mean_ad_g": round(float(both["ad_g"].mean()), 3),
                     "mean_gmv_g": round(float(both["gmv_g"].mean()), 3),
                     "quarters_ads_grew_while_gmv_flat_or_down": ads_grew_gmv_flat,
                     "adf_ad_g_p": econ.stationarity(ad_g).get("adf_p"),
                     "adf_gmv_g_p": econ.stationarity(gmv_g).get("adf_p"),
                     "kpss_ad_g_p": econ.stationarity(ad_g).get("kpss_p"),
                     "kpss_gmv_g_p": econ.stationarity(gmv_g).get("kpss_p")}
        wedges[t] = {int(k): round(float(v), 3) for k, v in wedge.items()}
        for p, r in both.iterrows():
            long_rows.append({"ticker": t, "period": int(p), "ad_g": r["ad_g"], "gmv_g": r["gmv_g"]})

    long = pd.DataFrame(long_rows)
    panel_res = {"error": "insufficient panel"} if len(long) < 12 else econ.panel_ols(
        long, y="ad_g", x=["gmv_g"], entity="ticker", time="period")

    # CART placement in the comp distribution
    cart = per_co.get("CART", {})
    others = {t: v for t, v in per_co.items() if t != "CART" and v.get("status") == "ok"}
    wedge_dist = sorted([(t, v["median_wedge_ad_minus_gmv"]) for t, v in per_co.items() if v.get("status") == "ok"],
                        key=lambda x: -x[1])

    out = {
        "workstream": "WS3_comp_panel_decoupling",
        "as_of": "2026-07-12",
        "companies_in_panel": [t for t in MKT if per_co.get(t, {}).get("status") == "ok"],
        "per_company": per_co,
        "panel_regression": panel_res,
        "decoupling_wedge_ranking_desc": wedge_dist,
        "cart_placement": {
            "cart_slope": cart.get("slope_ad_on_gmv"), "cart_wedge": cart.get("median_wedge_ad_minus_gmv"),
            "n_comps_with_positive_wedge": sum(1 for _, w in wedge_dist if w > 0),
            "n_comps_total": len(wedge_dist),
        },
        "wedges_by_quarter": wedges,
        "interpretation": None,
    }
    # honest read
    if isinstance(panel_res, dict) and "coefs" in panel_res and "gmv_g" in panel_res["coefs"]:
        beta = panel_res["coefs"]["gmv_g"]["beta"]; wr2 = panel_res.get("within_r2")
        pos = out["cart_placement"]["n_comps_with_positive_wedge"]; tot = out["cart_placement"]["n_comps_total"]
        decoup = (beta < 1.0) and (wr2 is not None and wr2 < 0.5)
        out["interpretation"] = (
            f"Panel ad-to-GMV beta={beta:.2f} (CI {panel_res['coefs']['gmv_g']['ci']}), within-R2={wr2:.2f}, "
            f"n={panel_res.get('n')} across {panel_res.get('entities')} entities. "
            f"{pos}/{tot} comps show a POSITIVE median decoupling wedge (ads outgrow GMV). "
            + ("SUPPORTS C9: beta<1 and a large idiosyncratic component => ads decouple from and outgrow GMV across marketplaces."
               if decoup else
               "MIXED on C9: ads track GMV more tightly than the decoupling story assumes; report per-company distribution honestly.")
        )
    else:
        out["interpretation"] = "C9 UNTESTABLE from assembled panel (insufficient overlapping ad+GMV growth data); see coverage."
    (PROC / "ws3_results.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    o = run()
    print(f"WS3 panel: companies={o['companies_in_panel']}")
    print("  per-company slope / median wedge / n:")
    for t, v in o["per_company"].items():
        if v.get("status") == "ok":
            print(f"    {t:5} slope={v['slope_ad_on_gmv']:+.2f}  wedge={v['median_wedge_ad_minus_gmv']:+.1%}  "
                  f"adg={v['mean_ad_g']:+.0%} gmvg={v['mean_gmv_g']:+.0%}  n={v['n']}  ads>gmv-flat q's={v['quarters_ads_grew_while_gmv_flat_or_down']}")
        else:
            print(f"    {t:5} {v.get('status')}")
    print("  panel:", o["panel_regression"] if "error" in o["panel_regression"] else
          {k: o["panel_regression"][k] for k in ["n", "entities", "within_r2", "coefs"]})
    print("  ->", o["interpretation"])
