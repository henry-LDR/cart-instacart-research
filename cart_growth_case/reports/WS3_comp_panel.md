# WS3 — Lever B(2) via Comps: Panel Test of Ad-vs-GMV Decoupling (Claim C9)

*Illustrative research exercise, not investment advice. IR-only access (10-Qs, 10-Ks, 8-K/Ex-99.1 press releases, shareholder letters); no management calls, transcripts, or non-public data were used.*

**Note on this revision:** an internal audit found growth calculations previously used pandas `.shift(N)`, which shifts by row position, not by index-label distance. Under IR-only extraction, quarterly series routinely have internal gaps, so a plain `.shift(4)` could silently compare a quarter against the wrong prior period across a gap. This is fixed — `econ.py` now reindexes every series to a full contiguous quarter range before shifting, so a gap correctly yields `NaN`/undefined instead of a mislabeled YoY comparison — and the pipeline was re-run. All numbers below are read fresh from the current `ws3_results.json`.

## 1. Question & Method

CART's short quarterly history (n=7 disclosed quarters with both GTV and ad revenue) is too small to test on its own whether ad revenue is **decoupling** from and outgrowing GMV (claim C9, the take-rate-expansion half of the bull thesis, mirrored by C7 on CART's own series). WS3 escapes that small-n problem by pooling CART with marketplace comps that disclose both a GMV-like metric and ad/advertising revenue.

Method (`src/ws3_panel.py`): for each ticker, compute gap-safe YoY (4-quarter-lag) growth of ad revenue (`ad_g`) and GMV (`gmv_g`) from `panels.json` via `econ.yoy`; require ≥3 overlapping quarters to report a company; fit a per-company OLS slope of `ad_g` on `gmv_g` and a decoupling wedge = median(`ad_g` − `gmv_g`); then stack all tickers into a long panel and fit `ad_g ~ gmv_g` via **PanelOLS with entity + time fixed effects and SEs clustered by entity**. ADF and KPSS stationarity tests are computed on each growth series as diagnostics only — neither is a pre-regression gate; PanelOLS runs on all series regardless, and both are reported as caveats. This is a {modeled} regression on {disclosed} IR quarterly figures, with one input flagged {proxy}.

Comps attempted: CART, DASH, UBER, ETSY, EBAY, MELI, AMZN, WMT. Three (DASH, UBER, WMT) could not be included — see §5.

## 2. Key Results

**Panel regression (5 usable comps, entity+time FE, clustered SE)** — {modeled}:
- n = 38 observations, 5 entities (CART, ETSY, EBAY, MELI, AMZN)
- β(ad_g on gmv_g) = **0.481**, SE = 0.240, p = 0.057, 95% CI [−0.015, 0.976]
- within-R² = 0.166, overall-R² = 0.293

(Post-fix correction: the panel previously reported β=0.46, n=40, within-R²=0.14; two gap-crossing observations — one at EBAY, one at MELI — were spuriously created by the row-position shift bug and are now correctly dropped, giving n=38, β=0.48, within-R²=0.17. No comp changed status and no final verdict flipped.)

**Per-company slope, wedge, and quarters where ads grew while GMV was flat/down** — {disclosed}/{modeled}, all 5 usable comps reported, not just favorable ones:

| Ticker | n | Slope (ad_g on gmv_g) | Median wedge (ad_g − gmv_g) | Mean ad_g | Mean gmv_g | Qtrs ad>5% & gmv<2% |
|---|---|---|---|---|---|---|
| MELI | 3 | 3.462 | **+30.2%** | +49.3% | +18.2% | 0 |
| EBAY | 8 | 0.508 | **+14.2%** | +23.3% | +6.0% | 4 |
| ETSY | 10 | 0.092 | **+13.9%** | +7.6% | −5.1% | 7 |
| AMZN | 10 | 1.150 | **+12.3%** | +21.9% | +9.7% | 0 |
| **CART** | **7** | **0.240** | **+0.3%** | **+11.7%** | **+11.1%** | **0** |

Decoupling wedge ranking (descending): MELI 30.2% > EBAY 14.2% > ETSY 13.9% > AMZN 12.3% > **CART 0.3%**. **CART has the smallest wedge of all 5 comps** — its ad and GMV growth are running almost exactly in step (+11.7% vs +11.1%) — while the other four all show ad revenue outrunning GMV by double digits. CART is also the only one of the 5 with zero quarters in which ads grew >5% while GMV was flat/down. 5/5 comps nonetheless show a **positive** median wedge — directionally universal, magnitude highly uneven. (Corrected vs. prior draft: MELI's wedge was misstated as +45.2%/n=4 — one observation spuriously compared 2024Q4 ad revenue to 2023Q3, five quarters back, across a real 2023Q4 gap; correctly +30.2%/n=3, mean ad growth +49% not the old +66%. EBAY was misstated as +15.4%/slope 0.417 from a small gap at 2024Q2; correctly +14.2%/slope ~0.51, n=8 not 9.)

## 3. Interpretation — Verdict

**C9 verdict, verbatim from the claims ledger: "SUPPORTED."** Evidence as computed: "panel ad~GMV beta=0.48 (CI [-0.0148, 0.9763]), within-R2=0.1661, 5/5 comps positive wedge." The read: β<1 combined with a modest within-R² (0.17 — most of the variance in ad growth is not explained by GMV growth once entity/time effects are absorbed) is evidence of a large idiosyncratic component, i.e. ad revenue growth across marketplaces has substantial drivers other than GMV, consistent with decoupling as a *sector-level* phenomenon. p=0.057 is just outside conventional 5% significance and the CI still spans (barely) below zero, so this reads as suggestive rather than airtight.

Honest placement matters: this is a **comp-level** verdict, not a CART-specific one. CART sits at the bottom of the wedge distribution — the weakest evidence of decoupling among the five names tested — directly consistent with C7's REFUTED finding on CART's own data (take-rate roughly flat at 2.7–3.1% of GTV; ad growth has largely ridden GTV growth, not decoupled from it). C9 says decoupling is structurally observed in marketplaces like this one; it does not say CART has captured it yet.

## 4. Statistical Caveats

- **n and df**: panel n=38 from unbalanced per-company samples (CART n=7, MELI n=3, EBAY n=8, ETSY n=10, AMZN n=10) across ~10 distinct quarter-periods; entity+time FE absorbs roughly 5 entity and up to 10 time dummies, so residual degrees of freedom for the single slope are limited. p=0.057 is not significant at the conventional 5% threshold.
- **Small-sample per-company slopes**: MELI's slope/wedge now rest on only 3 overlapping quarters (down from the previously-miscounted 4) — indicative at best, not a reliable slope estimate.
- **Stationarity (ADF + KPSS, both diagnostics, neither a gate)**: results are genuinely mixed and sometimes conflicting between the two tests. ETSY: ADF fails to reject a unit root in ad_g (p=0.535) while KPSS fails to reject stationarity in the same series (p=0.1) — the two tests disagree; ETSY gmv_g shows the mirror conflict (ADF p≈3.9e-27 strongly stationary, KPSS p=0.033 rejects stationarity). EBAY is more consistent: both ADF (p=0.016) and KPSS (p=0.1) point to ad_g being stationary, while both ADF (p=1.00) and KPSS (p=0.040) point to gmv_g being non-stationary. AMZN: ADF says ad_g stationary (p=0.0003) and gmv_g non-stationary (p=0.778), but KPSS says both are stationary (p=0.1 each) — another disagreement. CART and MELI's ad_g series have n<8 and are not computed (null, per the code's own guard). This mixed picture is a real spurious-regression caveat, not a refutation — it argues for reading the panel β as directional, not precise.
- **Multiple comparisons**: 5 comps were tested and all 5 reported, including the two most tightly-coupled (CART, ETSY have the smallest wedges) — no cherry-picking. The wedge ranking should be read as a distribution, and CART's position at the bottom of it is itself part of the honest result.

## 5. What We Could Not Source & How Proxied

- **DASH, UBER**: DoorDash discloses GMV/orders every quarter but not a comparable ad-revenue line (0 of 14 quarters filled) — {unavailable}. Uber has ad figures in only 1 of 14 quarters (10 quarters of GMV growth exist but only 1 overlapping ad-growth observation) — insufficient for the ≥3-quarter overlap requirement — {unavailable}.
- **WMT**: neither GMV nor ad revenue could be extracted in this panel build (0 of 14 quarters filled for either) — {unavailable}.
- **AMZN GMV**: Amazon does not disclose a "GMV" line; the series used is a {proxy}, not a directly {disclosed} GMV figure.
- All other figures in this workstream (CART, ETSY, EBAY, MELI GMV and ad revenue) are {disclosed} from 8-K Exhibit 99.1 press releases / shareholder letters per `coverage_manifest.json`.
