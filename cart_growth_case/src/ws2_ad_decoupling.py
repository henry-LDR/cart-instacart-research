"""
WS2 — LEVER B(2) on CART itself: does ad revenue decouple from GTV? (C7)

Accounting identity: ad_revenue = ad_take_rate x GTV, so in logs YoY:
  dlog(ad) = dlog(ad_take_rate) + dlog(GTV).
"Decoupling" = the take-rate (monetization) term carries a rising share of ad
growth. 2a decomposes each quarter into GTV-contribution vs take-rate-contribution.
2b regresses ad growth on GTV growth, advertiser-count growth, a macro index, and
take-rate change (HAC SEs). STATISTICAL HONESTY: CART has ~10-11 quarters; YoY
leaves ~6-7 obs -> severely underpowered. We report it with CIs and defer real
inference to WS3's panel. Advertiser count is annual (~7k->9k); interpolated to
quarters and flagged {modeled}.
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


def _lbl(k):
    return f"{k // 4}Q{k % 4 + 1}"


def run():
    panels = json.loads((PROC / "panels.json").read_text(encoding="utf-8"))
    v = panels.get("CART", {})
    rows = v.get("quarters", []) if isinstance(v, dict) else (v or [])
    gtv = _series(rows, "gmv_musd"); ad = _series(rows, "ad_revenue_musd")
    take = _series(rows, "take_rate_pct")           # TOTAL take; ad-take derived below
    ad_take = (ad / gtv).dropna()                    # ad revenue / GTV (the monetization lever)

    # ---- 2a: log decomposition of YoY ad growth ----
    ad_g = econ.logdiff(ad); gtv_g = econ.logdiff(gtv); take_g = econ.logdiff(ad_take)
    dec_rows = {}
    for k in ad_g.index:
        if k in gtv_g.index and k in take_g.index:
            tot = ad_g[k]
            dec_rows[_lbl(k)] = {"ad_growth": round(float(tot), 4),
                                 "gtv_contribution": round(float(gtv_g[k]), 4),
                                 "take_rate_contribution": round(float(take_g[k]), 4),
                                 "take_share_of_ad_growth": (round(float(take_g[k] / tot), 3) if abs(tot) > 1e-6 else None)}
    take_shares = [r["take_share_of_ad_growth"] for r in dec_rows.values() if r["take_share_of_ad_growth"] is not None]
    decomp = {"by_quarter": dec_rows,
              "median_take_share_of_ad_growth": (round(float(np.median(take_shares)), 3) if take_shares else None),
              "note": "take_rate_contribution>0 = monetization expanding (the decoupled component)"}

    # ---- 2b: regression (severely underpowered — reported with caveats) ----
    ac = _series(rows, "advertiser_count")
    # interpolate annual advertiser count to quarters if sparse (flagged modeled)
    ac_interp_note = None
    if len(ac) and len(ac) < len(gtv) / 2:
        full_idx = pd.Index(range(int(gtv.index.min()), int(gtv.index.max()) + 1))
        ac = ac.reindex(full_idx).interpolate(method="linear")
        ac_interp_note = "advertiser count interpolated from annual disclosures to quarters {modeled}"
    ac_g = econ.yoy(ac) if len(ac) >= 5 else pd.Series(dtype=float)

    macroQ = pd.read_csv(PROC / "macro_quarterly.csv", index_col=0, parse_dates=True)
    macroQ.index = [d.year * 4 + (d.month - 1) // 3 for d in macroQ.index]
    macro_idx = macroQ["consumer_sentiment"] if "consumer_sentiment" in macroQ else None

    reg = {"status": "not run"}
    y = econ.yoy(ad)
    Xcols = {}
    gg = econ.yoy(gtv)
    if len(gg):
        Xcols["gtv_g"] = gg
    if len(ac_g):
        Xcols["advertiser_count_g"] = ac_g
    tc = ad_take.diff().dropna()          # take-rate change (level diff)
    if len(tc):
        Xcols["take_rate_change"] = tc
    if macro_idx is not None:
        Xcols["macro_sentiment"] = macro_idx
    if Xcols and len(y) >= 5:
        X = pd.DataFrame(Xcols)
        reg = econ.ols_hac(y, X, maxlags=1, standardize=True)
        reg["WARNING"] = ("severely underpowered small-n (see n/df); do NOT interpret significance; "
                          "real inference is in WS3's comp panel")

    out = {
        "workstream": "WS2_cart_ad_decoupling", "as_of": "2026-07-12",
        "identity": "ad_revenue = ad_take_rate x GTV; decoupling = take-rate (monetization) expansion",
        "ad_take_rate_by_q": {_lbl(k): round(float(x), 4) for k, x in ad_take.items()},
        "C7_decomposition": decomp,
        "C7_regression_smalln": reg,
        "advertiser_count_note": ac_interp_note,
        "gtv_independent_surfaces_bound": {
            "value": "~20bps of GTV YoY gross-margin drag from 'publisher payments' (Q1'26)",
            "tier": "proxy", "note": "directional lower-bound fingerprint of off-platform/Carrot; NOT separately disclosed"},
        "interpretation": None,
    }
    ms = decomp["median_take_share_of_ad_growth"]
    if ms is not None:
        if ms > 0.15:
            out["interpretation"] = (f"PARTIAL support for C7: a median ~{ms:.0%} of CART ad growth comes from take-rate "
                                     f"(monetization) expansion, not GTV — a real decoupled component — but CART's own n is "
                                     f"too small for the regression to be decisive; lean on WS3.")
        elif ms > 0:
            out["interpretation"] = f"WEAK C7: only ~{ms:.0%} of ad growth is take-rate-driven; ads mostly ride GTV. Lean on WS3."
        else:
            out["interpretation"] = "C7 not supported on CART's own data: ad growth tracks GTV; take-rate not expanding in-sample. Lean on WS3."
    else:
        out["interpretation"] = "C7 UNTESTABLE on CART alone (insufficient quarterly ad/GTV overlap); rely on WS3."
    (PROC / "ws2_results.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    o = run()
    print("WS2 — CART ad decoupling")
    print("  ad take-rate by q:", {k: f"{v:.2%}" for k, v in list(o["ad_take_rate_by_q"].items())[-6:]})
    print("  median take-share of ad growth:", o["C7_decomposition"]["median_take_share_of_ad_growth"])
    r = o["C7_regression_smalln"]
    if r.get("coefs"):
        print(f"  regression n={r.get('n')} df={r.get('df_resid')} R2={r.get('r2'):.2f} (UNDERPOWERED):")
        for k, c in r["coefs"].items():
            print(f"    {k:20} beta={c['beta']:+.2f} p={c['p']:.2f}")
    print("  ->", o["interpretation"])
