# CART (Instacart) GTV-first Deep-Dive

A bottoms-up, **probabilistic**, **self-contained** investigation of Instacart / Maplebear (CART). As-of **2026-07-12**; prices are the **2026-07-10** close.

> **Illustrative, driver-based analysis — NOT investment advice.** Everything here is either a cited primary/third-party figure or an explicitly-labeled model output.

## The governing rule: honesty over completeness
Most of what a full version of this study would want is **not public** (live per-item cross-platform prices; household 1P/3P share-of-wallet; true advertiser churn; true ad incrementality). We do **not** paper over that. Every number carries a provenance tier:

| tier | meaning |
|---|---|
| `disclosed` | SEC filings / earnings calls / press releases (CART, DASH, UBER) |
| `benchmark` | third-party estimates & academic/industry literature (cited) |
| `modeled` | computed here (Monte Carlo, logit, valuation); assumptions logged |
| `proxy` | a stand-in for an unobservable, labeled as such |
| `unavailable` | needs a paid panel/licensed feed we do not have — value left null, gap listed |

The full ledger is `data/provenance_all.json` (module outputs) + `data/research_raw.json` (90 sourced research records) + `reports/_input_gaps_inventory.md`. **No figure is invented to fill a hole.**

## Run it (one command, idempotent, seeded)
```bash
python -m pip install numpy scipy pandas       # matplotlib optional
python run_all.py            # runs WS1..WS5 in dependency order -> */out/*.json
```
All inputs are local: `data/priors.json` (refined from provenance-tagged web research; see `data/research_raw.json`), `data/cart_timeseries.json` (disclosed quarterly revenue), and the market/fundamental anchors in `priors.json["cart_anchors"]`. No external repo is required.

## Layout
```
common/    provenance.py (tagging), mc_utils.py (LHS + Saltelli-Sobol, pure numpy/scipy), config.py
data/      priors.json (authoritative, tagged), research_raw.json, cart_timeseries.json,
           cpg_voice.md, provenance_all.json
sim/       cost_mc.py (WS1), valuation_mc.py (WS5)      -> sim/out/
models/    elasticity.py (WS2), ad_decoupling.py (WS4)  -> models/out/
geo/       overlap.py (WS3)                              -> geo/out/
reports/   CASE_STUDY.md (growth-&-profitability case, ad engine as spine) +
           SYNTHESIS.md (integrated valuation read) + WS1-5 reports + gaps input
run_all.py orchestrator ; sim/growth_margin_exhibit.py (case-study exhibits)
```

## Workstreams
- **WS1 — delivered-cost Monte Carlo (CART vs DoorDash vs Uber).** Parameterized total-cost-of-basket model (LHS, 80k draws), calibrated to disclosed all-in premiums (CART ~24% < Uber ~25% < DoorDash ~34% over in-store). Prices are **modeled, not scraped**. Outputs P(CART cheapest) by segment and a Sobol attribution of the cost gap. *Finding: CART is the cheapest 3P option roughly half the time and is level with Uber; DoorDash is dearest; the gap is driven by item/shelf markup and basket size, not the visible fees.*
- **WS2 — elasticity & GTV response.** Mixed-logit demand model whose price coefficient is **drawn from literature priors** (food-at-home is inelastic, ~0.4–0.8; online buyers ~0.6× as sensitive), yielding own-price elasticity ≈ **−0.74** and the key result that CART's dominant substitute is **in-store shopping** (cross-elasticity ≈ +0.5), not DoorDash/Uber (+0.02) or Walmart-1P (+0.06). Event study on disclosed quarterly revenue shows **no shock at fee changes** (weak, confounded check).
- **WS3 — 1P vs 3P separability.** True household overlap is **unavailable**. Cross-elasticity + demographic (income/urbanicity) + a proxy DMA panel land at **neutral / partial overlap** (separability score ~0.47): income bases overlap substantially with Walmart, yet CART's modeled cross-elasticity to 1P is low — it mostly converts in-store shopping among higher-income urban households rather than fighting Walmart's 1P head-to-head.
- **WS4 — advertising economics & decoupling.** The crux question. Ad revenue = GTV-bound on-platform take + GTV-independent off-platform/new-surface (Carrot/Caper/off-platform). *Finding: ad revenue is robust if core GTV stalls (P≈0.95 higher by 2030 conditional on flat/declining GTV), because a majority (~60%) of ad **growth** is GTV-independent — but GTV growth is still the #1 driver of ad-revenue **variance**, and FY2025 ad growth decelerated to +11%. Residual risk: a structural CPC/take-rate collapse; the GTV-independent off-platform share is not disclosed.* CPG commentary corroborates rising retail-media spend but with rising ROI/incrementality scrutiny.
- **WS5 — probabilistic GTV forecast + valuation MC.** Couples WS1–4 into the SOTP (100k draws), **discounted to present value on SBC-diluted shares**. *Headline: PV per-share median **~$50 vs $48.39 — roughly fairly valued**; bear $17 / base $46 / bull $101; ads ≈ 61% of EV; **~90% of valuation variance is the multiples**, not the operating forecast. Reframed: at $48.39 the market implies the ad stream is worth ~4.3× forward sales; CART is cheap only if that ~100%-margin stream deserves > ~6.6× — the single question that decides CART.* See `reports/SYNTHESIS.md`.

## Key gaps (see `reports/_input_gaps_inventory.md` for the full list + the paid source that would resolve each)
- Household 1P/3P share-of-wallet overlap → Numerator / Circana / YipitData / Earnest / Second Measure.
- True advertiser churn/retention and true ad incrementality → advertiser panel / geo-holdout experiments.
- Live per-item cross-platform prices → licensed feed (DataWeave); WS1 is therefore modeled.
- DoorDash grocery GOV & ad revenue; Uber grocery gross bookings → not broken out.
- CART off-platform (GTV-independent) ad share → not disclosed.

See `reports/SYNTHESIS.md` for the integrated read.
