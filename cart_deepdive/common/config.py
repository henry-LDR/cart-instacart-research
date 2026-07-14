"""
Shared config: paths, global seed, and links to the existing CART SOTP model
and sourced fact pack so the deep-dive stays consistent with the base model.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]       # cart_deepdive/ (self-contained)
DATA = ROOT / "data"
SEED = 20260712                                   # global RNG seed (as-of date)
AS_OF = "2026-07-12"
PRICE_DATE = "2026-07-10"

for _d in ["data", "sim/out", "models/out", "geo/out", "reports"]:
    (ROOT / _d).mkdir(parents=True, exist_ok=True)


def load_priors() -> dict:
    p = DATA / "priors.json"
    if not p.exists():
        raise FileNotFoundError(
            "cart_deepdive/data/priors.json not found — run the research/inputs "
            "step first (it is produced from provenance-tagged web research).")
    return json.loads(p.read_text(encoding="utf-8"))


def cart_anchors() -> dict:
    """Self-contained CART market/fundamental anchors for the valuation MC.

    Read from data/priors.json ("cart_anchors" + disclosed/ad_model blocks); no
    dependency on the parent repo. GTV/take/ads live in priors["disclosed"] and
    multiples in priors["ad_model"], so only the market anchors are echoed here.
    """
    pr = load_priors()
    a = pr["cart_anchors"]; d = pr["disclosed"]; adm = pr["ad_model"]
    return {
        "price": a["price"], "price_date": a["price_date"],
        "market_cap_M": a["market_cap_M"], "net_cash_M": a["net_cash_M"],
        "shares_M": a["shares_M"], "rev_ttm_M": a["rev_ttm_M"],
        "gtv_2025_M": d["cart_gtv_history_M"]["2025"],
        "take_2025": d["cart_transaction_take_fy2025"],
        "ads_2025_M": d["cart_ad_rev_history_M"]["2025"],
        "ads_ev_sales_base": adm["ad_ev_sales"]["mode"],
        "txn_ev_sales_base": adm["txn_ev_sales"]["mode"],
        "val_year": a["val_year"],
    }


if __name__ == "__main__":
    a = cart_anchors()
    print("CART anchors:", json.dumps(a, indent=2))
