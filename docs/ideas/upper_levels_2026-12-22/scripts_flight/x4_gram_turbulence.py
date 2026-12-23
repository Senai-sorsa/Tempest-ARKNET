"""Chance of turbulent layers (bulk Ri of 500 m layers, 1-18 km): V3 recipe against Earth-GRAM 2016 and 2026 and station climatology. DEV 2022-23, look only, RATIOS ONLY.
Fair Brier score of 'Ri < x' per layer (finite-member correction), and fair CRPS of the number of such layers per profile; same cases for both sides; station bootstrap."""
import sys
sys.path[:0] = [".", "scripts/global"]
import numpy as np, rebuild_bench as RB, earthgram_global as EG
c, y, _, _ = RB.load(); s = c.year.isin([2022, 2023]).to_numpy(); d = c[s].reset_index(drop=True); H = np.asarray(EG.heights(), float); lo = H[:-1]; dz = np.diff(H); K = lo >= 1000
st = d.station.to_numpy(); us = np.unique(st); rng = np.random.default_rng(0); bt = rng.integers(0, len(us), (1000, len(us)))
def Ri(u, v, T):
    S2 = (np.diff(u, axis=-1) ** 2 + np.diff(v, axis=-1) ** 2) / dz ** 2
    return (9.80665 / (.5 * (T[..., 1:] + T[..., :-1])) * (np.diff(T, axis=-1) / dz + .0098) / np.maximum(S2, 1e-10))[..., K]
RY = Ri(*(np.asarray(y[v])[s].astype(float) for v in "uvT")); R = {}
for a, f in {"recipe": "lr4nf4k_msw3a_lqm70s50_sshigh_uv_a16blrocap", "GRAM 2016": "dev_gram", "GRAM 2026": "dev_gram26m", "climatology": "dev_clim"}.items():
    z = np.load(f"data/kit/rebuild/{f}.npz"); i = {k: n for n, k in enumerate(z["case"].astype(str))}; ix = np.array([i.get(str(k), -1) for k in d.case])
    R[a] = Ri(*(np.where((ix >= 0)[:, None, None], z[v][ix].astype(float), np.nan) for v in "uvT"))
bands = ((1, 3), (3, 6), (6, 10), (10, 14), (14, 18)); km = lo[K] / 1000
def sc(r, x):
    ok = np.isfinite(r); n = ok.sum(1); p = (np.where(ok, r < x, 0)).sum(1) / np.maximum(n, 1); o = np.where(np.isfinite(RY), RY < x, np.nan)
    b = np.where(n >= 20, (p - o) ** 2 - p * (1 - p) / np.maximum(n - 1, 1), np.nan)
    g = np.isfinite(r).all((1, 2)) & np.isfinite(RY).all(1) if np.isfinite(r).all((1, 2)).any() else np.zeros(len(r), bool); cn = np.full(len(r), np.nan); q = np.sort((r[g] < x).sum(-1), 1).astype(float); t = np.nansum(o[g], 1); N = q.shape[1]
    cn[g] = abs(q - t[:, None]).mean(1) - (q * (2 * np.arange(1, N + 1) - N - 1)).sum(1) / (N * (N - 1)); return b, cn
def ratio(a, b):
    ok = np.isfinite(a) & np.isfinite(b); P, Q = (np.array([np.where(ok, v, 0)[st == k].sum() for k in us]) for v in (a, b)); w = 100 * (P[bt].sum(1) / Q[bt].sum(1) - 1); l, h = np.quantile(w, [.025, .975])
    return f"{100 * (P.sum() / Q.sum() - 1):+6.1f} % [{l:+.1f},{h:+.1f}] {'W' if h < 0 else 'L' if l > 0 else 'T'}"
for x in (.25, .5, 1.):
    A = {a: sc(r, x) for a, r in R.items()}
    for riv in ("GRAM 2016", "GRAM 2026", "climatology"):
        print(f"Ri < {x} vs {riv:11s} | number per profile {ratio(A['recipe'][1], A[riv][1])} | layer chance " + " | ".join(f"{p}-{q} km {ratio(A['recipe'][0][:, (km >= p) & (km < q)], A[riv][0][:, (km >= p) & (km < q)])}" for p, q in bands))
