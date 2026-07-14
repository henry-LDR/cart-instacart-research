# WS2 — Consumer Price Elasticity & GTV Response (CART deep-dive)

_As of 2026-07-12. Seed 20260714, 60,000 Monte Carlo draws. This analysis is **illustrative and educational, not investment advice.**_

## 1. Question & method

**Question:** How sensitive is Instacart (CART) demand to its own delivered price, what are the closest substitutes, and what does that imply for GTV growth?

**Honest method statement:** CART's internal elasticity is **{unavailable}** — isolating it needs transaction-level data / pricing experiments we do not have. We therefore triangulate three imperfect angles:

1. A mixed-logit demand model over {CART, DASH, UBER, Walmart-1P, in-store} whose price coefficient is **drawn from published literature priors, not estimated from CART data.** Own- and cross-price elasticities are then **{modeled}** and the prior uncertainty is propagated, not hidden.
2. An interrupted-time-series ("event study") on CART's **{disclosed}** quarterly revenue around its fee changes — a **weak, confounded corroborating check only.**
3. A heavy-vs-light **{proxy}** segment blend.

Choice shares (in-store 0.80, 1P 0.10, CART 0.045, DASH 0.03, UBER 0.025) are **{proxy}**. Representative delivered prices (in-store $90.0, P1 $91.9, CART $112.6, DASH $120.9, UBER $113.4) are **{modeled}** from WS1 premium medians. The own-price prior span [-1.20, -0.35] is **{benchmark}** (grocery / last-mile delivery literature).

## 2. Key results (current model output)

**Own-price elasticity of CART demand {modeled on benchmark prior}:** mean **-0.75**, median **-0.74**, sd 0.17, 5th–95th pct **-1.05 to -0.47**. Demand is **inelastic**; the distribution only reaches unit-elastic (-1.05) in the bottom 5%. This is **derived from the literature prior, not estimated** from CART data.

**Segment-blended own elasticity {modeled/proxy}:** mean **-0.735**, median **-0.72** (heavy/convenience users assumed inelastic at 0.5×, light users elastic at 1.3×).

**Cross-price elasticity of CART demand (positive = substitute) {modeled}:**
- **In-store: mean +0.50, median +0.49 (p5–p95 +0.32 to +0.71) — the dominant substitute by roughly an order of magnitude.**
- Walmart 1P: mean +0.064, median +0.063.
- DoorDash: mean +0.025, median +0.025.
- Uber: mean +0.020, median +0.019.

**GTV price effect of a typical annual fee move {modeled}:** mean **-0.0065%** (essentially zero), median ~0, p5–p95 **-3.2% to +3.1%** — small and symmetric.

**AOV vs. orders {modeled}:** order response mean +0.003% (p5–p95 -3.8% to +3.8%); AOV response mean -0.0003% (p5–p95 -0.73% to +0.73%). A fee increase trims order count but can lift AOV via basket consolidation; the net GTV effect is small and can be positive.

**Secular GTV-growth prior {benchmark}:** mean **+8.66%/yr** (p5–p95 +4.79% to +12.35%). **Implied annual GTV growth {modeled, feeds WS5}:** mean **+8.65%**, median +8.70% (p5–p95 +3.76% to +13.45%).

**Event study {disclosed GAAP revenue, weak check}:** across 10 disclosed quarter-ends (2023-09-30 → 2026-03-31), QoQ growth is computed on **consecutive quarters only** — **8 readings**, mean QoQ **+2.76%**, sd **1.58%**, with **no visible discontinuity** around CART's fee changes ($10 minimum basket, single-service-fee migration). **Data gap:** CART's pre-IPO quarters are **{unavailable}**, so the 2023-09-30 → 2024-03-31 step (183 days) is skipped rather than treated as one quarter.

## 3. Interpretation & findings

CART grocery demand is **modestly inelastic (median own-price ≈ -0.74)**, consistent with the food-at-home literature. Practical read: within the fee ranges CART actually moves, price is a **second-order lever** — the near-zero, symmetric GTV price effect says fee tweaks neither meaningfully help nor hurt volume, because the order-count drag is largely offset by AOV consolidation. **Volume/penetration (the ~8.7% secular prior), not price, drives the GTV forecast.** The event study is directionally consistent (steady growth, no fee-shock kink) but is confounded by growth/mix, has no clean counterfactual, and now spans only 8 usable QoQ steps because of the pre-IPO gap — so it corroborates only weakly.

## 4. What drives it / sensitivity

Sensitivity here is structural and parametric (no formal Sobol decomposition in the output):
- **Own-price elasticity is a pure function of the {benchmark} prior** — its mean of -0.75 is the mean of the triangular prior (low -1.20, implied mode ≈ -0.70, high -0.35). The logit maps this to a price coefficient β via `β = ε / (p·(1-share))`; moving the literature prior moves the result one-for-one.
- **Cross-price elasticities are competitor price × share** (`ε_C,k = -β·p_k·P_k`). **In-store dominates purely because its {proxy} 0.80 in-store share dwarfs every delivery channel — this is a mechanical consequence of the share assumption (per WS2's own caveat), not a measured substitution pattern.** Halve that share and the in-store cross roughly halves; the CART↔DASH/UBER crosses are tiny only because those shares (0.03, 0.025) are tiny.
- **Implied GTV-growth variance is dominated by the {benchmark} secular prior** (sd ≈ 2.3pp); the price effect adds little, widening the growth band only modestly.

## 5. What we could not source & how we proxied

- **CART internal own-price elasticity — {unavailable}.** Proxied by literature: food-at-home ~0.59 (Andreyeva 2010, AJPH); USDA ERS 0.42–1.1 (Okrent & Alston 2012); food-away-from-home ~0.81; online buyers ~0.51–0.71× offline sensitivity (Cebollada 2019); last-mile proxy -0.4 to -0.7 (Cohen 2016, NBER w22627). Span propagated as the [-1.20, -0.35] **{benchmark}** prior.
- **Cross-price elasticity between delivery platforms (CART vs DASH/UBER/Shipt) — {unavailable}** (no citable academic estimate; needs a transaction panel). Modeled only via logit shares, hence the mechanical share-driven magnitudes above.
- **Choice shares — {proxy}.** The 0.80 in-store share is the single most load-bearing assumption for the cross-elasticity read; it is a representative grocery-channel proxy, not a CART disclosure.
- **Heavy-vs-light cohort elasticity split — {unavailable}.** Direction supported by income/subscription literature; magnitudes are {proxy} factors (heavy 0.5×, light 1.3×).
- **Orders / AOV / delivered-price quarterly — not disclosed**, so the event study cannot isolate elasticity and is treated as a weak check only.
