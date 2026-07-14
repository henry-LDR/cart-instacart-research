# WS3 — 1P vs 3P: Separable or Directly Competitive Consumer Bases?

*As-of 2026-07-12 · seed 20260715 · sources: `geo/out/overlap.json`, `geo/overlap.py`, `reports/_input_overlap_altdata.md`*

> **Illustrative case-study exercise, not investment advice.** Figures are model outputs and proxies, kept visibly separate by tier: {disclosed} / {benchmark} / {modeled} / {proxy} / {unavailable}. No metric below is a GAAP or non-GAAP financial figure, so that distinction does not bind here.

## 1. Question & method

Does Instacart (CART, a 3P convenience layer) compete for the *same households* as first-party (1P) grocery — chiefly Walmart, plus Amazon/Prime — or serve a partly separable base? The honest constraint stated up front: **true household 1P/3P share-of-wallet overlap is {unavailable}** without a paid receipt/card panel (Numerator OmniPanel, Circana/NIQ Homescan, Consumer Edge / Bloomberg Second Measure, Earnest, YipitData). We therefore triangulate three proxies (`geo/overlap.py`):

1. **Cross-price elasticity** of CART demand vs 1P (Walmart) and vs in-store, carried over from the WS2 logit — the direct competitive test. *{modeled}*
2. **Demographic separation** — Bhattacharyya overlap of proxy income distributions and urbanicity skews for CART / Walmart / Prime. *{proxy}*
3. **Geospatial correlation** — a **modeled DMA panel** where CART penetration rises with income/urbanicity and Walmart store density rises with rural/lower-income. This is a **proxy panel, not a real spatial regression** on real penetration data (which is {unavailable}). *{modeled}*

## 2. Key results (current JSON values, tagged)

| Metric | Value | Tier |
|---|---|---|
| Cross-elasticity, CART demand vs **1P (Walmart)** price | **0.063** | {modeled} (WS2 logit) |
| Cross-elasticity, CART demand vs **in-store** price | **0.495** | {modeled} (WS2 logit) |
| Income overlap CART–Walmart (Bhattacharyya; lower = more separable) | **0.875** | {proxy} |
| Income overlap CART–Prime | **0.989** | {proxy} |
| Urbanicity (0 rural…1 urban): CART / WMT / PRIME | **0.66 / 0.42 / 0.58** | {proxy} |
| Geo corr: CART penetration vs Walmart density | **−0.398** | {modeled} |
| Composite **separability score** (0–1, higher = more separable) | **0.466** | {modeled} |
| **True household share-of-wallet overlap** | **null** | **{unavailable}** |
| GTV share-adjustment to annual growth (n=40,000): mean **−0.04%**, median **−0.04%**, sd **1.51%**; p5 **−2.51%** / p95 **+2.45%** (centered at neutral) | | {modeled} (MC) |

**Verdict (from JSON): "NEUTRAL / partial overlap," score 0.47.**

## 3. Interpretation

Two dimensions must be separated. On **co-usage**, the bases clearly overlap: survey usage is Amazon Prime 57% / Walmart 40% / Instacart 32% {benchmark}, online-grocery households transact with ~3 distinct online retailers on average {benchmark}, and >90% of grocery shoppers are omnichannel {benchmark} — so CART rarely owns an exclusive customer. The **income bases overlap heavily**: 0.875 vs Walmart and a near-total **0.989 vs Prime {proxy}**, meaning the more contested affluent-household boundary is with Amazon/Prime, not Walmart.

On **substitution**, the cross-elasticity vs 1P is low (0.063 {modeled}) versus 0.495 {modeled} in-store — CART demand responds to the convenience-vs-DIY decision far more than to Walmart's 1P prices. The reconciliation: **same households, different occasions** — CART converts in-store trips to delivery rather than winning primary baskets from Walmart's price-led, income-neutral machine (55.2% penetration even sub-$25k HH {benchmark}). The composite of **0.466 {modeled}** sits inside the neutral band, so the honest read is **NEUTRAL / partial overlap** — *not* "leans separable" and not disjoint. The GTV share-adjustment fed to WS5 is **centered at neutral** (sep=0.5 → 0): more 1P overlap (sep<0.5) → negative GTV share pressure, more separable → positive. At the current 0.466 it is mildly negative (median **−0.04%/yr**, p5/p95 −2.51%/+2.45% {modeled}) — the higher post-Bhattacharyya-fix income overlap (0.875) pushes toward mild share pressure, offset by the low behavioral cross-elasticity, netting to ≈0.

## 4. What drives it / sensitivity

The score is a simple mean of three terms, and its neutrality is fragile:

- **The cross-elasticity term is the dominant separability pull, but the in-store-dominant split is mechanically driven by WS2's assumed 0.80 in-store share {proxy}.** Per WS2's own caveat, the 0.063-vs-0.495 gap is largely an artifact of that input; a lower assumed in-store share would raise the effective 1P cross-elasticity and push the composite toward "competitive." Treat this term as input-driven, not observed.
- **The income-overlap term pulls the other way:** 0.875 {proxy} contributes only ~0.125 to separability — the main brake on the score.
- **The geo term (−0.398 {modeled})** contributes a moderate separable pull but comes from a synthetic panel with idiosyncratic noise; directional only.

Because the composite sits right at the neutral boundary, any tightening of the in-store-share proxy or the income skews could flip the label. WS5 should treat overlap as a **low-magnitude, high-uncertainty** swing factor (sd 1.51% {modeled}), not a directional call.

## 5. What we could not source & how we proxied

- **Household share-of-wallet / cross-shopping / switching — {unavailable}.** The load-bearing gap; requires Numerator, Circana/NIQ Homescan, or Second Measure/Earnest/YipitData panels, plus Similarweb/Comscore for de-duplicated cross-app audience.
- **Cross-price elasticities used here are {modeled}** logit outputs, not measured, and rest on the 0.80 in-store-share {proxy} (see §4).
- **Retailer-level income/urbanicity for CART — not disclosed.** Income means/SDs and urbanicity are **{proxy}** stand-ins from demographic commentary (CART HHI >$100k, affluent-urban); the Coresight "Who Shops Where" CART cut is paywalled / {unavailable}.
- **Geo panel — {modeled}, not real.** The −0.398 correlation is a synthetic 210-DMA construction, explicitly *not* a spatial regression on real penetration data. Illustrative direction only.
