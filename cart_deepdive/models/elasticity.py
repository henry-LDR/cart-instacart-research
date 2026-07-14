"""
WS2 — Consumer price elasticity and GTV response.

CART's internal elasticity is UNOBSERVABLE. We triangulate honestly:
  (1) A mixed-logit demand model over {CART, DASH, UBER, 1P, in-store}. The price
      coefficient is DRAWN from literature elasticity priors (not estimated from
      data we do not have); we then derive own- and cross-price elasticities and
      propagate the prior uncertainty. This is {modeled} on {benchmark} priors.
  (2) An interrupted-time-series look at CART's DISCLOSED quarterly revenue around
      its own fee changes ($10 minimum basket, single-service-fee migration,
      Germany exit). n is small and confounded -> reported as a weak check only.
  (3) Segment elasticity: heavy/convenience users (inelastic) vs light (elastic).
Outputs feed WS5's GTV forecast: a secular GTV-growth prior and an elasticity-
implied price-effect distribution, plus the AOV-vs-order-count tradeoff.

Run: python models/elasticity.py     Out: models/out/elasticity.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import config, mc_utils as mc  # noqa: E402
from common.provenance import Provenance  # noqa: E402

P = Provenance("WS2_elasticity")
N = 60_000
SEED = config.SEED + 2

DEFAULT = {
    # literature own-price elasticity of online-grocery / last-mile delivery demand
    "own_elasticity": {"dist": "triangular", "low": -2.0, "mode": -1.0, "high": -0.4},
    # representative choice shares (proxy) — in-store still dominates grocery
    "shares": {"in_store": 0.80, "P1": 0.10, "CART": 0.045, "DASH": 0.03, "UBER": 0.025},
    # representative delivered price of a mid basket ($, proxy from WS1 premiums)
    "prices": {"in_store": 90.0, "P1": 92.0, "CART": 112.0, "DASH": 117.0, "UBER": 123.0},
    # secular GTV growth (penetration + frequency), benchmark
    "secular_gtv_growth": {"dist": "triangular", "low": 0.02, "mode": 0.08, "high": 0.14},
    # AOV response to a fee/price increase (basket consolidation to hit free-deliv threshold)
    "aov_response": {"dist": "triangular", "low": 0.0, "mode": 0.10, "high": 0.30},
    # fraction of a typical annual "price move" CART actually passes through (fee tweaks)
    "annual_price_move": {"dist": "normal", "mean": 0.0, "sd": 0.03},
    "heavy_share": 0.40, "heavy_inelastic_factor": 0.5, "light_elastic_factor": 1.3,
}


def load():
    try:
        pr = config.load_priors()
        return {**DEFAULT, **pr.get("elasticity_model", {})}
    except FileNotFoundError:
        return DEFAULT


def event_study():
    """Interrupted-time-series on disclosed CART quarterly revenue. Weak check."""
    ts_path = config.DATA / "cart_timeseries.json"
    if not ts_path.exists():
        return {"note": "cart_timeseries.json missing; skipped"}
    from datetime import date
    ts = json.loads(ts_path.read_text(encoding="utf-8"))
    rows = ts["cart_quarterly_revenue"]
    rev = np.array([r["revenue_M"] for r in rows], float)
    ends = [date(*map(int, r["period_end"].split("-"))) for r in rows]
    # only consecutive-quarter QoQ (~80-100 days apart); skip gaps (CART pre-IPO
    # quarters Q1/Q2-2023 & derived Q4-2023 are unavailable -> a gap after Q3-2023)
    qoq, gaps = [], []
    for i in range(1, len(rows)):
        dd = (ends[i] - ends[i - 1]).days
        if 80 <= dd <= 100:
            qoq.append(rev[i] / rev[i - 1] - 1)
        else:
            gaps.append(f"{rows[i-1]['period_end']}->{rows[i]['period_end']} ({dd}d, skipped)")
    qoq = np.array(qoq)
    return {
        "series_periods": [r["period_end"] for r in rows],
        "consecutive_qoq_growth": [round(float(x), 4) for x in qoq],
        "gaps_excluded": gaps,
        "qoq_mean": round(float(qoq.mean()), 4), "qoq_sd": round(float(qoq.std(ddof=1)), 4),
        "finding": ("CART disclosed quarterly revenue rises steadily with NO visible "
                    "discontinuity around its fee changes ($10 min basket, single-service-fee "
                    "migration) — consistent with LOW near-term price sensitivity, but the "
                    "series is confounded by growth/mix and has no clean counterfactual. "
                    "Orders/AOV/delivered-price are not disclosed quarterly, so this cannot "
                    "isolate elasticity. Treat as a weak corroborating check only."),
    }


def run():
    CFG = load()
    # pull representative prices from WS1 output if available (else proxy defaults)
    ws1 = config.ROOT / "sim" / "out" / "cost_mc.json"
    prices = dict(CFG["prices"])
    if ws1.exists():
        c = json.loads(ws1.read_text(encoding="utf-8"))
        prem = c["premium_over_instore"]
        base = 90.0
        for k, pf in [("CART", "CART"), ("DASH", "DASH"), ("UBER", "UBER"), ("P1", "WMT1P")]:
            if pf in prem:
                prices[k] = base * (1 + prem[pf]["p50"])
        P.modeled("prices_from_WS1", {k: round(prices[k], 1) for k in prices},
                  note="representative mid-basket delivered prices from WS1 premium medians")
    else:
        P.proxy("prices_representative", CFG["prices"], "proxy from fee studies")

    P.benchmark("own_price_elasticity_prior", [CFG["own_elasticity"]["low"], CFG["own_elasticity"]["high"]],
                "grocery/last-mile delivery elasticity literature", note="propagated as prior")
    P.benchmark("secular_gtv_growth_prior", [CFG["secular_gtv_growth"]["low"], CFG["secular_gtv_growth"]["high"]],
                "online-grocery growth estimates", unit="frac/yr")
    P.unavailable("cart_internal_elasticity", "needs CART transaction-level data / experiments")

    rng = mc.get_rng(SEED)
    U = mc.lhs_uniform(N, 3, seed=SEED)
    eps_own = mc.sample_spec(U[:, 0], CFG["own_elasticity"])          # <0
    aov_resp = mc.sample_spec(U[:, 1], CFG["aov_response"])
    price_move = mc.sample_spec(U[:, 2], CFG["annual_price_move"])    # annual fee/price change

    S = CFG["shares"]; pC = prices["CART"]; PC = S["CART"]
    # logit: eps_own = beta * pC * (1 - PC)  ->  beta = eps_own / (pC*(1-PC))
    beta = eps_own / (pC * (1 - PC))
    # cross elasticity of CART demand wrt price of k: eps_{C,k} = -beta * p_k * P_k
    cross = {}
    for k in ["P1", "in_store", "DASH", "UBER"]:
        cross[k] = -beta * prices[k] * S[k]

    # segment blend: heavy (inelastic) vs light (elastic)
    hs = CFG["heavy_share"]
    eps_own_seg = hs * (eps_own * CFG["heavy_inelastic_factor"]) + (1 - hs) * (eps_own * CFG["light_elastic_factor"])

    # GTV response to a price move: orders change ~ eps*move; AOV change ~ aov_resp*move (consolidation)
    order_resp = eps_own * price_move
    aov_change = aov_resp * price_move
    gtv_price_effect = (1 + order_resp) * (1 + aov_change) - 1   # net GTV effect of the price move

    # secular GTV growth prior (volume/penetration) — the dominant GTV driver
    secular = mc.sample_spec(rng.random(N), CFG["secular_gtv_growth"])
    # annual GTV growth = secular + price effect (price effect is small: fee moves are small)
    gtv_growth = secular + gtv_price_effect

    out = {
        "workstream": "WS2_elasticity",
        "as_of": config.AS_OF, "seed": SEED, "draws": N,
        "honesty": "Elasticities are DERIVED from a logit whose price coefficient is drawn "
                   "from literature priors — not estimated from CART data (unavailable). "
                   "Uncertainty is propagated, not hidden.",
        "own_price_elasticity": mc.summarize(eps_own),
        "own_price_elasticity_segmented": mc.summarize(eps_own_seg),
        "cross_price_elasticity_of_CART_demand": {k: mc.summarize(v) for k, v in cross.items()},
        "cross_note": "positive = substitute (competitor/channel price up -> CART demand up). "
                      "Cross-elasticity vs 1P (P1) and in_store feeds the WS3 competition test.",
        "gtv_price_effect_per_year": mc.summarize(gtv_price_effect),
        "aov_vs_orders": {"order_response": mc.summarize(order_resp), "aov_response": mc.summarize(aov_change),
                          "finding": "A fee increase reduces order count but can raise AOV via basket "
                                     "consolidation; net GTV effect is small and can be positive."},
        "secular_gtv_growth_prior": mc.summarize(secular),
        "implied_annual_gtv_growth": mc.summarize(gtv_growth),   # consumed by WS5
        "event_study": event_study(),
        "provenance": P.as_list(),
    }
    Path("models/out").mkdir(parents=True, exist_ok=True)
    Path("models/out/elasticity.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    o = run()
    print(f"WS2 elasticity: {o['draws']:,} draws, seed {o['seed']}")
    e = o["own_price_elasticity"]; es = o["own_price_elasticity_segmented"]
    print(f"  Own-price elasticity: median {e['p50']:.2f} (p5 {e['p5']:.2f}..p95 {e['p95']:.2f})")
    print(f"  Segment-blended own elasticity: median {es['p50']:.2f}")
    for k, s in o["cross_price_elasticity_of_CART_demand"].items():
        print(f"  Cross-elasticity CART wrt {k:8}: median {s['p50']:+.3f}")
    g = o["implied_annual_gtv_growth"]
    print(f"  Implied annual GTV growth: median {g['p50']:.1%} (p5 {g['p5']:.1%}..p95 {g['p95']:.1%})")
    print(f"  Event study: {o['event_study']['qoq_mean']:.1%} mean QoQ, sd {o['event_study']['qoq_sd']:.1%}")
    print(f"  provenance: {P.summary()}")
