"""Provenance tagging — every figure carries {tier, source, url, as_of}."""
from __future__ import annotations
import json
from pathlib import Path

TIERS = {"disclosed", "benchmark", "modeled", "proxy", "unavailable"}


class Prov:
    def __init__(self, module: str):
        self.module = module
        self.records: list[dict] = []

    def log(self, key, value, tier, source, *, unit="", period="", url="", note="", asof=""):
        assert tier in TIERS, f"bad tier {tier}"
        self.records.append({"module": self.module, "key": key, "value": value, "tier": tier,
                             "source": source, "unit": unit, "period": period, "url": url,
                             "note": note, "as_of": asof})
        return value

    def dump(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(json.dumps(self.records, indent=2), encoding="utf-8")

    def summary(self):
        by = {}
        for r in self.records:
            by[r["tier"]] = by.get(r["tier"], 0) + 1
        return by
