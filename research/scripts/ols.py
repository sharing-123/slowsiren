"""Two-way fixed effects linear model with cluster robust (CR1) errors, written out so the arithmetic is visible."""
import numpy as np, pandas as pd
from scipy import stats
def demean(M, groups, tol=1e-9, it=500):
    M = M.astype(float).copy(); G = [pd.factorize(g)[0] for g in groups]; N = [np.bincount(g) for g in G]
    for _ in range(it):
        old = M.copy()
        for g, n in zip(G, N):
            for j in range(M.shape[1]): M[:, j] -= (np.bincount(g, M[:, j]) / n)[g]
        if np.abs(M - old).max() < tol: break
    return M
def fe(y, X, groups, cluster):
    X = np.asarray(X, float); X = X[:, None] if X.ndim == 1 else X; Z = demean(np.column_stack([np.asarray(y, float), X]), groups); y, X = Z[:, 0], Z[:, 1:]
    A = np.linalg.pinv(X.T @ X); b = A @ X.T @ y; e = y - X @ b; c = pd.factorize(cluster)[0]; G = c.max() + 1
    S = np.column_stack([np.bincount(c, X[:, j] * e, G) for j in range(X.shape[1])]); k = X.shape[1] + sum(len(np.unique(g)) for g in groups); n = len(y)
    V = A @ (S.T @ S) @ A * G / (G - 1) * (n - 1) / (n - k); se = np.sqrt(np.diag(V)); q = stats.t.ppf(.975, G - 1)
    return dict(b=b, se=se, lo=b - q * se, hi=b + q * se, p=2 * stats.t.sf(np.abs(b / se), G - 1), n=n, G=G)
def change(d, y='late', a=2019, b=2026, months=range(1, 10), place='zip'):
    q = d[d.ok & d.y.isin([a, b]) & d.m.isin(months) & d[place].notna()]; r = fe(q[y], (q.y == b).astype(float), [q[place], q.h], q[place])
    g = q.groupby('y')[y].mean(); n = q.groupby('y').size()
    return dict(n_a=int(n[a]), n_b=int(n[b]), raw_a=float(g[a]), raw_b=float(g[b]), raw=float(g[b] - g[a]), est=float(r['b'][0]), se=float(r['se'][0]), lo=float(r['lo'][0]), hi=float(r['hi'][0]), p=float(r['p'][0]), clusters=int(r['G']))
