# WS1 — Delivered Cost of a Grocery Basket: CART vs DoorDash vs Uber Eats vs Walmart 1P

*As of 2026-07-12. Seed 20260712; 80,000 Monte Carlo draws. Inputs: `sim/cost_mc.py` → `sim/out/cost_mc.json`. This analysis is **illustrative only and is not investment advice.***

## 1. Question & method

**Question:** For a typical U.S. grocery basket, how much more does a shopper pay all-in (item markup + delivery + service + small-order fee + surge, net of promos) on Instacart versus DoorDash, Uber Eats, and Walmart 1P — and how often is Instacart the cheapest?

**Method & honesty.** Live cross-platform per-item prices have no clean public API and raise ToS/geo issues, so **prices here are `{modeled}`, not observed.** Each cost component is drawn from a triangular prior and totalled across 80,000 draws; the output is a distribution, not a measurement. Provenance is kept visibly separate:
- Item-markup and service-fee ranges — **`{benchmark}`**, calibrated to third-party fee studies and published fee pages. The FinanceBuzz all-in premiums used as calibration anchors (CART ~24% < UBER ~25% < DASH ~34%) are **`{benchmark}` third-party estimates, NOT `{disclosed}`.**
- Walmart 1P ~0% item markup — **`{benchmark}`** (JSON provenance tier), anchored to Walmart's stated policy that store-fulfilled items are priced the same online as in-store.
- Platform availability (retailer coverage) — **`{proxy}`**: CART 0.95, DASH 0.85, UBER 0.80, WMT1P 0.90.
- Member/non-member premium split, real substitution behavior, live surge multiplier — **`{unavailable}`** (needs a paid transaction panel). No company GAAP/non-GAAP financials appear in this workstream.

## 2. Key results (all delivered-cost figures `{modeled}`; priors `{benchmark}`/`{proxy}`)

**Premium over in-store — median (p5–p95); mean:**
- CART: **+25.1%** (14.7%–58.4%); mean +30.2%
- DASH: **+34.3%** (20.1%–53.2%); mean +35.1%
- UBER: **+26.0%** (12.6%–52.4%); mean +28.0%
- WMT1P: **+2.1%** (−5.7%–54.3%); mean +12.6% (fee-only; wide right tail from sub-$35 baskets)

The modeled CART median (25.1%) lands on the `{benchmark}` FinanceBuzz non-member anchor (~24%) and preserves the CART < UBER < DASH ordering — a calibration check, not an independent observation.

**P(CART cheapest vs DASH/UBER), both-available draws: ~51.2%** overall `{modeled}`. By segment (archetype × membership): mid|member **83.9%**, weekly_haul|member 74.3%, weekly_haul|nonmember 57.6%, mid|nonmember 55.2%, small_topup|member 32.5%, small_topup|nonmember **23.9%**.

**Pairwise delivered-cost difference (USD; positive = CART dearer)** `{modeled}`:
- CART − DASH: median **−$6.92** (mean −$8.78; p5 −$29.99, p95 +$4.59) → CART reliably cheaper than DoorDash.
- CART − UBER: median **+$0.003** (mean −$0.44; p5 −$11.74, p95 +$8.82) → **level with Uber Eats.**

## 3. Interpretation

CART is the cheapest third-party option **just over half the time (~51%)** — it is **level with Uber Eats** (median gap ~$0) while **DoorDash is the dearest** rival (CART ~$6.92/order cheaper at the median). The "cheapest" claim is therefore conditional, not general. Membership and basket size decide it: on mid and weekly-haul baskets held by Instacart+ members, CART wins 74–84% of the time (percentage fees scale with basket, and membership waives delivery); on small top-ups it *loses* most of the time (24–33%), because CART's $35 free-delivery/small-order gate bites where DoorDash/Uber's ~$12 thresholds do not. Walmart 1P is structurally cheapest (+2.1% median) on a different axis — ~0% shelf markup rather than the 3P markup model.

## 4. What drives the gap (Sobol on the CART-vs-competitor differential)

| Component | S1 | ST |
|---|---|---|
| subtotal (basket size) | 0.271 | 0.312 |
| comp markup | 0.143 | 0.159 |
| comp delivery | 0.121 | 0.121 |
| CART member | 0.119 | 0.158 |
| comp service% | 0.110 | 0.122 |
| CART markup | 0.081 | 0.090 |
| CART delivery | 0.040 | 0.079 |
| CART service% | 0.035 | 0.040 |

**Basket size (subtotal) and the competitor's shelf markup dominate the gap** (S1 0.271 and 0.143; the two largest indices). CART's cost edge is driven mainly by *rivals'* markup and fees plus the shopper's membership/basket — not by CART's own fee schedule, whose components each score S1 ≤ 0.081. Subtotal is a scaling variable rather than a lever; the actionable driver is competitor shelf markup.

## 5. What we could not source & how we proxied

- **Live per-item prices — `{unavailable}`.** The entire premium distribution is `{modeled}` from `{benchmark}` fee ranges; treat levels as calibrated estimates, not measurements.
- **Member vs non-member premium split — `{unavailable}`.** FinanceBuzz measured non-members; member cost is reconstructed via a modeled membership penetration (CART 0.45, `{benchmark}`) plus delivery-waiver logic. Needs a transaction panel (YipitData/Numerator).
- **Platform availability — `{proxy}`.** Retailer-coverage weights set how often each rival even appears in a comparison, and thus move P(cheapest).
- **Surge multiplier — weak `{proxy}`.** Modeled as a triangular peak multiplier, not observed.
- **Grocery-specific 3P shelf markup — `{benchmark}` extrapolation.** Inferred from the FinanceBuzz basket; a controlled per-platform grocery study would require paid mystery-shopping.

---
*Every figure is drawn from `sim/out/cost_mc.json`; none were re-estimated for this report.*
