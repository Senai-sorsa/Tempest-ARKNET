"""Pressure and density at 24, 30, 34 km: right size and right rare values? Both add up the T departures of the whole column (hydrostatic),
so they test the links between heights, which no per-height T score sees. Balloons 2020-21 (DEV=1: 2022-23, look only), true 16-18 km given.
d ln p(h) = sum w_k dT_k, w_k = g/(R T^2) dz (trapezoid from 18 km); d ln rho = d ln p - dT/T. Drawn size from the sampler's own spread and links:
one global matrix (served) / learned mix (s1.183). Diagnosis; a fault is called if size (seen / drawn) is outside .90-1.10 or beyond 99.8 % range > .6 % (3 times).
cwd = repo root"""
import os, sys, numpy as np
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.getcwd()); sys.path.insert(0, os.path.join(P, "scripts_short_waves"))
s = open(os.path.join(P, "scripts_along_track", "c2_balloon_pairs.py"), encoding="utf8").read(); s = s[:s.index("A = rows(2016")]
s = s.replace(".clip(-8, 8)", "").replace("r=z)", "r=z, X=X, mu=mu, T18=Y[:, 2, 2])"); exec(compile(s, "c2", "exec"))
import strat_links as SL
y = (2022, 2023) if os.environ.get("DEV") else (2020, 2021)
R = rows(*y, 9); n = len(R["r"]); it = slice(2 * ne, 3 * ne)
r, sd, mu = R["r"][:, it], R["sd"][:, it], R["mu"][:, it]; T = R["T18"][:, None] + mu; HH = np.r_[18e3, E]; dz = np.diff(HH)
b = SL.load(); CL = np.empty((n, ne, ne), "f4")
for i in range(0, n, 4096): CL[i:i + 4096] = SL.links(b, R["X"][i:i + 4096], R["sd"][i:i + 4096])[:, it, it]
C1 = C0[it, it]; la = np.abs(R["lat"]); mo = (R["h"] // 24).astype("datetime64[D]").astype("datetime64[M]").astype(int) % 12
win = np.where(R["lat"] >= 0, np.isin(mo, (11, 0, 1, 2)), np.isin(mo, (5, 6, 7, 8)))
G = (("all", la >= 0), ("<25", la < 25), ("25-50 winter", (la >= 25) & (la < 50) & win), ("25-50 rest", (la >= 25) & (la < 50) & ~win), (">50 winter", (la >= 50) & win), (">50 rest", (la >= 50) & ~win))
from scipy.stats import norm
crps = lambda x, q: q * (x / q * (2 * norm.cdf(x / q) - 1) + 2 * norm.pdf(x / q) - 1 / np.pi**.5)
print("years", y, "rows", n)
for h in (24, 30, 34):
    j = int(np.flatnonzero(E == h * 1000)[0]); w = np.zeros((n, ne))
    for k in range(j + 1):                                   # trapezoid weights
        w[:, k] = .5 * (dz[k] + (dz[k + 1] if k < j else 0)) * 9.80665 / 287.05 / T[:, k]**2
    for name in ("p", "rho"):
        W = w.copy(); W[:, j] -= (name == "rho") / T[:, j]
        x = np.where(np.isfinite(r[:, :j + 1]), r[:, :j + 1], np.nan); x = (x * W[:, :j + 1]).sum(1); a = W * sd
        s1, s2 = np.sqrt(np.einsum("ni,ij,nj->n", a, C1, a)), np.sqrt(np.einsum("ni,nij,nj->n", a, CL, a))
        for g, m in G:
            m = m & np.isfinite(x)
            if m.sum() < 300: continue
            q = x[m]; z1, z2 = q / s1[m], q / s2[m]
            print(f"{name:3s} {h} km {g:12s} n {m.sum():6d} | seen rms {100*np.sqrt((q**2).mean()):.2f} % mean {100*q.mean():+.2f} % | seen / drawn: served {np.sqrt((z1**2).mean()):.2f} learned {np.sqrt((z2**2).mean()):.2f}"
                  f" | beyond 99.8 %: {100*np.mean(np.abs(z1) > 3.09):.2f} / {100*np.mean(np.abs(z2) > 3.09):.2f} % | CRPS learned vs served {100*(crps(q, s2[m]).mean()/crps(q, s1[m]).mean()-1):+.1f} %")
