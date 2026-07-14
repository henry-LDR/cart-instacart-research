# WS2 — Lever B(2) on CART: Ad-Revenue Decoupling from GTV

*Illustrative research exercise, not investment advice. All figures are tagged {disclosed|benchmark|modeled|proxy|unavailable} per source. As of 2026-07-12.*

## 1. Question & Method

The bull case's second lever (C7) claims CART's advertising revenue is "decoupling" from GTV — growing off rising monetization (take-rate) rather than simply riding basket volume. The accounting identity is mechanical: `ad_revenue = ad_take_rate × GTV`, so in YoY log-differences `dlog(ad) = dlog(ad_take_rate) + dlog(GTV)`. "Decoupling" is operationalized as the take-rate term carrying a rising share of ad growth. `src/ws2_ad_decoupling.py` runs two tests on `data/processed/panels.json`: **(2a)** a quarter-by-quarter log decomposition of ad growth into a GTV-contribution and a take-rate-contribution, and **(2b)** an HAC-OLS regression of ad growth on GTV growth, advertiser-count growth, take-rate change, and a macro-sentiment control.

**IR-only downgrade:** GTV and ad revenue are both fully disclosed for all 11 public CART quarters (2023Q3–2026Q1; `coverage_manifest.json` shows `gmv_filled=11`, `ad_filled=11`), so `ad_take_rate` (≡ ad revenue ÷ GTV — **not** CART's blended total take-rate of ~9.9–10.3% reported elsewhere in the panel, which also includes retail/delivery fees) is a {disclosed}-input, computed ratio. The YoY log transform consumes 4 quarters, so both tests below run on only **n=7** overlapping quarters (2024Q3–2026Q1). Advertiser count is thinner: `ir_provenance.json` has quoted disclosures for only **two dated points** — 5,500 (2023Q3) and 9,000 (2025Q4, carried to 2026Q1) — plus an undated "up from over 7,000" reference. The intermediate step-values in `panels.json` (6,000 / 7,000 / 7,500) lack their own quoted citation; the automatic modeled-flag (`advertiser_count_note`) reads `null` only because `panels.json` already supplied a value for every quarter upstream, not because interior points are independently disclosed. We treat them as {modeled}. No transcripts or management commentary on ad pricing/yield were used.

## 2. Key Results

- **Ad take-rate by quarter** {disclosed inputs / computed}, 2023Q3→2026Q1: 2.96%, 3.08%, 2.61%, 2.78%, 2.96%, 3.09%, 2.71%, 2.81%, 2.93%, 2.98%, 2.78% — a tight, roughly flat 2.6–3.1% band with no visible trend.
- **C7 log decomposition** {modeled, n=7}: take-rate's share of ad growth swings quarter to quarter — 2024Q3 0.1%, 2024Q4 3.1%, 2025Q1 28.8%, 2025Q2 8.2%, 2025Q3 **−11.1%**, 2025Q4 **−35.7%**, 2026Q1 17.9% — with **median take-share of ad growth = 0.031 (≈3%)**. GTV growth explains the large majority of ad growth in 5 of 7 quarters; take-rate actively *subtracted* from ad growth in 2025Q3–Q4.
- **C7 regression** {modeled}: n=7, df_resid=**2**, R²=0.721, adj-R²=**0.164** (standardized coefs, HAC/Newey-West SE, maxlags=1): gtv_g β=+0.126 (p=0.460); advertiser_count_g β=−0.258 (p=0.021); take_rate_change β=−0.911 (p=0.0006); macro_sentiment β=−0.125 (p=0.475).
- **Advertiser count headroom** {disclosed endpoints, modeled interior}: 5,500 → 9,000 active brand partners, +64%, real and disclosed at both endpoints — but not yet reflected in a rising ad take-rate.
- **GTV-independent margin fingerprint** {proxy}: ~20bps of GTV YoY gross-margin drag from "publisher payments" (Q1'26) — a directional lower bound for off-platform/Carrot ad activity; not separately disclosed as revenue.

## 3. Interpretation — Verdict (verbatim from `claims_ledger.json`)

**C7 — "CART ad growth driven by take-rate/structural more than GTV (decoupling)": verdict = REFUTED (on CART's own data).** Ledger evidence, verbatim: *"median take-rate share of ad growth=0.031 (i.e. ~3%) — ad take-rate has been roughly FLAT (~2.7-3.1% of GTV over the last 6 quarters); ad growth has largely RIDDEN GTV growth, not decoupled from it, on CART's own series... Contrast with C9 (comps show decoupling) — CART itself has the smallest decoupling wedge (+0.3%) of the 5-comp panel; decoupling is a live OPTION for CART (advertiser count 5,500->9,000, i.e. +64%, is real headroom) but has not yet SHOWN UP in the take-rate."* This REFUTED verdict is reported as-is, not softened to PARTIAL. It also caps **C10** ("the two levers are genuinely independent") at **PARTIAL**: since take-rate is roughly flat, ad growth mechanically tracks GTV growth in-sample, so the two "levers" are not yet cleanly separate shocks despite a low measured residual correlation (n=7). The thesis survives only as an *option* — comp evidence (C9, SUPPORTED) plus the 64% advertiser-count runway — not as a demonstrated fact in CART's own realized numbers.

## 4. Statistical Caveats

- **Severely underpowered regression:** n=7 against 4 regressors + intercept leaves **df_resid=2**. R²=0.721 looks strong but adj-R² collapses to 0.164 — the signature of overfitting. The nominally "significant" take_rate_change coefficient (p=0.0006, β=−0.91) is **not** real evidence — the module's own WARNING says so: *"severely underpowered small-n (see n/df); do NOT interpret significance; real inference is in WS3's comp panel."*
- **Shared sample:** the 2a decomposition and 2b regression draw on the same 7 quarters, so they are not independent confirmations of each other.
- **No stationarity testing (ADF/KPSS)** is run here on the ad-growth, GTV-growth, or take-rate-change series, though `econ.stationarity()` exists elsewhere in the codebase.
- **Multiple comparisons:** C7 is one of ten claims (C1–C10) tested off overlapping panels with no joint correction.
- The decomposition shares are **definitionally exhaustive** (sum to total ad growth by identity construction) — a clean accounting split, not a causal one.

## 5. What We Could Not Source & How Proxied

- **Ad pricing/yield, fill-rate, or CPM/CPC metrics** — {unavailable}; IR disclosures give only blended ad revenue and (sparsely) advertiser counts, not unit economics.
- **Quarterly advertiser-count granularity** — only 2 dated, quoted disclosure points exist (5,500 @ 2023Q3; 9,000 @ 2025Q4/2026Q1); the 6 intermediate quarters in `panels.json` are treated here as {modeled} interpolation despite appearing fully "filled" in the coverage manifest.
- **Off-platform / Carrot-style ad monetization** — not separately broken out; proxied only by the ~20bps GTV gross-margin drag from "publisher payments" in the Q1'26 release {proxy}, a directional lower bound, not a revenue estimate.
- **Management's own framing of monetization strategy** (guidance, forward commentary on take-rate intent) — {unavailable} under the IR-only, no-transcript constraint; this could contextualize the 2025Q3–Q4 take-rate declines, and its absence is a real limitation of this test.
