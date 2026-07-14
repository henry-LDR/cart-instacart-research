"""
One-command, idempotent runner for the CART deep-dive.

    python run_all.py            (from cart_deepdive/)

Runs the workstreams in dependency order (all outputs -> */out/*.json), seeded
so results are reproducible. Requires data/priors.json (built from the
provenance-tagged research) and the parent repo's CART base model.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

STEPS = [
    ("WS1 delivered-cost Monte Carlo", "sim.cost_mc"),
    ("WS2 elasticity + event studies", "models.elasticity"),
    ("WS3 1P-vs-3P overlap (proxy)", "geo.overlap"),
    ("WS4 ad economics + decoupling", "models.ad_decoupling"),
    ("WS5 probabilistic valuation MC", "sim.valuation_mc"),
]


def main():
    import importlib
    print("=" * 64, "\nCART deep-dive — full run (seeded, idempotent)\n" + "=" * 64)
    results = {}
    for i, (label, mod) in enumerate(STEPS, 1):
        print(f"[{i}/{len(STEPS)}] {label} ...")
        m = importlib.import_module(mod)
        results[mod] = m.run()
    v = results["sim.valuation_mc"]
    print("=" * 64)
    print(f"HEADLINE: per-share median ${v['per_share']['p50']:.0f} vs price ${v['price']}  "
          f"(P undervalued {v['p_undervalued_at_price']:.0%}); "
          f"market implies ad stream ~{v['implied_ad_ev_sales_at_price']:.1f}x sales; "
          f"multiples = {v['variance_by_group']['multiples']:.0%} of valuation variance.")
    print("Outputs: sim/out/, models/out/, geo/out/. Reports in reports/.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
