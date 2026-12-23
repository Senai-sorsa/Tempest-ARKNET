"""GX10: defensive subspace importance sampling in the global generator's noise space vs crude MC and the M9-style metric tilt.
Target = generator physical output (to_physical(raw)) at one place/time, as a function of eps (32-D N(0,1)); chi and member drawn
from their priors (not tilted). Two load proxies at p ~ 1e-3; 1M-row brute force is the truth; R repeats per method give empirical variances."""
import sys, time, numpy as np, pandas as pd
sys.path.insert(0, ".")
from tempest.output.global_atmosphere import GlobalAtmosphere
from tempest.generator.sample import to_physical
from tempest.generator import features as F, sample as S
from tempest.profiles.to_heights import HEIGHTS
from tempest_weather_v2.montecarlo import _ppf_normal

H = np.asarray(HEIGHTS, float); NH = len(H)
ga = GlobalAtmosphere(threads=6); F.set_active(ga.names); S.set_rh_target("dpd")
T0 = pd.Timestamp("2021-01-15 12:00")      # fit-era date; no observations are used anywhere
drv, _ = ga.drivers(T0, 1, np.random.default_rng(0))
COND = {}

def gen(eps, rng):
    n = len(eps)
    if n not in COND:
        COND[n] = ga.cond(28.5, -80.6, T0, np.repeat(drv, n, 0))[0]
    chi = (rng.chisquare(ga.nu, (n, ga.chi_dims))).astype(np.float32)
    return to_physical(ga.raw(COND[n], rng, (eps.astype(np.float32), chi)))

lo3 = H <= 3000.0
def shear03(x):                        # max layer vector shear 0-3 km (1/s)
    u, v = x[:, :NH][:, lo3], x[:, NH:2 * NH][:, lo3]
    return (np.hypot(np.diff(u, 1), np.diff(v, 1)) / np.diff(H[lo3])).max(1)

hq = (H >= 6000) & (H <= 14000)
Tstd = 288.15 - 0.0065 * np.minimum(H, 11000.0)
rho_std = 1.225 * (Tstd / 288.15) ** 4.256 * np.where(H > 11000, np.exp(-(H - 11000) / 6341.6), 1.0)
def qalpha(x):                         # Max-Q q*alpha proxy: max 6-14 km of 0.5 rho V_r |wind| (V_r 400 m/s), rho ~ rho_std * Tstd / T
    sp = np.hypot(x[:, :NH], x[:, NH:2 * NH])[:, hq]
    rho = (rho_std * Tstd)[hq] / x[:, 2 * NH:3 * NH][:, hq]
    return (0.5 * rho * 400.0 * sp).max(1)

def mean_wind03(x):
    return np.hypot(x[:, :NH], x[:, NH:2 * NH])[:, lo3].mean(1)

def plain(n, rng, f, chunk=200_000):
    out = []
    for k in range(0, n, chunk):
        m = min(chunk, n - k); out.append(f(gen(rng.standard_normal((m, ga.noise_dim)), rng)))
    return np.concatenate(out)

def logphi(e):
    return -0.5 * (e * e).sum(1)

def subspace_is(f, t, n_total, rng, alpha=0.1, k=3, pilot=1000, ce_n=500, ce_it=3, rho=0.1):
    """Pilot -> 3-D subspace (top eigenvectors of E[eps eps^T | f > pilot q90] - I) -> cross-entropy Gaussian N(mu, S) in it
    -> defensive mixture q = alpha p + (1 - alpha) g, weights p / q <= 1 / alpha. Every f call counts toward n_total."""
    e0 = rng.standard_normal((pilot, ga.noise_dim)); y0 = f(gen(e0, rng))
    tail = e0[y0 >= np.quantile(y0, 0.9)]
    w_, V = np.linalg.eigh(tail.T @ tail / len(tail) - np.eye(ga.noise_dim))
    B = V[:, np.argsort(-np.abs(w_))[:k]]                       # (32, k), orthonormal
    mu, Sg = tail @ B, None
    mu, Sg = mu.mean(0), np.cov(mu.T) + 1e-3 * np.eye(k)
    used = pilot

    def draw(n):
        e = rng.standard_normal((n, ga.noise_dim))
        g = rng.random(n) >= alpha                              # from g: replace the subspace part
        z = rng.multivariate_normal(mu, Sg, g.sum())
        e[g] = e[g] - (e[g] @ B) @ B.T + z @ B.T
        zb = e @ B
        lp = -0.5 * (zb * zb).sum(1)                             # log p of the subspace part (complement cancels)
        d = zb - mu; Si = np.linalg.inv(Sg)
        lg = -0.5 * np.einsum("ij,jk,ik->i", d, Si, d) - 0.5 * np.log(np.linalg.det(Sg))
        w = 1.0 / (alpha + (1 - alpha) * np.exp(lg - lp))
        return e, w

    for _ in range(ce_it):                                      # CE: elite of the current proposal, weighted back to p
        e, w = draw(ce_n); y = f(gen(e, rng)); used += ce_n
        lev = min(np.quantile(y, 1 - rho), t)
        el = y >= lev
        zb, we = (e[el] @ B), w[el]
        mu = (we[:, None] * zb).sum(0) / we.sum()
        d = zb - mu; Sg = (we[:, None, None] * d[:, :, None] * d[:, None, :]).sum(0) / we.sum() + 1e-3 * np.eye(k)
    n = n_total - used
    e, w = draw(n); y = f(gen(e, rng))
    term = w * (y > t)
    return term.mean(), term.std(ddof=1) / np.sqrt(n), float(w.sum() ** 2 / (w * w).sum())

def m9_tilt(f, t, n, rng, pool_m=45_000, tilt=2.0):
    """M9 run_importance logic (pool drawn from the generator, tilt on mean wind 0-3 km); the pool's f is evaluated only for chosen rows."""
    ep = rng.standard_normal((pool_m, ga.noise_dim)); xp = gen(ep, rng)
    x = mean_wind03(xp)
    r = np.argsort(np.argsort(x, kind="stable"), kind="stable"); z = _ppf_normal((r + 0.5) / pool_m)
    lq = tilt * z; q = np.exp(lq - lq.max()); q /= q.sum()
    idx = rng.choice(pool_m, n, p=q); w = (1.0 / pool_m) / q[idx]
    term = w * (f(xp[idx]) > t)
    return term.mean(), term.std(ddof=1) / np.sqrt(n), float(w.sum() ** 2 / (w * w).sum())

if __name__ == "__main__":
    R, N = int(sys.argv[1]) if len(sys.argv) > 1 else 20, 4500
    for name, f in (("shear03", shear03), ("qalpha", qalpha)):
        t0 = time.time()
        t = float(np.quantile(plain(200_000, np.random.default_rng(11), f), 0.999))
        bf = plain(1_000_000, np.random.default_rng(12), f) > t
        p = bf.mean(); se_bf = np.sqrt(p * (1 - p) / len(bf))
        bf50 = bf[:50_000].mean()
        print(f"\n== {name}: threshold {t:.5g}; brute force 1M p = {p:.3e} +- {se_bf:.1e} (95 % {p - 1.96 * se_bf:.3e}..{p + 1.96 * se_bf:.3e}); first 50k {bf50:.3e}  [{time.time() - t0:.0f} s]", flush=True)
        var_crude = p * (1 - p) / N
        for meth in ("crude", "m9", "subspace"):
            est, cov, ess = [], 0, []
            for r in range(R):
                rng = np.random.default_rng(1000 + r)
                if meth == "crude":
                    y = plain(N, rng, f) > t; m, s, ne = y.mean(), y.std(ddof=1) / np.sqrt(N), N
                elif meth == "m9":
                    m, s, ne = m9_tilt(f, t, N, rng)
                else:
                    m, s, ne = subspace_is(f, t, N, rng)
                est.append(m); ess.append(ne); cov += abs(m - p) <= 1.96 * max(s, 1e-12)
            est = np.array(est); v = est.var(ddof=1)
            print(f"  {meth:9s} n={N}: mean {est.mean():.3e} (bias {est.mean() / p - 1:+.1%}), emp sd {np.sqrt(v):.2e}, "
                  f"VR vs crude theory {var_crude / max(v, 1e-30):6.1f}x, own-CI covers truth {cov}/{R}, ESS {np.mean(ess):.0f}", flush=True)
