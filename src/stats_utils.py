"""Statistical helpers (tests are always paired with an effect size). AI-assisted (Claude), reviewed by the student."""
import numpy as np, pandas as pd
from scipy import stats

Z = 1.959964

def wilson(k, n, z=Z):
    """Wilson 95% CI for a proportion."""
    if n == 0: return (np.nan, np.nan)
    p = k / n; d = 1 + z**2 / n
    c = (p + z**2 / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / d
    return (c - h, c + h)

def prop_diff_ci(k1, n1, k2, n2, z=Z):
    """Difference p1 - p2 with Wald 95% CI."""
    p1, p2 = k1 / n1, k2 / n2; se = np.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    return p1 - p2, p1 - p2 - z * se, p1 - p2 + z * se

def rel_risk_ci(k1, n1, k2, n2, z=Z):
    """Relative risk (group 1 vs group 2) with log-method 95% CI."""
    rr = (k1 / n1) / (k2 / n2); se = np.sqrt(1 / k1 - 1 / n1 + 1 / k2 - 1 / n2)
    return rr, np.exp(np.log(rr) - z * se), np.exp(np.log(rr) + z * se)

def cohen_d(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    sp = np.sqrt(((len(a) - 1) * a.var(ddof=1) + (len(b) - 1) * b.var(ddof=1)) / (len(a) + len(b) - 2))
    return (a.mean() - b.mean()) / sp

def cliffs_delta(a, b):
    """Cliff's delta = P(a>b) - P(a<b), computed from the Mann-Whitney U statistic."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    u = stats.mannwhitneyu(a, b, alternative="two-sided").statistic
    return 2 * u / (len(a) * len(b)) - 1

def mean_diff_ci(a, b, z=Z):
    """Welch 95% CI for mean(a) - mean(b)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = a.mean() - b.mean(); se = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return d, d - z * se, d + z * se

def mean_ci(x, z=Z):
    x = np.asarray(x, float); m = x.mean(); se = x.std(ddof=1) / np.sqrt(len(x))
    return m, m - z * se, m + z * se

def cramers_v(table):
    chi2 = stats.chi2_contingency(table, correction=False)[0]; n = np.asarray(table).sum()
    r, c = np.asarray(table).shape
    return np.sqrt(chi2 / (n * (min(r, c) - 1)))

def gini(x):
    x = np.sort(np.asarray(x, float)); n = len(x); cum = np.cumsum(x)
    return (n + 1 - 2 * (cum / cum[-1]).sum()) / n

def lorenz(x):
    x = np.sort(np.asarray(x, float)); cum = np.cumsum(x) / x.sum()
    return np.r_[0, np.arange(1, len(x) + 1) / len(x)], np.r_[0, cum]

def ols(y, X, robust=True):
    """OLS with HC1 robust standard errors. X is a DataFrame including a constant column."""
    Xv = X.values.astype(float); y = np.asarray(y, float)
    beta, *_ = np.linalg.lstsq(Xv, y, rcond=None); e = y - Xv @ beta
    n, k = Xv.shape; XtXi = np.linalg.pinv(Xv.T @ Xv)
    if robust:
        meat = (Xv * e[:, None]).T @ (Xv * e[:, None]); cov = XtXi @ meat @ XtXi * n / (n - k)
    else:
        cov = XtXi * (e @ e) / (n - k)
    se = np.sqrt(np.diag(cov))
    return pd.DataFrame({"coef": beta, "se": se, "lo": beta - Z * se, "hi": beta + Z * se}, index=X.columns)
