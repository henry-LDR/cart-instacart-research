"""
One-command, (mostly) idempotent end-to-end runner for the CART growth-lever
test.

    python run_all.py                    # rebuild analysis from cached data
    python run_all.py --refresh          # re-pull EDGAR/FRED structured data first
    python run_all.py --ir <journal.jsonl>  # re-assemble panels from a new IR-extraction run

The IR narrative panel (GMV/ad-revenue/AOV time series from 8-K shareholder
letters) is NOT re-scraped by this script — it was built once via a multi-agent
research workflow (see reports/claims_ledger.md "IR coverage manifest" and
data/processed/ir_provenance.json for the citation trail) and cached to
data/processed/panels.json. Re-running that extraction requires re-invoking the
workflow; pass --ir to re-assemble from a fresh journal if you do.
"""
from __future__ import annotations
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))


def sh(*args):
    print(f"  $ {' '.join(args)}")
    r = subprocess.run([sys.executable, *args], cwd=SRC)
    if r.returncode != 0:
        raise SystemExit(f"step failed: {args}")


def main(argv):
    print("=" * 64)
    if "--refresh" in argv:
        print("[0] Refreshing structured data (EDGAR + FRED) ...")
        sh("pull_structured.py")
    else:
        print("[0] Using cached data/raw + data/processed (offline). Pass --refresh to re-pull.")

    if "--ir" in argv:
        j = argv[argv.index("--ir") + 1]
        print(f"[1] Re-assembling panels from IR journal: {j}")
        sh("assemble_panels.py", j)
    elif not (ROOT / "data" / "processed" / "panels.json").exists():
        raise SystemExit("data/processed/panels.json missing and --ir not given; "
                         "the IR narrative panel must be assembled at least once "
                         "(see README) before this pipeline can run.")
    else:
        print("[1] Using cached data/processed/panels.json (IR panel).")

    print("[2] WS4 macro-adjusted CPG ad demand ..."); sh("ws4_macro_cpg.py")
    print("[3] WS1 Lever A: large-basket + discorrelation ..."); sh("ws1_lever_a.py")
    print("[4] WS2 CART ad decoupling ..."); sh("ws2_ad_decoupling.py")
    print("[5] WS3 comp panel decoupling ..."); sh("ws3_panel.py")
    print("[6] WS5 synthesis + claims ledger ..."); sh("ws5_synth.py")
    print("[7] Topline/bottom-line financial model ..."); sh("financial_model.py")
    print("[8] Figures ..."); sh("make_figures.py")
    print("=" * 64)
    print("DONE. See data/processed/claims_ledger.json and reports/*.md "
          "(claims_ledger.md, pitch.md, WS1-WS5 reports).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
