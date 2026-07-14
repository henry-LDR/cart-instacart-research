# WS1 — Lever A: Large-Basket Differentiation & GTV Discorrelation

*Illustrative research exercise, not investment advice. All figures are tagged {disclosed|benchmark|modeled|proxy|unavailable} per source. As of 2026-07-12.*

## 1. Question & Method

Lever A of the CART bull case claims Instacart (CART) wins structurally larger, discretionary grocery baskets that DoorDash (DASH), Uber (UBER), and 1P retailer apps (Amazon/Walmart) cannot easily contest, insulating GTV growth from 3P/1P pressure. Six sub-claims (C1–C6) are tested against `data/processed/panels.json`, built from IR-only primary sources (SEC 8-K Ex-99.1 releases / shareholder letters; `coverage_manifest.json`) — no transcripts or third-party basket data.

**IR-only downgrade:** CART has only **11** quarters of public history (Q3-2023 IPO–Q1-2026) vs. **14** for DASH/UBER (back to 2022Q4), shrinking every cross-company window; the C6 discorrelation test is further reduced to **7** overlapping quarters (a 4-quarter lag is consumed computing YoY). Methods: company-wide AOV level/trend (`src/ws1_lever_a.py`, simple `np.polyfit` slope, no HAC/significance test), a PCA common-factor residualizer (`econ.pca_common_factor`) separating shared online-grocery trend from idiosyncratic co-movement, and a descriptive pre/post event study (`econ.event_study`, no control group).

## 2. Key Results

- **C2/C3 — AOV (company-wide proxy, GMV or GOV ÷ orders):** CART median AOV **$113.00** (n=11, latest=$113.00) vs. DASH **$31.07** (n=14, latest=$33.87) — ~3.6x. Gap trend (CART − DASH): median **$80.94**, slope **−$0.63/quarter** (n=11) — stable, narrowing only marginally. UBER AOV: **{unavailable}**.
- **C5 — CART GTV YoY resilience:** 2024Q3 10.8% → 2024Q4 9.6% → 2025Q1 9.65% → 2025Q2 10.8% → 2025Q3 10.4% → 2025Q4 **14.0%** → 2026Q1 **12.8%**, trend **+0.56pp/quarter**, trajectory "accelerating."
- **C6 — discorrelation:** raw GTV-growth correlations (n=7) are all high: CART~DASH **0.942**, CART~UBER **0.764**, DASH~UBER **0.886**. PC1 explains **91%** of variance (loadings CART 0.573, DASH 0.599, UBER 0.56) — nearly all raw co-movement is one common factor. Residual (idiosyncratic) correlations: CART~DASH **0.115**, CART~UBER **−0.913**, DASH~UBER **−0.511**.
- **C6b — event study:** Kroger adds DoorDash (2025Q4): CART GTV-growth pre-mean **10.31%** (n=3) → post-mean **13.37%** (n=2), step **+3.07pp**. ALDI multi-platform (2024Q1) is out of CART's GTV-growth window — **underpowered/not tested**.

## 3. Interpretation — Verdicts (verbatim from `claims_ledger.json`)

- **C1** (>70% share of digital-first baskets >$75; ~75% of online grocery): **PARTIAL (disclosed point stat; no granular time series)** — "CART discloses large-basket leadership qualitatively; not a testable time series." Tier: disclosed/unavailable.
- **C2** (CART basket structurally larger than DASH/UBER, AOV proxy): **SUPPORTED** — the ~3.6x gap is large and persistent (n=11). Tier: proxy.
- **C3** (3P competitors concentrated in smaller/convenience orders): **PARTIAL** — "consistent with 3P skewing to small/convenience orders, but grocery-specific basket data is {unavailable}; directional only." Tier: proxy.
- **C4** (1P Amazon/Walmart delivery proprietary, not cross-platform → no direct cannibalization): **SUPPORTED (structural/qualitative)** — not a regression; based on Amazon/Walmart being proprietary, not a cross-retailer aggregator. Tier: disclosed.
- **C5** (CART GTV growth resilient/not decelerating): **SUPPORTED** — trajectory accelerating, latest 12.78% YoY, trend +0.56pp/quarter.
- **C6** (CART GTV discorrelated with 3P/1P net of common trend): **PARTIAL** — residual corr CART~DASH=0.115 (near-zero, genuinely discorrelated), but CART~UBER=**−0.913** is flagged in the ledger itself: **"PCA on 3 series / n=7 is fragile, the CART~UBER extreme value is likely a small-sample artifact, not a reliable signal — weight CART~DASH more."** The Kroger→DoorDash event study shows a non-negative (+3.1pp) step, i.e. no visible cannibalization, over a short post-window. Net: **"supportive but not decisive."** Tier: modeled.

**Bottom line:** C2 (basket size) is the strongest leg — a large, stable, disclosed-input AOV gap. C6 (discorrelation) is directionally supportive on the more-trustworthy CART~DASH pair, but should NOT be read as "CART and UBER move in opposite directions" — that figure is a small-sample PCA artifact. C1/C3 remain qualitative/directional; C4 is structural, not data-tested.

## 4. Statistical Caveats

- **Small n:** CART's history caps most tests at n=7–11 quarters. C6's PCA/residual-correlation test uses only **7** overlapping quarters across 3 series — effectively ~4 degrees of freedom after estimating a common factor — so the −0.913 CART~UBER figure has a wide, unreported confidence interval and could flip sign with one added/removed quarter.
- **No significance testing on trends:** the AOV-gap slope (−$0.63/q) and GTV YoY slope (+0.56pp/q) are simple `np.polyfit` point estimates, no SEs/p-values/HAC — unlike the HAC-OLS used elsewhere (e.g., WS2/C7). Treat directions as suggestive, not confirmed.
- **No stationarity testing:** `ws1_lever_a.py` never runs `econ.stationarity()` (ADF/KPSS) on any WS1 series; growth-rate stationarity is assumed, not verified.
- **Event study is descriptive, not causal:** `econ.event_study()` is an unweighted pre/post mean diff with **no control group** (n_pre=3, n_post=2) — cannot isolate the Kroger effect from concurrent macro/seasonal shifts; ALDI is untested entirely.
- **Multiple comparisons:** six claims are read off a small, overlapping set of series with no correction; the "3 SUPPORTED / 2 PARTIAL / 1 structural" scorecard is an honest read of noisy evidence, not a hypothesis-tested batting average.

## 5. What We Could Not Source & How Proxied

- **C1's granular time series** (share of baskets >$75, share of large-basket online grocery) is {unavailable}; only a qualitative IR disclosure exists, hence PARTIAL not SUPPORTED.
- **Grocery-specific AOV for DASH/UBER** is {unavailable} — both report blended, company-wide GOV/GMV and orders across all verticals. Proxied with **company-wide AOV** (GMV or GOV ÷ orders; UBER via Delivery-GB ÷ trips where present), flagged in `C2_C3_aov_company_wide_proxy.caveat` — the true grocery-only gap could differ from ~3.6x. UBER AOV itself could not be computed and is omitted from `aov_levels`.
- **ALDI multi-platform event (2024Q1)** predates CART's usable GTV-growth window (starts 2024Q3) — marked underpowered/not tested rather than forced.
- **C4** could not be tested quantitatively (no cross-listing/cannibalization data to regress); carried as a structural/qualitative argument, not a statistical result.
