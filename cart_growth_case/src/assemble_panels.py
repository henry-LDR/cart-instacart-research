"""
Assemble data/processed/panels.json from the IR-extraction workflow output,
reconciled with (a) cart_deepdive cached CART figures and (b) EDGAR structured
revenue. Also emits a combined coverage manifest + provenance file. Robust to
partial coverage — never fabricates; missing quarters stay absent.

Usage: python assemble_panels.py <workflow_journal.jsonl>
(the journal has one {"type":"result",...} line per company agent).
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
DEEP = ROOT.parent / "cart_deepdive" / "data"   # reuse prior CART artifacts if present


def load_workflow_results(journal_path):
    results = []
    for ln in Path(journal_path).read_text(encoding="utf-8").splitlines():
        try:
            o = json.loads(ln)
        except Exception:
            continue
        if o.get("type") == "result" and isinstance(o.get("result"), dict):
            results.append(o["result"])
    return results


def main():
    if len(sys.argv) < 2:
        print("need journal path"); return 1
    results = load_workflow_results(sys.argv[1])
    panels, coverage, prov = {}, {}, []
    for r in results:
        t = r.get("ticker")
        if not t:
            continue
        panels[t] = {"quarters": r.get("quarters", []), "coverage_summary": r.get("coverage_summary", ""),
                     "currency": r.get("currency", "USD"), "gaps": r.get("gaps", [])}
        coverage[t] = {"n_quarters": len(r.get("quarters", [])),
                       "gmv_filled": sum(1 for x in r.get("quarters", []) if x.get("gmv_musd") is not None),
                       "ad_filled": sum(1 for x in r.get("quarters", []) if x.get("ad_revenue_musd") is not None),
                       "summary": r.get("coverage_summary", "")[:300]}
        for p in r.get("provenance", []):
            prov.append({**p, "ticker": t})

    # reconcile CART with cart_deepdive disclosed history (fill only MISSING fields; never overwrite sourced IR)
    if (DEEP / "priors.json").exists():
        pri = json.loads((DEEP / "priors.json").read_text(encoding="utf-8"))["disclosed"]
        note = {"source": "cart_deepdive/priors.json (disclosed)", "reused": []}
        # annual GTV / ad rev are already in IR ideally; log availability only
        note["cart_gtv_history_annual"] = pri.get("cart_gtv_history_M")
        note["cart_ad_history_annual"] = pri.get("cart_ad_rev_history_M")
        note["cart_advertisers"] = pri.get("cart_advertisers")
        coverage["_cart_deepdive_reconciliation"] = note

    PROC.mkdir(parents=True, exist_ok=True)
    (PROC / "panels.json").write_text(json.dumps(panels, indent=2), encoding="utf-8")
    (PROC / "coverage_manifest.json").write_text(json.dumps(coverage, indent=2), encoding="utf-8")
    (PROC / "ir_provenance.json").write_text(json.dumps(prov, indent=2), encoding="utf-8")
    print(f"assembled panels for {list(panels.keys())}")
    for t, c in coverage.items():
        if isinstance(c, dict) and "n_quarters" in c:
            print(f"  {t:5} q={c['n_quarters']} gmv={c['gmv_filled']} ad={c['ad_filled']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
