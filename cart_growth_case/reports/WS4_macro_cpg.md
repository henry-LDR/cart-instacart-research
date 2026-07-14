# WS4 — Lever B(1): Macro-Adjusted CPG Ad Demand (Claim C8)

*Illustrative research build, not investment advice. Figures tagged {disclosed|benchmark|modeled|proxy|unavailable}.*

**Audit correction notice:** an internal review found that growth calculations across the codebase used pandas `.shift(N)`, which shifts by row **position**, not by index **label** distance — so any series with an internal data gap (routine under IR-only extraction) could silently compute "YoY" against the wrong prior period. This is fixed (`econ.py` now reindexes every series to a contiguous period range before differencing, so a gap correctly yields `NaN`/undefined instead of a mislabeled comparison), and this workstream was re-run. The figures below are the corrected, current numbers from `data/processed/ws4_results.json`; nothing here is an upgrade or downgrade of the C8 verdict, only a correction of specific quoted figures (see §2, §3).

## 1. Question & Method

Claim **C8** (Lever B, CART's retail-media/ads thesis) asks whether CPG advertisers' underlying ad demand is **positive/rising**, with recent softness explained away as a **macro drag masking real strength**.

**IR-only downgrade (stated in code/JSON):** the ideal test — NLP-scored forward-guidance language from CPG earnings-call transcripts — is **not feasible** under an IR-only build. The substitute is the best available **{disclosed}** structured signal: annual `AdvertisingExpense`/`MarketingAndAdvertisingExpense` from 10-K XBRL filings (SEC EDGAR) for 12 CPGs (PG, MDLZ, PEP, KO, GIS, KHC, CL, KMB, CLX, CHD, CAG, KVUE), 2013–2025 (n=13 years). This is a realized-spend proxy, not advertiser intent, and caps C8 at PARTIAL on data-availability grounds alone before any result is even computed.

**Frequency/comparability caveat:** ad expense is annual, fiscal-year-ends differ (PG/GIS/CAG/CLX non-calendar); each firm's FY-over-FY growth is keyed to FY end-year, then aggregated by median.

**Macro adjustment {modeled}:** median CPG basket ad-growth is regressed (HAC/Newey-West SEs, maxlags=1, standardized coefs) on **{benchmark}** FRED series — consumer sentiment (UMCSENT), real PCE growth (PCEC96), commodity-cost growth (cocoa/coffee/sugar) — plus an alternate single-factor macro-PC1 spec as a robustness check. The OLS residual = "macro-adjusted ad demand," used to test whether C8's recent trajectory is positive/rising.

## 2. Key Results (`ws4_results.json`, post-audit)

**Audit-fix illustration — KHC:** KHC's 10-K ad-expense series has a real gap at FY2015 (not disclosed that year under the tracked tags). The old row-position `.shift(1)` bug compared FY2016 ($708M) to FY2014 ($241M) — a 2-year gap mislabeled as one year — producing a spurious **+193.8%** KHC growth print that fed into the 2016 basket median. The fix reindexes to a contiguous annual range first, so FY2016 KHC growth is now correctly `NaN` (undefined, gap-adjacent) and excluded from that year's median. **Only the 2016 basket-median print changes**; the 2023–2025 window driving the C8 verdict is unaffected.

**Basket ad-growth median and ad-to-sales ratio, by year {disclosed/modeled}:**

| Year | Basket ad-growth (median) | Ad-to-sales ratio (median) |
|---|---|---|
| 2013 | +4.4% | 4.9% |
| 2014 | −3.7% | 4.5% |
| 2015 | −3.0% | 5.2% |
| 2016 | **0.0%** *(corrected — see KHC note above)* | 9.4% |
| 2017 | −2.6% | 4.8% |
| 2018 | 0.0% | 4.5% |
| 2019 | +6.5% | 7.3% |
| 2020 | +10.3% | 7.1% |
| 2021 | +11.8% | 7.9% |
| 2022 | −3.7% | 9.3% |
| 2023 | +18.0% | 9.8% |
| 2024 | +5.8% | 10.8% |
| 2025 | −3.0% | 10.8% |

Ad-to-sales intensity roughly doubled from ~5% (2013–2018) to ~10–11% (2023–2025) even as raw growth decelerated sharply from 2023's +18.0% to 2025's −3.0%.

- **Parsimonious macro spec {modeled}:** n=13, df_resid=9, **R²=0.107** (adj. R²=**−0.191**). No coefficient significant: sentiment β=−0.015 (p=0.96), real PCE growth β=−0.060 (p=0.77), commodity-cost growth β=+0.329 (p=0.15); all 95% CIs span zero.
- **Macro-PC1 spec {modeled}:** n=13, df_resid=11, **R²=0.036**, PC1 β=+0.189 (p=0.35) — weaker still. `macro_fit_weak: true`.
- **Macro-adjusted residual, recent {modeled}:** 2023=**+13.7%**, 2024=**−2.3%**, 2025=**−7.0%** (`latest_year_residual`).
- **Residual direction 2023→2025 {modeled}:** **−20.6%** (falling, not rising).
- **2023–2025 mean residual {modeled}:** **+1.5%**.
- **Full-series residual trend {modeled}:** +0.28 pts/yr.

## 3. Interpretation — Verdict on C8

Per the claims ledger, verbatim: **C8 verdict = "REFUTED/UNTESTABLE."**

Exact ledger text: *"does NOT support C8 (leans REFUTED/UNTESTABLE): the latest (2025) macro-adjusted CPG ad demand is -7.0% — spend fell MORE than macro explains — and the residual DIRECTION 2023->2025 is -20.6% (falling). Note the 2023-2025 MEAN residual is +1.5% (mildly positive) — but that average is carried entirely by a strong, now-stale 2023 print, and every year since has been negative and falling; the trend, not the 3-point average, is the relevant test of 'strength emerging now.' The 'macro masks underlying strength' claim is not supported by the structured annual signal. Caveat: the macro model is weak (R2=0.11, no significant control, n=13), so it has little power to strip macro out; the forward-guidance/intent signal that could better test C8 needs transcripts (UNAVAILABLE under IR-only). Net: C8 largely UNTESTABLE from structured data, and what data exists leans against the claim."* (provenance_tier: modeled/benchmark)

**Reconciling −7.0% vs. +1.5%, explicitly:** these are not in conflict — they answer different questions. The **+1.5% mean** averages three residuals (+13.7%, −2.3%, −7.0%); it is positive only because 2023's print was unusually strong, and that print is now two years stale. The **−7.0% latest value**, and the **−20.6% direction** from 2023 to 2025, describe the current trajectory: every year since 2023 has been negative and getting more negative. Since C8's actual claim is that underlying strength is *emerging now* (masked by a transient macro drag), the trend is the relevant test, not the 3-point average — and the trend is down. Plainly: this is a **negative finding for Lever B**. 2025 spend fell more than the (weak) macro model predicts, undercutting the "macro masks underlying strength" sub-claim. The code's a-priori note caps C8 at PARTIAL on data-availability grounds alone; the *computed* result landed worse — REFUTED/UNTESTABLE — because the residual evidence itself leans against the claim, not merely because data was missing.

## 4. Statistical Caveats

- **Small n:** 13 annual obs, df_resid=9–11 — low power; wide SEs (e.g. sentiment CI [−0.60, +0.57]).
- **Weak/negative-adjusted fit:** parsimonious R²=0.107, adj. R²=**−0.19**; PC1 spec R²=0.036, weaker still (`macro_fit_weak: true`).
- **No significant coefficients:** all macro coefs p>0.14 (HAC, maxlags=1); none reliably drives CPG ad growth in-sample.
- **Two specs, both weak:** a robustness check (3-variable vs. single-factor PC1), both underpowered — reinforces rather than undermines "macro fit is weak."
- **Annual + FY-end heterogeneity:** non-calendar fiscal years (PG/GIS/CAG/CLX) mean "2025" growth is an approximation across overlapping-not-identical 12-month windows.
- **Gap-safe by construction, post-audit:** KHC's FY2015 gap (and any other basket gap) now correctly drops to `NaN` rather than silently comparing non-adjacent years — see §2. No other basket company had a gap large enough to change a reported median in this series.
- **Multiple-comparisons context:** C8 is 1 of 10 claims (C1–C10) tested case-wide; no study-wide correction applied, so p-values here are descriptive, not confirmatory.

## 5. What Could Not Be Sourced / How Proxied

- **Advertiser forward-guidance/intent language** (NLP-scored transcript sentiment on ad-budget plans) is **{unavailable}** under IR-only scope.
- **Substitute used {disclosed→modeled}:** structured annual 10-K `AdvertisingExpense`/`MarketingAndAdvertisingExpense` for 12 CPGs, converted to gap-safe YoY growth, residualized against **{benchmark}** FRED macro series — a backward-looking realized-spend proxy, not forward-looking intent.
- **Quarterly CPG ad-spend** is not disclosed at that frequency by most names, forcing the annual approximation above.

**Net for the case:** an honest negative data point for Lever B. It does not by itself refute Lever B in total (C9's comp-panel ad/GMV-decoupling evidence remains separately SUPPORTED), but the specific "macro masks CPG ad-demand strength" mechanism is not supported by the best available IR-only signal, and what data exists points the other way.
