# WS5 — Probabilistic GTV Forecast & Valuation (CART)

*Illustrative analysis for the DESCO case; **not investment advice**. As-of 2026-07-12. All figures are quoted from `sim/out/valuation_mc.json` (100,000 Latin-hypercube draws, seed 20260717) or a cited record, and tagged by provenance tier: {disclosed} / {benchmark} / {modeled} / {proxy} / {unavailable}. Streams are GAAP revenue; this is a revenue-multiple SOTP {modeled} — it does **not** use non-GAAP earnings/adj. EBITDA as the valuation basis.*

## 1. Question & method
Is CART, at **$48.39** {disclosed, market}, under- or over-valued, and what actually decides the answer? Method: a sum-of-the-parts (SOTP) Monte Carlo coupling the workstreams — WS2/WS3 GTV growth → transaction revenue (GTV × take) and advertising revenue (GTV-bound on-platform take + a GTV-independent off-platform base). Each FY2027 stream is capitalized on an EV/Sales multiple, netted to net cash, **discounted to present value (PV) at the cost of equity**, and divided by **SBC-diluted** shares. The non-ad "other" (~8% of advertising & other) is valued at the transaction multiple; the ad component at the ad multiple. GTV drives both transaction and on-platform ad from the *same* draw so they stay coherent.

Inputs: GTV $37,224M {disclosed}; transaction take 7.2% {disclosed}; advertising & other revenue **$1,065M {disclosed — bundles a small non-ad "other"}**; off-platform ad base $97.2M {modeled} (ad_rev − GTV×on-take); GTV-growth prior mean 8.9% / sd 3.3% {modeled — WS2 elasticity + WS3 share adjustment}. Multiples are {benchmark} triangulars: **ad EV/Sales 2.0 / 6.0 / 12.0x** (comp-anchored: Criteo ~1–2x, DoorDash/Uber ~4–5x, DoubleVerify ~6x, Trade Desk ~15–20x); txn EV/Sales 0.6 / 1.5 / 3.0x; cost of equity 9.0 / 10.5 / 12.5%; SBC dilution 1.0 / 2.0 / 3.5% p.a. Anchors — net cash $690M, shares 235.03M — are {disclosed}.

## 2. Key results (FY2027 valuation year; all {modeled} unless tagged)
- **Headline — PV + diluted per-share value:** median **$49.49**, mean $50.14, sd $11.2; p5 $32.83, p95 $69.39. (The undiscounted FY2027-forward figure, median $60.63, is *not* the headline.)
- **Upside vs $48.39 {disclosed price}:** median **+2.7%** (p5 −31.8%, p95 +44.0%).
- **P(undervalued) = 53.9%** — **conditional on the priors, chiefly the ad EV/Sales prior** (mode 6.0x, support 2–12x); read alongside the break-even multiple and bridge, not as unconditional (per `p_undervalued_caveat`).
- FY2027 medians: GTV $44,130M; transaction revenue $3,162M; advertising revenue $1,441M.
- EV median $14,249M = ads $8,626M + txn $5,433M; **ads = 61.3% of EV** (median).
- **Market-implied ad EV/Sales at $48.39 = 4.31x**; **break-even ad EV/Sales (PV) = 6.62x**.

## 3. Interpretation & findings
On a like-for-like PV + diluted basis CART is **roughly fairly valued** — median intrinsic ≈ $50 against a $48.39 tape, upside a coin-flip. Scenario bridge (PV/share {modeled}): **bear $17.13 (−64.6%) / base $45.42 (−6.1%) / bull $101.26 (+109.3%)** — a wide, right-skewed cone whose base sits just below price. The debate is entirely about the right tail.

The reframe that matters: at $48.39 the market implies the advertising stream is worth only **~4.3x** forward sales; on our PV+diluted basis CART is cheap only if that stream deserves **> ~6.6x**. Given comps span ~1–2x (Criteo) to 15–20x (Trade Desk), 4.3x is defensible-to-cheap but not obviously mispriced. The ad multiple is the single question that decides CART. Caveat: FY2025 advertising grew only **+11% {disclosed}**, decelerating from 20%+ — WS4 flags this stress-tests the assumed on-platform take ramp toward 3.4% by 2030, biasing outcomes toward the bear/base region.

## 4. What drives it / sensitivity
Ad-multiple sensitivity (PV/share, txn held at mode) {modeled}:

| Ad EV/Sales | 2x | 3x | 4x | 6x | 8x | 10x | 12x |
|---|---|---|---|---|---|---|---|
| PV/share | $27.78 | $32.24 | $36.70 | $45.62 | $54.54 | $63.47 | $72.39 |

The $48.39 price sits between the 6x and 8x rows on this PV basis. Sobol total-effect indices (ST): **ad EV/Sales 0.672**, txn EV/Sales 0.234, GTV growth 0.049, ad on-take-2030 0.047, all others <0.01. Grouped, per-share variance is **multiples 89.5%**, GTV 4.8%, ad-monetization 4.8%, transaction take 0.2%, discount-and-dilution 0.7%. So **~90% of valuation variance is the multiples** — the GTV-growth, take-rate, cost-of-equity and dilution debates barely move the answer; the ad EV/Sales assumption dominates, which is precisely why P(undervalued) must be read as conditional on that prior.

## 5. What we could not source & how we proxied
- **GTV-independent ad-revenue share {unavailable}** — not broken out by CART; off-platform base $97.2M {modeled} backed out as ad_rev − GTV×on-take. The $1,065M advertising & other is {disclosed} but **bundles a small non-ad "other,"** carved at ~8% and valued at the transaction multiple.
- **Ad & txn EV/Sales {benchmark}** — no disclosed multiple; deliberately wide comp-anchored triangulars. Sobol confirms this is intentionally the dominant uncertainty.
- **GTV growth {modeled}** — from WS2 elasticity + WS3 overlap, inheriting WS2's assumed ~0.80 in-store share {proxy}; pre-IPO GTV quarters are {unavailable}, so the path is a smoothed CAGR.
- **GAAP note:** revenue is GAAP; we do **not** add back SBC — we dilute shares and discount to PV. A **double-count guard** (in the JSON) confirms this is *not* stacked conservatism: at the mode 6× multiple, forward-sales×multiple discounted+diluted (**$45.42**) ≈ a naive spot-multiple-on-*current*-sales valuation (**$45.60**) — ratio 0.996 — because ad/txn forward growth offsets the discount + dilution. The multiple is treated as an **FY-exit multiple** proxied by today's comps, so discounting the forward EV is the single, correct time adjustment (if anything, using today's comp multiple as the 2027 exit is mildly *generous*, not conservative).
