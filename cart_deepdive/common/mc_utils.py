"""
Monte Carlo utilities — pure numpy/scipy so the whole pipeline runs with no
heavy/optional dependencies (SALib/statsmodels not required).

Provides:
  * seeded RNG and Latin Hypercube sampling (scipy.stats.qmc)
  * inverse-CDF transforms (uniform / triangular / (log)normal / pert)
  * Saltelli/Jansen first- and total-order Sobol sensitivity indices
  * a distribution sampler driven by a {dist, ...} spec (used everywhere)
  * summary-statistics helper

Everything is deterministic given a seed so results are reproducible.
"""
from __future__ import annotations

import numpy as np
from scipy.stats import norm, qmc


def get_rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(seed)


def lhs_uniform(n: int, d: int, seed: int) -> np.ndarray:
    """n x d Latin Hypercube sample in [0,1)."""
    return qmc.LatinHypercube(d=d, seed=seed).random(n)


# ---- inverse-CDF transforms (map U~[0,1] to a distribution) --------------
def to_uniform(u, lo, hi):
    return lo + np.asarray(u) * (hi - lo)


def to_triangular(u, lo, mode, hi):
    u = np.asarray(u, float)
    if hi <= lo:
        return np.full_like(u, lo)
    c = (mode - lo) / (hi - lo)
    left = lo + np.sqrt(np.clip(u * (hi - lo) * (mode - lo), 0, None))
    right = hi - np.sqrt(np.clip((1 - u) * (hi - lo) * (hi - mode), 0, None))
    return np.where(u < c, left, right)


def to_pert(u, lo, mode, hi, lam=4.0):
    """PERT (smooth triangular) via Beta inverse-CDF."""
    from scipy.stats import beta
    if hi <= lo:
        return np.full_like(np.asarray(u, float), lo)
    a = 1 + lam * (mode - lo) / (hi - lo)
    b = 1 + lam * (hi - mode) / (hi - lo)
    return lo + beta.ppf(np.clip(u, 1e-9, 1 - 1e-9), a, b) * (hi - lo)


def to_normal(u, mean, sd):
    return norm.ppf(np.clip(np.asarray(u, float), 1e-9, 1 - 1e-9), mean, sd)


def to_lognormal(u, mean_log, sd_log):
    return np.exp(to_normal(u, mean_log, sd_log))


def sample_spec(u, spec):
    """Map uniforms u -> samples using a distribution spec dict.
    spec examples:
      {"dist":"triangular","low":a,"mode":m,"high":b}
      {"dist":"pert","low":a,"mode":m,"high":b}
      {"dist":"uniform","low":a,"high":b}
      {"dist":"normal","mean":m,"sd":s}
      {"dist":"lognormal","mean_log":m,"sd_log":s}
      {"dist":"const","value":v}
    """
    d = spec["dist"]
    if d == "const":
        return np.full_like(np.asarray(u, float), spec["value"])
    if d == "uniform":
        return to_uniform(u, spec["low"], spec["high"])
    if d == "triangular":
        return to_triangular(u, spec["low"], spec["mode"], spec["high"])
    if d == "pert":
        return to_pert(u, spec["low"], spec["mode"], spec["high"], spec.get("lam", 4.0))
    if d == "normal":
        return to_normal(u, spec["mean"], spec["sd"])
    if d == "lognormal":
        return to_lognormal(u, spec["mean_log"], spec["sd_log"])
    raise ValueError(f"unknown dist {d!r}")


def summarize(x) -> dict:
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if x.size == 0:
        return {"n": 0}
    q = np.percentile(x, [5, 10, 25, 50, 75, 90, 95])
    return {
        "n": int(x.size), "mean": float(x.mean()), "sd": float(x.std(ddof=1)),
        "p5": float(q[0]), "p10": float(q[1]), "p25": float(q[2]),
        "p50": float(q[3]), "p75": float(q[4]), "p90": float(q[5]),
        "p95": float(q[6]), "min": float(x.min()), "max": float(x.max()),
    }


# ---- Sobol variance-based sensitivity (Saltelli sampling; Jansen) --------
def sobol_indices(func, bounds, n_base_pow2: int = 12, seed: int = 0):
    """First-order (S1) and total-order (ST) Sobol indices.

    func: vectorized callable taking an (m, d) real array -> (m,) outputs.
    bounds: list of (low, high) per input (sampled uniformly for attribution).
    n_base_pow2: base sample = 2**n_base_pow2 rows for A and B (Sobol balance).
    Returns dict {names_index: {S1, ST}} plus arrays.
    """
    d = len(bounds)
    N = 2 ** n_base_pow2
    sob = qmc.Sobol(d=2 * d, scramble=True, seed=seed)
    X = sob.random_base2(m=n_base_pow2)  # (N, 2d) in [0,1)
    lo = np.array([b[0] for b in bounds]); hi = np.array([b[1] for b in bounds])

    def scale(mat):
        return lo + mat * (hi - lo)

    A = scale(X[:, :d]); B = scale(X[:, d:])
    fA = np.asarray(func(A), float)
    fB = np.asarray(func(B), float)
    var = np.var(np.concatenate([fA, fB]), ddof=1)
    S1 = np.zeros(d); ST = np.zeros(d)
    if var <= 0:
        return {"var": 0.0, "S1": S1.tolist(), "ST": ST.tolist()}
    for i in range(d):
        AB = A.copy(); AB[:, i] = B[:, i]
        fAB = np.asarray(func(AB), float)
        # Saltelli 2010 (first order) and Jansen 1999 (total order)
        S1[i] = np.mean(fB * (fAB - fA)) / var
        ST[i] = 0.5 * np.mean((fA - fAB) ** 2) / var
    return {"var": float(var), "S1": S1.tolist(), "ST": ST.tolist(),
            "N_base": N}


if __name__ == "__main__":
    # self-test: Ishigami-style / linear model sanity for Sobol
    rng = get_rng(1)
    u = lhs_uniform(1000, 3, seed=1)
    print("LHS shape", u.shape, "means ~0.5:", u.mean(axis=0).round(2))
    print("triangular sample summary:", summarize(to_triangular(u[:, 0], 0, 1, 3)))

    def f(x):  # y = 3*x0 + 1*x1 + 0*x2  -> S1 ~ [0.9,0.1,0]
        return 3 * x[:, 0] + 1 * x[:, 1] + 0 * x[:, 2]
    s = sobol_indices(f, [(0, 1), (0, 1), (0, 1)], n_base_pow2=12, seed=0)
    print("Sobol S1 (expect ~[0.9,0.1,0]):", [round(v, 2) for v in s["S1"]])
    print("Sobol ST:", [round(v, 2) for v in s["ST"]])
