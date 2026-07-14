# Topline & Bottom-Line Effect of the Tested Two-Lever Thesis

*Illustrative research exercise, not investment advice. As of 2026-07-12. Every figure tagged `{disclosed|modeled}`. Source: `data/processed/financial_model.json`, `src/financial_model.py`.*

## 1. Question

Given what was actually tested (claims_ledger.json, C1–C10), what is the **dollar** topline (revenue) and bottom-line (profit) effect — and how much of the difference between a conservative and an optimistic outcome is attributable to each lever?

## 2. Base (TTM 2025Q2–2026Q1, all `{disclosed}`)

| | Value |
|---|--:|
| GTV | $38,391M |
| Total revenue | $3,866M |
| — Ad revenue (2.88% of GTV) | $1,104M |
| — Transaction revenue (7.19% of GTV) | $2,762M |
| **Adjusted EBITDA (non-GAAP, company-defined)** | **$1,143M (29.6% margin)** |
| GAAP operating income *(cross-check)* | $570M (14.7% margin) |
| GAAP net income *(cross-check)* | $485M (12.5% margin) |

Adjusted EBITDA is built from four independently-cited disclosures (Q1'25 $244M, Q4'25 $303M, FY2025 $1,087M, Q1'26 $300M — each sourced to a specific SEC-hosted shareholder letter/press release), summed as FY2025 − Q1'25 + Q1'26. GAAP figures are pulled directly from XBRL and shown as a cross-check; the large gap to adjusted EBITDA is materially SBC (Instacart is heavily RSU-compensated), consistent with prior findings in this build.

## 3. Margin calibration — tested first, then modeled

Before assuming any margin structure, I ran the direct empirical test: regress CART's own quarterly GAAP operating margin on its ad-revenue mix (n=10, excluding 2023Q3's disclosed one-time IPO-related RSU/SBC vesting charge, which prints a −321% operating margin and is a known one-off, not a structural data point).

**Result: statistically null.** R² = 0.05, p = 0.52, slope −0.85pp per point of ad-mix (wrong-signed, not significant). This is not a failure of method — it's the expected consequence of **C7 (REFUTED)**: CART's ad take-rate has barely moved in six quarters, so there isn't enough ad-mix variation in the data to identify a margin slope from in the first place.

So the segment-margin split used below is a **calibrated structural assumption**, not an econometric estimate — clearly flagged `{modeled}`. Ads are assumed near-100%-incremental margin (central case 90%, range 85–95%), and the transaction-segment margin is solved as the residual that ties combined EBITDA to the disclosed TTM figure: **implied transaction-segment EBITDA margin ≈ 5.4%** (central case). This is directionally consistent with a thin-margin logistics/marketplace business layered under a high-margin ad network — the same structural story used throughout this case study, now tied to fresher TTM data.

## 4. Scenario paths — anchored to what was tested, not to the original bull case

| Driver | Floor | Base | Bull | Anchor |
|---|---|---|---|---|
| GTV growth (2026→2030) | 9.0%→5.5% | 11.0%→8.5% | 13.0%→11.0% | **C5 SUPPORTED** (GTV accelerating, latest +12.8% YoY) — Base/Bull assume continued resilience with a realistic fade, not indefinite acceleration; Floor is a conservative deceleration, not a "bear" case built on a refuted claim. |
| Ad take-rate by 2030 | flat at 2.88% (TTM level) | 3.50% | 4.80% | **C7 REFUTED** on CART's own data (flat 2.7–3.1% for 6 quarters) → Floor holds it flat, the empirically-supported case. **C9 SUPPORTED** in comps (ad/GMV decoupling beta=0.48<1, real elsewhere) → Bull assumes the comp-proven mechanism finally shows up on CART's own books, reaching management's disclosed 4–5% long-term target; Base is a partial realization. |
| Transaction take-rate | 7.19% flat, all scenarios | | | No tested claim of change; stable historical range. |

## 5. Result

| Year | **Floor** Rev / Adj EBITDA (margin) | **Base** Rev / Adj EBITDA (margin) | **Bull** Rev / Adj EBITDA (margin) |
|---|---|---|---|
| 2026E | $4,214M / $1,247M (29.6%) | $4,344M / $1,318M (30.3%) | $4,535M / $1,443M (31.8%) |
| 2028E | $4,824M / $1,428M (29.6%) | $5,360M / $1,702M (31.8%) | $6,134M / $2,196M (35.8%) |
| **2030E** | **$5,395M / $1,597M (29.6%)** | **$6,489M / $2,148M (33.1%)** | **$8,111M / $3,186M (39.3%)** |

**5-yr revenue CAGR:** Floor 6.9%, Base 10.9%, Bull 15.9%. **5-yr EBITDA CAGR:** Floor 6.9% (margin flat — pure volume, no mix effect), Base 13.4% (margin expands +3.5pp), Bull 22.8% (margin expands +9.7pp).

Note the mechanical fingerprint of the ad_rev = take_rate × GTV identity, applied throughout this build: in the **Floor** scenario, EBITDA grows in exact lockstep with revenue (both 6.9% CAGR, margin pinned at 29.6%) because take-rate is held flat — there is no mix effect, only volume. In **Base** and **Bull**, EBITDA growth *outpaces* revenue growth specifically because rising ad mix drags the near-100%-margin ad segment's weight higher — margin expansion is a direct, mechanical readout of whether Lever B (the refuted-so-far claim) materializes.

## 6. The decomposition — why the unproven lever matters more than the proven one

Isolating each lever's dollar contribution to the 2030 Bull-vs-Floor Adjusted EBITDA gap:

| | 2030 Adj. EBITDA | Contribution to the gap |
|---|--:|--:|
| Floor | $1,597M | — |
| + Lever A (GTV/volume, holding take-rate at Floor) | $2,017M | **$420M (26%)** |
| + Lever B (take-rate/mix, on top of Bull GTV) | $3,186M | **$1,169M (74%)** |
| **Bull (both levers)** | **$3,186M** | **$1,589M total gap** |

**Lever B — the one claim that was directly REFUTED on CART's own data (C7) — drives nearly three-quarters of the upside case's bottom-line delta**, versus roughly a quarter for Lever A (GTV resilience, the claim that tested SUPPORTED). This is not a contradiction; it's the mechanical consequence of margin structure: ad revenue is worth ~17x as much EBITDA per dollar as transaction revenue (90% vs 5.4% margin) in this calibration, so a given percentage-point of take-rate expansion is disproportionately powerful next to an equivalent percentage-point of GTV growth.

**The honest read:** the tested, proven lever (GTV) is worth real money and should anchor any base case. But the single most important variable for CART's long-run profitability is precisely the one the data says has **not yet happened** — take-rate expansion. The comp panel (C9) proves the mechanism is real somewhere in this business category; whether it shows up on CART's own income statement is the open, falsifiable question this entire build was built to not paper over.

## 7. What could not be sourced / how proxied

- **Segment-level margins are not disclosed** by Instacart (single reportable segment) — the 90%/5.4% split is `{modeled}`, calibrated to tie to disclosed consolidated EBITDA, not independently verifiable from filings.
- **The direct empirical alternative was tested and found underpowered** (see §3) — reported honestly rather than silently skipped in favor of the calibrated assumption.
- **Scenario growth/take-rate paths beyond the TTM print are `{modeled}` extrapolations**, anchored to the claims ledger's tested verdicts but not themselves statistically fit — a judgment call, stated as such.

See `reports/claims_ledger.md` for the full claim-by-claim verdicts this model is built on, and `reports/pitch.md` for the qualitative synthesis.
