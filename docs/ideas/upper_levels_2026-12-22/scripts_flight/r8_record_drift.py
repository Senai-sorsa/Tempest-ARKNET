"""Does the detail in the balloon record itself grow over the years (coarser reports in old years)? The DEV stations with data in every period, equal station weight; heights above ground of the library grid.
Mean of the largest wind change per flight over 500 m and 1 km, mean absolute change of T over 500 m, strongest warming with height below 3 km, share of winds under 1 m/s at 1 km. 2022-23 look only."""
import sys, os; sys.path[:0] = [".", "scripts/global"]
exec(open(os.path.join(os.path.dirname(__file__), "f1_landing.py"), encoding="utf8").read().split("arms = sys.argv")[0].split('sys.path[:0] = [".", "scripts/global"]')[1])
P = [(1990, 2000), (2001, 2009), (2010, 2014), (2015, 2018), (2019, 2021), (2022, 2023)]; O = []; names = ["500 m shear 0-5 km", "1 km shear 0-10 km", "1 km shear 8-18 km", "|dT| 500 m 1-10 km", "|dT| 500 m 10-18 km", "warming 0-3 km", "under 1 m/s at 1 km", "wind gain 10-100"]
for s in np.unique(st):
    p = f"data/igra_heights/{s}.npz"
    if not os.path.exists(p): continue
    with np.load(p, allow_pickle=True) as q:
        y = pd.DatetimeIndex(q["time"]).year.values; k = (y <= 2023) & (y >= 1990); y = y[k]; h = q["heights"]; J = [int(np.argmin(abs(h - v))) for v in H]; assert max(abs(h[J] - H)) < 1; u, v, T = (np.where(q[a][k][:, J] < -9000, np.nan, q[a][k][:, J] / 10.) for a in ("u", "v", "T"))
    def ch(a, d, lo, hi):
        i = np.array([i for i in range(len(H)) if H[i] >= lo and H[i] + d <= hi and (abs(H - H[i] - d) < 1).any()]); j = np.array([int(np.argmin(abs(H - H[i_] - d))) for i_ in i]); return a[:, j] - a[:, i]
    w = lambda d, lo, hi: np.hypot(ch(u, d, lo, hi), ch(v, d, lo, hi)).max(1)
    s0, s1 = np.hypot(u[:, 0], v[:, 0]), np.hypot(u[:, 2], v[:, 2]); s0 = np.where((s0 > 25) & (s0 > 2.5 * s1), np.nan, s0); one = np.hypot(u[:, H == 1000][:, 0], v[:, H == 1000][:, 0]); iv = H <= 3000
    m = [w(500, 0, 5000), w(1000, 0, 10000), w(1000, 8000, 18001), abs(ch(T, 500, 1000, 10000)).mean(1), abs(ch(T, 500, 10000, 18001)).mean(1), np.diff(T[:, iv], axis=1).max(1), np.where(np.isfinite(one), one < 1, np.nan), s1 - s0]
    O.append([[np.nanmean(a[g]) if np.isfinite(a[g]).sum() > 200 else np.nan for a in m] for g in ((y >= l) & (y <= b) for l, b in P)])
O = np.array(O); print("periods", P)
for i, n in enumerate(names): k = np.isfinite(O[:, :, i]).all(1); r = O[k, :, i].mean(0); print(f"{n:22s} stations {k.sum():2d} ", np.round(r, 3).tolist(), " against 2022-23:", np.round(r / r[-1], 2).tolist())
