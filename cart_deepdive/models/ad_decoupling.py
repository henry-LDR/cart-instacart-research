"""
WS4 — Advertising economics & the DECOUPLING test (the crux question):
if core GTV stalls or declines, is the ad business still robust?

Ad revenue is split into a GTV-BOUND part (on-platform impressions scale with
traffic) and a GTV-INDEPENDENT part (take-rate expansion + off-platform / new
surfaces: Carrot Ads on retailers' own sites, Caper in-store cart screens, and
off-platform data deals with Meta/Trade Desk/TikTok). We simulate both, run the
brief's {core GTV} x {ad take-rate path} scenario matrix, compute
P(ad revenue robust | core flat-or-declining), Sobol-attribute the ad-rev
drivers, and report EV sensitivity to the ad segment.

Advertiser retention/churn is NOT disclosed -> {modeled} on {benchmark} priors,
clearly flagged. True incrementality is {unavailable} (needs geo/ghost-ad holdouts).

Run:  python models/ad_decoupling.py     Out: models/out/ad_decoupling.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import config, mc_utils as mc  # noqa: E402
from common.provenance import Provenance  # noqa: E402

P = Provenance("WS4_ad_decoupling")
N = 60_000
H = 5  # years to 2030
SEED = config.SEED + 4

DEFAULT = {
    "ad_rev_2025_M": 1150.0,          # disclosed-ish "advertising & other"
    "gtv_2025_M": 36500.0,
    "on_platform_take_2025": 0.026,   # on-platform ad take (% of GTV)
    # offplat_2025 solved so on*GTV + offplat = ad_rev_2025
    # downside allowed: off-platform can scale slowly; on-take can COMPRESS (Amazon/
    # Walmart ad-network competition on CPCs) as well as expand. Honest 2-sided ranges.
    "offplat_growth": {"dist": "triangular", "low": 0.03, "mode": 0.25, "high": 0.40},
    "on_take_2030": {"dist": "triangular", "low": 0.021, "mode": 0.032, "high": 0.045},
    "advertisers_2025": 9000.0,
    "advertiser_net_growth": {"dist": "triangular", "low": 0.03, "mode": 0.08, "high": 0.14},
    "advertiser_retention": {"dist": "triangular", "low": 0.85, "mode": 0.90, "high": 0.95},
    "ad_ev_sales": {"dist": "triangular", "low": 6.0, "mode": 8.0, "high": 11.0},
    "gtv_growth_scenarios": {"decline": -0.03, "flat": 0.0, "base": 0.08, "bull": 0.12},
    "take_path_scenarios": {"compress": 0.022, "stall": 0.026, "drift": 0.035, "reach": 0.045},  # on-take at 2030
}


def load():
    try:
        pr = config.load_priors()
        return {**DEFAULT, **pr.get("ad_model", {})}
    except FileNotFoundError:
        return DEFAULT


def ad_rev_path(gtv0, gtv_g, on0, on2030, off0, off_g, years=H):
    """Ad revenue at horizon given on-platform take ramp + off-platform growth."""
    gtv = gtv0 * (1 + gtv_g) ** years
    on_take = on0 + (on2030 - on0) * min(years / H, 1.0)  # ramp with the horizon
    on_rev = gtv * on_take
    off_rev = off0 * (1 + off_g) ** years
    return on_rev + off_rev, on_rev, off_rev, gtv


def run():
    CFG = load()
    a = config.cart_anchors()
    gtv0 = P.disclosed("gtv_2025_M", CFG["gtv_2025_M"], "CART KPI (base model)", unit="$M",
                       note="GTV not XBRL-tagged; from base-model calibration")
    adrev0 = P.disclosed("ad_rev_2025_M", CFG["ad_rev_2025_M"], "CART Q4/FY2025 release", unit="$M",
                         note="disclosed 'advertising & other'; bundles a small non-ad 'other' component")
    on0 = P.benchmark("on_platform_take_2025", CFG["on_platform_take_2025"], "Stratably/eMarketer + brief", unit="frac")
    off0 = adrev0 - gtv0 * on0
    P.modeled("offplat_rev_2025_M", off0, note="solved: ad_rev - GTV*on_take; GTV-independent base (Carrot/Caper/off-platform)")
    P.benchmark("offplat_growth", CFG["offplat_growth"], "new-surface growth prior", note="Carrot/Caper/off-platform, small fast-growing base")
    P.unavailable("advertiser_true_churn", "needs advertiser panel", note="retention modeled on benchmark prior")
    P.unavailable("ad_incrementality_true", "needs geo/ghost-ad holdouts", note="only case-study lift is public")

    rng = mc.get_rng(SEED)
    U = mc.lhs_uniform(N, 5, seed=SEED)
    gtv_g = rng.uniform(-0.05, 0.14, N)                       # sample core GTV growth broadly
    on2030 = mc.sample_spec(U[:, 0], CFG["on_take_2030"])
    off_g = mc.sample_spec(U[:, 1], CFG["offplat_growth"])
    adv_g = mc.sample_spec(U[:, 2], CFG["advertiser_net_growth"])
    ev_mult = mc.sample_spec(U[:, 3], CFG["ad_ev_sales"])

    adrev_2030, on_rev, off_rev, gtv_2030 = ad_rev_path(gtv0, gtv_g, on0, on2030, off0, off_g)
    growth_total = adrev_2030 - adrev0
    # share of ad growth that is GTV-independent (off-platform + take-rate expansion on flat GTV)
    on_rev_if_flat_gtv = gtv0 * on2030      # on-platform rev if GTV had stayed flat (take-expansion only)
    gtv_independent_growth = (on_rev_if_flat_gtv - gtv0 * on0) + (off_rev - off0)
    gtv_indep_share = np.clip(gtv_independent_growth / np.where(growth_total != 0, growth_total, np.nan), -2, 2)

    # decoupling: P(ad revenue robust | core GTV flat-or-declining)
    flat_or_decl = gtv_g <= 0.0
    robust = adrev_2030 > adrev0
    p_robust_given_flat = float((robust & flat_or_decl).sum() / max(flat_or_decl.sum(), 1))

    # scenario matrix: {GTV: decline/flat/base/bull} x {take: stall/drift/reach}
    matrix = {}
    for gname, gval in CFG["gtv_growth_scenarios"].items():
        for tname, tval in CFG["take_path_scenarios"].items():
            # off-platform at mode growth for the matrix (deterministic cell)
            off_mode = CFG["offplat_growth"]["mode"]
            ar, onr, ofr, g30 = ad_rev_path(gtv0, gval, on0, tval, off0, off_mode)
            growth = ar - adrev0
            gi_num = (gtv0 * tval - gtv0 * on0) + (ofr - off0)
            gi_share = round(float(gi_num / growth), 3) if abs(growth) > 50 else None
            matrix[f"GTV_{gname}|take_{tname}"] = {
                "ad_rev_2030_M": round(float(ar), 1),
                "vs_2025_pct": round(float(ar / adrev0 - 1), 4),
                "gtv_independent_share": gi_share,
                "gtv_indep_note": None if gi_share is not None else "ad growth ~0; share undefined",
            }

    # advertiser count / ARPU (modeled on benchmark retention)
    adv_2030 = CFG["advertisers_2025"] * (1 + adv_g) ** H
    arpu_2025 = adrev0 / CFG["advertisers_2025"] * 1e6  # $ per advertiser
    arpu_2030 = adrev_2030 * 1e6 / adv_2030

    # Sobol tornado on ad_rev_2030 drivers
    names = ["GTV growth", "on-take 2030", "offplat growth", "offplat base", "adv net growth"]
    def f(X):
        g, ot, og, ob, _ = [X[:, j] for j in range(5)]
        gtv = gtv0 * (1 + g) ** H
        return gtv * ot + ob * (1 + og) ** H
    bounds = [(-0.05, 0.14), (0.021, 0.045), (0.03, 0.40), (off0 * 0.6, off0 * 1.4), (0.03, 0.14)]
    sob = mc.sobol_indices(f, bounds, n_base_pow2=13, seed=SEED)

    # EV sensitivity to ad segment: ad EV = ad_rev_valyear * ev_mult
    valyear_adrev, _, _, _ = ad_rev_path(gtv0, gtv_g, on0, on2030, off0, off_g, years=a["val_year"] - 2025)
    ad_ev = valyear_adrev * ev_mult

    out = {
        "workstream": "WS4_ad_business_and_decoupling",
        "as_of": config.AS_OF, "seed": SEED, "draws": N,
        "decoupling_verdict": {
            "p_ad_robust_given_gtv_flat_or_declining": round(p_robust_given_flat, 4),
            "gtv_independent_share_of_ad_growth": mc.summarize(gtv_indep_share[np.isfinite(gtv_indep_share)]),
            "interpretation": "Share of projected ad-revenue growth attributable to "
                              "take-rate expansion + off-platform/new surfaces rather than CART's own GTV.",
        },
        "ad_rev_2030_M": mc.summarize(adrev_2030),
        "ad_ev_valyear_M": mc.summarize(ad_ev),
        "scenario_matrix": matrix,
        "advertiser": {"arpu_2025_usd": round(float(arpu_2025), 0),
                       "arpu_2030_usd": mc.summarize(arpu_2030),
                       "advertisers_2030": mc.summarize(adv_2030),
                       "note": "retention {modeled} on benchmark prior; true churn {unavailable}"},
        "sobol_tornado_ad_rev_2030": {"names": names, "S1": [round(x, 3) for x in sob["S1"]],
                                      "ST": [round(x, 3) for x in sob["ST"]]},
        "provenance": P.as_list(),
    }
    Path("models/out").mkdir(parents=True, exist_ok=True)
    Path("models/out/ad_decoupling.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    o = run()
    dv = o["decoupling_verdict"]
    print(f"WS4 ad decoupling: {o['draws']:,} draws, seed {o['seed']}")
    print(f"  P(ad revenue robust | core GTV flat-or-declining) = {dv['p_ad_robust_given_gtv_flat_or_declining']:.1%}")
    print(f"  GTV-independent share of ad growth: median {dv['gtv_independent_share_of_ad_growth']['p50']:.0%} "
          f"(p25 {dv['gtv_independent_share_of_ad_growth']['p25']:.0%}..p75 {dv['gtv_independent_share_of_ad_growth']['p75']:.0%})")
    print(f"  Ad rev 2030 ($M): median {o['ad_rev_2030_M']['p50']:.0f} (p5 {o['ad_rev_2030_M']['p5']:.0f}..p95 {o['ad_rev_2030_M']['p95']:.0f})")
    print("  Scenario matrix (ad rev 2030 vs 2025):")
    for k, v in o["scenario_matrix"].items():
        gi = v['gtv_independent_share']
        gis = f"{gi:.0%}" if gi is not None else "n/a"
        print(f"    {k:26} ${v['ad_rev_2030_M']:>6.0f}M ({v['vs_2025_pct']:+.0%})  GTV-indep {gis}")
    print("  Sobol S1 tornado:", dict(zip(o['sobol_tornado_ad_rev_2030']['names'], o['sobol_tornado_ad_rev_2030']['S1'])))
    print(f"  provenance: {P.summary()}")
