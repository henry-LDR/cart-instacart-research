"""
WS5 — synthesis + lever-independence (C10) + claims ledger assembly.

C10: correlate the IDIOSYNCRATIC (residual) components of CART GTV growth and ad
growth after removing common drivers (macro). Low corr => two genuinely
independent levers; high corr => one shock hits both (weakens the pitch).
Then fill the C1-C10 ledger by pulling the specific statistic from each WS result
and assigning SUPPORTED / PARTIAL / REFUTED / UNTESTABLE with provenance.
Writes data/processed/claims_ledger.json (the reports workflow renders the .md).
"""
from __future__ import annotations
import json
from pathlib import Path

import numpy as np
import pandas as pd

import econ

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"


def _load(name):
    p = PROC / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def _pidx(p):
    try:
        y, q = p.upper().split("Q"); return int(y) * 4 + int(q) - 1
    except Exception:
        return None


def c10_independence():
    panels = _load("panels.json")
    v = panels.get("CART", {})
    rows = v.get("quarters", []) if isinstance(v, dict) else (v or [])
    def ser(f):
        d = {_pidx(r["period"]): r.get(f) for r in rows if _pidx(r.get("period", "")) is not None and r.get(f) is not None}
        return pd.Series({k: float(x) for k, x in d.items()}).sort_index()
    gtv_g = econ.yoy(ser("gmv_musd")); ad_g = econ.yoy(ser("ad_revenue_musd"))
    both = pd.concat([gtv_g.rename("gtv_g"), ad_g.rename("ad_g")], axis=1).dropna()
    if len(both) < 4:
        return {"status": "UNTESTABLE", "n": int(len(both)), "note": "insufficient CART quarterly overlap"}
    raw = float(both["gtv_g"].corr(both["ad_g"]))
    # residualize each on macro sentiment (common driver), then correlate residuals
    macroQ = pd.read_csv(PROC / "macro_quarterly.csv", index_col=0, parse_dates=True)
    macroQ.index = [d.year * 4 + (d.month - 1) // 3 for d in macroQ.index]
    m = macroQ["consumer_sentiment"].reindex(both.index)
    res = {}
    for c in ["gtv_g", "ad_g"]:
        df = pd.concat([both[c], m.rename("m")], axis=1).dropna()
        if len(df) >= 4:
            b = np.polyfit(df["m"], df[c], 1)
            res[c] = df[c] - (b[0] * df["m"] + b[1])
    resid_corr = (float(res["gtv_g"].corr(res["ad_g"])) if len(res) == 2 else None)
    return {"status": "computed", "n": int(len(both)), "raw_corr": round(raw, 3),
            "residual_corr_after_macro": (round(resid_corr, 3) if resid_corr is not None else None),
            "note": "small-n; low residual corr supports independent levers"}


def verdict_ledger(c10):
    ws1, ws2, ws3, ws4 = _load("ws1_results.json"), _load("ws2_results.json"), _load("ws3_results.json"), _load("ws4_results.json")
    L = {}

    def add(cid, claim, verdict, evidence, tier):
        L[cid] = {"claim": claim, "verdict": verdict, "evidence": evidence, "provenance_tier": tier}

    # C1 large baskets — disclosed point stat; verdict set by whether IR sourced it
    c1 = ws1.get("C1_large_basket_leadership", {})
    add("C1", c1.get("claim", ""), "PARTIAL (disclosed point stat; no granular time series)",
        "CART discloses large-basket leadership qualitatively; not a testable time series.", "disclosed/unavailable")
    # C2/C3 AOV
    aov = ws1.get("C2_C3_aov_company_wide_proxy", {})
    lv = aov.get("levels", {}); gt = aov.get("gap_trend", {})
    cart_a = lv.get("CART", {}).get("median_aov_usd"); dash_a = lv.get("DASH", {}).get("median_aov_usd"); uber_a = lv.get("UBER", {}).get("median_aov_usd")
    avail = {k: v for k, v in {"DASH": dash_a, "UBER": uber_a}.items() if v}
    if cart_a and avail:
        larger = all(cart_a > v for v in avail.values())
        ratio = {k: round(cart_a / v, 1) for k, v in avail.items()}
        untested = [k for k in ["DASH", "UBER"] if k not in avail]
        badge = ("SUPPORTED vs. DASH" + (f" (UBER untested)" if untested else "")) if larger else "REFUTED"
        add("C2", "CART basket structurally larger than DASH/UBER (company-wide AOV proxy)",
            badge,
            f"median company-wide AOV CART ${cart_a} vs {avail} (~{ratio}x); gap trend {gt}. COMPANY-WIDE proxy "
            f"(GMV/orders), NOT grocery-specific; UBER AOV {'available' if uber_a else '{unavailable}'}.",
            "proxy")
        add("C3", "3P competitors concentrated in smaller/convenience orders",
            "PARTIAL" if larger else "REFUTED",
            f"CART AOV ~{ratio}x DoorDash's ${dash_a} company-wide AOV — consistent with 3P skewing to small/convenience "
            "orders, but grocery-specific basket data is {unavailable}; directional only.", "proxy")
    else:
        add("C2", "CART basket larger (AOV proxy)", "UNTESTABLE", "AOV data insufficient in assembled panel.", "unavailable")
        add("C3", "3P skew small orders", "UNTESTABLE", "no grocery-specific data.", "unavailable")
    # C4 structural
    add("C4", "1P (Amazon/Walmart) delivery proprietary, not cross-platform -> no direct CART cannibalization",
        "SUPPORTED (structural/qualitative)", ws1.get("C4_1p_not_cross_platform", {}).get("status", ""), "disclosed")
    # C5 resilience
    r5 = ws1.get("C5_gtv_resilience", {})
    traj = r5.get("trajectory")
    add("C5", "CART GTV growth resilient (not decelerating) recently",
        {"accelerating": "SUPPORTED", "roughly flat": "PARTIAL", "decelerating": "REFUTED"}.get(traj, "UNTESTABLE"),
        f"CART GTV YoY trajectory={traj}, latest={r5.get('latest')}, trend/q={r5.get('yoy_trend_per_q')}.", "disclosed")
    # C6 discorrelation (idiosyncratic) — combine the PCA-residual test with the event study.
    # CAVEAT: PCA on only 3 series with n=7 overlapping quarters is a fragile/near-degenerate
    # estimate (a 2-series residual pair is nearly deterministic); do not over-read a single
    # extreme value (CART~UBER -0.91). Weight the DASH residual (larger, more liquid comp) and
    # the event study, which is a cleaner (if still short-window) test of actual cannibalization.
    disc = ws1.get("C6_discorrelation", {})
    rc = disc.get("residual_corr", {})
    ev = ws1.get("C6b_event_study_nonexclusivity", {})
    kroger_step = ev.get("Kroger_joins_DoorDash_2025Q4", {}).get("step")
    if rc:
        dash_r = abs(rc.get("CART~DASH", 1.0))
        ev_no_cannib = (kroger_step is not None and kroger_step >= 0)
        if dash_r < 0.3 and ev_no_cannib:
            verdict = "PARTIAL"
            note = "supportive but not decisive"
        elif dash_r < 0.5:
            verdict = "PARTIAL"
            note = "mixed"
        else:
            verdict = "REFUTED"
            note = "residual correlation with DASH not low"
        add("C6", "CART GTV discorrelated with 3P/1P after removing common online-grocery trend",
            verdict,
            f"idiosyncratic residual corr CART~DASH={rc.get('CART~DASH')}, CART~UBER={rc.get('CART~UBER')} "
            f"(raw {disc.get('raw_growth_corr')}); CAUTION: PCA on 3 series / n=7 is fragile, the CART~UBER "
            f"extreme value is likely a small-sample artifact, not a reliable signal — weight CART~DASH more. "
            f"Event study: CART GTV growth step after Kroger->DoorDash (2025Q4) = {kroger_step:+.1%} "
            f"(non-negative = no visible cannibalization, short post-window). Net: {note}.",
            "modeled")
    else:
        add("C6", "GTV discorrelation", "UNTESTABLE", "insufficient overlapping competitor growth series.", "unavailable")
    # C7 CART ad decoupling — properly threshold: a tested-and-small share is a (weak) NEGATIVE
    # finding on CART's own data, not "untestable" (untestable = no data, not "data says no").
    ms = ws2.get("C7_decomposition", {}).get("median_take_share_of_ad_growth")
    if ms is None:
        c7v = "UNTESTABLE"
    elif ms > 0.15:
        c7v = "PARTIAL"
    else:
        c7v = "REFUTED (on CART's own data)"
    add("C7", "CART ad growth driven by take-rate/structural more than GTV (decoupling)",
        c7v,
        f"median take-rate share of ad growth={ms} (i.e. ~{(ms or 0):.0%}) — ad take-rate has been roughly FLAT "
        f"(~2.7-3.1% of GTV over the last 6 quarters); ad growth has largely RIDDEN GTV growth, not decoupled "
        f"from it, on CART's own series. Regression is severely underpowered (n=7, df=2) so treat directionally, "
        f"not as a precise estimate. Contrast with C9 (comps show decoupling) — CART itself has the smallest "
        f"decoupling wedge (+0.3%) of the 5-comp panel; decoupling is a live OPTION for CART (advertiser count "
        f"5,500->9,000, i.e. +64%, is real headroom) but has not yet SHOWN UP in the take-rate.", "modeled")
    # C8 macro-adjusted CPG demand
    add("C8", "Macro-adjusted CPG ad demand positive/rising (macro masking strength)",
        "REFUTED/UNTESTABLE" if ws4.get("macro_fit_weak") and ws4.get("latest_year_residual", {}).get("value", 0) <= 0 else "PARTIAL",
        ws4.get("interpretation", ""), "modeled/benchmark")
    # C9 comp panel decoupling
    pr = ws3.get("panel_regression", {})
    if pr.get("coefs", {}).get("gmv_g"):
        beta = pr["coefs"]["gmv_g"]["beta"]; wr2 = pr.get("within_r2")
        decoup = beta < 1 and (wr2 or 1) < 0.5
        add("C9", "In marketplace comps, ad revenue decouples from and outgrows GMV",
            "SUPPORTED" if decoup else "PARTIAL",
            f"panel ad~GMV beta={beta:.2f} (CI {pr['coefs']['gmv_g']['ci']}), within-R2={wr2}, "
            f"{ws3.get('cart_placement',{}).get('n_comps_with_positive_wedge')}/{ws3.get('cart_placement',{}).get('n_comps_total')} comps positive wedge.",
            "disclosed/modeled")
    else:
        add("C9", "Comp ad-GMV decoupling", "UNTESTABLE", "panel insufficient; see coverage manifest.", "unavailable")
    # C10 independence — the residual-correlation statistic alone overstates confidence at n=7.
    # It also sits in tension with C7: since ad_rev = take_rate x GTV and CART's take-rate has
    # been roughly flat, ad growth and GTV growth are PARTLY the same shock by construction on
    # CART's own data today; independence is more a matter of degree (and of C9's comp evidence
    # for where the ad lever COULD decouple) than a clean "two separate shocks" result. Cap at
    # PARTIAL even when the correlation reads low, and say why.
    rescorr = c10.get("residual_corr_after_macro"); c10n = c10.get("n", 0)
    if rescorr is None:
        c10v = "UNTESTABLE"
    elif abs(rescorr) < 0.4:
        c10v = "PARTIAL"  # capped — see tension-with-C7 note below, not a clean SUPPORTED
    elif abs(rescorr) < 0.7:
        c10v = "PARTIAL"
    else:
        c10v = "REFUTED"
    tension_note = (" TENSION WITH C7: since ad_rev = take_rate x GTV and CART's take-rate has been "
                    "roughly flat, ad growth mechanically tracks GTV growth on CART's own recent data "
                    "— so the two 'levers' are not yet cleanly separate shocks in practice, even though "
                    "the low measured residual correlation (small-n, n=%d) looks clean. Capped at PARTIAL "
                    "rather than SUPPORTED for that reason; independence is a live possibility (per C9's "
                    "comp evidence) more than a demonstrated fact." % c10n)
    add("C10", "The two levers (GTV, ads) are genuinely independent",
        c10v,
        f"residual corr(GTV_g, ad_g after macro)={rescorr}, raw={c10.get('raw_corr')}, n={c10.get('n')}."
        + tension_note, "modeled")
    return L


def run():
    c10 = c10_independence()
    ledger = verdict_ledger(c10)
    out = {"workstream": "WS5_synthesis", "as_of": "2026-07-12",
           "C10_lever_independence": c10, "claims_ledger": ledger}
    (PROC / "claims_ledger.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    o = run()
    print("C10 independence:", o["C10_lever_independence"])
    print("\nCLAIMS LEDGER:")
    for cid, c in o["claims_ledger"].items():
        print(f"  {cid}: {c['verdict']}")
        print(f"      {c['evidence'][:150]}")
