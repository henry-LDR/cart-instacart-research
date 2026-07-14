"""
Econometric utilities (statsmodels + linearmodels + numpy).

Everything works in growth rates / log-differences (never levels-on-levels):
stationarity tests, HAC/Newey-West OLS, a PCA common-factor residualizer (to
separate common-trend correlation from idiosyncratic correlation — the crux of
the discorrelation and independence tests), a PanelOLS wrapper with entity+time
effects and clustered SEs, and a simple pre/post event-study break test.
"""
from __future__ import annotations
import warnings

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")


def _reindex_full(series: pd.Series) -> pd.Series:
    """Reindex an integer-labeled series (year, or year*4+quarter) to a full
    CONTIGUOUS range so a later .shift(N) moves by N units of the index LABEL,
    not by N rows of existing data. Without this, pandas .shift() shifts by row
    POSITION: a series with an internal gap (a period IR extraction could not
    source) silently gets its 'N-period-back' comparison computed against the
    wrong period instead of correctly returning NaN for the gap-adjacent period.
    This is gap-SAFE: missing periods become explicit NaN rows, so growth across
    a gap comes out undefined (dropped), never mislabeled."""
    s = series.sort_index()
    if len(s) < 2:
        return s
    full_idx = pd.RangeIndex(int(s.index.min()), int(s.index.max()) + 1)
    return s.reindex(full_idx)


def yoy(series: pd.Series, periods: int = 4) -> pd.Series:
    """Year-over-year growth of a quarterly (or annual, periods=1) series,
    gap-safe (see _reindex_full)."""
    s = _reindex_full(series)
    return (s / s.shift(periods) - 1).dropna()


def logdiff(series: pd.Series, periods: int = 4) -> pd.Series:
    s = _reindex_full(series)
    return np.log(s / s.shift(periods)).dropna()


def stationarity(series: pd.Series) -> dict:
    from statsmodels.tsa.stattools import adfuller, kpss
    s = pd.Series(series).dropna()
    out = {"n": int(s.size)}
    if s.size < 8:
        return {**out, "note": "n<8, tests unreliable"}
    try:
        adf = adfuller(s, autolag="AIC")
        out["adf_stat"], out["adf_p"] = float(adf[0]), float(adf[1])
    except Exception as e:  # noqa: BLE001
        out["adf_error"] = type(e).__name__
    try:
        k = kpss(s, regression="c", nlags="auto")
        out["kpss_stat"], out["kpss_p"] = float(k[0]), float(k[1])
    except Exception as e:  # noqa: BLE001
        out["kpss_error"] = type(e).__name__
    out["stationary_adf"] = bool(out.get("adf_p", 1) < 0.10)
    return out


def ols_hac(y: pd.Series, X: pd.DataFrame, maxlags: int = 1, standardize: bool = True) -> dict:
    """OLS with Newey-West (HAC) SEs. Returns coefs, CIs, partial-R², n, df."""
    import statsmodels.api as sm
    df = pd.concat([y.rename("y"), X], axis=1).dropna()
    n = len(df)
    yv = df["y"]; Xv = df.drop(columns="y")
    names = list(Xv.columns)
    if standardize:
        yv = (yv - yv.mean()) / (yv.std(ddof=0) or 1)
        Xv = (Xv - Xv.mean()) / Xv.std(ddof=0).replace(0, 1)
    Xc = sm.add_constant(Xv, has_constant="add")
    try:
        res = sm.OLS(yv, Xc).fit(cov_type="HAC", cov_kwds={"maxlags": maxlags})
    except Exception as e:  # noqa: BLE001
        return {"error": type(e).__name__, "n": n}
    ci = res.conf_int()
    coefs = {}
    for nm in names:
        coefs[nm] = {"beta": float(res.params[nm]), "se": float(res.bse[nm]),
                     "p": float(res.pvalues[nm]),
                     "ci": [float(ci.loc[nm, 0]), float(ci.loc[nm, 1])]}
    return {"n": int(n), "df_resid": int(res.df_resid), "r2": float(res.rsquared),
            "r2_adj": float(res.rsquared_adj), "coefs": coefs,
            "note": "standardized coefs; HAC/Newey-West SE maxlags=%d" % maxlags if standardize else "HAC SE"}


def pca_common_factor(growth_df: pd.DataFrame) -> dict:
    """First principal component of a set of growth series = the common
    (online-grocery / retail) trend. Regress each series on PC1 and return the
    RESIDUALS (idiosyncratic components). Uses numpy SVD (no sklearn)."""
    df = growth_df.dropna()
    if df.shape[0] < 4 or df.shape[1] < 2:
        return {"error": "insufficient overlap", "shape": list(df.shape)}
    Z = (df - df.mean()) / df.std(ddof=0).replace(0, 1)
    U, S, Vt = np.linalg.svd(Z.values, full_matrices=False)
    pc1 = U[:, 0] * S[0]
    var_expl = float((S[0] ** 2) / (S ** 2).sum())
    resid = {}
    loadings = {}
    for j, col in enumerate(df.columns):
        # regress standardized col on pc1
        b = np.polyfit(pc1, Z.values[:, j], 1)
        fitted = b[0] * pc1 + b[1]
        resid[col] = pd.Series(Z.values[:, j] - fitted, index=df.index)
        loadings[col] = float(b[0])
    resid_df = pd.DataFrame(resid)
    return {"pc1_var_explained": var_expl, "loadings": loadings,
            "residuals": resid_df, "index": [str(i) for i in df.index]}


def panel_ols(long: pd.DataFrame, y: str, x: list[str], entity: str, time: str,
              entity_effects=True, time_effects=True) -> dict:
    """linearmodels PanelOLS with entity+time effects and clustered SEs."""
    from linearmodels.panel import PanelOLS
    d = long.dropna(subset=[y] + x).copy()
    d = d.set_index([entity, time])
    try:
        mod = PanelOLS(d[y], d[x], entity_effects=entity_effects, time_effects=time_effects,
                       drop_absorbed=True, check_rank=False)
        res = mod.fit(cov_type="clustered", cluster_entity=True)
    except Exception as e:  # noqa: BLE001
        return {"error": f"{type(e).__name__}: {e}"}
    coefs = {}
    for nm in x:
        if nm in res.params.index:
            coefs[nm] = {"beta": float(res.params[nm]), "se": float(res.std_errors[nm]),
                         "p": float(res.pvalues[nm]),
                         "ci": [float(res.conf_int().loc[nm].iloc[0]), float(res.conf_int().loc[nm].iloc[1])]}
    return {"n": int(res.nobs), "entities": int(d.index.get_level_values(0).nunique()),
            "within_r2": float(res.rsquared_within), "overall_r2": float(res.rsquared_overall),
            "coefs": coefs, "note": "entity+time FE, clustered-by-entity SE"}


def event_study(growth: pd.Series, event_period, k: int = 3) -> dict:
    """Simple pre/post break: mean growth in the k quarters before vs after an
    event. NOT a true DiD (no control) unless a control residual is passed in;
    interpret as descriptive. Returns pre/post means and the step."""
    s = growth.sort_index()
    idx = list(s.index)
    if event_period not in [str(i) for i in idx]:
        # find nearest
        pass
    labels = [str(i) for i in idx]
    try:
        pos = labels.index(str(event_period))
    except ValueError:
        return {"error": f"event {event_period} not in series"}
    pre = s.iloc[max(0, pos - k):pos]
    post = s.iloc[pos:pos + k]
    return {"event": str(event_period), "pre_mean": float(pre.mean()) if len(pre) else None,
            "post_mean": float(post.mean()) if len(post) else None,
            "step": (float(post.mean() - pre.mean()) if len(pre) and len(post) else None),
            "n_pre": len(pre), "n_post": len(post),
            "note": "descriptive pre/post; no control group unless residualized first"}


def resid_corr(a: pd.Series, b: pd.Series) -> dict:
    """Correlation of two (residual) series over their overlap."""
    df = pd.concat([a.rename("a"), b.rename("b")], axis=1).dropna()
    if len(df) < 4:
        return {"error": "insufficient overlap", "n": len(df)}
    r = float(df["a"].corr(df["b"]))
    return {"corr": r, "n": int(len(df))}
