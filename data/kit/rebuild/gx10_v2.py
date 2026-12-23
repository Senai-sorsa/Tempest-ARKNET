"""GX10 v2: joint defensive CE importance sampling over the generator's whole noise: eps mean shift (k-D subspace or full 32-D),
chi scale (Gamma with scale c_j per chi dim) and member probabilities; defensive mixture alpha with the prior, weights <= 1 / alpha.
Variants (argv[2]): k=3/8/32, chi tilt on/off, member tilt on/off. Same truth / repeats / budget as v1 (gx10_is.py)."""
import sys, numpy as np
sys.path.insert(0, "."); sys.path.insert(0, sys.argv[3] if len(sys.argv) > 3 else ".")
import gx10_is as G

FULLCOV = False   # v2a: CE covariance collapsed (bias -100 % shear); mean-shift only, S = I
ga = G.ga; D, CD, K, NU = ga.noise_dim, ga.chi_dims, ga.K, float(ga.nu)

def gen_m(eps, chi, mem, rng):
    """rows with chosen member indices: place row i at a position == mem[i] (mod K) of a padded batch."""
    n = len(eps); cnt = np.bincount(mem, minlength=K); L = int(cnt.max()) * K
    E = np.zeros((L, D), np.float32); C = np.full((L, CD), NU, np.float32); pos = np.empty(n, int)
    for k in range(K):
        ii = np.flatnonzero(mem == k); p = k + K * np.arange(len(ii)); E[p], C[p], pos[ii] = eps[ii], chi[ii], p
    if L not in G.COND:
        G.COND[L] = ga.cond(28.5, -80.6, G.T0, np.repeat(G.drv, L, 0))[0]
    return G.to_physical(ga.raw(G.COND[L], rng, (E, C)))[pos]

class Prop:
    def __init__(self, B, tilt_chi, tilt_mem):
        self.B, self.tc, self.tm = B, tilt_chi, tilt_mem
        k = B.shape[1]; self.mu, self.S = np.zeros(k), np.eye(k); self.c = np.ones(CD); self.pi = np.full(K, 1.0 / K)

    def draw(self, n, rng, alpha):
        e = rng.standard_normal((n, D)); chi = rng.chisquare(NU, (n, CD)); mem = rng.integers(0, K, n)
        g = rng.random(n) >= alpha; ng = int(g.sum()); B = self.B
        if B.shape[1]:
            z = rng.multivariate_normal(self.mu, self.S, ng); e[g] = e[g] - (e[g] @ B) @ B.T + z @ B.T
        if self.tc: chi[g] = rng.gamma(NU / 2, 2 * self.c, (ng, CD))
        if self.tm: mem[g] = rng.choice(K, ng, p=self.pi)
        zb = e @ B; d = zb - self.mu
        lr = np.zeros(n) if not B.shape[1] else -0.5 * np.einsum("ij,jk,ik->i", d, np.linalg.inv(self.S), d) - 0.5 * np.log(np.linalg.det(self.S)) + 0.5 * (zb * zb).sum(1)
        if self.tc: lr += (-NU / 2 * np.log(self.c) - chi / (2 * self.c) + chi / 2).sum(1)
        if self.tm: lr += np.log(self.pi[mem] * K)
        w = 1.0 / (alpha + (1 - alpha) * np.exp(np.clip(lr, -50, 50)))
        return e, chi, mem, w

    def update(self, e, chi, mem, w):
        zb = e @ self.B; s = w.sum()
        self.mu = (w[:, None] * zb).sum(0) / s if zb.shape[1] else self.mu
        d = zb - self.mu; k = len(self.mu)
        if FULLCOV: self.S = (w[:, None, None] * d[:, :, None] * d[:, None, :]).sum(0) / s + 1e-2 * np.eye(k) if len(w) > 3 * k else np.eye(k)
        if self.tc: self.c = np.clip((w[:, None] * chi).sum(0) / s / NU, 0.3, 1.0)
        if self.tm: self.pi = 0.9 * np.bincount(mem, w, K) / s + 0.1 / K

def joint_is(f, t, n_total, rng, k=8, tilt_chi=True, tilt_mem=True, alpha=0.1, pilot=1000, ce_n=500, ce_it=4, rho=0.1):
    e0 = rng.standard_normal((pilot, D)); c0 = rng.chisquare(NU, (pilot, CD)); m0 = rng.integers(0, K, pilot)
    y0 = f(gen_m(e0, c0, m0, rng)); el = y0 >= np.quantile(y0, 1 - rho)
    if k == 0:
        B = np.zeros((D, 0))   # v2b: no eps tilt, chi / member only
    elif k >= D:
        B = np.eye(D)
    else:   # directions: hit-mean first, then top excess second-moment eigenvectors, orthonormalised
        m = e0[el].mean(0); Cm = e0[el].T @ e0[el] / el.sum() - np.eye(D); w_, V = np.linalg.eigh(Cm)
        B = np.linalg.qr(np.column_stack([m] + [V[:, j] for j in np.argsort(-np.abs(w_))[:k - 1]]))[0]
    P = Prop(B, tilt_chi, tilt_mem); P.update(e0[el], c0[el], m0[el], np.ones(el.sum()))
    used = pilot
    for _ in range(ce_it):
        e, c, mm, w = P.draw(ce_n, rng, alpha); y = G.np.asarray(f(gen_m(e, c, mm, rng))); used += ce_n
        lev = min(np.quantile(y, 1 - rho), t); el = y >= lev
        P.update(e[el], c[el], mm[el], w[el])
    n = n_total - used
    e, c, mm, w = P.draw(n, rng, alpha); y = f(gen_m(e, c, mm, rng))
    term = w * (y > t)
    return term.mean(), term.std(ddof=1) / np.sqrt(n), float(w.sum() ** 2 / (w * w).sum())

if __name__ == "__main__":
    R, N = int(sys.argv[1]), 4500
    k, tc, tm, fc = (int(a) for a in (sys.argv[2] + ",0").split(",")[:4]); FULLCOV = bool(fc)
    print(f"variant k={k} chi_tilt={tc} member_tilt={tm} fullcov={fc}", flush=True)
    for name, f in (("shear03", G.shear03), ("qalpha", G.qalpha)):
        t = float(np.quantile(G.plain(200_000, np.random.default_rng(11), f), 0.999))
        p = (G.plain(1_000_000, np.random.default_rng(12), f) > t).mean()
        est, cov, ess = [], 0, []
        for r in range(R):
            m, s, ne = joint_is(f, t, N, np.random.default_rng(1000 + r), k, bool(tc), bool(tm))
            est.append(m); ess.append(ne); cov += abs(m - p) <= 1.96 * max(s, 1e-12)
        est = np.array(est); v = est.var(ddof=1)
        print(f"  {name}: truth {p:.3e}; joint n={N}: mean {est.mean():.3e} (bias {est.mean() / p - 1:+.1%}), emp sd {np.sqrt(v):.2e}, "
              f"VR vs crude {p * (1 - p) / N / max(v, 1e-30):5.1f}x, own-CI covers {cov}/{R}, ESS {np.mean(ess):.0f}", flush=True)
