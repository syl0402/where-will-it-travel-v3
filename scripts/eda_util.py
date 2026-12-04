"""Small helpers for the Step 1 EDA (plan 6). Descriptive only; nothing here is a Step 2 feature."""
import numpy as np
from scipy.stats import rankdata, spearmanr


def market_rate(Y, O, rows):
    """Pooled entry rate per market over the overseas cells of the given titles; NaN where no cell."""
    n = O[rows].sum(0)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(n > 0, (Y[rows] * O[rows]).sum(0) / n, np.nan)


def shrunk_rate(Y, O, rows, base, m):
    """(entries + m * base) / (overseas titles + m) per market."""
    return ((Y[rows] * O[rows]).sum(0) + m * base) / (O[rows].sum(0) + m)


def rho(a, b):
    ok = ~(np.isnan(a) | np.isnan(b))
    return float(spearmanr(a[ok], b[ok]).statistic) if ok.sum() > 2 else np.nan


def auc_title(score, y, o):
    """Within-title AUC over overseas markets (ties count half); NaN unless 0 < entries < markets."""
    s, t = score[o], y[o]
    n1 = t.sum()
    n0 = len(t) - n1
    if n1 == 0 or n0 == 0:
        return np.nan
    r = rankdata(s)
    return float((r[t == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def boot_mean(x, groups=None, n=2000, seed=0):
    """95% percentile interval of a mean over titles; stratified by group (e.g. year) when given."""
    x = np.asarray(x, float)
    r = np.random.default_rng(seed)
    if groups is None:
        b = [x[r.integers(0, len(x), len(x))].mean() for _ in range(n)]
    else:
        parts = [x[groups == g] for g in np.unique(groups)]
        b = [np.concatenate([p[r.integers(0, len(p), len(p))] for p in parts]).mean() for _ in range(n)]
    return [float(v) for v in np.percentile(b, [2.5, 97.5])]


def boot_ratio(num, den, n=2000, seed=0):
    """95% interval of sum(num)/sum(den), titles resampled."""
    r = np.random.default_rng(seed)
    b = []
    for _ in range(n):
        i = r.integers(0, len(num), len(num))
        b.append(num[i].sum() / den[i].sum())
    return [float(v) for v in np.percentile(b, [2.5, 97.5])]
