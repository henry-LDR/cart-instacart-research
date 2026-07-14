# WS4 — Advertising Economics & the GTV-Decoupling Test (CART deep-dive)

*As-of 2026-07-12. Monte Carlo: 60,000 draws, seed 20260716, Latin-hypercube. Illustrative research analysis only — not investment advice. All figures are GAAP revenue unless noted (no non-GAAP figures are used here). Tags: {disclosed} company/filing, {benchmark} third-party estimate, {modeled} computed here, {proxy} directional secondary, {unavailable} not sourceable.*

## 1. Question & method
The crux question: **if Instacart's core GTV stalls or declines, is the advertising business still robust?** We split ad revenue into a **GTV-bound** part (on-platform impressions that scale with basket traffic) and a **GTV-independent** part (on-platform take-rate expansion + off-platform/new surfaces — Carrot Ads on retailers' sites, Caper in-store cart screens, and Meta/TikTok/Pinterest data deals). We Monte-Carlo the path to 2030, run a 4x4 {core GTV growth} x {ad take-rate path} scenario matrix, compute P(ad revenue robust | GTV flat-or-declining), Sobol-decompose the ad-revenue variance, and value the ad segment on FY2027E revenue.

Anchors: FY2025 advertising & other = **$1,065M {disclosed}** (bundles a small non-ad "other"; ~+11% YoY); GTV 2025 = **$37,224M {disclosed}** (base-model calibration, not XBRL-tagged); on-platform take **2.6% {benchmark}** (Stratably/eMarketer). The GTV-independent 2025 base solves residually to **~$97M {modeled}** (ad rev − GTV x take), ~9% of ad revenue.

## 2. Key results (current JSON, tagged)
- **Decoupling — P(ad revenue robust | core GTV flat-or-declining) = 95.1% {modeled}.** Ad revenue exceeds its 2025 level in ~95% of draws where GTV is flat or shrinking.
- **GTV-independent share of ad *growth* {modeled}:** median **60%**, mean **74%** (p25 41%, p75 100%, p5 22%, p95 188%). The majority of expected ad growth does not depend on CART's own GTV.
- **Ad revenue 2030 {modeled}:** median **$1,873M**, mean $1,941M (p5 $1,212M … p95 $2,893M).
- **Ad-segment EV, FY2027E rev x EV/Sales {modeled}:** median **$8,704M**, mean $8,966M (p5 $4,463M … p95 $14,272M), on EV/Sales triangular **2.0 / 6.0 / 12.0x {benchmark}** (comp-anchored: Criteo ~1-2x, DoorDash/Uber ~4-5x, DoubleVerify ~6x, Trade Desk ~15-20x).
- **Advertisers:** 9,000 in 2025 {disclosed} → median **15,204** by 2030 {modeled}; **ARPU** $118,333 (2025) {modeled} → median $122,293 (2030) {modeled}.

**Scenario matrix — ad rev 2030 vs 2025 {modeled}:** in 15 of 16 cells ad revenue grows. The *only* decline is `GTV_decline | take_compress` at **$1,037M (−2.6%)**. With any take expansion under declining GTV, ads still rise: stall **$1,165M (+9%)**, drift **$1,485M (+39%)**, reach **$1,804M (+69%)**. Under flat GTV the whole range is positive (**+8%** to **+92%**). Upside: `GTV_bull | take_reach` **$3,352M (+215%)**.

## 3. Interpretation
The decoupling thesis holds at the **level**: because the median GTV-independent share of growth is ~60% (take-rate expansion + off-platform), flat/declining GTV rarely breaks ad growth, and only a *simultaneous* GTV decline and take-rate compression breaks it. Take-rate has headroom — disclosed ~2.9% of GTV vs management's reaffirmed **4-5% {disclosed}** long-term total-take target — and Q1-2026 already showed ads **+16%** vs GTV **+13% {disclosed}**, a first clear quarter of decoupling.

But this describes the expected level, not the risk. The stress test: FY2025 ad growth decelerated to **~+11% {disclosed}** (from 20%+), which pressures the modeled on-platform take ramp from 2.6% (2025) toward a **3.4% mode** by 2030 (range 2.0-4.8%) {modeled on benchmark}. **CPG voice** corroborates the tension: retail-media budgets keep rising, but with intensifying ROI/incrementality scrutiny (PepsiCo's Krishnan: RMNs must clear the Meta/Google bar; P&G and Mondelez shifting toward "working media"). That posture pressures rather than validates open-ended take-rate expansion — favoring the "drift" path over "reach" — with CART at <2% grocery ad share {benchmark} behind Amazon (~80%) and Walmart (~8%).

## 4. What drives it / sensitivity (Sobol)
The nuance: **the majority of ad *growth* is GTV-independent, yet GTV is the single largest driver of ad-revenue *variance*.** Sobol first-order indices on 2030 ad revenue {modeled}: **GTV growth S1 0.55** (ST 0.58), **on-take 2030 S1 0.36** (ST 0.39), off-platform growth 0.05, off-platform base 0.01, advertiser net growth ~0.0. GTV growth and on-take together explain ~91% of variance. The paradox resolves cleanly: GTV growth is sampled over a wide −5% to +14% band, so it swings outcomes most, while take-rate expansion supplies the bulk of the central-case increase. Practically, the ad thesis is robust in level but its *dispersion* is governed by core GTV and by whether on-platform take expansion (not off-platform) materializes.

## 5. What we could not source & how we proxied
- **GTV-independent off-platform ad share: {unavailable}** — the true crux number. CART does not break out on-marketplace vs Carrot/Caper/off-platform, and no citable third-party estimate exists; proxied via a modeled growth decomposition with the $97M base backed out {modeled}. Weakest input.
- **Advertiser true churn/retention: {unavailable}** (needs an advertiser panel); retention {modeled} on a {benchmark} triangular 85/90/95% prior; ARPU/advertiser-count outputs inherit this.
- **True ad incrementality / ROAS: {unavailable}** — only case-study lift (e.g., Schnucks ~5.7x ROAS) is public {proxy}; needs geo/ghost-ad holdouts.
- On-platform take (2.6%) and realized CPC/CPM are {benchmark}; the ad EV/Sales multiple is {benchmark} and is the dominant valuation uncertainty carried into WS5.
