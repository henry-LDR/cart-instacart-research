"""
Figures for the CART growth-lever case, generated directly from the computed
JSON outputs (no numbers invented for the chart). Saves to /figures.
"""
from __future__ import annotations
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
FIG = ROOT / "figures"
FIG.mkdir(exist_ok=True)


def fig_gtv_trajectory():
    ws1 = json.loads((PROC / "ws1_results.json").read_text(encoding="utf-8"))
    d = ws1["C5_gtv_resilience"]["gtv_yoy_by_q"]
    labels = list(d.keys()); vals = [v * 100 for v in d.values()]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(labels, vals, marker="o", color="#1F3864", linewidth=2)
    ax.axhline(0, color="grey", linewidth=0.8)
    ax.set_ylabel("GTV YoY growth (%)")
    ax.set_title("CART GTV growth is accelerating, not decelerating (C5: SUPPORTED)\n{disclosed} Instacart shareholder letters, 8-K exhibits")
    ax.tick_params(axis="x", rotation=45)
    fig.tight_layout()
    fig.savefig(FIG / "fig1_cart_gtv_trajectory.png", dpi=140)
    plt.close(fig)


def fig_decoupling_wedge():
    ws3 = json.loads((PROC / "ws3_results.json").read_text(encoding="utf-8"))
    rows = [(t, v["median_wedge_ad_minus_gmv"] * 100) for t, v in ws3["per_company"].items() if v.get("status") == "ok"]
    rows.sort(key=lambda x: x[1])
    labels = [r[0] for r in rows]; vals = [r[1] for r in rows]
    colors = ["#1F3864" if t != "CART" else "#C00000" for t in labels]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.barh(labels, vals, color=colors)
    ax.axvline(0, color="grey", linewidth=0.8)
    ax.set_xlabel("Median decoupling wedge: ad-revenue growth minus GMV growth (pp)")
    ax.set_title("Ad revenue decouples from & outgrows GMV across marketplaces (C9: SUPPORTED)\nCART (red) has the SMALLEST wedge of the 5-comp panel — the option is proven, not yet realized\n{modeled} from {disclosed} IR figures")
    fig.tight_layout()
    fig.savefig(FIG / "fig2_decoupling_wedge_by_comp.png", dpi=140)
    plt.close(fig)


def fig_take_rate():
    ws2 = json.loads((PROC / "ws2_results.json").read_text(encoding="utf-8"))
    d = ws2["ad_take_rate_by_q"]
    labels = list(d.keys()); vals = [v * 100 for v in d.values()]
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(labels, vals, marker="o", color="#C00000", linewidth=2)
    ax.set_ylabel("Ad revenue / GTV (%)")
    ax.set_title("CART's own ad take-rate has been roughly FLAT, not expanding (C7: REFUTED on CART's own data)\n{disclosed} advertising & other revenue / GTV, Instacart shareholder letters")
    ax.tick_params(axis="x", rotation=45)
    fig.tight_layout()
    fig.savefig(FIG / "fig3_cart_ad_take_rate.png", dpi=140)
    plt.close(fig)


def fig_topline_bottomline():
    fm = json.loads((PROC / "financial_model.json").read_text(encoding="utf-8"))
    years = [r["year"] for r in fm["projection"]["base"]]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8))
    colors = {"floor": "#808080", "base": "#1F3864", "bull": "#2E7D32"}
    for s in ["floor", "base", "bull"]:
        rev = [r["total_revenue_M"] / 1000 for r in fm["projection"][s]]
        eb = [r["adj_ebitda_M"] / 1000 for r in fm["projection"][s]]
        ax1.plot([2025] + years, [fm["ttm_actuals"]["total_revenue_M"] / 1000] + rev,
                marker="o", color=colors[s], label=s.capitalize())
        ax2.plot([2025] + years, [fm["ttm_actuals"]["adj_ebitda_M"] / 1000] + eb,
                marker="o", color=colors[s], label=s.capitalize())
    ax1.set_title("Topline: Total Revenue ($B)\nTTM actual (2025) + 5yr projection")
    ax2.set_title("Bottom line: Adj. EBITDA ($B, non-GAAP)\nTTM actual (2025) + 5yr projection")
    for ax in (ax1, ax2):
        ax.legend(); ax.axvline(2025.5, color="grey", linewidth=0.6, linestyle="--")
    fig.suptitle("CART topline & bottom-line effect of the tested two-lever thesis\n"
                 "{disclosed} TTM base; scenario paths anchored to claims ledger (C5 GTV, C7/C9 take-rate)", fontsize=10)
    fig.tight_layout()
    fig.savefig(FIG / "fig4_topline_bottomline_projection.png", dpi=140)
    plt.close(fig)


def fig_lever_decomposition():
    fm = json.loads((PROC / "financial_model.json").read_text(encoding="utf-8"))
    d = fm["bull_vs_floor_decomposition"]
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    labels = ["Lever A\n(GTV/volume,\nTESTED: supported)", "Lever B\n(take-rate/mix,\nTESTED: refuted-on-CART-\nso-far, supported-in-comps)"]
    vals = [d["gtv_lever_contribution_M"] / 1000, d["take_rate_lever_contribution_M"] / 1000]
    ax.bar(labels, vals, color=["#1F3864", "#C00000"])
    for i, v in enumerate(vals):
        ax.text(i, v + 0.02, f"${v:.2f}B\n({[d['gtv_lever_share'],d['take_rate_lever_share']][i]:.0%})", ha="center")
    ax.set_ylabel(f"Contribution to {d['terminal_year']} Bull-vs-Floor Adj. EBITDA gap ($B)")
    ax.set_title(f"The unproven lever is worth more than the proven one\n"
                f"Total gap: ${d['total_gap_M']/1000:.2f}B — because ad EBITDA margin (90%) >> transaction margin (~5%)")
    fig.tight_layout()
    fig.savefig(FIG / "fig5_lever_decomposition.png", dpi=140)
    plt.close(fig)


if __name__ == "__main__":
    fig_gtv_trajectory()
    fig_decoupling_wedge()
    fig_take_rate()
    fig_topline_bottomline()
    fig_lever_decomposition()
    print("wrote figures/fig1-5 (gtv trajectory, decoupling wedge, take rate, topline/bottomline projection, lever decomposition)")
