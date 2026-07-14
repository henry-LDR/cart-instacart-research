"""
Provenance tagging — the honesty backbone of the CART deep-dive.

Every number that enters the analysis is logged with a tier and a source, so a
reviewer (and the automated audit) can see exactly what is observed vs modeled
vs proxied vs unavailable. The hard rule for this project: an incomplete but
honestly-labeled analysis beats a complete but fabricated one.

Tiers
-----
  disclosed    SEC filings / earnings-call transcripts (CART, DASH, UBER).
  benchmark    third-party estimates (eMarketer, Stratably, Skai, price studies, literature).
  modeled      computed here (Monte Carlo, elasticity, valuation). Assumptions logged.
  proxy        stand-in for an unobservable, clearly labeled.
  unavailable  requires paid panels / licensed feeds we do not have. value is None.
"""
from __future__ import annotations

import json
from pathlib import Path

TIERS = {"disclosed", "benchmark", "modeled", "proxy", "unavailable"}


class Provenance:
    """Append-only ledger of provenance-tagged records for one module."""

    def __init__(self, module: str):
        self.module = module
        self.records: list[dict] = []

    def log(self, key, value, tier, source, *, unit="", period="",
            url="", note="", low=None, high=None):
        if tier not in TIERS:
            raise ValueError(f"bad tier {tier!r}; must be one of {sorted(TIERS)}")
        if tier == "unavailable" and value is not None:
            note = (note + " [tier=unavailable but a value was given — check]").strip()
        self.records.append({
            "module": self.module, "key": key, "value": value,
            "low": low, "high": high, "unit": unit, "period": period,
            "tier": tier, "source": source, "url": url, "note": note,
        })
        return value

    # convenience wrappers
    def disclosed(self, key, value, source, **kw):
        return self.log(key, value, "disclosed", source, **kw)

    def benchmark(self, key, value, source, **kw):
        return self.log(key, value, "benchmark", source, **kw)

    def modeled(self, key, value, source="computed here", **kw):
        return self.log(key, value, "modeled", source, **kw)

    def proxy(self, key, value, source, **kw):
        return self.log(key, value, "proxy", source, **kw)

    def unavailable(self, key, source, **kw):
        return self.log(key, None, "unavailable", source, **kw)

    def as_list(self):
        return list(self.records)

    def dump(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(json.dumps(self.records, indent=2), encoding="utf-8")

    def summary(self):
        by = {}
        for r in self.records:
            by[r["tier"]] = by.get(r["tier"], 0) + 1
        return by
