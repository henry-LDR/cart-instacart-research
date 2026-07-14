"""
SEC EDGAR companyfacts fetcher + concept extraction.

Period-end-accurate quarterly extraction: a 10-Q tags BOTH the current quarter
and the prior-year comparative under the SAME fy/fp, so filtering on fy/fp alone
matches two periods and tie-breaking on filed date can silently return the
year-ago number. We disambiguate on the actual period-END date (latest end wins,
then latest filed). Annual (FY) figures group by end-year. All raw responses are
cached to data/raw/edgar/. Descriptive User-Agent required by EDGAR.
"""
from __future__ import annotations
import json
import os
import time
from datetime import date
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "edgar"
RAW.mkdir(parents=True, exist_ok=True)
UA = os.environ.get("EDGAR_UA", "Your Name your.email@example.com")  # SEC requires a descriptive UA; set EDGAR_UA env var
H = {"User-Agent": UA, "Accept-Encoding": "gzip, deflate"}
SLEEP = 0.18

# Verified/known CIKs (resolved from the SEC ticker file; cross-checked).
CIK = {"CART": 1579091, "DASH": 1792789, "UBER": 1543151, "ETSY": 1370637,
       "MELI": 1099590, "EBAY": 1065088, "AMZN": 1018724, "WMT": 104169,
       "PINS": 1506293, "SNAP": 1564408, "ROKU": 1428439,
       # CPG basket
       "PG": 80424, "MDLZ": 1103982, "PEP": 77476, "KO": 21344, "GIS": 40704,
       "KHC": 1637459, "CL": 21665, "KMB": 55785, "CLX": 21076, "CHD": 1739104,
       "CAG": 23217, "KVUE": 1944048}


def _get(url, as_json=True):
    time.sleep(SLEEP)
    r = requests.get(url, headers=H, timeout=45)
    r.raise_for_status()
    return r.json() if as_json else r.text


def resolve_ciks():
    """Refresh CIK map from the SEC ticker file (cache); cross-check known."""
    p = RAW / "company_tickers.json"
    data = _get("https://www.sec.gov/files/company_tickers.json")
    p.write_text(json.dumps(data), encoding="utf-8")
    m = {r["ticker"].upper(): int(r["cik_str"]) for r in data.values()}
    out = {}
    for t in CIK:
        resolved = m.get(t)
        out[t] = {"cik": resolved or CIK[t], "source": "ticker_file" if resolved else "hardcoded",
                  "matches": (resolved == CIK[t]) if resolved else None}
    return out


_RESOLVED = {}


def _resolved_cik(ticker: str) -> int:
    """Authoritative CIK from the cached SEC ticker file; hardcoded only as fallback."""
    global _RESOLVED
    if not _RESOLVED:
        p = RAW / "company_tickers.json"
        data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else _get(
            "https://www.sec.gov/files/company_tickers.json")
        if not p.exists():
            p.write_text(json.dumps(data), encoding="utf-8")
        _RESOLVED = {r["ticker"].upper(): int(r["cik_str"]) for r in data.values()}
    return _RESOLVED.get(ticker.upper(), CIK.get(ticker))


def get_facts(ticker: str) -> dict:
    cik = _resolved_cik(ticker)
    p = RAW / f"{ticker}_facts.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    facts = _get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")
    p.write_text(json.dumps(facts), encoding="utf-8")
    return facts


def _days(s, e):
    if not s or not e:
        return None
    a = date(*map(int, s.split("-"))); b = date(*map(int, e.split("-")))
    return (b - a).days


def _tax(facts, taxonomy="us-gaap"):
    return facts.get("facts", {}).get(taxonomy, {})


def _pick(tax, cands):
    for c in cands:
        if c in tax:
            return c
    return None


def _entries(tax, concept):
    units = tax[concept]["units"]
    for u in ("USD", "shares", "pure", "USD/shares"):
        if u in units:
            return u, units[u]
    k = next(iter(units))
    return k, units[k]


def quarterly_series(facts, cands, taxonomy="us-gaap"):
    """{ 'YYYY-MM-DD'(period end): value } for ~3-month flow facts (10-Q/10-K),
    period-end-accurate (dedupe prior-year comparatives). Q4 is not tagged; derive
    separately if needed. Returns dict + concept used."""
    tax = _tax(facts, taxonomy)
    concept = _pick(tax, cands)
    if concept is None:
        return {}, None
    unit, entries = _entries(tax, concept)
    best = {}  # end -> (filed, val)
    for e in entries:
        if e.get("form") not in ("10-Q", "10-K"):
            continue
        end, start = e.get("end"), e.get("start")
        d = _days(start, end)
        if d is None or not (80 <= d <= 100):  # ~one quarter
            continue
        filed = e.get("filed", "")
        if end not in best or filed > best[end][0]:
            best[end] = (filed, e.get("val"))
    return {k: v[1] for k, v in sorted(best.items())}, concept


def annual_series(facts, cands, taxonomy="us-gaap", min_year=2015, max_year=2026):
    """{year: value} for full-year (FY) flow facts, grouped by end-year, latest filed."""
    tax = _tax(facts, taxonomy)
    concept = _pick(tax, cands)
    if concept is None:
        return {}, None
    unit, entries = _entries(tax, concept)
    out, chosen = {}, {}
    for e in entries:
        end, start = e.get("end"), e.get("start")
        d = _days(start, end)
        if d is None or d < 350:  # full year
            continue
        yr = int(end[:4])
        if not (min_year <= yr <= max_year):
            continue
        filed = e.get("filed", "")
        if yr not in chosen or filed > chosen[yr]:
            out[yr] = e.get("val"); chosen[yr] = filed
    return out, concept


if __name__ == "__main__":
    import sys
    r = resolve_ciks()
    mism = {t: v for t, v in r.items() if v["matches"] is False}
    print("CIK cross-check mismatches:", mism or "none")
    t = sys.argv[1] if len(sys.argv) > 1 else "CART"
    f = get_facts(t)
    rev, c = quarterly_series(f, ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues"])
    print(f"{t} quarterly revenue via {c}: {list(rev.items())[-6:]}")
