"""V3-13: improved cross-entropy (iCE) importance sampling with a von Mises-Fisher-Nakagami (vMFN) density
(Papaioannou, Geyer and Straub 2019), for rare-event probabilities P(g(U) <= 0), U ~ N(0, I_d).

Opt-in utility (e.g. P(wind shear or max-q load above a limit) from a sample-to-response map in standard-normal
space). One vMFN component: direction ~ vMF(mu, kappa), radius ~ Nakagami(m, omega).
"""
import numpy as np
from scipy import special, stats


def _vmf_sample(mu, kappa, n, rng):
    """Wood (1994) sampler on the unit sphere in d dims."""
    d = len(mu)
    if kappa < 1e-8:
        x = rng.standard_normal((n, d))
        return x / np.linalg.norm(x, axis=1, keepdims=True)
    b = (d - 1) / (2 * kappa + np.sqrt(4 * kappa ** 2 + (d - 1) ** 2))
    x0 = (1 - b) / (1 + b)
    c = kappa * x0 + (d - 1) * np.log(1 - x0 ** 2)
    w = np.empty(n)
    todo = np.arange(n)
    while len(todo):
        z = rng.beta((d - 1) / 2, (d - 1) / 2, len(todo))
        ww = (1 - (1 + b) * z) / (1 - (1 - b) * z)
        ok = kappa * ww + (d - 1) * np.log(1 - x0 * ww) - c >= np.log(rng.uniform(size=len(todo)))
        w[todo[ok]] = ww[ok]
        todo = todo[~ok]
    v = rng.standard_normal((n, d))
    v -= (v @ mu)[:, None] * mu
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    return w[:, None] * mu + np.sqrt(np.clip(1 - w ** 2, 0, None))[:, None] * v


def _vmf_logpdf(a, mu, kappa):
    d = len(mu)
    if kappa < 1e-8:
        return np.full(len(a), special.gammaln(d / 2) - np.log(2) - (d / 2) * np.log(np.pi))
    nu = d / 2 - 1
    logc = nu * np.log(kappa) - (d / 2) * np.log(2 * np.pi) - (np.log(special.ive(nu, kappa)) + kappa)
    return logc + kappa * (a @ mu)


def _logq(u, mu, kappa, m, omega):
    """log density of the vMFN in Cartesian coordinates."""
    d = u.shape[1]
    r = np.linalg.norm(u, axis=1)
    a = u / r[:, None]
    return stats.nakagami.logpdf(r, m, scale=np.sqrt(omega)) + _vmf_logpdf(a, mu, kappa) - (d - 1) * np.log(r)


def _logphi(u):
    return -0.5 * (u ** 2).sum(1) - 0.5 * u.shape[1] * np.log(2 * np.pi)


def ice_vmfn(g, d, n=1000, delta=1.5, max_iter=50, seed=0):
    """g: (n, d) standard-normal points -> (n,) limit state, failure where g <= 0. Returns (pf, info).
    n samples per level; stops when the coefficient of variation of the failure weights is below delta."""
    rng = np.random.default_rng(seed)
    mu, kappa, m, omega = np.eye(d)[0], 0.0, d / 2, float(d)          # start: the standard normal itself (chi_d radius)
    sigma, total = np.inf, 0
    for it in range(max_iter):
        r = np.sqrt(stats.nakagami.rvs(m, scale=np.sqrt(omega), size=n, random_state=rng) ** 2)
        u = r[:, None] * _vmf_sample(mu, kappa, n, rng)
        gu = np.asarray(g(u), float)
        total += n
        lw = _logphi(u) - _logq(u, mu, kappa, m, omega)
        w0 = np.exp(lw - lw.max())
        fail = gu <= 0
        if fail.any():
            wf = w0 * fail
            if wf.std() / max(wf.mean(), 1e-300) <= delta:
                break
        # next smoothing width: CoV of Phi(-g/s) / Phi(-g/sigma) equal to delta (bisection)
        prev = stats.norm.logcdf(-gu / sigma) if np.isfinite(sigma) else np.zeros(n)

        def cov(s):
            x = np.exp(stats.norm.logcdf(-gu / s) - prev)
            return x.std() / max(x.mean(), 1e-300)
        lo, hi = 1e-6, sigma if np.isfinite(sigma) else 10 * np.abs(gu).mean() + 1
        for _ in range(60):
            s = 0.5 * (lo + hi)
            lo, hi = (s, hi) if cov(s) > delta else (lo, s)
        sigma = hi
        wt = w0 * np.exp(stats.norm.logcdf(-gu / sigma))
        wt /= wt.sum()
        a = u / np.linalg.norm(u, axis=1, keepdims=True)
        s_a = wt @ a
        rbar = min(np.linalg.norm(s_a), 0.999999)
        mu = s_a / np.linalg.norm(s_a)
        kappa = max(rbar * (d - rbar ** 2) / (1 - rbar ** 2), 0.0)
        r2 = (u ** 2).sum(1)
        omega = float(wt @ r2)
        m = max(omega ** 2 / max(float(wt @ (r2 - omega) ** 2), 1e-12), 0.5)
    pf = float(np.mean(np.exp(lw) * fail))
    return pf, dict(levels=it + 1, samples=total, mu=mu, kappa=kappa, m=m, omega=omega,
                    converged=bool(fail.any()) and it < max_iter - 1)
