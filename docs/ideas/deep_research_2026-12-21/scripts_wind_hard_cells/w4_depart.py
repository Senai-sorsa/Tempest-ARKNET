"""Q4: ERA5 anomaly a against balloon departure d = balloon - ERA5 at the 23 heights 1-11.5 km, matched pairs 1991-2021 (944 non-locked points).
Both with station x month x hour-half means removed. A random departure gives variance A + D; the real balloon variance is A + D + 2 cov.
ratio = sqrt((A + D) / (A + D + 2 cov)); Gaussian CRPS cost of the wrong spread = 100 * (sqrt(1 + r^2) * sqrt(2) - r - 1) / 1 on a unit-sd truth, r = ratio.
pct_random = share of variance (over the station x month means) that d adds; bias = mean d in the zone x month bank is not studied here."""
import sys, time, numpy as np, pandas as pd
sys.path.insert(0, "docs/ideas/deep_research_2026-12-21/scripts_wind_hard_cells")
import wc
t0 = time.time(); m = np.load(wc.S + "pairs_meta.npz"); O = np.load(wc.S + "pairs_obs.npy", mmap_mode="r"); E = np.load(wc.S + "pairs_era.npy", mmap_mode="r")
t = pd.DatetimeIndex(m["t"]); assert t.year.max() <= 2021; pt = m["point"]; lat = m["lat"]; mo = t.month.to_numpy(); hh = ((t.hour.to_numpy() + 6) % 24 >= 12).astype(int)
u, g = np.unique(pt.astype(np.int64) * 24 + (mo - 1) * 2 + hh, return_inverse=True); up, gp = np.unique(pt, return_inverse=True)
Z = {"tropics |lat|<23.5": np.abs(lat) < 23.5, "15S-15N": np.abs(lat) < 15, "mid N": (lat >= 23.5) & (lat < 60), "mid S": (lat <= -23.5) & (lat > -60), "polar N": lat >= 60, "polar S": lat <= -60, "all": np.ones(len(lat), bool)}
hs = wc.h; sel = [int(np.argmin(np.abs(hs - x))) for x in (1000, 1500, 2000, 3000, 5000, 7000, 9000, 10000, 11500)]
cost = lambda r: 100 * (np.sqrt(2 * (1 + r * r)) - r - 1)
rng = np.random.default_rng(0); W = rng.multinomial(len(up), np.ones(len(up)) / len(up), 400)
rows = []
for iv, v in enumerate("uv"):
    for j in range(len(hs)):
        o, e = np.array(O[:, iv, j], float), np.array(E[:, iv, j], float); d = o - e; k = np.isfinite(d) & (np.abs(d) <= 30); n = np.bincount(g[k], minlength=len(u)).astype(float)
        f = k & (n[g] >= 20)
        def c(x):
            s = np.bincount(g[k], x[k], len(u)) / np.maximum(n, 1); return x - s[g]
        a, dd = c(e), c(d); dof = np.where(n[g] > 1, n[g] / np.maximum(n[g] - 1, 1), 1)
        S = [np.where(f, q * dof, 0) for q in (a * a, dd * dd, a * dd)]
        for z, i in Z.items():
            P = np.stack([np.bincount(gp[i], q[i], len(up)) for q in S]); A, D, X = P.sum(1); r = np.sqrt((A + D) / (A + D + 2 * X)); B = W @ P.T
            rb = np.sqrt((B[:, 0] + B[:, 1]) / (B[:, 0] + B[:, 1] + 2 * B[:, 2])) if z in ("all", "tropics |lat|<23.5") else np.array([np.nan])
            rows.append(dict(v=v, h=int(hs[j]), zone=z, corr=X / np.sqrt(A * D), slope=X / A, dep_var_share=D / (A + D + 2 * X), sd_ratio=r, lo=np.nanpercentile(rb, 2.5), hi=np.nanpercentile(rb, 97.5), cost_pct=cost(r), era_sd_ratio=np.sqrt(A / (A + D + 2 * X))))
R = pd.DataFrame(rows)
for q, f in (("corr", 2), ("slope", 3), ("sd_ratio", 3), ("era_sd_ratio", 3), ("dep_var_share", 3), ("cost_pct", 3)):
    print("\n" + q); print(R[R.h.isin(hs[sel])].pivot_table(index=["v", "zone"], columns="h", values=q, sort=False).round(f).to_string())
print("\nband means (heights weighted alike)"); R["band"] = np.where(R.h < 5000, "1-5", "5-12"); print(R.groupby(["v", "band", "zone"], sort=False)[["corr", "slope", "sd_ratio", "lo", "hi", "cost_pct"]].mean().round(3).to_string())
print("pairs", len(pt), "points", len(up), round(time.time() - t0), "s")
