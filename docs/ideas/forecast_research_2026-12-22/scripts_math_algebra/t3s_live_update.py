"""T3. Live update: part of the column is measured at the valid time, the rest follows from the Schur complement (Gaussian conditioning).
z_rest | z_seen ~ N(G z_seen, C_rr - G C_sr), G = C_rs (C_ss + R)^-1. Fit of correlations 2021, scored on 2022, ERA5 as truth.
The measured values are truth + balloon-size noise (bundle table rep_sd), correlated over 2 km in the vertical, so not perfect values.
KILL RULE (before the run): with the lowest 3 km measured, CRPS of u, v or T at 5-12 km must be >= 5 % better than the served net at every
lead day 1..10 (CI < 0), and >= 2 % better than the dull way (regress each height on the same variable at the highest measured height).
Arms of the correlation: S served, M mirrored refit 2021, D dull one-height regression (slopes from 2021 pooled)."""
from common import *
OBS = {"surface 10 m": lambda v, h: h <= 10, "0-1 km": lambda v, h: h <= 1000, "0-3 km": lambda v, h: h <= 3000, "0-5 km": lambda v, h: h <= 5000,
       "aircraft 9-11 km u,v,T": lambda v, h: (v != "RH") & (h >= 9000) & (h <= 11000)}
vn = np.repeat(list(VAR), 44); hh = np.tile(H, 4); K = np.load("docs/ideas/forecast_research_2026-12-22/scripts_math_algebra/work_copulas.npz")
RN = np.exp(-np.abs(hh[:, None] - hh) / 2000) * (vn[:, None] == vn)
rng = np.random.default_rng(0); L0 = [0, 1, 2, 4, 6, 9]
CN = np.linalg.cholesky(RN + 1e-9 * np.eye(D)); BANDS = {"0-1": (0, 1000), "1-5": (1001, 5000), "5-12": (5001, 12000), "12-18": (12001, 18000)}
TL = {}; SDM = []
for mo in range(1, 13):                                   # month by month: under 200 MB, no memory lock needed
    d = resid(2022, [mo]); s = mirror(d["lat"]); SDM.append(np.nanmean(d["sd"][:, 1], (0, 1)))
    for name, f in OBS.items():
        o = np.array([f(a, b) for a, b in zip(vn, hh)]); u = ~o
        for l in L0:
            b = LB[l]; sd = np.nan_to_num(d["sd"][:, l], nan=1.); z = np.nan_to_num(d["r"][:, l] / sd); ok = d["ok"][:, l]
            q = np.nanmean((REP / d["sd"][:, l][ok]), 0); R = RN * q[:, None] * q
            zo = z + (rng.standard_normal(z.shape) @ CN.T) * q
            base = crps(z, 1.) * sd; res = {}
            for k in "SMD":
                if k == "D":
                    C = K["N"][b - 1]; G = np.zeros((u.sum(), o.sum())); vu, vo, ho = vn[u], vn[o], hh[o]; io, iu = np.flatnonzero(o), np.flatnonzero(u); vr = np.ones(u.sum())
                    for i, j in enumerate(iu):
                        c = np.flatnonzero(vo == vn[j])
                        if len(c):
                            c = c[np.argmin(abs(ho[c] - hh[j]))]; G[i, c] = C[j, io[c]] / (1 + R[io[c], io[c]]); vr[i] -= G[i, c] * C[j, io[c]]
                    y, x = z, zo
                else:
                    C = CS[b] if k == "S" else K["M"][b - 1]
                    G = np.linalg.solve(C[np.ix_(o, o)] + R[np.ix_(o, o)], C[np.ix_(o, u)]).T; vr = np.diag(C)[u] - (G * C[np.ix_(u, o)]).sum(1)
                    y, x = (z, zo) if k == "S" else (z * s, zo * s)
                e = y[..., u] - x[..., o] @ G.T; vr = np.sqrt(np.clip(vr, 1e-4, None))
                res[k] = crps(e, vr) * sd[..., u], (np.abs(e / vr) < 1.645)
            for v in VAR:
                for bn, (lo, hi) in BANDS.items():
                    m = (vn[u] == v) & (hh[u] >= lo) & (hh[u] <= hi)
                    if not m.any(): continue
                    w = lambda x: np.where(ok[..., None], x[..., m], 0).sum((1, 2))
                    TL.setdefault((name, l, v, bn), []).append(np.stack([w(base[..., u])] + [w(res[k][0]) for k in "SMD"] + [w(res["M"][1].astype(float)), ok.sum(1) * m.sum()], 1))
last = None
for (name, l, v, bn), x in TL.items():
    if name != last: print("\n###", name, "| CRPS change in % against the served net at heights NOT measured"); last = name
    x = np.concatenate(x); g = {k: 100 * np.array(boot(x[:, [i + 1]], x[:, [0]])) - 100 for i, k in enumerate("SMD")}
    print(f"day {l+1:2d} {v:2s} {bn:5s} S {g['S'][0]:+.1f} M {g['M'][0]:+.1f} [{g['M'][1]:+.1f},{g['M'][2]:+.1f}] dull {g['D'][0]:+.1f} | M against dull {100*x[:,2].sum()/x[:,3].sum()-100:+.1f} | cover90 {x[:,4].sum()/x[:,5].sum():.2f}")
# which heights to measure first (greedy; near-optimal when the gain is close to submodular). Target: drift 0-12 km variance, served sd of day 2
print("\n### Best heights for wind readings: share of the 0-12 km drift variance (u and v) removed, day 2")
C = K["M"][0]; sd = np.mean(SDM, 0); q = REP / sd; P = (C + 0) * sd[:, None] * sd; RR = np.diag((q * sd) ** 2)
F = np.stack([layer("u", 10, 12000), layer("v", 10, 12000)]); tot = np.trace(F @ P @ F.T)
def gain(S):
    i = np.r_[np.array(S), 44 + np.array(S)]
    A = F @ P[:, i]; return np.trace(A @ np.linalg.solve(P[np.ix_(i, i)] + RR[np.ix_(i, i)], A.T)) / tot
S = []
for _ in range(5):
    j = max((j for j in range(44) if j not in S), key=lambda j: gain(S + [j])); S.append(j); print("greedy", [int(H[t]) for t in S], f"{gain(S):.3f}")
b2 = max(((i, j) for i in range(44) for j in range(i)), key=gain); print("best pair", [int(H[t]) for t in b2], f"{gain(list(b2)):.3f}")
for t in (1000, 3000, 5000): print(f"everything up to {t} m", f"{gain(list(np.flatnonzero(H <= t))):.3f}")
