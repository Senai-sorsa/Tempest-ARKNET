"""Which instrument sees the real 2-8 km steps of T? Step rms (departure from the station/lat-band x month mean) from SABER, MLS, lidar (per site), rocketsondes (by sensor), and vertical noise from
the second difference at 1 km (rockets, raw 1 km grid). Usage: a6_step_truth.py <rocket.npz>"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import *
def steps(T, grp):                         # T (n, 21) -> departures from the group mean
    T = np.where((T > 150) & (T < 330), T, np.nan); D = np.full(T.shape, np.nan)
    for g in np.unique(grp):
        i = grp == g
        if i.sum() >= 8: D[i] = T[i] - np.nanmean(T[i], 0)
    return D
def show(nm, D):
    out = []
    for h in BANDS:
        k = np.where(bi(*h))[0]; q = []
        for l in (1, 2, 4):
            kk = k[k + l < 21]; x = (D[:, kk + l] - D[:, kk]); x = x[np.isfinite(x)]; q.append(f"{np.sqrt(np.mean(np.clip(x, *np.quantile(x, [.001, .999])) ** 2)):.1f}" if x.size > 300 else "-")
        out.append(f"{h[0]}-{h[1]}: " + "/".join(q))
    print(f"{nm:44s} n {len(D):5d} step rms K at 2/4/8 km | " + " | ".join(out), flush=True)
r = np.load(sys.argv[1]); Z = r["Z"]; print("rocket levels", Z[:3], Z[-1]); s = load("saber", 2016, 2021); ml = load("mls", 2016, 2021); li = load("lidar", 2019, 2023)
for lo, hi in ((0, 20), (20, 45), (45, 85)):
    f = lambda d: (abs(d["lat"]) >= lo) & (abs(d["lat"]) < hi)
    for nm, d in (("SABER", s), ("MLS", ml)): g = f(d); show(f"{nm} |lat| {lo}-{hi}", steps(d["y"][g], np.round(d["lat"][g] / 10) * 100 + d["month"][g]))
    g = f(li)
    if g.sum() > 50: show(f"lidar |lat| {lo}-{hi}", steps(li["y"][g], np.round(li["lat"][g], 1) * 1000 + li["month"][g]))
    zk = Z if Z.max() > 1000 else Z * 1000; mo = r["t"].astype("M8[M]").astype(int) % 12
    for ts in np.unique(r["tsen"]):
        g = (abs(r["lat"]) >= lo) & (abs(r["lat"]) < hi) & (r["tsen"] == ts) & (np.isfinite(r["T"]).sum(1) > 8)
        if g.sum() < 300: continue
        T = r["T"][g].astype(float); Y = np.stack([T[:, np.argmin(abs(zk - q))] for q in ZO], 1); show(f"rocket sensor {ts} |lat| {lo}-{hi}", steps(Y, np.unique(r["station"][g], return_inverse=True)[1] * 100 + mo[g]))
z = np.load("data/raw/ndacc_lidar_T.npz"); t = z["time"]
for u in np.unique(z["site"]):
    g = z["site"] == u; a = np.sort(t[g]); dd = np.diff(a).astype(float) / 60; i = np.where(g)[0][len(a) // 2]; e = z["prof_start"]; q = z["z_m"][e[i]:e[i] + 60]; print("lidar", u, g.sum(), "median hours between profiles", round(float(np.median(dd)), 1), "height step m", np.round(np.median(np.diff(q))), "years", a[0].astype("M8[Y]"), a[-1].astype("M8[Y]"))
