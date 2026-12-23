"""Features for the live-mode tests; no judging. Usage: l2_feat.py <cache dir>
Rows: at most 120 MLS and 120 SABER profiles per satellite day 2004-2023 (rows.npz). Climatology of ERA5 (E) and of the gridded chain (C, net copy <= 2014): place x level,
season harmonics 0-2, fitted on 2001-2014 only. For each age L the newest cached ERA5 day with age L-1 .. L+3 days (nearest to L):
 S = ERA5 anomaly, D = ERA5 minus chain on that same old day (minus its own climatology), each split along longitude into
 zonal mean | wave 1 | wave 1 shifted by a quarter | wave 2 | wave 2 shifted | rest (waves 3+) ; plus the zonal mean of the u anomaly.
f_{L}.npy: (row, 13, 30 levels) float16; missing day = nan. e_{L}.npy age in days."""
import os, sys, time, numpy as np
from numpy.lib.format import open_memmap
W = sys.argv[1]; A0 = lambda dt: (np.array([np.datetime64(f"{d//10000}-{d//100%100:02d}-{d%100:02d}") for d in dt]).astype(int))
def H(day):
    d = day.astype("M8[D]"); x = 2 * np.pi * (d - d.astype("M8[Y]").astype("M8[D]")).astype(int) / 365.25; return np.stack([np.ones(len(x)), np.cos(x), np.sin(x), np.cos(2 * x), np.sin(2 * x)], 1)
if not os.path.exists(W + "/clim.npz"):
    hh = np.zeros((5, 5)); hy = {"E": 0., "C": 0.}
    for y in range(2001, 2015):
        g = np.load(f"{W}/g_{y}.npz"); h = H(A0(g["date"])); hh += h.T @ h
        for k in "EC": hy[k] = hy[k] + np.tensordot(h, g[k].astype("f4"), (0, 0))
    np.savez(W + "/clim.npz", **{k: np.tensordot(np.linalg.inv(hh), v, (1, 0)).astype("f4") for k, v in hy.items()})
cl = np.load(W + "/clim.npz"); cl = {k: cl[k] for k in "EC"}
if not os.path.exists(W + "/rows.npz"):
    R = []
    for y in range(2004, 2024):
        s = np.load(f"{W}/s_{y}.npz"); g = np.load(f"{W}/g_{y}.npz"); r = np.random.default_rng(y).random(len(s["di"])); key = s["di"].astype(int) * 2 + s["kind"]; o = np.lexsort((r, key)); k = key[o]; first = np.searchsorted(k, k); i = np.sort(o[np.arange(len(o)) - first < 120])
        R.append({**{q: s[q][i] for q in ("kind", "lat", "lon", "t", "Y", "top", "mA", "sA", "mB", "sB")}, "day": A0(g["date"])[s["di"][i]]})
    R = {q: np.concatenate([a[q] for a in R]) for q in R[0]}
    # chain climatology at the row (T) and ERA5 climatology of the 16-18 km column, for the chain's own anomaly
    h = H(R["day"]); n = len(h); cT = np.zeros((n, 30), "f4"); ct = np.zeros((n, 9), "f4"); a = np.clip((84 - R["lat"]) / 6, 0, 27.999); b = (R["lon"] % 360) / 10; i, j = a.astype(int), b.astype(int) % 36; a, b = a - i, b - b.astype(int)
    for ii, jj, w in ((i, j, (1 - a) * (1 - b)), (i, (j + 1) % 36, (1 - a) * b), (i + 1, j, a * (1 - b)), (i + 1, (j + 1) % 36, a * b)):
        for q in range(5): cT += (w * h[:, q])[:, None] * cl["C"][q, ii, jj, 0]
    R["cT"] = cT; np.savez(W + "/rows.npz", **R)
z = np.load(W + "/rows.npz"); day, lat, lon = z["day"], z["lat"].astype(float), z["lon"].astype(float) % 360; n = len(day); print("rows", n, flush=True)
a = np.clip((84 - lat) / 6, 0, 27.999); b = lon / 10; i, j = a.astype(int), b.astype(int) % 36; a, b = (a - i)[:, None, None], (b - b.astype(int))[:, None, None]
dates = np.concatenate([A0(np.load(f"{W}/g_{y}.npz")["date"]) for y in range(2001, 2024)]); yd = np.repeat(np.arange(2001, 2024), [len(np.load(f"{W}/g_{y}.npz")["date"]) for y in range(2001, 2024)]); first = {y: np.flatnonzero(yd == y)[0] for y in range(2001, 2024)}
ud = np.unique(day); Ls = (5, 10, 20, 40, 365); out = {L: open_memmap(f"{W}/f_{L}.npy", "w+", "f2", (n, 13, 30)) for L in Ls}; age = {L: np.full(n, np.nan, "f4") for L in Ls}; cache = {}; rows = {d: np.flatnonzero(day == d) for d in ud}
def year(y):
    if y not in cache:
        for k in [k for k in cache if k < y - 1]: cache.pop(k)
        g = np.load(f"{W}/g_{y}.npz"); h = H(A0(g["date"])).astype("f4"); E = g["E"].astype("f4") - np.tensordot(h, cl["E"], (1, 0)); C = g["C"][..., 0, :].astype("f4") - np.tensordot(h, cl["C"][..., 0, :], (1, 0)); cache[y] = (E, C)
    return cache[y]
def split(f):
    F = np.fft.rfft(f, axis=1); o = [np.broadcast_to(f.mean(1, keepdims=True), f.shape)]
    for k in (1, 2):
        for ph in (1, 1j): G = np.zeros_like(F); G[:, k] = F[:, k] * ph; o.append(np.fft.irfft(G, 36, axis=1))
    G = F.copy(); G[:, :3] = 0; o.append(np.fft.irfft(G, 36, axis=1)); return o
t0 = time.time()
for d in ud:
    r = rows[d]
    for L in Ls:
        c = np.flatnonzero((d - dates >= L - 1) & (d - dates <= L + 3))
        if not len(c): out[L][r] = np.nan; continue
        q = c[abs(d - dates[c] - L).argmin()]; y = yd[q]; E, C = year(y); m = q - first[y]; e = E[m]; g = np.stack(split(e[..., 0, :]) + split(e[..., 0, :] - C[m]) + [np.broadcast_to(e[..., 1, :].mean(1, keepdims=True), e[..., 1, :].shape)], 2); jj = (j[r] + 1) % 36
        out[L][r] = (g[i[r], j[r]] * (1 - b[r]) + g[i[r], jj] * b[r]) * (1 - a[r]) + (g[i[r] + 1, j[r]] * (1 - b[r]) + g[i[r] + 1, jj] * b[r]) * a[r]; age[L][r] = d - dates[q]
for L in Ls: np.save(f"{W}/e_{L}.npy", age[L]); print("age", L, dict(zip(*[x.tolist() for x in np.unique(age[L][np.isfinite(age[L])], return_counts=True)])), "missing", np.isnan(age[L]).sum())
print(f"{time.time()-t0:.0f}s")
