"""Minimal Gaussian HMM (full covariance) in numpy: Baum-Welch fit, log-likelihood, forward filter.

Written for the regime family (spec desk/specs/AaronMontano99__whynot-lite.md). No code copied from the source
repo (it has no license). Read-only research code.
"""
import numpy as np

REG = 1e-4  # covariance ridge


def _log_gauss(X, means, covs):
    n, d = X.shape
    k = len(means)
    out = np.empty((n, k))
    for j in range(k):
        L = np.linalg.cholesky(covs[j])
        diff = np.linalg.solve(L, (X - means[j]).T)
        out[:, j] = -0.5 * (diff ** 2).sum(0) - np.log(np.diag(L)).sum() - 0.5 * d * np.log(2 * np.pi)
    return out


def _forward_backward(logB, pi, A):
    n, k = logB.shape
    mx = logB.max(1, keepdims=True)
    B = np.exp(logB - mx)
    alpha = np.empty((n, k))
    c = np.empty(n)
    a = pi * B[0]
    c[0] = a.sum()
    alpha[0] = a / c[0]
    for t in range(1, n):
        a = (alpha[t - 1] @ A) * B[t]
        c[t] = a.sum()
        alpha[t] = a / c[t]
    beta = np.ones((n, k))
    for t in range(n - 2, -1, -1):
        beta[t] = (A @ (B[t + 1] * beta[t + 1])) / c[t + 1]
    ll = np.log(c).sum() + mx.sum()
    gamma = alpha * beta
    gamma /= gamma.sum(1, keepdims=True)
    xi = np.zeros((k, k))
    for t in range(n - 1):
        m = alpha[t][:, None] * A * (B[t + 1] * beta[t + 1])[None, :] / c[t + 1]
        xi += m
    return ll, gamma, xi


def loglik(X, model):
    logB = _log_gauss(X, model["means"], model["covs"])
    ll, _, _ = _forward_backward(logB, model["pi"], model["A"])
    return ll


def fit_once(X, k, seed, n_iter=300, tol=1e-5):
    rng = np.random.default_rng(seed)
    n, d = X.shape
    means = X[rng.choice(n, k, replace=False)].copy()
    covs = np.array([np.cov(X.T) + REG * np.eye(d) for _ in range(k)])
    A = np.full((k, k), 0.1 / max(k - 1, 1))
    np.fill_diagonal(A, 0.9)
    if k == 1:
        A = np.ones((1, 1))
    pi = np.full(k, 1.0 / k)
    prev = -np.inf
    for it in range(n_iter):
        logB = _log_gauss(X, means, covs)
        ll, g, xi = _forward_backward(logB, pi, A)
        pi = g[0] + 1e-10
        pi /= pi.sum()
        A = xi + 1e-10
        A /= A.sum(1, keepdims=True)
        w = g.sum(0) + 1e-10
        means = (g.T @ X) / w[:, None]
        for j in range(k):
            D = X - means[j]
            covs[j] = (g[:, j][:, None] * D).T @ D / w[j] + REG * np.eye(d)
        if ll - prev < tol * abs(ll):
            break
        prev = ll
    return dict(pi=pi, A=A, means=means, covs=covs, ll=float(ll), iters=it + 1)


def fit(X, k, seeds):
    best = None
    for s in seeds:
        try:
            m = fit_once(X, k, s)
        except np.linalg.LinAlgError:
            continue
        if best is None or m["ll"] > best["ll"]:
            best = m
    return best


def n_params(k, d):
    return (k - 1) + k * (k - 1) + k * d + k * d * (d + 1) // 2


def filter_probs(X, model):
    """Forward-filtered state probabilities P(state_t | x_1..x_t). Row t uses rows <= t only."""
    logB = _log_gauss(X, model["means"], model["covs"])
    mx = logB.max(1, keepdims=True)
    B = np.exp(logB - mx)
    n, k = B.shape
    out = np.empty((n, k))
    a = model["pi"] * B[0]
    out[0] = a / a.sum()
    for t in range(1, n):
        a = (out[t - 1] @ model["A"]) * B[t]
        out[t] = a / a.sum()
    return out


def to_json(model):
    return {k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in model.items()}


def from_json(d):
    return {k: (np.array(v) if isinstance(v, list) else v) for k, v in d.items()}
