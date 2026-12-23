"""Why does r40 find 71 % of balloons above the served 95 % shear limit when r18 (bench) found 5 %? Compare both truths and the served members at the same balloons."""
import sys; sys.path[:0] = [".", "scripts/global"]
import os, numpy as np, pandas as pd, rebuild_bench as RB, earthgram_global as EG
from tempest_arknet import api
H = np.asarray(EG.heights(), float); c, y, _, _ = RB.load(); s = c.year.isin([2022, 2023]).to_numpy(); print(list(c.columns))
z0 = dict(np.load("data/kit/rebuild/gx22h_ssruv.npz")); c = c.reset_index(drop=True); sid = [k for k in ("station", "id", "site") if k in c][0]; tk = "time_utc"
G = np.arange(1000, 18001, 500.); jb = [int(np.argmin(abs(H - g))) for g in G]; sh = lambda u, v: np.hypot(np.diff(u), np.diff(v)).max(-1)
rng = np.random.default_rng(0); out = []
for i in rng.permutation(np.flatnonzero(s))[:400]:
    f = f"data/igra_heights/{c[sid][i]}.npz"
    if not os.path.exists(f) or os.path.getsize(f) < 200000 or len(out) >= 45: continue
    z = dict(np.load(f)); t = z["time"].astype("datetime64[h]"); w = np.flatnonzero(t == np.datetime64(pd.Timestamp(c[tk][i]).tz_localize(None), "h"))
    if not len(w): continue
    k = [int(np.argmin(abs(z["heights"] - g))) for g in G]; a = {q: z[q][w[0], k].astype(float) for q in "uv"}
    if min(a["u"].min(), a["v"].min()) < -9000: continue
    e = max(float(np.ravel(z["elev"])[0]), 0.); r = []
    for st in (500, 250):
        m = api.monte_carlo(api.LaunchSite("s", float(c.lat[i]), float(c.lon[i]), e), str(pd.Timestamp(c[tk][i])), "UTC", n=40, seed=int(i), top_m=e + 19000, step_m=st)
        A = m.mean.alt_m.to_numpy(float) - e; q = lambda n: np.array([np.interp(G, A, x) for x in m.values(n)]); r.append(np.median(sh(q("u"), q("v"))))
    out.append([sh(a["u"] / 10, a["v"] / 10), sh(np.asarray(y["u"][i])[jb], np.asarray(y["v"][i])[jb]), np.median(sh(np.asarray(z0["u"][i])[:, jb], np.asarray(z0["v"][i])[:, jb])), *r])
o = pd.DataFrame(out, columns=["balloon file", "bench truth", "bench served members (median)", "api step 500", "api step 250"]); print(len(o), "cases, strongest change of wind over 500 m at 1-18 km, m/s"); print(o.median().round(2).to_string())
