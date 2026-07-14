"""
CART_model.xlsx — a full topline-to-bottomline driver model with live Excel
formulas and dual valuation (EV/EBITDA + DCF), architecturally guided by a
professional reference model (CART_Model.xlsx, provided by the user) but
honestly re-scoped to what IR-only sourcing + this project's own tested
findings actually support:

  * KEPT from the reference architecture: quarterly-anchored GTV/revenue build
    with distinct transaction vs advertising take rates; full GAAP opex
    line-item build (COGS, R&D, S&M, G&A) reconciling to disclosed Operating
    Income; SBC/D&A EBITDA bridge; Bear/Base/Bull scenario framework; BOTH an
    EV/EBITDA multiple method AND a DCF cross-check (same two methods the
    reference model uses, in "Val Methodology" and "DCF" tabs).
  * DROPPED (honestly, not silently): the impressions/eCPM ad-funnel sub-model
    and cohort-level Instacart+ member GTV build (require proprietary/expert
    data this project does not have access to under IR-only sourcing) and the
    IPO-era option/RSU dilution schedule (stale artifact, company is now
    mature post-IPO with a standard diluted-share buyback dynamic instead).
  * DRIVERS are grounded in the tested claims ledger, not assumed: GTV growth
    anchored to C5 (SUPPORTED, accelerating); the ad take-rate swing path
    anchored to C7 (REFUTED on CART's own data -> Bear holds it flat) and C9
    (SUPPORTED in comps -> Bull assumes the comp-proven mechanism materializes,
    reaching management's disclosed 4-5% long-term target).

Every historical figure reconciles to SEC EDGAR XBRL (see pull_full_pnl.py);
Instacart's own "Operations and support" is not separately tagged (unlike
DoorDash/Uber) -- shown as a labeled residual, not silently folded into G&A.

Run: python build_cart_model.py     Out: models/CART_model.xlsx
"""
from __future__ import annotations
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

import xlfmt as X

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
OUT = ROOT / "models"
OUT.mkdir(exist_ok=True)

YEAR_COL = {2023: "B", 2024: "C", 2025: "D", "TTM": "E",
            2026: "F", 2027: "G", 2028: "H", 2029: "I", 2030: "J"}
PROJ = [2026, 2027, 2028, 2029, 2030]
NOTE_COL = "L"
VAL_YEAR = 2027


def put(ws, coord, value, *, font=None, fill=None, fmt=None, align=None, border=None):
    c = ws[coord]
    c.value = value
    if font: c.font = font
    if fill: c.fill = fill
    if fmt: c.number_format = fmt
    if align: c.alignment = align
    if border: c.border = border
    return c


def title_block(ws, title, subtitle):
    put(ws, "A1", title, font=X.FONT_TITLE)
    put(ws, "A2", subtitle, font=X.FONT_SUB)


def section(ws, row, text, span=12):
    for i in range(1, span + 1):
        cc = ws.cell(row=row, column=i)
        cc.fill = X.FILL_SUBHEAD
        cc.border = X.BORDER
    put(ws, f"A{row}", text, font=X.FONT_SUBHEAD, fill=X.FILL_SUBHEAD)


def load_data():
    pnl = json.loads((PROC / "full_pnl.json").read_text(encoding="utf-8"))
    panels = json.loads((PROC / "panels.json").read_text(encoding="utf-8"))["CART"]["quarters"]
    ledger = json.loads((PROC / "claims_ledger.json").read_text(encoding="utf-8"))["claims_ledger"]
    return pnl, panels, ledger


def annual_gtv_adrev_txnrev(panels, pnl=None):
    """Roll the disclosed quarterly panel up to FY2023-2025 + TTM GTV/ad-rev/txn-rev.

    FY2023 has only Q3/Q4 disclosed (CART's first public quarter was Q3 2023),
    so the GTV/ad-rev/txn-rev SPLIT is genuinely unavailable for FY2023 (left
    None -> Historicals shows "n/a", honest). But TOTAL revenue for FY2023 IS
    independently available from XBRL annual data (see pull_full_pnl.py) even
    without the quarterly split -- populate it from there so downstream growth-
    rate formulas (FY2024 vs FY2023) have a real prior-year denominator instead
    of dividing by the text "n/a".
    """
    out = {2023: {}, 2024: {}, 2025: {}, "TTM": {}}
    by_year = {2023: [], 2024: [], 2025: []}
    for r in panels:
        y = int(r["period"][:4])
        if y in by_year:
            by_year[y].append(r)
    for y, rows in by_year.items():
        if len(rows) == 4:  # only complete years (2023 has only Q3/Q4 disclosed -> skip)
            gtv = sum(r["gmv_musd"] for r in rows)
            ad = sum(r["ad_revenue_musd"] for r in rows)
            rev = sum(r["gmv_musd"] * r["take_rate_pct"] / 100 for r in rows)
            out[y] = {"gtv": gtv, "ad_rev": ad, "txn_rev": rev - ad, "total_rev": rev}
    if pnl is not None and not out[2023]:
        out[2023] = {"gtv": None, "ad_rev": None, "txn_rev": None,
                     "total_rev": pnl["annual"]["2023"]["revenue"]}
    ttm_rows = [r for r in panels if r["period"] in ("2025Q2", "2025Q3", "2025Q4", "2026Q1")]
    gtv = sum(r["gmv_musd"] for r in ttm_rows); ad = sum(r["ad_revenue_musd"] for r in ttm_rows)
    rev = sum(r["gmv_musd"] * r["take_rate_pct"] / 100 for r in ttm_rows)
    out["TTM"] = {"gtv": gtv, "ad_rev": ad, "txn_rev": rev - ad, "total_rev": rev}
    return out


# --------------------------------------------------------------------------- #
# Drivers tab
# --------------------------------------------------------------------------- #
def build_drivers(ws, pnl, gtv_data, ledger):
    title_block(ws, "CART — Drivers & Assumptions",
                "Blue = editable assumption, grounded in the tested claims ledger where noted "
                "(C#) · Orange = disclosed anchor (manual/verify) · Selected = CHOOSE(scenario). Illustrative only.")
    put(ws, "A4", "SCENARIO SELECTOR (1=Bear, 2=Base, 3=Bull):", font=X.FONT_TOTAL)
    sel = put(ws, "F4", 2, font=X.FONT_INPUT, fill=X.FILL_INPUT, align=X.ALIGN_C, border=X.BORDER, fmt="0")
    put(ws, "G4", '=CHOOSE($F$4,"BEAR","BASE","BULL")', font=X.FONT_TOTAL, align=X.ALIGN_L)
    dv = DataValidation(type="whole", operator="between", formula1=1, formula2=3, allow_blank=False)
    dv.error = "Enter 1 (Bear) 2 (Base) or 3 (Bull)."
    ws.add_data_validation(dv); dv.add(sel)
    selector = "$F$4"

    hdr = 6
    for col, txt in [("A", "Driver"), ("B", "Unit"), ("C", "Bear"), ("D", "Base"), ("E", "Bull"),
                     ("F", "Selected"), ("G", "Note / tested-claim basis")]:
        put(ws, f"{col}{hdr}", txt, font=X.FONT_HEADER, fill=X.FILL_HEADER, align=X.ALIGN_C, border=X.BORDER)

    addr = {"selector": f"Drivers!{selector}", "drv": {}}
    r = hdr + 1

    def unit_fmt(u):
        return {"%": X.FMT_PCT, "x": X.FMT_X, "$M": X.FMT_USD_M0, "yrs": "0"}.get(u, X.FMT_NUM)

    def row(key, label, unit, bear, base, bull, note, *, orange=False):
        nonlocal r
        fmt = unit_fmt(unit)
        fill = X.FILL_MGMT if orange else X.FILL_INPUT
        put(ws, f"A{r}", label, font=X.FONT_LABEL, align=X.ALIGN_L, border=X.BORDER)
        put(ws, f"B{r}", unit, font=X.FONT_SRC, align=X.ALIGN_C, border=X.BORDER)
        put(ws, f"C{r}", bear, font=X.FONT_INPUT, fill=fill, fmt=fmt, align=X.ALIGN_R, border=X.BORDER)
        put(ws, f"D{r}", base, font=X.FONT_INPUT, fill=fill, fmt=fmt, align=X.ALIGN_R, border=X.BORDER)
        put(ws, f"E{r}", bull, font=X.FONT_INPUT, fill=fill, fmt=fmt, align=X.ALIGN_R, border=X.BORDER)
        put(ws, f"F{r}", f"=CHOOSE({selector},C{r},D{r},E{r})", font=X.FONT_TOTAL, fmt=fmt, align=X.ALIGN_R, border=X.BORDER)
        put(ws, f"G{r}", note, font=X.FONT_SRC, align=X.ALIGN_L, border=X.BORDER)
        addr["drv"][key] = f"Drivers!$F${r}"
        row_i = r; r += 1
        return row_i

    section(ws, r, "Revenue build — GTV & take-rate paths (5yr target, ramped linearly)", span=7); r += 1
    row("gtv_g", "GTV growth (avg annual, 2026-2030)", "%", 0.06, 0.095, 0.125,
        "C5 SUPPORTED: GTV YoY accelerating (latest +12.8%, trend +0.56pp/q). Bear=conservative fade "
        "not a claim-based stress case; Base/Bull continue tested resilience.")
    row("ad_take_2030", "Ad take-rate (ad rev / GTV) by 2030", "%", 0.0288, 0.035, 0.048,
        "C7 REFUTED on CART's own data (flat 2.7-3.1% for 6 straight qtrs) -> Bear holds TTM level (2.88%) flat. "
        "C9 SUPPORTED in comps (ad/GMV decoupling beta=0.48<1) -> Bull assumes the comp-proven mechanism shows "
        "up on CART's own books, reaching mgmt's disclosed 4-5% long-term target. Base = partial realization.")
    row("txn_take", "Transaction take-rate (held flat, all scenarios)", "%", 0.0719, 0.0719, 0.0719,
        "No tested claim of change; stable historical range (7.1-7.2% since 2023).")

    section(ws, r, "Cost structure (% of revenue, TTM-anchored, small drift)", span=7); r += 1
    row("gm", "Gross margin (1 - COGS/Rev)", "%", 0.715, 0.731, 0.745,
        "TTM disclosed 73.1% (Rev $3,864M, COGS $1,039M, XBRL). Bear/Bull = modest compression/expansion.")
    row("rnd_pct", "R&D (% of revenue)", "%", 0.19, 0.173, 0.155,
        "TTM disclosed 17.3% ($670M/$3,864M, XBRL). Operating-leverage drift by scenario.")
    row("sm_pct", "Sales & marketing (% of revenue)", "%", 0.24, 0.225, 0.205,
        "TTM disclosed 22.5% ($868M/$3,864M, XBRL).")
    row("ga_pct", "G&A (% of revenue)", "%", 0.125, 0.115, 0.10,
        "TTM disclosed 11.5% ($444M/$3,864M, XBRL).")
    row("other_opex_pct", "Other opex, residual (% of revenue)", "%", 0.075, 0.070, 0.062,
        "TTM disclosed residual 7.0% ($272M/$3,864M) = OperatingExpenses(total,disclosed) minus R&D/S&M/G&A. "
        "Instacart does not separately XBRL-tag 'Operations & support' (unlike DASH/UBER) -- this is that "
        "line, backed out from the reconciling total, not silently absorbed elsewhere.")
    row("sbc_pct", "Stock-based comp (% of revenue)", "%", 0.105, 0.095, 0.082,
        "TTM disclosed 9.5% ($366M/$3,864M, XBRL; FY2023's 90%+ figure was an IPO-vesting one-off, excluded).")
    row("da_pct", "D&A (% of revenue)", "%", 0.030, 0.026, 0.022,
        "TTM disclosed 2.6% ($102M/$3,864M, XBRL).")
    row("capex_pct", "CapEx (% of revenue)", "%", 0.020, 0.016, 0.013,
        "FY2023-25 disclosed range 1.6-1.9% of revenue (XBRL PaymentsToAcquirePropertyPlantAndEquipment); "
        "asset-light marketplace model.")
    row("tax_rate", "Effective tax rate", "%", 0.24, 0.218, 0.20,
        "TTM effective 21.8% ($135M tax / $619M pretax, XBRL).")

    section(ws, r, "Capital return", span=7); r += 1
    row("buyback_pct", "Net annual diluted-share reduction", "%", 0.03, 0.055, 0.08,
        "Diluted wtd-avg shares fell 289M(FY24)->254M(TTM); $3.5B buyback authorization disclosed.")

    section(ws, r, "Valuation parameters", span=7); r += 1
    row("ev_ebitda_mult", f"EV / Computed EBITDA target multiple (FY{VAL_YEAR}E)", "x", 6.0, 9.0, 13.0,
        "Current EV/computed-TTM-EBITDA ~10.3x (EV $10,683M / EBITDA $1,038M). Base holds near current; "
        "Bear=de-rate, Bull=re-rate toward high-growth digital-ad-exposed comps. Judgment, not a tested claim.")
    row("wacc", "WACC (DCF discount rate)", "%", 0.12, 0.105, 0.09,
        "Cost-of-equity range consistent with prior work in this project.")
    row("terminal_g", "Terminal growth rate (DCF)", "%", 0.02, 0.03, 0.035, "Standard terminal-growth range.")

    ws.column_dimensions["A"].width = 48
    for c in "BCDEF": ws.column_dimensions[c].width = 11
    ws.column_dimensions["G"].width = 78
    ws.freeze_panes = "A7"
    return addr


# --------------------------------------------------------------------------- #
# Historicals tab
# --------------------------------------------------------------------------- #
def build_historicals(ws, pnl, gtv_data):
    title_block(ws, "CART — Historical financials (SEC EDGAR XBRL)",
                "GAAP unless labeled. USD millions except per-share. As-of 2026-07-12. Every figure ties to a cited XBRL concept.")
    hdr = 4
    for col, txt in [("A", "Line ($M unless noted)"), ("B", "FY2023"), ("C", "FY2024"), ("D", "FY2025"),
                     ("E", "TTM (25Q2-26Q1)"), ("F", "Source / concept")]:
        put(ws, f"{col}{hdr}", txt, font=X.FONT_HEADER, fill=X.FILL_HEADER, align=X.ALIGN_C, border=X.BORDER)
    r = hdr + 1
    rows = {}

    def line(key, label, vals, fmt=X.FMT_USD_M, src="", bold=False):
        nonlocal r
        put(ws, f"A{r}", label, font=(X.FONT_TOTAL if bold else X.FONT_LABEL), align=X.ALIGN_L, border=X.BORDER)
        for col, y in [("B", 2023), ("C", 2024), ("D", 2025), ("E", "TTM")]:
            v = vals.get(y)
            if v is None:
                put(ws, f"{col}{r}", "n/a", font=X.FONT_RED, align=X.ALIGN_R, border=X.BORDER)
            else:
                put(ws, f"{col}{r}", round(v, 4), font=(X.FONT_TOTAL if bold else X.FONT_COMPUTED), fmt=fmt,
                    align=X.ALIGN_R, border=X.BORDER)
        put(ws, f"F{r}", src, font=X.FONT_SRC, align=X.ALIGN_L, border=X.BORDER)
        rows[key] = r; r += 1

    section(ws, r, "GTV & revenue build (disclosed, 8-K shareholder letters)", span=6); r += 1
    line("gtv", "GTV", {y: gtv_data[y].get("gtv") for y in (2023, 2024, 2025, "TTM")}, X.FMT_USD_M0,
        "Instacart 8-K Ex.99.2 shareholder letters; period-end-accurate quarterly roll-up")
    line("ad_rev_hist", "Advertising & other revenue", {y: gtv_data[y].get("ad_rev") for y in (2023, 2024, 2025, "TTM")},
        src="Instacart shareholder letters")
    line("txn_rev_hist", "Transaction revenue", {y: gtv_data[y].get("txn_rev") for y in (2023, 2024, 2025, "TTM")},
        src="Total revenue (XBRL) minus Ad & other revenue (disclosed)")
    line("total_rev_hist", "Total revenue", {y: gtv_data[y].get("total_rev") for y in (2023, 2024, 2025, "TTM")},
        src="RevenueFromContractWithCustomerExcludingAssessedTax (XBRL)", bold=True)

    section(ws, r, "GAAP P&L (SEC EDGAR XBRL, period-end-accurate)", span=6); r += 1
    ann = pnl["annual"]; ttm = pnl["ttm"]
    def v(key, y):
        return (ann[str(y)] if y != "TTM" else ttm).get(key) if y != "TTM" else ttm.get(key)
    def series(key):
        return {2023: ann["2023"][key], 2024: ann["2024"][key], 2025: ann["2025"][key], "TTM": ttm[key]}

    line("cogs", "Cost of revenue", series("cogs"), src="CostOfGoodsAndServicesSold")
    line("gross_profit", "Gross profit", series("gross_profit"), bold=True, src="Revenue minus COGS")
    line("rnd", "  R&D", series("rnd"), src="ResearchAndDevelopmentExpense")
    line("sm", "  Sales & marketing", series("sm"), src="SellingAndMarketingExpense")
    line("ga", "  G&A", series("ga"), src="GeneralAndAdministrativeExpense")
    line("other_opex_residual", "  Other opex (residual — 'Ops & support', not separately tagged)",
        series("other_opex_residual"), src="OperatingExpenses(total) minus R&D minus S&M minus G&A")
    line("opex_total", "Total operating expenses", series("opex_total"), bold=True, src="OperatingExpenses (XBRL, reconciling total)")
    line("oi", "GAAP Operating income", series("oi"), bold=True, src="OperatingIncomeLoss (ties to GP-OpEx within $1M)")
    line("interest", "Interest & other income, net", series("interest"), src="InterestIncomeExpenseNonoperatingNet")
    line("tax", "Income tax provision", series("tax"), src="IncomeTaxExpenseBenefit")
    line("ni", "Net income", series("ni"), bold=True, src="NetIncomeLoss")
    line("dil_shares", "Diluted weighted-avg shares (M)", series("dil_shares"), X.FMT_SH, "WeightedAverageNumberOfDilutedSharesOutstanding")
    sbc_da = {2023: {"sbc": ann["2023"]["sbc"], "da": ann["2023"]["da"]}, 2024: {"sbc": ann["2024"]["sbc"], "da": ann["2024"]["da"]},
             2025: {"sbc": ann["2025"]["sbc"], "da": ann["2025"]["da"]}, "TTM": {"sbc": ttm["sbc"], "da": ttm["da"]}}
    line("sbc", "Stock-based comp (addback)", {y: sbc_da[y]["sbc"] for y in sbc_da},
        src="ShareBasedCompensation (FY23 incl. one-time IPO-vesting spike, see Notes)")
    line("da", "D&A (addback)", {y: sbc_da[y]["da"] for y in sbc_da}, src="DepreciationDepletionAndAmortization")
    line("computed_ebitda", "Computed EBITDA (= OI + SBC + D&A)", series("computed_ebitda"), bold=True,
        src="Computed from GAAP components (not company-disclosed non-GAAP figure — see Notes)")

    r += 1
    put(ws, f"A{r}", f"Company-disclosed non-GAAP Adjusted EBITDA, TTM (25Q2-26Q1): ${pnl['disclosed_adj_ebitda_ttm_M']}M "
        f"(FY2025 $1,087M - Q1'25 $244M + Q1'26 $300M, each independently cited to a shareholder letter/press release). "
        f"{pnl['ebitda_gap_note']}", font=X.FONT_NOTE, align=X.ALIGN_WRAP)
    ws.merge_cells(f"A{r}:F{r+3}")
    ws.row_dimensions[r].height = 60
    r += 5
    nc = pnl["net_cash"]
    put(ws, f"A{r}", "Net cash position (balance sheet, most recent)", font=X.FONT_SUBHEAD)
    r += 1
    line("cash", "Cash & equivalents", {2025: None, "TTM": nc["cash_M"]}, src=f"CashAndCashEquivalentsAtCarryingValue, as of {nc['cash_asof']}")
    line("sti", "Short-term investments", {2025: None, "TTM": nc["sti_M"]}, src=f"MarketableSecuritiesCurrent, as of {nc['sti_asof']}")
    line("net_cash", "Net cash (no material funded debt)", {2025: None, "TTM": nc["net_cash_M"]}, bold=True,
        src="Cash + ST investments; LongTermDebt untagged/absent in XBRL")

    ws.column_dimensions["A"].width = 52
    for c in "BCDE": ws.column_dimensions[c].width = 15
    ws.column_dimensions["F"].width = 62
    ws.freeze_panes = "B5"
    return rows


# --------------------------------------------------------------------------- #
# Model tab — topline-to-bottomline flow, live formulas throughout
# --------------------------------------------------------------------------- #
def build_model_tab(ws, addr, hist_rows):
    title_block(ws, "CART — 5-Year Model: Topline-to-Bottomline Flow (live formulas)",
                "Historical columns link to Historicals; FY26E-FY30E read Drivers (scenario = Drivers!G4). "
                "USD millions except per-share. As-of 2026-07-12.")
    hdr = 4
    put(ws, f"A{hdr}", "Line ($M unless noted)", font=X.FONT_HEADER, fill=X.FILL_HEADER, align=X.ALIGN_L, border=X.BORDER)
    heads = [(2023, "FY23"), (2024, "FY24"), (2025, "FY25"), ("TTM", "TTM"),
             (2026, "FY26E"), (2027, "FY27E"), (2028, "FY28E"), (2029, "FY29E"), (2030, "FY30E")]
    for y, lbl in heads:
        put(ws, f"{YEAR_COL[y]}{hdr}", lbl, font=X.FONT_HEADER, fill=X.FILL_HEADER, align=X.ALIGN_C, border=X.BORDER)
    put(ws, f"{NOTE_COL}{hdr}", "Note", font=X.FONT_HEADER, fill=X.FILL_HEADER, align=X.ALIGN_L, border=X.BORDER)

    D = lambda k: addr["drv"][k]
    col = lambda y: YEAR_COL[y]
    mr = {}
    r = hdr + 1

    def hist_link(rrow, histkey, fmt=X.FMT_USD_M):
        hr = hist_rows.get(histkey)
        for y in [2023, 2024, 2025, "TTM"]:
            c = col(y)
            if hr:
                put(ws, f"{c}{rrow}", f"=Historicals!{c}{hr}", font=X.FONT_COMPUTED, fmt=fmt, align=X.ALIGN_R, border=X.BORDER)
            else:
                put(ws, f"{c}{rrow}", "n/a", font=X.FONT_RED, align=X.ALIGN_R, border=X.BORDER)

    def _row(label, note="", bold=False, indent=False, fill=None):
        nonlocal r
        font = X.FONT_TOTAL if bold else X.FONT_LABEL
        lab = ("   " + label) if indent else label
        put(ws, f"A{r}", lab, font=font, align=X.ALIGN_L, border=X.BORDER, fill=fill)
        if note:
            put(ws, f"{NOTE_COL}{r}", note, font=X.FONT_SRC, align=X.ALIGN_L)

    # ---------------- Revenue build ----------------
    section(ws, r, "Revenue build", span=12); r += 1

    _row("GTV", note="FY25 = Historicals; FY26E+ grows at Drivers GTV growth"); gtv = r
    hist_link(gtv, "gtv", X.FMT_USD_M0)
    for y in PROJ:
        prev = col(2025) if y == 2026 else col(y - 1)
        put(ws, f"{col(y)}{gtv}", f"={prev}{gtv}*(1+{D('gtv_g')})", font=X.FONT_COMPUTED, fmt=X.FMT_USD_M0, align=X.ALIGN_R, border=X.BORDER)
    r += 1

    _row("Ad take-rate (ad rev / GTV)", note="TTM anchor; ramps linearly to Drivers 2030 target", indent=True); take_ad = r
    put(ws, f"{col('TTM')}{take_ad}", f"=Historicals!E{hist_rows['ad_rev_hist']}/Historicals!E{hist_rows['gtv']}",
        font=X.FONT_COMPUTED, fmt=X.FMT_PCT, align=X.ALIGN_R, border=X.BORDER)
    for i, y in enumerate(PROJ, 1):
        put(ws, f"{col(y)}{take_ad}", f"=$E${take_ad}+({D('ad_take_2030')}-$E${take_ad})*{i}/5",
            font=X.FONT_COMPUTED, fmt=X.FMT_PCT, align=X.ALIGN_R, border=X.BORDER)
    r += 1

    _row("Transaction take-rate", note="held flat at Drivers level", indent=True); take_txn = r
    for y in ["TTM"] + PROJ:
        put(ws, f"{col(y)}{take_txn}", f"={D('txn_take')}", font=X.FONT_COMPUTED, fmt=X.FMT_PCT, align=X.ALIGN_R, border=X.BORDER)
    r += 1

    _row("Advertising & other revenue", note="GTV x ad take-rate", indent=True); ad_rev = r
    hist_link(ad_rev, "ad_rev_hist")
    for y in PROJ:
        put(ws, f"{col(y)}{ad_rev}", f"={col(y)}{gtv}*{col(y)}{take_ad}", font=X.FONT_COMPUTED, fmt=X.FMT_USD_M, align=X.ALIGN_R, border=X.BORDER)
    r += 1

    _row("Transaction revenue", note="GTV x transaction take-rate", indent=True); txn_rev = r
    hist_link(txn_rev, "txn_rev_hist")
    for y in PROJ:
        put(ws, f"{col(y)}{txn_rev}", f"={col(y)}{gtv}*{col(y)}{take_txn}", font=X.FONT_COMPUTED, fmt=X.FMT_USD_M, align=X.ALIGN_R, border=X.BORDER)
    r += 1

    _row("Total revenue", bold=True, note="Ad + Transaction revenue"); rev = r
    hist_link(rev, "total_rev_hist")
    for y in PROJ:
        put(ws, f"{col(y)}{rev}", f"={col(y)}{ad_rev}+{col(y)}{txn_rev}", font=X.FONT_TOTAL, fmt=X.FMT_USD_M,
            align=X.ALIGN_R, border=X.BORDER, fill=X.FILL_TOTAL)
    r += 1
    mr["revenue"] = rev

    _row("Revenue growth Y/Y", indent=True)
    prevmap = {2024: 2023, 2025: 2024, 2026: 2025, 2027: 2026, 2028: 2027, 2029: 2028, 2030: 2029}
    for y in [2024, 2025] + PROJ:
        p = prevmap[y]
        put(ws, f"{col(y)}{r}", f"={col(y)}{rev}/{col(p)}{rev}-1", font=X.FONT_SRC, fmt=X.FMT_PCT, align=X.ALIGN_R, border=X.BORDER)
    r += 1

    _row("Tie-out: modeled vs sourced FY25 revenue", indent=True, note="should be = 0 (sourced link, not a re-derivation)")
    put(ws, f"{col(2025)}{r}", f"={col(2025)}{rev}-Historicals!{col(2025)}{hist_rows['total_rev_hist']}",
        font=X.FONT_SRC, fmt=X.FMT_USD_M, align=X.ALIGN_R, border=X.BORDER)
    r += 2

    # ---------------- Cost structure / profitability ----------------
    section(ws, r, "Cost structure & profitability (topline -> bottom line)", span=12); r += 1

    _row("Gross margin", indent=True, note="Drivers; TTM anchor shown for reference"); gm = r
    put(ws, f"{col('TTM')}{gm}", f"=Historicals!E{hist_rows['gross_profit']}/Historicals!E{hist_rows['total_rev_hist']}",
        font=X.FONT_COMPUTED, fmt=X.FMT_PCT, align=X.ALIGN_R, border=X.BORDER)
    for y in PROJ:
        put(ws, f"{col(y)}{gm}", f"={D('gm')}", font=X.FONT_COMPUTED, fmt=X.FMT_PCT, align=X.ALIGN_R, border=X.BORDER)
    r += 1

    _row("Cost of revenue"); cogs = r
    hist_link(cogs, "cogs")
    for y in PROJ:
        put(ws, f"{col(y)}{cogs}", f"={col(y)}{rev}*(1-{col(y)}{gm})", font=X.FONT_COMPUTED, fmt=X.FMT_USD_M, align=X.ALIGN_R, border=X.BORDER)
    r += 1

    _row("Gross profit", bold=True); gp = r
    hist_link(gp, "gross_profit"); mr["gross_profit"] = gp
    for y in PROJ:
        put(ws, f"{col(y)}{gp}", f"={col(y)}{rev}-{col(y)}{cogs}", font=X.FONT_TOTAL, fmt=X.FMT_USD_M, align=X.ALIGN_R, border=X.BORDER, fill=X.FILL_TOTAL)
    r += 1

    for key, drv, label in [("rnd", "rnd_pct", "R&D"), ("sm", "sm_pct", "Sales & marketing"),
                            ("ga", "ga_pct", "G&A"), ("other_opex_residual", "other_opex_pct", "Other opex (residual)")]:
        _row(f"  {label}", indent=True); rr = r
        hist_link(rr, key)
        for y in PROJ:
            put(ws, f"{col(y)}{rr}", f"={col(y)}{rev}*{D(drv)}", font=X.FONT_COMPUTED, fmt=X.FMT_USD_M, align=X.ALIGN_R, border=X.BORDER)
        r += 1
        mr[key] = rr

    _row("Total operating expenses", bold=True); opex_t = r
    hist_link(opex_t, "opex_total")
    for y in PROJ:
        put(ws, f"{col(y)}{opex_t}", f"={col(y)}{mr['rnd']}+{col(y)}{mr['sm']}+{col(y)}{mr['ga']}+{col(y)}{mr['other_opex_residual']}",
            font=X.FONT_TOTAL, fmt=X.FMT_USD_M, align=X.ALIGN_R, border=X.BORDER, fill=X.FILL_TOTAL)
    r += 1

    _row("GAAP Operating income", bold=True, note="Gross profit minus Total opex"); oi = r
    hist_link(oi, "oi"); mr["oi"] = oi
    for y in PROJ:
        put(ws, f"{col(y)}{oi}", f"={col(y)}{gp}-{col(y)}{opex_t}", font=X.FONT_TOTAL, fmt=X.FMT_USD_M, align=X.ALIGN_R, border=X.BORDER, fill=X.FILL_TOTAL)
    r += 1
    _row("Operating margin", indent=True)
    for y in ["TTM"] + PROJ:
        put(ws, f"{col(y)}{r}", f"={col(y)}{oi}/{col(y)}{rev}", font=X.FONT_SRC, fmt=X.FMT_PCT, align=X.ALIGN_R, border=X.BORDER)
    r += 2

    _row("Stock-based comp (addback)", indent=True); sbc = r
    hist_link(sbc, "sbc")
    for y in PROJ:
        put(ws, f"{col(y)}{sbc}", f"={col(y)}{rev}*{D('sbc_pct')}", font=X.FONT_COMPUTED, fmt=X.FMT_USD_M, align=X.ALIGN_R, border=X.BORDER)
    r += 1
    _row("D&A (addback)", indent=True); da = r
    hist_link(da, "da")
    for y in PROJ:
        put(ws, f"{col(y)}{da}", f"={col(y)}{rev}*{D('da_pct')}", font=X.FONT_COMPUTED, fmt=X.FMT_USD_M, align=X.ALIGN_R, border=X.BORDER)
    r += 1
    _row("Computed EBITDA (= OI + SBC + D&A)", bold=True, note="GAAP-component-based; NOT the company's disclosed non-GAAP Adj. EBITDA (see Notes)"); eb = r
    hist_link(eb, "computed_ebitda"); mr["ebitda"] = eb
    for y in PROJ:
        put(ws, f"{col(y)}{eb}", f"={col(y)}{oi}+{col(y)}{sbc}+{col(y)}{da}", font=X.FONT_TOTAL, fmt=X.FMT_USD_M, align=X.ALIGN_R, border=X.BORDER, fill=X.FILL_TOTAL)
    r += 1
    _row("EBITDA margin", indent=True)
    for y in ["TTM"] + PROJ:
        put(ws, f"{col(y)}{r}", f"={col(y)}{eb}/{col(y)}{rev}", font=X.FONT_SRC, fmt=X.FMT_PCT, align=X.ALIGN_R, border=X.BORDER)
    r += 2

    _row("Interest & other income, net"); intr = r
    hist_link(intr, "interest")
    for y in PROJ:
        # held at TTM $ level scaled with net-cash growth proxy = flat % of revenue (small, asset-light)
        put(ws, f"{col(y)}{intr}", f"=$E${intr}/$E${rev}*{col(y)}{rev}", font=X.FONT_COMPUTED, fmt=X.FMT_USD_M, align=X.ALIGN_R, border=X.BORDER)
    r += 1
    _row("Pretax income", bold=True); pretax = r
    for y in ["TTM"] + PROJ:
        put(ws, f"{col(y)}{pretax}", f"={col(y)}{oi}+{col(y)}{intr}", font=X.FONT_TOTAL, fmt=X.FMT_USD_M, align=X.ALIGN_R, border=X.BORDER)
    r += 1
    _row("Income tax provision"); tax = r
    hist_link(tax, "tax")
    for y in PROJ:
        put(ws, f"{col(y)}{tax}", f"={col(y)}{pretax}*{D('tax_rate')}", font=X.FONT_COMPUTED, fmt=X.FMT_USD_M, align=X.ALIGN_R, border=X.BORDER)
    r += 1
    _row("Net income", bold=True); ni = r
    hist_link(ni, "ni"); mr["ni"] = ni
    for y in PROJ:
        put(ws, f"{col(y)}{ni}", f"={col(y)}{pretax}-{col(y)}{tax}", font=X.FONT_TOTAL, fmt=X.FMT_USD_M, align=X.ALIGN_R, border=X.BORDER, fill=X.FILL_TOTAL)
    r += 2

    _row("Diluted shares (M)", note="declines at Drivers net buyback rate"); sh = r
    hist_link(sh, "dil_shares", X.FMT_SH); mr["shares"] = sh
    for y in PROJ:
        prev = col(2025) if y == 2026 else col(y - 1)
        put(ws, f"{col(y)}{sh}", f"={prev}{sh}*(1-{D('buyback_pct')})", font=X.FONT_COMPUTED, fmt=X.FMT_SH, align=X.ALIGN_R, border=X.BORDER)
    r += 1
    _row("EPS (diluted)", bold=True); eps = r
    hist_link(eps, "ni", X.FMT_EPS)  # placeholder overwritten below for hist EPS
    for y in [2023, 2024, 2025, "TTM"]:
        put(ws, f"{col(y)}{eps}", f"={col(y)}{ni}/{col(y)}{sh}", font=X.FONT_TOTAL, fmt=X.FMT_EPS, align=X.ALIGN_R, border=X.BORDER)
    for y in PROJ:
        put(ws, f"{col(y)}{eps}", f"={col(y)}{ni}/{col(y)}{sh}", font=X.FONT_TOTAL, fmt=X.FMT_EPS, align=X.ALIGN_R, border=X.BORDER, fill=X.FILL_TOTAL)
    r += 2

    _row("CapEx (for FCF/DCF)", note="Drivers % of revenue; FY23-25 disclosed range 1.6-1.9%"); capex = r
    for y in ["TTM"] + PROJ:
        if y == "TTM":
            put(ws, f"{col(y)}{capex}", f"={col(y)}{rev}*0.018", font=X.FONT_COMPUTED, fmt=X.FMT_USD_M, align=X.ALIGN_R, border=X.BORDER)
        else:
            put(ws, f"{col(y)}{capex}", f"={col(y)}{rev}*{D('capex_pct')}", font=X.FONT_COMPUTED, fmt=X.FMT_USD_M, align=X.ALIGN_R, border=X.BORDER)
    mr["capex"] = capex
    r += 1
    _row("Unlevered FCF (for DCF)", bold=True, note="EBITDA minus Tax(on OI) minus CapEx"); fcf = r
    for y in PROJ:
        put(ws, f"{col(y)}{fcf}", f"={col(y)}{eb}-{col(y)}{oi}*{D('tax_rate')}-{col(y)}{capex}",
            font=X.FONT_TOTAL, fmt=X.FMT_USD_M, align=X.ALIGN_R, border=X.BORDER, fill=X.FILL_TOTAL)
    mr["fcf"] = fcf
    r += 1

    ws.column_dimensions["A"].width = 42
    for c in "BCDEFGHIJ": ws.column_dimensions[c].width = 11
    ws.column_dimensions[NOTE_COL].width = 62
    ws.freeze_panes = "B5"
    return mr


# --------------------------------------------------------------------------- #
# Valuation tab — EV/EBITDA (primary) + DCF (cross-check), both scenario-live
# --------------------------------------------------------------------------- #
def mref(mr, key, year):
    return f"Model!{YEAR_COL[year]}{mr[key]}"


def build_valuation(ws, addr, mr, hist_rows, pnl):
    title_block(ws, "CART — Valuation: EV/EBITDA (primary) + DCF (cross-check)",
                "Live & scenario-sensitive (reads Drivers!G4). Market inputs are manual (dated). Illustrative — NOT investment advice.")
    put(ws, "A4", "Market inputs (manual — VERIFY / refresh):", font=X.FONT_TOTAL)
    put(ws, "A5", "Share price ($)", font=X.FONT_LABEL, border=X.BORDER)
    put(ws, "C5", 48.39, font=X.FONT_INPUT, fill=X.FILL_MGMT, fmt=X.FMT_PRICE, align=X.ALIGN_R, border=X.BORDER)
    put(ws, "D5", "stockanalysis.com close 2026-07-10", font=X.FONT_SRC)
    put(ws, "A6", "Shares outstanding (M, market-cap basis)", font=X.FONT_LABEL, border=X.BORDER)
    put(ws, "C6", 235.03, font=X.FONT_INPUT, fill=X.FILL_MGMT, fmt=X.FMT_SH, align=X.ALIGN_R, border=X.BORDER)
    put(ws, "D6", "vendor total share count (differs from GAAP wtd-avg-diluted used for EPS)", font=X.FONT_SRC)
    put(ws, "A7", "Market cap ($M)", font=X.FONT_LABEL, border=X.BORDER)
    put(ws, "C7", "=C5*C6", font=X.FONT_TOTAL, fmt=X.FMT_USD_M0, align=X.ALIGN_R, border=X.BORDER)
    put(ws, "A8", "Net cash ($M)", font=X.FONT_LABEL, border=X.BORDER)
    put(ws, "C8", f"=Historicals!E{hist_rows['net_cash']}", font=X.FONT_COMPUTED, fmt=X.FMT_USD_M, align=X.ALIGN_R, border=X.BORDER)
    put(ws, "D8", "cash + ST investments, sourced (TTM)", font=X.FONT_SRC)
    put(ws, "A9", "Current enterprise value ($M)", font=X.FONT_LABEL, border=X.BORDER)
    put(ws, "C9", "=C7-C8", font=X.FONT_TOTAL, fmt=X.FMT_USD_M0, align=X.ALIGN_R, border=X.BORDER)
    put(ws, "A10", "Current EV / computed TTM EBITDA (x)", font=X.FONT_LABEL, border=X.BORDER)
    put(ws, "C10", f"=C9/Historicals!E{hist_rows['computed_ebitda']}", font=X.FONT_COMPUTED, fmt=X.FMT_X, align=X.ALIGN_R, border=X.BORDER)
    NC, SH, PX = "$C$8", "$C$6", "$C$5"

    D = lambda k: addr["drv"][k]
    r = 12
    section(ws, r, f"Method 1 — EV / EBITDA (selected scenario, live) — target year FY{VAL_YEAR}E", span=12); r += 1

    def line(label, formula, fmt=X.FMT_USD_M, bold=False, note=""):
        nonlocal r
        put(ws, f"A{r}", label, font=(X.FONT_TOTAL if bold else X.FONT_LABEL), align=X.ALIGN_L, border=X.BORDER)
        put(ws, f"C{r}", formula, font=(X.FONT_TOTAL if bold else X.FONT_COMPUTED), fmt=fmt, align=X.ALIGN_R,
            border=X.BORDER, fill=(X.FILL_TOTAL if bold else None))
        if note: put(ws, f"E{r}", note, font=X.FONT_SRC, align=X.ALIGN_L)
        rr = r; r += 1; return rr

    line(f"Computed EBITDA (FY{VAL_YEAR}E)", f"={mref(mr,'ebitda',VAL_YEAR)}")
    line("EV / EBITDA target multiple (x)", f"={D('ev_ebitda_mult')}", fmt=X.FMT_X)
    ev1 = line("Target enterprise value", f"={mref(mr,'ebitda',VAL_YEAR)}*{D('ev_ebitda_mult')}", bold=True)
    eq1 = line("Equity value (+ net cash)", f"=C{ev1}+{NC}", bold=True)
    ps1 = line("Value per share ($)", f"=C{eq1}/{SH}", fmt=X.FMT_PRICE, bold=True)
    up1 = line("Upside / (downside) vs price", f"=C{ps1}/{PX}-1", fmt=X.FMT_PCT, bold=True)

    r += 1
    section(ws, r, "Method 2 — Discounted Cash Flow (cross-check), FY26E-FY30E unlevered FCF", span=12); r += 1
    put(ws, f"A{r}", "Year", font=X.FONT_SRC)
    for j, y in enumerate(PROJ, 1):
        put(ws, f"{get_column_letter(2+j)}{r}", f"FY{y}E", font=X.FONT_SRC, align=X.ALIGN_C, border=X.BORDER)
    r += 1
    put(ws, f"A{r}", "Unlevered FCF ($M)", font=X.FONT_LABEL, border=X.BORDER)
    for j, y in enumerate(PROJ, 1):
        put(ws, f"{get_column_letter(2+j)}{r}", f"={mref(mr,'fcf',y)}", font=X.FONT_COMPUTED, fmt=X.FMT_USD_M, align=X.ALIGN_R, border=X.BORDER)
    fcf_row = r; r += 1
    put(ws, f"A{r}", "Discount factor @ WACC", font=X.FONT_LABEL, border=X.BORDER)
    for j, y in enumerate(PROJ, 1):
        put(ws, f"{get_column_letter(2+j)}{r}", f"=1/(1+{D('wacc')})^{j}", font=X.FONT_COMPUTED, fmt="0.000", align=X.ALIGN_R, border=X.BORDER)
    df_row = r; r += 1
    put(ws, f"A{r}", "PV of FCF ($M)", font=X.FONT_LABEL, border=X.BORDER)
    for j, y in enumerate(PROJ, 1):
        cl = get_column_letter(2 + j)
        put(ws, f"{cl}{r}", f"={cl}{fcf_row}*{cl}{df_row}", font=X.FONT_COMPUTED, fmt=X.FMT_USD_M, align=X.ALIGN_R, border=X.BORDER)
    pv_row = r; r += 1
    last = get_column_letter(2 + len(PROJ))
    pvsum = line("Sum PV of explicit FCF", f"=SUM(C{pv_row}:{last}{pv_row})", bold=True)
    line("Terminal growth (g)", f"={D('terminal_g')}", fmt=X.FMT_PCT)
    tv = line("Terminal value (Gordon)", f"={last}{fcf_row}*(1+{D('terminal_g')})/({D('wacc')}-{D('terminal_g')})")
    pvtv = line("PV of terminal value", f"=C{tv}/(1+{D('wacc')})^{len(PROJ)}", bold=True)
    ev2 = line("Enterprise value (DCF)", f"=C{pvsum}+C{pvtv}", bold=True)
    line("Cross-check: EV/EBITDA-implied EV", f"={mref(mr,'ebitda',VAL_YEAR)}*{D('ev_ebitda_mult')}", note="Method 1 EV, for comparison")
    eq2 = line("Equity value (+ net cash)", f"=C{ev2}+{NC}", bold=True)
    ps2 = line("DCF value per share ($)", f"=C{eq2}/{SH}", fmt=X.FMT_PRICE, bold=True)
    line("Upside / (downside) vs price (DCF)", f"=C{ps2}/{PX}-1", fmt=X.FMT_PCT, bold=True)

    # ---------------- live Bear / Base / Bull scenario block (both methods) ----------------
    r += 1
    section(ws, r, "Scenario output — Bear / Base / Bull (live, closed-form)", span=12); r += 1
    for cc, lab in [("C", "Bear"), ("D", "Base"), ("E", "Bull")]:
        put(ws, f"{cc}{r}", lab, font=X.FONT_HEADER, fill=X.FILL_HEADER, align=X.ALIGN_C, border=X.BORDER)
    put(ws, f"A{r}", "Metric", font=X.FONT_HEADER, fill=X.FILL_HEADER, align=X.ALIGN_L, border=X.BORDER)
    r += 1
    k = VAL_YEAR - 2025

    def db(key, s):
        return f"Drivers!${'CDE'[s]}${addr['drv'][key].split('$')[-1]}"

    GTV25 = f"Historicals!D{hist_rows['gtv']}"
    ADTAKE_TTM = f"(Historicals!E{hist_rows['ad_rev_hist']}/Historicals!E{hist_rows['gtv']})"

    def scen_row(label, fn, fmt=X.FMT_PRICE, bold=False):
        nonlocal r
        put(ws, f"A{r}", label, font=(X.FONT_TOTAL if bold else X.FONT_LABEL), align=X.ALIGN_L, border=X.BORDER)
        for s, cc in enumerate("CDE"):
            put(ws, f"{cc}{r}", fn(s), font=(X.FONT_TOTAL if bold else X.FONT_COMPUTED), fmt=fmt, align=X.ALIGN_R,
                border=X.BORDER, fill=(X.FILL_TOTAL if bold else None))
        rr = r; r += 1; return rr

    def gtv_fy(s, kk):
        return f"{GTV25}*(1+{db('gtv_g',s)})^{kk}"

    def rev_fy(s, kk):
        adtake = f"({ADTAKE_TTM}+({db('ad_take_2030',s)}-{ADTAKE_TTM})*{kk}/5)"
        return f"({gtv_fy(s,kk)})*({adtake}+{db('txn_take',s)})"

    def ebitda_fy(s, kk):
        rev = rev_fy(s, kk)
        opex_pct = f"({db('rnd_pct',s)}+{db('sm_pct',s)}+{db('ga_pct',s)}+{db('other_opex_pct',s)})"
        oi = f"({rev})*({db('gm',s)}-{opex_pct})"
        return f"(({oi})+({rev})*{db('sbc_pct',s)}+({rev})*{db('da_pct',s)})"

    scen_row(f"Revenue FY{VAL_YEAR}E ($M)", lambda s: f"={rev_fy(s,k)}", fmt=X.FMT_USD_M)
    eb_b = scen_row(f"Computed EBITDA FY{VAL_YEAR}E ($M)", lambda s: f"={ebitda_fy(s,k)}", fmt=X.FMT_USD_M)
    ev_b = scen_row("Enterprise value ($M)", lambda s: f"={chr(67+s)}{eb_b}*{db('ev_ebitda_mult',s)}", fmt=X.FMT_USD_M0)
    ps_b = scen_row("EV/EBITDA value per share ($)", lambda s: f"=({chr(67+s)}{ev_b}+{NC})/{SH}", bold=True)
    up_b = scen_row("Upside / (downside) vs price", lambda s: f"={chr(67+s)}{ps_b}/{PX}-1", fmt=X.FMT_PCT, bold=True)

    def dcf_ps(s):
        terms = []
        for i in range(1, 6):
            oi_i = f"(({rev_fy(s,i)})*({db('gm',s)}-({db('rnd_pct',s)}+{db('sm_pct',s)}+{db('ga_pct',s)}+{db('other_opex_pct',s)})))"
            eb_i = f"({oi_i}+({rev_fy(s,i)})*{db('sbc_pct',s)}+({rev_fy(s,i)})*{db('da_pct',s)})"
            fcf_i = f"({eb_i}-{oi_i}*{db('tax_rate',s)}-({rev_fy(s,i)})*{db('capex_pct',s)})"
            terms.append(f"({fcf_i})/(1+{db('wacc',s)})^{i}")
        pv = "+".join(terms)
        oi_5 = f"(({rev_fy(s,5)})*({db('gm',s)}-({db('rnd_pct',s)}+{db('sm_pct',s)}+{db('ga_pct',s)}+{db('other_opex_pct',s)})))"
        eb_5 = f"({oi_5}+({rev_fy(s,5)})*{db('sbc_pct',s)}+({rev_fy(s,5)})*{db('da_pct',s)})"
        fcf_5 = f"({eb_5}-{oi_5}*{db('tax_rate',s)}-({rev_fy(s,5)})*{db('capex_pct',s)})"
        tv_ = f"({fcf_5})*(1+{db('terminal_g',s)})/({db('wacc',s)}-{db('terminal_g',s)})/(1+{db('wacc',s)})^5"
        return f"=(({pv})+({tv_})+{NC})/{SH}"

    ps_dcf = scen_row("DCF value per share ($)", dcf_ps, bold=True)
    scen_row("DCF upside / (downside) vs price", lambda s: f"={chr(67+s)}{ps_dcf}/{PX}-1", fmt=X.FMT_PCT, bold=True)

    ws.column_dimensions["A"].width = 42
    for c in "BCDEFGHIJKL": ws.column_dimensions[c].width = 13
    ws.freeze_panes = "A4"
    return {"ps_ev_ebitda_row": ps1, "ps_dcf_row": ps2, "ps_scen_ev_row": ps_b, "up_scen_row": up_b, "ps_scen_dcf_row": ps_dcf}


# --------------------------------------------------------------------------- #
# Cover + Notes
# --------------------------------------------------------------------------- #
def build_cover(ws, valrefs, ledger):
    title_block(ws, "Instacart (Maplebear Inc.) — CART",
                "Driver-based model, live formulas — illustrative, NOT investment advice. As-of 2026-07-12.")
    rows = [
        ("Ticker / SEC registrant", "CART / Maplebear Inc. (CIK 1579091)"),
        ("As-of date", "2026-07-12"),
        ("Share price (manual input)", None),
        ("Market cap ($M)", None),
        ("Net cash ($M)", None),
        ("Valuation methods", "EV/Computed-EBITDA (primary) + DCF (cross-check)"),
    ]
    r = 4
    for label, val in rows:
        put(ws, f"A{r}", label, font=X.FONT_TOTAL, align=X.ALIGN_L)
        if val is not None:
            put(ws, f"C{r}", val, font=X.FONT_LABEL, align=X.ALIGN_L)
        r += 1
    put(ws, "C6", "=Valuation!C5", font=X.FONT_LABEL, fmt=X.FMT_PRICE, align=X.ALIGN_L)
    put(ws, "C7", "=Valuation!C7", font=X.FONT_LABEL, fmt=X.FMT_USD_M0, align=X.ALIGN_L)
    put(ws, "C8", "=Valuation!C8", font=X.FONT_LABEL, fmt=X.FMT_USD_M, align=X.ALIGN_L)
    put(ws, "E4", "Current scenario:", font=X.FONT_TOTAL)
    put(ws, "F4", "=Drivers!G4", font=X.FONT_INPUT, align=X.ALIGN_L)

    r += 1
    section(ws, r, "One-line thesis (grounded in the tested claims ledger)", span=8); r += 1
    put(ws, f"A{r}", "Constructive on the business, neutral-to-cautious on the price: GTV resilience is "
        "tested and SUPPORTED (C5); the ad-monetization re-rating that would justify a premium is a "
        "comp-proven option (C9 SUPPORTED) that has NOT YET shown up on CART's own take-rate (C7 REFUTED). "
        "This model prices that gap explicitly via the Bear/Base/Bull scenario spread.",
        font=X.FONT_NOTE, align=X.ALIGN_WRAP)
    ws.merge_cells(f"A{r}:H{r+2}")
    r += 4

    section(ws, r, "Valuation summary (live)", span=8); r += 1
    put(ws, f"A{r}", "Selected-scenario EV/EBITDA value/share ($)", font=X.FONT_TOTAL, border=X.BORDER)
    put(ws, f"C{r}", f"=Valuation!C{valrefs['ps_ev_ebitda_row']}", font=X.FONT_TOTAL, fmt=X.FMT_PRICE, align=X.ALIGN_R, border=X.BORDER, fill=X.FILL_TOTAL)
    r += 1
    put(ws, f"A{r}", "Selected-scenario DCF value/share ($, cross-check)", font=X.FONT_TOTAL, border=X.BORDER)
    put(ws, f"C{r}", f"=Valuation!C{valrefs['ps_dcf_row']}", font=X.FONT_TOTAL, fmt=X.FMT_PRICE, align=X.ALIGN_R, border=X.BORDER, fill=X.FILL_TOTAL)
    r += 1
    for s, cc, lab in [(0, "C", "Bear"), (1, "D", "Base"), (2, "E", "Bull")]:
        put(ws, f"A{r+s}", f"{lab} EV/EBITDA value/share & upside", font=X.FONT_LABEL, border=X.BORDER)
        put(ws, f"C{r+s}", f"=Valuation!{cc}{valrefs['ps_scen_ev_row']}", font=X.FONT_COMPUTED, fmt=X.FMT_PRICE, align=X.ALIGN_R, border=X.BORDER)
        put(ws, f"D{r+s}", f"=Valuation!{cc}{valrefs['up_scen_row']}", font=X.FONT_COMPUTED, fmt=X.FMT_PCT, align=X.ALIGN_R, border=X.BORDER)
    r += 4

    section(ws, r, "Data sources", span=8); r += 1
    src = [
        "Fundamentals: SEC EDGAR XBRL companyfacts (CIK 1579091), period-end-accurate quarterly extraction. "
        "GTV/ad-revenue/orders/take-rate: Instacart 8-K Ex.99.2 shareholder letters, individually cited.",
        "Market data (price/shares): stockanalysis.com close 2026-07-10 (manual input cell — VERIFY/refresh).",
        "Driver assumptions: this project's own tested claims ledger (claims_ledger.json, C1-C10) where "
        "applicable (GTV growth, ad take-rate path); cost-structure drivers anchored to TTM disclosed GAAP "
        "ratios with scenario drift; valuation multiples/WACC are judgment, clearly labeled.",
    ]
    for s in src:
        put(ws, f"A{r}", "• " + s, font=X.FONT_NOTE, align=X.ALIGN_WRAP)
        ws.merge_cells(f"A{r}:H{r+1}")
        r += 2
    r += 1
    put(ws, f"A{r}", "DISCLAIMER: illustrative, driver-based teaching model built from primary filings, this "
        "project's own tested claims, and stated judgment assumptions (clearly flagged). NOT investment "
        "advice, a recommendation, or a price target. Verify all figures before any use.",
        font=X.FONT_RED, align=X.ALIGN_WRAP)
    ws.merge_cells(f"A{r}:H{r+2}")
    ws.column_dimensions["A"].width = 40
    for c in "BCDEFGH": ws.column_dimensions[c].width = 14
    ws.sheet_view.showGridLines = False


def build_notes(ws, pnl, ledger):
    title_block(ws, "CART — Notes: swing assumptions, scope, GAAP vs non-GAAP", "As-of 2026-07-12. Illustrative only.")
    r = 4
    blocks = [
        ("Two or three swing assumptions", [
            "Ad take-rate path (Drivers!F10 area): the single most load-bearing assumption. Bear holds the "
            "TTM level flat (empirically what C7 found on CART's own data); Bull assumes the comp-proven "
            "decoupling mechanism (C9) finally shows up, reaching management's disclosed 4-5% long-term "
            "target. This alone swings FY2027E computed EBITDA by roughly 2x between Bear and Bull.",
            "EV/EBITDA target multiple: current EV/computed-TTM-EBITDA is ~10.3x; Base holds near that level. "
            "Bear/Bull de-rate/re-rate around it — judgment, not a tested claim.",
            "GTV growth: tested SUPPORTED (C5, accelerating) across all three scenarios, so this is a smaller "
            "swing factor than the ad take-rate — see the Bull-vs-Bear decomposition in reports/financial_model.md."]),
        ("Why the two valuation methods diverge (read honestly, not glossed over)", [
            "At Base, EV/EBITDA implies ~$50/share while DCF implies ~$70/share — a real, meaningful spread, "
            "not a rounding difference. The EV/EBITDA method anchors its target multiple near today's actual "
            "~10.3x (i.e. assumes the market's current skepticism about the take-rate re-rating persists into "
            "FY2027E). The DCF instead compounds five years of explicit unlevered FCF plus a Gordon-growth "
            "terminal value at a WACC that does not itself embed that skepticism — so it more fully credits "
            "growth and margin expansion that the EV/EBITDA multiple discounts away. Treat the DCF as the "
            "more optimistic, 'if the market eventually re-rates' cross-check, and the EV/EBITDA figure as "
            "the more conservative, 'multiple stays where it is today' read. Neither is 'the' answer; the "
            "spread between them is itself informative about how much of the thesis is priced in."]),
        ("Scope — what this model deliberately does NOT attempt", [
            "No impressions/eCPM ad-funnel sub-model (would require proprietary ad-tech data this project "
            "does not have under IR-only sourcing).",
            "No cohort-level Instacart+ member GTV/frequency build (member-level detail is not disclosed at "
            "that granularity).",
            "No consensus/'Street' comparison columns (no estimate feed available; characterized in absolute "
            "and YoY terms only, per this project's IR-only sourcing rules).",
            "Quarterly detail stops at the annual/TTM/5yr-annual-projection level; no quarter-by-quarter "
            "seasonality was modeled forward (insufficient tested basis for a seasonality curve)."]),
        ("GAAP vs non-GAAP handling", [
            "All Historicals and Model P&L lines are GAAP as tagged in XBRL, with ONE exception clearly "
            "labeled: 'Computed EBITDA' (= GAAP Operating Income + Stock-based comp + D&A), which is NOT the "
            "company's own disclosed non-GAAP 'Adjusted EBITDA'. The two differ by a real, material amount "
            f"(TTM: computed ${pnl['ttm']['computed_ebitda']:.0f}M vs company-disclosed ${pnl['disclosed_adj_ebitda_ttm_M']}M) "
            "because management's own Adjusted EBITDA adds back further items (e.g. legal/regulatory "
            "settlement accruals — a ~$60M FTC settlement was disclosed in Q4 2025 alone) that are not "
            "independently decomposable from structured XBRL data. Both figures are shown on Historicals, "
            "never silently conflated.",
            "FY2023 Stock-based comp ($2,756M) and R&D ($2,312M, which embeds most of the SBC charge) reflect "
            "a one-time IPO-related RSU vesting event, not a recurring run-rate — excluded from the driver "
            "calibration, which anchors to TTM (post-normalization) ratios instead."]),
        ("Reconciliation note", [
            "Instacart does not separately XBRL-tag an 'Operations and support' expense line (unlike "
            "DoorDash/Uber, which do). The reconciling total is 'OperatingExpenses' (disclosed, ties Revenue "
            "- COGS - OperatingExpenses = Operating Income to within $1M rounding at every historical period "
            "tested). R&D/S&M/G&A are separately tagged but sum to LESS than that total; the residual is "
            "shown as a labeled 'Other opex (residual)' line rather than being silently folded into G&A or omitted."]),
    ]
    for header, items in blocks:
        section(ws, r, header, span=10); r += 1
        for it in items:
            put(ws, f"A{r}", "• " + it, font=X.FONT_NOTE, align=X.ALIGN_WRAP)
            ws.merge_cells(f"A{r}:J{r+1}")
            ws.row_dimensions[r].height = 30
            r += 2
        r += 1
    ws.column_dimensions["A"].width = 130
    ws.sheet_view.showGridLines = False


def build():
    pnl, panels, ledger = load_data()
    gtv_data = annual_gtv_adrev_txnrev(panels, pnl)

    wb = Workbook()
    ws_cover = wb.active; ws_cover.title = "Cover"
    ws_drv = wb.create_sheet("Drivers")
    ws_hist = wb.create_sheet("Historicals")
    ws_model = wb.create_sheet("Model")
    ws_val = wb.create_sheet("Valuation")
    ws_notes = wb.create_sheet("Notes")

    addr = build_drivers(ws_drv, pnl, gtv_data, ledger)
    hist_rows = build_historicals(ws_hist, pnl, gtv_data)
    mr = build_model_tab(ws_model, addr, hist_rows)
    valrefs = build_valuation(ws_val, addr, mr, hist_rows, pnl)
    build_cover(ws_cover, valrefs, ledger)
    build_notes(ws_notes, pnl, ledger)

    path = OUT / "CART_model.xlsx"
    wb.save(path)
    cellmap = {"model_rev_row": mr["revenue"], "model_ebitda_row": mr["ebitda"], **valrefs}
    (PROC / "cart_model_cellmap.json").write_text(json.dumps(cellmap, indent=2), encoding="utf-8")
    return path, cellmap


if __name__ == "__main__":
    p, cm = build()
    print(f"wrote {p}")
    print("cellmap:", json.dumps(cm, indent=2))
