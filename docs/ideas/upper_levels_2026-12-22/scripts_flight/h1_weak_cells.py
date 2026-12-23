"""Where is the V3 recipe weakest against Earth-GRAM (2016 and 2026) and against the station climatology? DEV 2022-23, look only, ratios only.
Quantities: u, v, T, wind speed, 1 km changes of T and wind, layer-mean u, v, T (0-1, 1-5, 5-12, 12-18 km). Cells: belt x season, local time, elevation. Prints every cell whose upper 95 % end (station bootstrap) is above 0 = no clear win."""
import sys; sys.path[:0] = [".", "scripts/global"]
import numpy as np, pandas as pd
import rebuild_bench as RB, earthgram_global as EG
c, y, m, cl = RB.load(); yr = c.year.to_numpy(); dev = (yr == 2022) | (yr == 2023); d = c[dev].reset_index(drop=True); H = np.asarray(EG.heights(), float); st = d.station.to_numpy(); us = np.unique(st)
rng = np.random.default_rng(0); bt = rng.integers(0, len(us), (1000, len(us)))
A = {"recipe": "lr4nf4k_msw3a_lqm70s50_sshigh_uv_a16blrocap", "g16": "dev_gram", "g26": "dev_gram26m", "clim": "dev_clim"}
Y = {v: y[v][dev].astype(float) for v in "uvT"}
k1 = np.array([int(np.argmin(abs(H - h - 1000))) for h in H]); okk = abs(H[k1] - H - 1000) < 110
def quant(q):
    o = {v: q[v] for v in "uvT"}; o["speed"] = np.hypot(q["u"], q["v"])
    o["dT 1km"] = np.where(okk, q["T"][..., k1] - q["T"], np.nan); o["shear 1km"] = np.where(okk, np.hypot(q["u"][..., k1] - q["u"], q["v"][..., k1] - q["v"]), np.nan)
    for v in "uvT":
        o["mean " + v] = np.stack([np.nan_to_num(q[v][..., (H >= a) & (H <= b)]).mean(-1) + 0 * q[v][..., (H >= a) & (H <= b)].sum(-1) for a, b in B], -1)
    return o
B = [(0, 1000), (1000, 5000), (5000, 12000), (12000, 18001)]; bn = ["0-1", "1-5", "5-12", "12-18"]
to = quant(Y); S = {}
for a, f in A.items():
    z = np.load(f"data/kit/rebuild/{f}.npz"); i = {k: n for n, k in enumerate(z["case"].astype(str))}; ix = np.array([i.get(str(k), -1) for k in d.case]); q = {}
    for v in "uvT": q[v] = np.where((ix >= 0)[:, None, None], z[v][ix].astype(float), np.nan)
    if a != "recipe": print(a, "members", q["u"].shape[1])
    o = quant(q)
    for n in o:
        e, t = o[n], to[n]; M = np.isfinite(e).sum(1); good = np.isfinite(t) & (M >= 20)
        s = np.full(t.shape, np.nan)
        for j in range(t.shape[1]):
            g = good[:, j]
            if g.sum() < 5: continue
            x = np.sort(e[g, :, j], 1); mm = np.isfinite(x).all(1); w = np.where(g)[0][mm]; x = x[mm]; N = x.shape[1]; r = 2 * np.arange(1, N + 1) - N - 1
            s[w, j] = abs(x - t[w, j][:, None]).mean(1) - (x * r).sum(1) / (N * (N - 1))   # fair CRPS
        S[a, n] = s
al = d.lat.abs().to_numpy(); mo = pd.to_datetime(d.time_utc, utc=True); lst = (mo.dt.hour + d.lon / 15) % 24; mon = np.where(d.lat < 0, (mo.dt.month + 5) % 12 + 1, mo.dt.month); sea = np.array(["DJF", "DJF", "MAM", "MAM", "MAM", "JJA", "JJA", "JJA", "SON", "SON", "SON", "DJF"])[mon - 1]
bl = np.array(["0-23", "23-35", "35-55", "55-90"])[np.digitize(al, [23.5, 35, 55])]
G = {"all": np.ones(len(d), bool)}
for b in np.unique(bl):
    G[b] = bl == b
    for s in ("DJF", "MAM", "JJA", "SON"): G[b + " " + s] = (bl == b) & (sea == s)
G["night 21-05"] = ((lst >= 21) | (lst < 5)).to_numpy(); G["day 9-17"] = ((lst >= 9) & (lst < 17)).to_numpy(); G["elev>800"] = d.elev.to_numpy() > 800
for r in ("g16", "g26", "clim"):
    print(f"\n== recipe against {r}: score difference %, all cases by band"); weak = []; tot = 0
    for n in to:
        row = []
        for b, (lo, hi) in enumerate(B):
            col = (H >= lo) & (H <= hi) if not n.startswith("mean") else np.arange(4) == b
            for g, w in G.items():
                p, q = S["recipe", n][w][:, col], S[r, n][w][:, col]; f = np.isfinite(p) & np.isfinite(q)
                if f.sum() < 20: continue
                stw = st[w]; P = np.array([np.where(f, p, 0)[stw == s].sum() for s in us]); Q = np.array([np.where(f, q, 0)[stw == s].sum() for s in us]); den = Q[bt].sum(1); den[den == 0] = np.nan; h = 100 * (P[bt].sum(1) / den - 1); v = 100 * (P.sum() / Q.sum() - 1); lo2, hi2 = np.nanquantile(h, [.025, .975]); tot += 1
                if g == "all": row.append(f"{bn[b]}: {v:+.1f} [{lo2:+.1f},{hi2:+.1f}]")
                if hi2 > 0: weak.append((v, f"{n} {bn[b]} km, {g}: {v:+.1f} [{lo2:+.1f},{hi2:+.1f}] n={int(f.any(1).sum())}, stations {len(np.unique(stw[f.any(1)]))}"))
        print(f"  {n:10s}", " | ".join(row))
    weak.sort(reverse=True); print(f"  cells without a clear win: {len(weak)} of {tot}; worst 45:"); [print("   ", w[1]) for w in weak[:45]]
