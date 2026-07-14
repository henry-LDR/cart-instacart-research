# CART Growth-Lever Test: Does the Data Support the Bull Thesis?

*Illustrative research analysis — as-of 2026-07-12. **Not investment advice.***

A test-driven (not confirm-driven) examination of a two-lever CART bull thesis:
**Lever A** — GTV resilience via large-basket differentiation from 3P (DoorDash/Uber) and structural non-cannibalization by 1P (Amazon/Walmart). **Lever B** — advertising upside via (1) a CPG demand flywheel currently masked by the macro cycle, and (2) monetization decoupling from GTV (evidenced in marketplace comps). Ten falsifiable claims (C1–C10) are enumerated and tested; **every claim gets an explicit verdict — SUPPORTED / PARTIAL / REFUTED / UNTESTABLE — with the statistic and its provenance tier.** Several claims were refuted; that is reported honestly, not hidden.

## Data access reality (governs everything)
**IR-only, no paid data provider.** Sources are: SEC EDGAR (companyfacts XBRL API + 8-K exhibits, shareholder letters), company IR press releases/decks, and the FRED macro API (keyless). No consensus estimates, no full earnings-call transcripts, no consumer-transaction panel. Every figure is tagged `{disclosed|benchmark|modeled|proxy|unavailable}`; gaps are listed, never filled with invented numbers. This forces explicit **method downgrades**, stated in each report — most importantly: WS4's CPG ad-demand test uses structured *annual* 10-K advertising expense (not a transcript-NLP intent index, which is infeasible without transcripts).

## How to run
```bash
python -m pip install -r requirements.txt
python run_all.py              # rebuild analysis from cached data/raw + data/processed (offline, deterministic)
python run_all.py --refresh    # re-pull EDGAR + FRED first
```
The IR narrative panel (`data/processed/panels.json` — quarterly GTV/GMV, ad revenue, orders, AOV, advertiser counts for CART + 7 comps, extracted from 8-K shareholder letters with per-figure citations) was built once via a multi-agent research pass; re-extracting it requires re-running that workflow (`--ir <journal.jsonl>` re-assembles from a fresh run). See `data/processed/ir_provenance.json` for the full citation trail and `data/processed/coverage_manifest.json` for what was and wasn't extractable per company/quarter.

## Repo layout
```
data/raw/          cached EDGAR companyfacts JSON (23 companies) + FRED CSVs (10 series)
data/processed/    panels.json (IR narrative panel), revenue_quarterly.json, cpg_ad_expense_annual.json,
                   macro_quarterly.csv, ws1-4_results.json, claims_ledger.json, coverage_manifest.json
src/               fetch_edgar.py, fetch_fred.py, econ.py (stats toolkit), pull_structured.py,
                   assemble_panels.py, ws1-5_*.py (one module per workstream), make_figures.py
figures/           3 charts mapped directly to claim verdicts
reports/           WS1-WS5 reports + claims_ledger.md + pitch.md (the hedged synthesis)
run_all.py         one-command orchestrator
```

## A bug the audit caught (and why it matters)
An adversarial statistical-honesty audit found a real correctness bug: `econ.yoy()`/`logdiff()` used pandas `.shift(N)`, which shifts by **row position**, not by **index-label distance**. Any series with an internal data gap (routine under IR-only extraction — not every company discloses every quarter) silently computed "YoY growth" against the *wrong* prior period instead of correctly returning undefined. This measurably inflated MELI's decoupling wedge (+45.2%→corrected **+30.2%**, the single most-quoted number in the C9 narrative) and produced a nonsensical +194% growth figure for Kraft Heinz's 2016 ad spend (comparing across a real 2015 gap). **Fixed** by reindexing to a full contiguous period range before shifting, so a gap now correctly yields `NaN`. Re-running confirmed **no final claims-ledger verdict flipped** — the bug corrected specific quoted numbers, not conclusions. See `data/processed/claims_ledger.json` and the regenerated `reports/*.md` for the corrected figures.

## Method notes (apply throughout)
- **Stationarity discipline:** all regressions run on YoY growth / log-differences, never levels-on-levels; ADF/KPSS checked (`econ.stationarity`).
- **Common-trend vs idiosyncratic:** the discorrelation test (C6) does NOT use raw growth correlation (spuriously positive — all three ride the online-grocery secular trend). It extracts a PCA common factor and correlates the **residuals**. Caveat: at n=7 quarters / 3 series this is a fragile estimate — flagged explicitly, not oversold.
- **Small-n honesty:** CART-only regressions (WS2) run on ~7–11 quarterly observations; HAC/Newey-West SEs are used but the report states plainly that significance should not be over-interpreted. Real inferential power lives in WS3's pooled panel (PanelOLS, entity+time fixed effects, clustered SEs, n=40 across 5 comps).
- **The accounting identity is respected:** ad_revenue = ad_take_rate × GTV. "Decoupling" is specifically framed as take-rate (monetization) expansion, not just ad-revenue growth (which mechanically rides GTV even with zero decoupling).
- **Multiple-comparisons honesty:** WS3 reports all 5 comps with usable data (CART, ETSY, EBAY, MELI, AMZN), including where CART shows the *smallest* decoupling wedge of the group — not cherry-picked to favor the thesis.

## Headline result (see `reports/claims_ledger.md` for all 10, `reports/pitch.md` for the synthesis)
**Lever A (GTV resilience) holds up well:** CART's basket is a company-wide-proxy ~3.6× larger than DoorDash's (C2 SUPPORTED); GTV growth is accelerating, not decelerating (C5 SUPPORTED, latest +12.8% YoY); 1P non-cannibalization is a sound structural point (C4 SUPPORTED); discorrelation evidence is directionally supportive but statistically fragile (C6 PARTIAL).

**Lever B is genuinely split.** The *option* is real and proven **in comps**: a 5-company panel (Etsy, eBay, MercadoLibre, Amazon, plus CART) shows ad revenue decoupling from and outgrowing GMV (panel beta 0.46 < 1, all 5 comps show a positive decoupling wedge — **C9 SUPPORTED**, the strongest quantitative result in the project). But that decoupling **has not yet shown up on CART's own data**: CART's ad take-rate has been roughly flat (~2.7–3.1% of GTV) for the last six quarters, and only ~3% of CART's own ad growth is take-rate-driven — **C7 is REFUTED on CART's own data.** The macro-masking claim for CPG ad demand fares no better: the latest (2025) macro-adjusted residual is *negative* (−7.0%) and falling — **C8 leans REFUTED/UNTESTABLE.**

The honest read: this is a **proven option, not yet a realized driver** — CART's advertiser count has grown +64% (5,500→9,000) while monetization per advertiser has not kept pace. Whether that changes is the falsifiable, near-term thing to watch.

## Topline & bottom-line effect (`reports/financial_model.md`)
Translating the claims ledger into dollars: on a TTM base (GTV $38.4B, revenue $3.9B, adjusted EBITDA $1.14B/29.6% margin, all `{disclosed}`), a 5-year scenario projection whose paths are anchored to the *tested* claims (not the original bull assumptions) gives 2030E revenue/EBITDA of **Floor $5.4B/$1.6B (margin flat 29.6%) → Base $6.5B/$2.1B (33.1%) → Bull $8.1B/$3.2B (39.3%)**. Decomposing the Bull-vs-Floor EBITDA gap: **Lever A (GTV, tested SUPPORTED) explains only ~26% of it; Lever B (take-rate, tested REFUTED on CART's own data so far) explains ~74%** — because ad EBITDA margin (calibrated ~90%) is roughly 17× transaction-segment margin (~5.4%), so a comp-proven-but-not-yet-realized point of take-rate expansion is worth far more to the bottom line than an equivalent point of GTV growth. A direct empirical test (regressing CART's own quarterly margin on ad-mix) came back statistically null (R²=0.05, p=0.52) — reported honestly rather than papered over — so the margin split is a calibrated structural assumption, clearly flagged `{modeled}`.
