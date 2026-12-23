"""T4 (idea 8, percolation of critical layers): does the wind column below tell how large the small-scale T wiggles (vertical size under ~10 km) are above?
Data: SABER T profiles on days that ERA5 (5-day cache) also has; log of the wiggle variance at 30-45, 45-60, 60-75 km. Wiggle = T minus a 10 km running mean.
Column from ERA5 at the nearest grid point: |u|,|v| at 16-34 km, and the open share: waves of 8 directions and phase speeds 0-40 m/s launched at 16 km,
share not yet absorbed at 34 and 50 km (wind along the direction reaches the phase speed = absorbed), launch weights exp(-c/15).
PASS RULE (before the first run): fit up to 2014, judge 2015-21. Pass if (a) the error (RMSE) of log variance falls by at least 5 % against
latitude x month + solar hour, in at least two of three bands, 95 % interval over years below 0, AND (b) the open share adds at least 1 % beyond
the plain winds. (a) alone means "use the winds for the spread, the percolation picture is not needed". KILL: under 2 %."""
import sys, os, numpy as np
D = sys.argv[1]; ZK = np.array([15.6, 17.1, 18.2, 20.2, 24.1, 27.5, 32.5, 35, 38.8, 43.3, 48.6, 53.5, 57.1, 61.2, 65.9, 68.4, 71.2, 74.1]); BD = [(30, 45), (45, 60), (60, 75)]
rows = []; az = np.arange(8) * np.pi / 4; cs = np.arange(0, 41, 5.); wc = np.exp(-cs / 15); wc = wc / wc.sum() / 8
for y in range(2002, 2024):
    with np.load(f"{D}/e5_{y}.npz") as g: X, date, glat = g["X"], g["date"], g["lat"]
    for i, d in enumerate(date):
        k = (np.datetime64(f"{d//10000}-{d//100%100:02d}-{d%100:02d}") - np.datetime64(f"{y}-01-01")).astype(int) + 1; f = f"data/raw/sat_d8/saber/{y}_{k:03d}.npz"
        if not os.path.exists(f): continue
        with np.load(f) as s: T, z, la, lo, sec = s["T"].astype(float), s["z_km"].astype(float), s["lat"], s["lon"], s["sec"].astype(float)
        T = np.where((T > 120) & (T < 360), T, np.nan); c = (z >= 20) & (z <= 85); T, z = T[:, c], z[c]; g_ = np.isfinite(T).all(1) & (abs(la) < 84) & np.isfinite(lo) & (sec < 9 * 3600)
        T, la, lo, sec = T[g_], la[g_], lo[g_], sec[g_]
        if len(T) < 20: continue
        ker = np.ones(11) / 11; sm = np.array([np.convolve(t, ker, "same") for t in T]); w = T - sm; w -= np.array([np.convolve(t, ker, "same") for t in w])   # second pass takes the curvature of the mean out
        L = np.stack([np.log(w[:, (z >= a) & (z < b)].var(1) + .05) for a, b in BD], 1); j = abs(la[:, None] - glat).argmin(1); x = np.rint((lo % 360) / 10).astype(int) % 36
        U, V = X[i, 1][:, j, x].T.astype(float), X[i, 2][:, j, x].T.astype(float); al = U[..., None] * np.cos(az) + V[..., None] * np.sin(az)              # (n, lev, dir)
        base = al[:, :1]; rise = np.maximum.accumulate(al - base, 1); op = [((rise[:, q][..., None] < cs + 1e-6) * wc).sum((1, 2)) for q in (6, 10)]
        lst = (sec / 3600 + lo / 15) % 24; rows.append(np.column_stack([np.full(len(T), y), np.full(len(T), d // 100 % 100), la, lst, L, np.hypot(U, V)[:, [0, 2, 4, 6]], abs(U[:, [2, 6, 10]]), U[:, [2, 6, 10]], np.column_stack(op)]))
A = np.concatenate(rows); y, mo, la, lst, L = A[:, 0], A[:, 1], A[:, 2], A[:, 3], A[:, 4:7]; W, OP = A[:, 7:17], A[:, 17:19]; tr, te, dv = y <= 2014, (y >= 2015) & (y <= 2021), y >= 2022
print("profiles", tr.sum(), te.sum(), dv.sum()); lb = np.clip(((la + 90) // 10).astype(int), 0, 17); cell = np.eye(18 * 12, dtype=np.float32)[lb * 12 + mo.astype(int) - 1]; h = 2 * np.pi * lst / 24
C0 = np.column_stack([cell] + [f(k * h) * g for k in (1, 2) for f in (np.sin, np.cos) for g in (np.ones(len(h)), abs(la) < 30)]).astype(np.float32); trop = np.array([abs(la) < 25, (abs(la) >= 25) & (la > 0), (abs(la) >= 25) & (la < 0)]).T
def inter(M): M = (M - M[tr].mean(0)) / M[tr].std(0); M = np.column_stack([M, M ** 2]).astype(np.float32); return np.concatenate([M * trop[:, [q]] for q in range(3)], 1)
SET = {"lat x month + hour": lambda: C0, "+ winds 16-50 km": lambda: np.column_stack([C0, inter(W)]), "+ winds 16-18 only": lambda: np.column_stack([C0, inter(W[:, [0, 1, 4, 7]])]), "+ open share": lambda: np.column_stack([C0, inter(OP)]), "+ winds + open share": lambda: np.column_stack([C0, inter(np.column_stack([W, OP]))])}
R = np.random.default_rng(0); P = {}
for nm, F in SET.items():
    F = F().astype(np.float32); it = np.flatnonzero(tr); mu = L[tr].mean(0); H = 5 * np.eye(F.shape[1]); G = np.zeros((F.shape[1], 3))   # normal equations in blocks: little memory
    for q in range(0, len(it), 20000): f = F[it[q:q + 20000]].astype(float); H += f.T @ f; G += f.T @ (L[it[q:q + 20000]] - mu)
    P[nm] = F @ np.linalg.solve(H, G) + mu
for per, mk in (("2015-21", te), ("DEV (look)", dv)):
    for b, (z0, z1) in enumerate(BD):
        u = np.unique(y[mk]); sq = {nm: np.array([((L[:, b] - p[:, b]) ** 2)[mk & (y == v)].sum() for v in u]) for nm, p in P.items()}; r0 = sq["lat x month + hour"]; print(f"{per} {z0}-{z1} km: RMSE of log variance {np.sqrt(r0.sum()/mk.sum()):.3f}")
        for nm in list(SET)[1:]:
            ii = R.integers(0, len(u), (1000, len(u))); q = 100 * (np.sqrt(sq[nm][ii].sum(1) / r0[ii].sum(1)) - 1); print(f"   {nm:22s} {100*(np.sqrt(sq[nm].sum()/r0.sum())-1):+5.1f} % [{np.percentile(q,2.5):+.1f}, {np.percentile(q,97.5):+.1f}]")
