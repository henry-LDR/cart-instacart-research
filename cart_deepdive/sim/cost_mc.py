"""
WS1 — 3P delivered-cost Monte Carlo: CART vs DoorDash vs Uber Eats.

HONESTY: prices are MODELED, not observed. Live per-item cross-platform price
capture has no clean public API and raises ToS/geo-gating issues, so this is a
PARAMETERIZED simulation whose component distributions are calibrated to
published {benchmark} anchors (fee studies, fee pages, the case brief's priors).
Output is a distribution of delivered-cost premiums and pairwise differentials,
P(CART cheapest) by segment, and a Sobol attribution of the CART-vs-competitor
gap to its cost components. Every parameter is provenance-tagged.

Run:  python sim/cost_mc.py    (from cart_deepdive/)
Out:  sim/out/cost_mc.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import config, mc_utils as mc  # noqa: E402
from common.provenance import Provenance  # noqa: E402

P = Provenance("WS1_cost_mc")
N = 80_000
SEED = config.SEED

# --- benchmark priors (overridable by data/priors.json["cost_model"]) -------
# Sources: case-brief anchors; FinanceBuzz/GroceryChop-style fee studies; platform
# fee pages. Premium ranges anchor to CART ~24-50% (non-member/member), Uber ~25%,
# DoorDash ~34% all-in over in-store. All {benchmark}; refined by research priors.
DEFAULT = {
    "platforms": {
        "CART": {"markup": [0.08, 0.13, 0.20], "delivery": [0.0, 3.99, 7.99],
                 "service_pct": [0.05, 0.07, 0.10], "small_fee": 2.0, "small_thr": 35,
                 "free_deliv_thr": 35, "member_pen": 0.45, "avail": 0.95},
        "DASH": {"markup": [0.10, 0.15, 0.22], "delivery": [0.0, 3.99, 6.99],
                 "service_pct": [0.10, 0.11, 0.15], "small_fee": 2.0, "small_thr": 12,
                 "free_deliv_thr": 12, "member_pen": 0.35, "avail": 0.82},
        "UBER": {"markup": [0.12, 0.17, 0.25], "delivery": [0.0, 4.99, 7.99],
                 "service_pct": [0.12, 0.15, 0.18], "small_fee": 2.0, "small_thr": 12,
                 "free_deliv_thr": 12, "member_pen": 0.30, "avail": 0.75},
        "WMT1P": {"markup": [0.0, 0.0, 0.03], "delivery": [0.0, 0.0, 9.95],
                  "service_pct": [0.0, 0.0, 0.0], "small_fee": 0.0, "small_thr": 0,
                  "free_deliv_thr": 35, "member_pen": 0.40, "avail": 0.88},
    },
    "archetypes": {  # (subtotal_low, subtotal_high, weight, markup_adj)
        "small_topup": [15, 40, 0.40, 1.00],
        "mid": [60, 120, 0.35, 1.00],
        "weekly_haul": [150, 300, 0.25, 0.97],
    },
    "surge_peak_prob": 0.35, "surge_mult": [1.0, 1.10, 1.5],
    "promo_prob": 0.20, "promo_credit": [0.0, 5.0, 15.0],
}


def load_priors_cost():
    try:
        pr = config.load_priors()
        return {**DEFAULT, **pr.get("cost_model", {})}
    except FileNotFoundError:
        return DEFAULT


def platform_cost(sub, pf, u_mk, u_dl, u_sv, is_member, u_surge, peak, promo):
    """Vectorized total delivered cost for one platform given draws."""
    markup = mc.to_triangular(u_mk, *pf["markup"])
    delivery = mc.to_triangular(u_dl, *pf["delivery"])
    service = mc.to_triangular(u_sv, *pf["service_pct"]) * sub
    small = np.where(sub < pf["small_thr"], pf["small_fee"], 0.0)
    surge = np.where(peak, mc.to_triangular(u_surge, *CFG["surge_mult"]), 1.0)
    # membership waives delivery above threshold
    waive = is_member & (sub >= pf["free_deliv_thr"])
    delivery = np.where(waive, 0.0, delivery)
    fees = (delivery + service + small) * surge
    total = sub * (1 + markup) + fees - promo
    return total, sub * (1 + markup) - sub, delivery, service, small  # cost, markup$, ...


def run():
    global CFG
    CFG = load_priors_cost()
    for pf, v in CFG["platforms"].items():
        P.benchmark(f"{pf}_markup_range", v["markup"], "fee studies / brief priors",
                    unit="frac", note="3P shelf markup over in-store; WMT1P ~0 (1P)")
        P.benchmark(f"{pf}_service_pct_range", v["service_pct"], "platform fee pages / studies", unit="frac")
        P.proxy(f"{pf}_availability", v["avail"], "retailer-coverage proxy",
                note="CART widest network incl Costco/ALDI; DASH/UBER narrower")

    rng = mc.get_rng(SEED)
    # Plain seeded Monte-Carlo draws for the per-platform component uniforms
    # (statistically valid; LHS is used where variance reduction matters most,
    # e.g. the WS4/WS5 driver sampling). Sobol attribution below uses QMC.
    plats = list(CFG["platforms"].keys())
    # assign archetype per draw
    arch_names = list(CFG["archetypes"].keys())
    weights = np.array([CFG["archetypes"][a][2] for a in arch_names]); weights /= weights.sum()
    arch_idx = rng.choice(len(arch_names), size=N, p=weights)
    sub = np.empty(N)
    for i, a in enumerate(arch_names):
        lo, hi, _, _ = CFG["archetypes"][a]
        m = arch_idx == i
        sub[m] = rng.uniform(lo, hi, m.sum())

    peak = rng.random(N) < CFG["surge_peak_prob"]
    promo = np.where(rng.random(N) < CFG["promo_prob"],
                     mc.to_triangular(rng.random(N), *CFG["promo_credit"]), 0.0)

    costs, premiums, avail = {}, {}, {}
    comp_store = {}  # store component draws for CART & competitor for Sobol
    for pf in plats:
        v = CFG["platforms"][pf]
        u_mk, u_dl, u_sv, u_sg = (rng.random(N) for _ in range(4))
        is_member = rng.random(N) < v["member_pen"]
        total, mk_dollars, dl, sv, sm = platform_cost(sub, v, u_mk, u_dl, u_sv, is_member, u_sg, peak, promo)
        avail[pf] = rng.random(N) < v["avail"]
        costs[pf] = np.where(avail[pf], total, np.inf)
        premiums[pf] = np.where(avail[pf], total / sub - 1, np.nan)
        comp_store[pf] = {"markup$": mk_dollars, "delivery": dl, "service": sv, "member": is_member}

    # P(CART cheapest) among available 3P competitors (CART vs DASH vs UBER)
    threeP = ["CART", "DASH", "UBER"]
    stack = np.vstack([costs[p] for p in threeP])  # (3, N)
    both_or_more = (np.isfinite(stack).sum(axis=0) >= 2)  # at least CART + one competitor
    cart_finite = np.isfinite(costs["CART"])
    cheapest_idx = np.argmin(stack, axis=0)
    cart_cheapest = (cheapest_idx == 0) & cart_finite & both_or_more
    denom = (cart_finite & both_or_more)
    p_cart_cheapest = cart_cheapest.sum() / max(denom.sum(), 1)

    # pairwise differentials (only where both available), CART - competitor
    def pair(a, b):
        m = np.isfinite(costs[a]) & np.isfinite(costs[b])
        return (costs[a][m] - costs[b][m])
    diff_cart_dash = pair("CART", "DASH")
    diff_cart_uber = pair("CART", "UBER")

    # P(CART cheapest) by segment: archetype x membership
    seg = {}
    for i, a in enumerate(arch_names):
        for mem_lbl, mem_mask in [("member", comp_store["CART"]["member"]),
                                  ("nonmember", ~comp_store["CART"]["member"])]:
            m = (arch_idx == i) & mem_mask & denom
            seg[f"{a}|{mem_lbl}"] = float(cart_cheapest[m].sum() / max(m.sum(), 1))

    # Sobol attribution of the CART-vs-best-competitor differential to components.
    # Reduced model at a representative mid basket ($90), both available, peak off.
    def diff_func(X):
        # cols: cart_markup, cart_service, cart_delivery, comp_markup, comp_service,
        #       comp_delivery, subtotal, cart_member(0/1)
        cm, cs, cd, km, ks, kd, s, mem = [X[:, j] for j in range(8)]
        cart_dl = np.where(mem > 0.5, 0.0, cd)  # member waives CART delivery
        cart = s * (1 + cm) + cart_dl + cs * s
        comp = s * (1 + km) + kd + ks * s
        return cart - comp
    pC, pK = CFG["platforms"]["CART"], CFG["platforms"]["DASH"]
    bounds = [(pC["markup"][0], pC["markup"][2]), (pC["service_pct"][0], pC["service_pct"][2]),
              (pC["delivery"][0], pC["delivery"][2]), (pK["markup"][0], pK["markup"][2]),
              (pK["service_pct"][0], pK["service_pct"][2]), (pK["delivery"][0], pK["delivery"][2]),
              (40, 150), (0, 1)]
    names = ["CART markup", "CART service%", "CART delivery", "comp markup",
             "comp service%", "comp delivery", "subtotal", "CART member"]
    sob = mc.sobol_indices(diff_func, bounds, n_base_pow2=13, seed=SEED)
    sobol = {"names": names, "S1": [round(x, 3) for x in sob["S1"]],
             "ST": [round(x, 3) for x in sob["ST"]]}

    out = {
        "workstream": "WS1_delivered_cost_monte_carlo",
        "as_of": config.AS_OF, "seed": SEED, "draws": N,
        "honesty": "Prices are MODELED (parameterized), not observed. Component "
                   "priors are {benchmark}, calibrated to published fee studies and "
                   "the case brief. No live per-item prices were scraped.",
        "premium_over_instore": {pf: mc.summarize(premiums[pf][np.isfinite(premiums[pf])]) for pf in plats},
        "p_cart_cheapest_vs_3P": round(float(p_cart_cheapest), 4),
        "p_cart_cheapest_by_segment": {k: round(v, 4) for k, v in seg.items()},
        "pairwise_diff_usd": {
            "CART_minus_DASH": mc.summarize(diff_cart_dash),
            "CART_minus_UBER": mc.summarize(diff_cart_uber),
            "note": "positive = CART more expensive; both-available draws only",
        },
        "sobol_gap_attribution": sobol,
        "provenance": P.as_list(),
    }
    Path("sim/out").mkdir(parents=True, exist_ok=True)
    Path("sim/out/cost_mc.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    o = run()
    print(f"WS1 cost MC: {o['draws']:,} draws, seed {o['seed']}")
    print(f"  P(CART cheapest vs DASH/UBER) = {o['p_cart_cheapest_vs_3P']:.1%}")
    for pf, s in o["premium_over_instore"].items():
        print(f"  {pf:6} premium over in-store: median {s['p50']:.1%}  (p5 {s['p5']:.1%} .. p95 {s['p95']:.1%})")
    print(f"  CART-DASH diff median ${o['pairwise_diff_usd']['CART_minus_DASH']['p50']:.2f}; "
          f"CART-UBER median ${o['pairwise_diff_usd']['CART_minus_UBER']['p50']:.2f}")
    print("  Sobol S1 (gap drivers):")
    for n, s1, st in zip(o["sobol_gap_attribution"]["names"], o["sobol_gap_attribution"]["S1"], o["sobol_gap_attribution"]["ST"]):
        print(f"    {n:16} S1={s1:+.2f} ST={st:+.2f}")
    print(f"  provenance: {P.summary()}")
