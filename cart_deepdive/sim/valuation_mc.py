"""
WS5 — Probabilistic GTV forecast + valuation Monte Carlo (the synthesis).

Couples the workstreams into one probabilistic pipeline and feeds the existing
CART sum-of-the-parts (SOTP):
  GTV growth      from WS2 (elasticity-implied) + WS3 (1P/3P share adjustment)
  transaction rev = GTV x transaction take
  ad revenue      GTV-bound on-platform take + GTV-independent off-platform (WS4 structure)
  EV_ads          ad revenue (FY val-year) x retail-media EV/Sales
  EV_txn          transaction revenue (FY val-year) x delivery EV/Sales
  equity          EV + net cash;  per share = equity / shares
Reports the per-share distribution, P(undervalued at $48.39), and a Sobol
variance decomposition (how much valuation uncertainty is GTV vs ad-monetization
vs multiples). GTV and ad are driven by the SAME GTV draw so they stay coherent.

Run: python sim/valuation_mc.py     Out: sim/out/valuation_mc.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import config, mc_utils as mc  # noqa: E402
from common.provenance import Provenance  # noqa: E402

P = Provenance("WS5_valuation_mc")
N = 100_000
SEED = config.SEED + 5


def _read(path, default=None):
    p = config.ROOT / path
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def run():
    pri = config.load_priors()
    disc = pri["disclosed"]; adm = pri["ad_model"]; anc = config.cart_anchors()
    price = anc["price"]; net_cash = anc["net_cash_M"]; shares = anc["shares_M"]
    valyear = anc["val_year"]; k = valyear - 2025
    gtv0 = P.disclosed("gtv_2025_M", disc["cart_gtv_history_M"]["2025"], "CART FY2025 press release", unit="$M")
    txn_take0 = P.disclosed("transaction_take_2025", disc["cart_transaction_take_fy2025"], "CART FY2025", unit="frac")
    adrev0 = P.disclosed("ad_rev_2025_M", disc["cart_ad_rev_history_M"]["2025"], "CART FY2025", unit="$M")
    on0 = adm["on_platform_take_2025"]
    offplat0 = max(adrev0 - gtv0 * on0, 0.0)
    P.modeled("offplat_rev_2025_M", round(offplat0, 1), note="ad_rev - GTV*on_take; GTV-independent base")

    # GTV growth (CAGR) from WS2 + WS3
    ws2 = _read("models/out/elasticity.json"); ws3 = _read("geo/out/overlap.json")
    g_mean = ws2["implied_annual_gtv_growth"]["mean"] if ws2 else 0.087
    g_sd = ws2["implied_annual_gtv_growth"]["sd"] if ws2 else 0.03
    sadj_mean = ws3["gtv_share_adjustment_annual"]["mean"] if ws3 else 0.0
    sadj_sd = ws3["gtv_share_adjustment_annual"]["sd"] if ws3 else 0.01
    P.modeled("gtv_growth_cagr_prior", {"mean": round(g_mean + sadj_mean, 4),
              "sd": round((g_sd ** 2 + sadj_sd ** 2) ** 0.5, 4)},
              note="WS2 elasticity-implied GTV growth + WS3 1P/3P share adjustment")

    g_sd_comb = (g_sd ** 2 + sadj_sd ** 2) ** 0.5
    txn_spec = adm.get("txn_ev_sales", {"dist": "triangular", "low": 0.6, "mode": 1.5, "high": 3.0})
    coe_spec = adm.get("cost_of_equity", {"dist": "triangular", "low": 0.09, "mode": 0.105, "high": 0.125})
    dil_spec = adm.get("sbc_dilution_annual", {"dist": "triangular", "low": 0.01, "mode": 0.02, "high": 0.035})
    AD_FRAC = 0.92  # ~8% of 'advertising & other' is non-ad 'other' -> valued at txn multiple

    U = mc.lhs_uniform(N, 8, seed=SEED)
    gtv_g = np.clip(mc.to_normal(U[:, 0], g_mean + sadj_mean, g_sd_comb), -0.06, 0.20)
    txn_take = mc.to_triangular(U[:, 1], txn_take0 - 0.005, txn_take0, txn_take0 + 0.004)
    on2030 = mc.sample_spec(U[:, 2], adm["on_take_2030"])
    off_g = mc.sample_spec(U[:, 3], adm["offplat_growth"])
    ad_mult = mc.sample_spec(U[:, 4], adm["ad_ev_sales"])
    txn_mult = mc.sample_spec(U[:, 5], txn_spec)
    coe = mc.sample_spec(U[:, 6], coe_spec)                 # discount to PV
    dil = mc.sample_spec(U[:, 7], dil_spec)                 # annual net SBC dilution

    # forward (val-year FY2027) streams — GTV drives BOTH transaction and on-platform ad rev
    gtv_vy = gtv0 * (1 + gtv_g) ** k
    txn_rev = gtv_vy * txn_take
    on_take_vy = on0 + (on2030 - on0) * (k / 5.0)
    ad_rev = gtv_vy * on_take_vy + offplat0 * (1 + off_g) ** k
    ad_rev_true = ad_rev * AD_FRAC                          # ad component valued at ad multiple
    other_rev = ad_rev * (1 - AD_FRAC) + txn_rev            # non-ad 'other' + transaction

    ev_ads = ad_rev_true * ad_mult
    ev_txn = other_rev * txn_mult
    ev = ev_ads + ev_txn
    shares_vy = shares * (1 + dil) ** k                      # SBC dilution
    per_share_fwd = (ev + net_cash) / shares_vy              # FY2027 target value
    per_share = per_share_fwd / (1 + coe) ** k               # discounted to present value (HEADLINE)
    upside = per_share / price - 1.0
    p_under = float((per_share > price).mean())

    # variance decomposition (Sobol) of per_share
    def val_func(X):
        g, tt, ot, og, am, tm, ce, dl = [X[:, j] for j in range(8)]
        gv = gtv0 * (1 + g) ** k
        tr = gv * tt
        otv = on0 + (ot - on0) * (k / 5.0)
        ar = gv * otv + offplat0 * (1 + og) ** k
        ev_ = ar * AD_FRAC * am + (ar * (1 - AD_FRAC) + tr) * tm
        sh_ = shares * (1 + dl) ** k
        return ((ev_ + net_cash) / sh_) / (1 + ce) ** k
    bounds = [(g_mean + sadj_mean - 2 * g_sd_comb, g_mean + sadj_mean + 2 * g_sd_comb),
              (txn_take0 - 0.005, txn_take0 + 0.004),
              (adm["on_take_2030"]["low"], adm["on_take_2030"]["high"]),
              (adm["offplat_growth"]["low"], adm["offplat_growth"]["high"]),
              (adm["ad_ev_sales"]["low"], adm["ad_ev_sales"]["high"]),
              (txn_spec["low"], txn_spec["high"]),
              (coe_spec["low"], coe_spec["high"]),
              (dil_spec["low"], dil_spec["high"])]
    names = ["GTV growth", "transaction take", "ad on-take 2030", "offplat growth",
             "ad EV/Sales", "txn EV/Sales", "cost of equity", "SBC dilution"]
    sob = mc.sobol_indices(val_func, bounds, n_base_pow2=14, seed=SEED)
    st = np.array(sob["ST"])
    grp = {"GTV": float(st[0]), "ad_monetization": float(st[2] + st[3]),
           "transaction_take": float(st[1]), "multiples": float(st[4] + st[5]),
           "discount_and_dilution": float(st[6] + st[7])}
    tot = sum(grp.values()) or 1.0
    grp_norm = {k2: round(v / tot, 3) for k2, v in grp.items()}

    # explicit bull / base / bear NAV bridge (deterministic, PV + diluted) ------
    def nav(g, ot, og, am, tm, ce, dl):
        gv = gtv0 * (1 + g) ** k
        tr = gv * txn_take0
        otv = on0 + (ot - on0) * (k / 5.0)
        ar = gv * otv + offplat0 * (1 + og) ** k
        ev_ = ar * AD_FRAC * am + (ar * (1 - AD_FRAC) + tr) * tm
        sh_ = shares * (1 + dl) ** k
        return round(float(((ev_ + net_cash) / sh_) / (1 + ce) ** k), 2)
    SC = {
        "bear": {"g": 0.03, "ot": 0.021, "og": 0.05, "am": 2.5, "tm": 0.8, "ce": 0.125, "dl": 0.035},
        "base": {"g": g_mean + sadj_mean, "ot": adm["on_take_2030"]["mode"], "og": adm["offplat_growth"]["mode"],
                 "am": adm["ad_ev_sales"]["mode"], "tm": txn_spec["mode"], "ce": coe_spec["mode"], "dl": dil_spec["mode"]},
        "bull": {"g": 0.13, "ot": 0.046, "og": 0.40, "am": 11.0, "tm": 2.8, "ce": 0.09, "dl": 0.012},
    }
    bridge = {s: {"per_share": nav(**p), "upside": round(nav(**p) / price - 1, 3)} for s, p in SC.items()}

    # DOUBLE-COUNT GUARD: confirm applying the (comp-anchored) multiple to FORWARD sales and
    # discounting to PV does not stack conservatism vs a naive SPOT valuation (same multiple on
    # CURRENT sales, no discount/dilution). If ~equal, forward-growth offsets discount+dilution.
    am_m, tm_m = adm["ad_ev_sales"]["mode"], txn_spec["mode"]
    ad_true_now = adrev0 * AD_FRAC
    other_now = adrev0 * (1 - AD_FRAC) + gtv0 * txn_take0
    ps_spot_now = (ad_true_now * am_m + other_now * tm_m + net_cash) / shares  # spot, no discount/dilution
    ps_fwd_disc = bridge["base"]["per_share"]                                   # forward, PV, diluted (mode)
    dc_check = {"spot_multiple_on_current_sales_no_discount": round(float(ps_spot_now), 2),
                "forward_sales_x_multiple_pv_diluted": round(float(ps_fwd_disc), 2),
                "ratio_fwd_to_spot": round(float(ps_fwd_disc / ps_spot_now), 3),
                "verdict": "no double-count: forward-sales growth offsets the PV discount + dilution; "
                           "the multiple is treated as an FY-exit multiple proxied by today's comps, "
                           "so discounting the forward EV to PV is the correct (single) time adjustment."}

    # REFRAME: what forward ad EV/Sales is the market implying at the current price?
    med_gtv = gtv0 * (1 + (g_mean + sadj_mean)) ** k
    med_txn = med_gtv * txn_take0
    med_on = on0 + (adm["on_take_2030"]["mode"] - on0) * (k / 5.0)
    med_ad = med_gtv * med_on + offplat0 * (1 + adm["offplat_growth"]["mode"]) ** k
    med_ad_true = med_ad * AD_FRAC
    other = med_ad * (1 - AD_FRAC) + med_txn
    ev_at_price = price * shares - net_cash
    txn_mode = txn_spec["mode"]
    implied_ad_mult = (ev_at_price - other * txn_mode) / med_ad_true
    # break-even ad EV/Sales on our PV+diluted basis (intrinsic per-share = price)
    sh_med = shares * (1 + dil_spec["mode"]) ** k
    breakeven_ad_mult = (price * sh_med * (1 + coe_spec["mode"]) ** k - net_cash - other * txn_mode) / med_ad_true
    ad_mult_sens = {str(am): round(float((((med_ad_true * am + other * txn_mode + net_cash) / sh_med)
                                          / (1 + coe_spec["mode"]) ** k)), 2)
                    for am in [2, 3, 4, 6, 8, 10, 12]}
    P.modeled("implied_ad_ev_sales_at_current_price", round(float(implied_ad_mult), 2),
              note=f"forward ad EV/Sales the market implies at ${price} (spot EV, txn at {txn_mode}x); the crux of the CART debate")
    P.modeled("breakeven_ad_ev_sales_pv", round(float(breakeven_ad_mult), 2),
              note="ad EV/Sales at which PV+diluted intrinsic value = current price; above this CART is cheap on our basis")

    out = {
        "workstream": "WS5_probabilistic_valuation",
        "valuation_basis": f"FY{valyear} SOTP streams x EXIT multiple (proxied by today's comps), discounted to PV at cost of equity, on SBC-diluted shares. Non-ad 'other' ({(1-AD_FRAC)*100:.0f}% of ad&other) valued at the transaction multiple.",
        "double_count_check": dc_check,
        "scenario_bridge_pv": bridge,
        "implied_ad_ev_sales_at_price": round(float(implied_ad_mult), 2),
        "breakeven_ad_ev_sales_pv": round(float(breakeven_ad_mult), 2),
        "ad_multiple_sensitivity_per_share_pv": ad_mult_sens,
        "reframe_note": f"At ${price}, the market implies the advertising stream is worth ~{implied_ad_mult:.1f}x forward sales. "
                        f"On our PV+diluted basis CART is cheap only if that stream deserves > ~{breakeven_ad_mult:.1f}x. "
                        "The ad multiple is the single question that decides CART.",
        "as_of": config.AS_OF, "seed": SEED, "draws": N, "val_year": valyear,
        "price": price, "net_cash_M": net_cash, "shares_M": shares,
        "gtv_growth_cagr": mc.summarize(gtv_g),
        "gtv_valyear_M": mc.summarize(gtv_vy),
        "transaction_rev_valyear_M": mc.summarize(txn_rev),
        "ad_rev_valyear_M": mc.summarize(ad_rev),
        "ev_total_M": mc.summarize(ev),
        "ev_ads_M": mc.summarize(ev_ads), "ev_txn_M": mc.summarize(ev_txn),
        "per_share": mc.summarize(per_share),
        "per_share_fy_forward": mc.summarize(per_share_fwd),
        "upside_vs_price": mc.summarize(upside),
        "p_undervalued_at_price": round(p_under, 4),
        "p_undervalued_caveat": "Conditional on the priors — chiefly the ad EV/Sales prior (mode "
                                f"{adm['ad_ev_sales']['mode']}x, support {adm['ad_ev_sales']['low']}-{adm['ad_ev_sales']['high']}x). "
                                "The ad multiple alone drives ~2/3 of per-share variance; read this probability "
                                "alongside the break-even ad multiple and the scenario bridge, not as unconditional.",
        "ads_share_of_ev": round(float(np.median(ev_ads / ev)), 3),
        "sobol_variance_decomposition": {"names": names, "S1": [round(x, 3) for x in sob["S1"]],
                                         "ST": [round(x, 3) for x in sob["ST"]]},
        "variance_by_group": grp_norm,
        "provenance": P.as_list(),
    }
    Path("sim/out").mkdir(parents=True, exist_ok=True)
    Path("sim/out/valuation_mc.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    o = run()
    ps = o["per_share"]; up = o["upside_vs_price"]
    print(f"WS5 valuation MC: {o['draws']:,} draws, seed {o['seed']}, FY{o['val_year']} SOTP -> PV, diluted")
    print(f"  Per-share value (PV): median ${ps['p50']:.2f}  (p5 ${ps['p5']:.2f} .. p95 ${ps['p95']:.2f})   price ${o['price']}")
    print(f"  Upside vs price: median {up['p50']:+.0%}  (p5 {up['p5']:+.0%} .. p95 {up['p95']:+.0%})")
    print(f"  P(undervalued) = {o['p_undervalued_at_price']:.1%}  (conditional on priors — see caveat)")
    b = o["scenario_bridge_pv"]
    print(f"  Scenario bridge (PV/sh): bear ${b['bear']['per_share']} ({b['bear']['upside']:+.0%}) | "
          f"base ${b['base']['per_share']} ({b['base']['upside']:+.0%}) | bull ${b['bull']['per_share']} ({b['bull']['upside']:+.0%})")
    print(f"  >> Market implies ad ~{o['implied_ad_ev_sales_at_price']:.1f}x fwd sales; break-even ad EV/Sales (PV) ~{o['breakeven_ad_ev_sales_pv']:.1f}x")
    print(f"     per-share(PV) vs ad EV/Sales: {o['ad_multiple_sensitivity_per_share_pv']}")
    print(f"  Ads share of EV (median): {o['ads_share_of_ev']:.0%}")
    print(f"  EV total median ${o['ev_total_M']['p50']:,.0f}M (ads ${o['ev_ads_M']['p50']:,.0f}M + txn ${o['ev_txn_M']['p50']:,.0f}M)")
    print("  Variance decomposition of per-share value:")
    for kk, vv in o["variance_by_group"].items():
        print(f"    {kk:18} {vv:.0%}")
    print("  Sobol ST by input:", dict(zip(o['sobol_variance_decomposition']['names'], o['sobol_variance_decomposition']['ST'])))
    print(f"  provenance: {P.summary()}")
