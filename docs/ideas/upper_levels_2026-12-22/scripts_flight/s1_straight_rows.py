"""Are the lowest levels of the library measured or only drawn as straight lines between far-apart reports? A row is 'straight' at 50-300 m if u and v at 10, 50, 100, 150, 200, 300 m lie on one line (within .16 m/s rounding), same for T (.16 K).
Per period, DEV stations, equal weight: share of straight rows, and the 10 -> 100 m wind gain and |T 100 m - T 10 m| in straight and other rows, night and day. 2022-23 look only.
Then the pairs file used for training: share of straight rows per period (random 60,000 rows)."""
import sys, os; sys.path[:0] = [".", "scripts/global"]
exec(open(os.path.join(os.path.dirname(__file__), "f1_landing.py"), encoding="utf8").read().split("arms = sys.argv")[0].split('sys.path[:0] = [".", "scripts/global"]')[1])
P = [(1991, 2000), (2001, 2009), (2010, 2014), (2015, 2021), (2022, 2023)]; Z = np.array([10., 50, 100, 150, 200, 300])
def dev_line(a): f = (Z - 10) / 290; return abs(a - (a[:, :1] + (a[:, -1:] - a[:, :1]) * f)).max(1)
O = []
for s in np.unique(st):
    p = f"data/igra_heights/{s}.npz"
    if not os.path.exists(p): continue
    with np.load(p, allow_pickle=True) as q:
        t = pd.DatetimeIndex(q["time"]); y = t.year.values; k = (y <= 2023) & (y >= 1991); y = y[k]; h = q["heights"]; J = [int(np.argmin(abs(h - v))) for v in Z]; assert max(abs(h[J] - Z)) < 1
        u, v, T = (np.where(q[a][k][:, J] < -9000, np.nan, q[a][k][:, J] / 10.) for a in ("u", "v", "T")); lt = (t[k].hour.values + q["lon"][k] / 15) % 24
    g = np.isfinite(u + v + T).all(1); sw = np.maximum(dev_line(u), dev_line(v)) < .16; sT = dev_line(T) < .16; ga = np.hypot(u[:, 2], v[:, 2]) - np.hypot(u[:, 0], v[:, 0]); ga = np.where(abs(ga) > 25, np.nan, ga); dT = T[:, 2] - T[:, 0]; ni = (lt < 6) | (lt >= 19); r = []
    for l, b in P:
        e = g & (y >= l) & (y <= b); mm = lambda a, q: np.nanmean(a[q]) if q.sum() > 30 else np.nan
        r.append([mm(sw * 1., e), mm(sT * 1., e), mm(ga, e & sw), mm(ga, e & ~sw), mm(ga, e), mm(dT, e & ni & sT), mm(dT, e & ni & ~sT), mm(dT, e & ni), mm(dT, e & ~ni), np.nanstd(dT[e & ni]) if (e & ni).sum() > 30 else np.nan])
    O.append(r)
O = np.array(O); n = ["straight share wind", "straight share T", "gain, straight rows", "gain, other rows", "gain, all", "night T 100-10, straight", "night T 100-10, other", "night T 100-10, all", "day T 100-10, all", "night T 100-10, sd"]; print(P)
for i, m in enumerate(n): print(f"{m:26s}", np.round(np.nanmean(O[:, :, i], 0), 2).tolist(), "stations", np.isfinite(O[:, :, i]).sum(0).tolist())
import zipfile
q = np.load("data/train/balloon_pairs.npz", allow_pickle=True); y = q["time"].astype("datetime64[Y]").astype(int) + 1970; z = zipfile.ZipFile("data/train/balloon_pairs.npz"); print("pairs obs", z.getinfo("obs.npy").file_size, "rows", len(y), "per period", [round(float(np.mean((y >= l) & (y <= b))), 2) for l, b in P])
