"""GX10 v3: subset simulation (Au & Beck 2001) over the generator's whole noise (eps N(0,1), chi chi2(nu) via the exact
Gaussian-copula step chi_step, member uniform). pCN moves (rho) keep the prior invariant, so accept = stay above the level.
Budget = n_lv f-evaluations per level; p0 = 0.1. Same targets / truth / repeats as gx10_is.py.
argv: R [n_lv] [rho]."""
import sys, numpy as np
sys.path.insert(0, ".")
import gx10_is as G
import gx10_v2 as V

ga = G.ga; D, CD, K, NU = ga.noise_dim, ga.chi_dims, ga.K, float(ga.nu)

def f_of(f, e, c, m, rng):
    return np.asarray(f(V.gen_m(e.astype(np.float32), c.astype(np.float32), m, rng)), float)

def sus(f, t, rng, n_lv=1500, p0=0.1, rho=0.8, max_lv=4):
    e = rng.standard_normal((n_lv, D)); c = rng.chisquare(NU, (n_lv, CD)); m = rng.integers(0, K, n_lv)
    y = f_of(f, e, c, m, rng); p, used, deltas = 1.0, n_lv, []
    for lv in range(max_lv):
        b = np.quantile(y, 1 - p0)
        if b >= t or lv == max_lv - 1:
            pf = (y > t).mean(); deltas.append((1 - pf) / max(pf * n_lv, 1e-12))
            return p * pf, used, deltas
        p *= p0; deltas.append((1 - p0) / (p0 * n_lv))
        s = np.flatnonzero(y >= b)[: int(p0 * n_lv)]; L = n_lv // len(s)
        E, C, M, Y = e[s], c[s], m[s], y[s]; keep = [(E, C, M, Y)]
        for _ in range(L - 1):     # one batched pCN step for every chain
            E2 = rho * E + np.sqrt(1 - rho * rho) * rng.standard_normal(E.shape)
            C2 = ga.chi_step(C.astype(np.float32), rho, NU, rng).astype(float)
            M2 = np.where(rng.random(len(M)) < 0.3, rng.integers(0, K, len(M)), M)   # symmetric under the uniform prior
            Y2 = f_of(f, E2, C2, M2, rng); used += len(s)
            a = Y2 >= b
            E, C, M, Y = np.where(a[:, None], E2, E), np.where(a[:, None], C2, C), np.where(a, M2, M), np.where(a, Y2, Y)
            keep.append((E, C, M, Y))
        e, c, m, y = (np.concatenate([k[j] for k in keep]) for j in range(4))
    raise AssertionError

if __name__ == "__main__":
    R = int(sys.argv[1]); n_lv = int(sys.argv[2]) if len(sys.argv) > 2 else 1500; rho = float(sys.argv[3]) if len(sys.argv) > 3 else 0.8
    print(f"subset simulation n_lv={n_lv} rho={rho}", flush=True)
    for name, f in (("shear03", G.shear03), ("qalpha", G.qalpha)):
        t = float(np.quantile(G.plain(200_000, np.random.default_rng(11), f), 0.999))
        p = (G.plain(1_000_000, np.random.default_rng(12), f) > t).mean()
        est, us, cov = [], [], 0
        for r in range(R):
            m_, u, d = sus(f, t, np.random.default_rng(2000 + r), n_lv, rho=rho)
            est.append(m_); us.append(u)
            cov += abs(m_ - p) <= 1.96 * m_ * np.sqrt(3 * sum(d))   # shortcut: chain correlation gamma ~ 2 assumed, not estimated
        est = np.array(est); v = est.var(ddof=1); N = np.mean(us)
        print(f"  {name}: truth {p:.3e}; SuS mean n={N:.0f}: mean {est.mean():.3e} (bias {est.mean() / p - 1:+.1%}), emp sd {np.sqrt(v):.2e}, "
              f"VR vs crude {p * (1 - p) / N / max(v, 1e-30):5.1f}x, own-CI(g=2) covers {cov}/{R}", flush=True)
