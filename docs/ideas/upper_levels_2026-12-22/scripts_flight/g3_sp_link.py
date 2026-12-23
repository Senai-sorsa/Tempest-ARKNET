"""Why are the served members' pressure and density at 5 km wrong? Link of surface pressure with layer-mean temperature: members against balloons, within station (DEV 2022-23, look only),
and the same link in the training rows of the net (<= 2021). Usage: g3_sp_link.py g1.npz"""
import sys; sys.path[:0] = [".", "scripts/global"]
import numpy as np, rebuild_bench as RB, earthgram_global as EG
g = np.load(sys.argv[1]); x = g["x"].astype(float); lp = g["lp"] / 2000.; c, y, m, cl = RB.load(); yr = c.year.to_numpy(); dev = (yr == 2022) | (yr == 2023); d = c[dev].reset_index(drop=True); Tt = y["T"][dev]
assert d.year.max() == 2023 and list(g["case"]) == d.case.astype(str).tolist()
H = np.asarray(EG.heights(), float); G, R = 9.80665, 287.05; k16 = int(np.argmin(abs(H - 16000)))
grav = np.full(len(d), G); ok = np.isfinite(lp[:, 0]) & np.isfinite(Tt).all(1)
w = -.5 * np.diff(H) / R
def thick(T): i = 1 / T; return np.einsum("...k,k->...", (i[..., 1:k16 + 1] + i[..., :k16]), w[:k16])     # ln p16 - ln p10m, dry, over g
ps = np.exp(lp[:, 0] - grav * (1 - 2 * (8000 + d.elev.to_numpy()) / 6.371e6) * thick(Tt)) / 100; T = x[..., 88:132]; sp = x[..., 177] / 100
L = [(0, 1500), (1500, 5000), (5000, 9000), (9000, 13000), (13000, 18000)]; lay = lambda T, a, b: T[..., (H >= a) & (H <= b)].mean(-1)
st = d.station.to_numpy(); mo = d.month.to_numpy() if "month" in d else None; belts = np.abs(d.lat.to_numpy())
print("member sd of sp, hPa, by belt; balloon departure from member mean")
for lo, hi in ((0, 25), (25, 50), (50, 90)):
    k = ok & (belts >= lo) & (belts < hi); a = sp[k] - sp[k].mean(1, keepdims=True); r = ps[k] - sp[k].mean(1); S = st[k]
    rs = r - np.array([r[S == q].mean() for q in S]); print(f"|lat| {lo}-{hi} n {k.sum()} member sd {a.std():.1f}; balloon rmse {np.sqrt((r**2).mean()):.1f}, mean {r.mean():+.1f}, station mean taken off {rs.std():.1f}")
    for A, B in L:
        tm = lay(T, A, B)[k]; ta = tm - tm.mean(1, keepdims=True); tr = lay(Tt, A, B)[k] - tm.mean(1); trs = tr - np.array([tr[S == q].mean() for q in S])
        print(f"   T {A/1000:g}-{B/1000:g} km: members corr {np.corrcoef(a.ravel(), ta.ravel())[0,1]:+.2f} sd {ta.std():.2f} | balloons corr {np.corrcoef(rs, trs)[0,1]:+.2f} sd {trs.std():.2f} (raw err {np.sqrt((tr**2).mean()):.2f}, mean {tr.mean():+.2f})")
t = np.load("data/train/rebuild_balloon_ft_uvrhT1kdb_c8x.npz", allow_pickle=True); yrs = t["year"]; keep = np.flatnonzero(yrs <= 2021); keep = keep[:: max(1, len(keep) // 60000)]; Y = t["target"][keep].astype(float); pt = t["row_point"][keep]; cn = list(t["cond_names"]); print(cn[:20]); print("years", yrs.min(), yrs[yrs <= 2021].max())
mth = t["row_time"][keep].astype("datetime64[M]").astype(int) % 12; key = pt.astype(np.int64) * 12 + mth; u, iv, n = np.unique(key, return_inverse=True, return_counts=True); big = n[iv] >= 6
print("training rows used", big.sum(), "station months", (n >= 6).sum())
def dev_(v): s = np.bincount(iv, v) / n; return v - s[iv]
a = dev_(Y[:, 177]) / 100; ilat = [i for i, q in enumerate(cn) if "lat" in q.lower()]; print([cn[i] for i in ilat])
np.savez(sys.argv[1].replace("g1", "g3"), ps=ps, ok=ok)
print("training rows, all belts, departure from own station-month mean: sd sp", a[big].std().round(1), {f"{A/1000:g}-{B/1000:g}": round(float(np.corrcoef(a[big], dev_(lay(Y[:, 88:132], A, B))[big])[0, 1]), 2) for A, B in L})
