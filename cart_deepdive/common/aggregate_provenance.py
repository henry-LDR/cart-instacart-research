"""Aggregate every module's provenance records into one auditable ledger."""
import json, glob, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
recs = []
for f in sorted(glob.glob(str(ROOT/"**"/"out"/"*.json"), recursive=True)):
    d = json.loads(Path(f).read_text(encoding="utf-8"))
    recs += d.get("provenance", [])
tiers = {}
for r in recs: tiers[r["tier"]] = tiers.get(r["tier"],0)+1
out = {"total_records": len(recs), "by_tier": tiers, "records": recs}
(ROOT/"data"/"provenance_all.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
print(f"aggregated {len(recs)} provenance records across modules: {tiers}")
