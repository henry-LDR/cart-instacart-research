# WS5 — Synthesis: Lever Independence & Claims Ledger

*As of 2026-07-12. Illustrative research exercise, not investment advice. Figures tagged {disclosed|benchmark|modeled|proxy|unavailable}. IR-only build — no earnings-call transcripts or management-intent language anywhere in WS1–WS5.*

## Audit correction (read this first)

An adversarial audit found a real bug: growth calculations used pandas `.shift(N)`, which shifts by **row position**, not by index-**label** distance — so any series with an internal data gap (routine under IR-only extraction) silently computed "YoY" against the wrong prior period. This is now fixed (`econ.py` reindexes to a full contiguous period range before shifting, so a gap correctly yields NaN instead of a mislabeled comparison), and the full pipeline was re-run. Every number below is read from the **current** `claims_ledger.json`/`ws3_results.json`/`ws4_results.json` on disk. Corrected vs. prior drafts: WS3's panel beta 0.46→**0.48** (n=40→**38**, within-R²=0.14→**0.17**); MELI's wedge +45.2%/n=4→**+30.2%/n=3**; EBAY's wedge/slope +15.4%/0.417→**+14.2%/~0.51**; WS4's 2025 residual **−7.0%** (reconciled against a mildly positive but stale +1.5% 2023–2025 mean); C2's badge is now **"SUPPORTED vs. DASH (UBER untested)"**, not a flat SUPPORTED. **No verdict flipped** — still 5 SUPPORTED-tier / 4 PARTIAL / 2 REFUTED-tier.

## 1. Method

WS5 asks the meta-question the first four workstreams can't: are GTV-resilience (Lever A) and ad-decoupling (Lever B) genuinely **independent** shocks, or is Lever B mechanically a restatement of Lever A? Method (C10): regress CART's YoY GTV growth and YoY ad-revenue growth each on `consumer_sentiment` (common macro driver), take residuals, correlate them — {modeled}, n=7 CART quarters, unaffected by the shift bug (CART's panel has no internal gap). WS5 then assembles the final ledger by carrying forward each workstream's own verdict, not re-adjudicating it.

## 2. The central tension: C10 vs. C7

**C10 (modeled, n=7):** raw corr(GTV growth, ad growth) = **0.167**; residual correlation after removing macro sentiment = **0.005** — near zero, reading as clean statistical independence.

But by accounting identity, `ad_revenue = ad_take_rate × GTV`. **C7** found CART's own ad take-rate has sat flat at 2.7–3.1% of GTV for six quarters, with median take-rate share of ad growth = **0.031 (~3%)**: ad growth has "largely RIDDEN GTV growth, not decoupled from it, on CART's own series." So on CART's own numbers today, ad growth is *mechanically* a near-linear transform of GTV growth — the two "levers" are not yet two separable shocks in practice, even though a residual-correlation test at n=7 reads near zero (easy to obtain by construction at that sample size, not proof of separability).

This is why **C10 is capped at PARTIAL, not upgraded to SUPPORTED**, verbatim: *"TENSION WITH C7: since ad_rev = take_rate x GTV and CART's take-rate has been roughly flat, ad growth mechanically tracks GTV growth on CART's own recent data — so the two 'levers' are not yet cleanly separate shocks in practice, even though the low measured residual correlation (small-n, n=7) looks clean. Capped at PARTIAL rather than SUPPORTED for that reason; independence is a live possibility (per C9's comp evidence) more than a demonstrated fact."*

**C9** is the escape hatch, not the resolution: pooling CART with 4 comps (entity+time FE panel, clustered SE), ad~GMV beta = **0.48** (n=**38**, 5 entities, CI [−0.015, 0.976], p=0.057), within-R²=**0.166**, and **5/5** comps show a positive median wedge — MELI **+30.2%** (n=3, slope 3.46), EBAY **+14.2%** (n=8, slope ~0.51), ETSY +13.9% (n=10, slope 0.09), AMZN +12.3% (n=10, slope 1.15), **CART +0.3%** (n=7, slope 0.24) — dead last, and the only comp with zero quarters of ads-up-5%-while-GMV-flat. Decoupling is real *elsewhere* in marketplace models and a live option for CART (advertiser count 5,500→9,000, +64%) — not yet realized in CART's take-rate.

## 3. Full C1–C10 Ledger (verdicts verbatim from `claims_ledger.json`)

| ID | Verdict (verbatim) | Evidence (key figures, tagged) |
|---|---|---|
| C1 | **PARTIAL (disclosed point stat; no granular time series)** | >70%/~75% large-basket share is a one-off {disclosed} statistic, no testable series. |
| C2 | **SUPPORTED vs. DASH (UBER untested)** | Median AOV {proxy}: CART $113.0 vs. DASH $31.07 (~3.6x); gap trend $80.94 median, −$0.63/q, n=11. UBER AOV {unavailable}. |
| C3 | **PARTIAL** | AOV gap consistent with 3P skewing small/convenience, but grocery-specific data {unavailable} — directional only. |
| C4 | **SUPPORTED (structural/qualitative)** | Amazon/Walmart delivery is proprietary, not cross-platform — {disclosed} structural reasoning, not a regression. |
| C5 | **SUPPORTED** | CART GTV YoY trajectory=accelerating {disclosed}, latest=0.1278, trend=+0.0056/q. |
| C6 | **PARTIAL** | Residual corr CART~DASH=0.115 (supportive), CART~UBER=−0.913 flagged as a likely small-n PCA artifact; Kroger→DoorDash (2025Q4) event study step=+3.1% (no visible cannibalization, short window) {modeled}. |
| C7 | **REFUTED (on CART's own data)** | Median take-rate share of ad growth=0.031 (~3%); take-rate flat 2.7–3.1% of GTV; ad growth has ridden GTV, not decoupled {modeled}, n=7/df=2 (underpowered). |
| C8 | **REFUTED/UNTESTABLE** | 2025 macro-adjusted CPG ad-demand residual=**−7.0%**; 2023→2025 direction=−20.6% (falling). 2023–2025 mean residual=+1.5%, but that average is carried entirely by a stale strong 2023 print — the falling trend, not the mean, is the relevant read. Macro model weak (R²=0.11, n=13, no significant control); transcript intent data {unavailable}. |
| C9 | **SUPPORTED** | Panel beta=0.48 (CI [−0.015, 0.976]), within-R²=0.166, n=38/5 entities; 5/5 comps positive wedge {disclosed/modeled}. |
| C10 | **PARTIAL** | Residual corr=0.005, raw=0.167, n=7; capped by tension with C7 (see §2) {modeled}. |

**Tally:** SUPPORTED-tier — C2, C4, C5, C9 (4); PARTIAL — C1, C3, C6, C10 (4); REFUTED-tier — C7, C8 (2). Unchanged by the audit.

## 4. Caveats

Small-n/df throughout (C10 n=7; C7 df_resid=2; C9's panel n=38 is unbalanced across 5 entities with entity+time FE absorbing most df); no multiple-testing correction across ten claims; C10's macro control is thin (one FRED variable, and WS4's own macro model is weak, R²=0.11) so true common-shock exposure could exceed the measured 0.005; ADF/KPSS stationarity diagnostics are mixed across series (reported, not gating) and no correction was applied to C10's correlation.

## Bottom line

The claim that GTV resilience and ad-monetization expansion are two separate, de-risking levers is **not yet supported as stated**. Today it is closer to one demonstrated lever (GTV, via C5/C2) plus a second lever (take-rate) that is real in principle — proven at 4 other marketplace comps (C9) and backed by real advertiser-count headroom — but dormant in practice on CART's own numbers (C7), which is exactly why C10's clean-looking correlation is capped at PARTIAL rather than promoted to proof of independence.
