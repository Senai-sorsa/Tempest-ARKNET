"""Decisive check for T4: the SAME sounding in the fine-tune target and in the bench truth (b5, 2019-21)."""
from common import *
import pandas as pd
c, y = bench("b5_truth"); cs = pd.read_csv(os.path.join(KIT, "b5_cases.csv")).set_index("case").loc[c]; tm = pd.to_datetime([a.split("|")[1] + ":00" for a in c]); st = np.array([a.split("|")[0] for a in c])
rp, rt = np.array(mm(BASE, "row_point")), pd.DatetimeIndex(np.array(mm(BASE, "row_time"))); cond, targ = mm(BASE, "cond"), mm(BASE, "target"); nm = list(np.load(BASE)["cond_names"])
up, first = np.unique(rp, return_index=True); pl = np.stack([np.array(cond[int(f)][[nm.index("lat"), nm.index("lon")]]) for f in first]); hit = np.full(len(c), -1); dist = np.zeros(len(c)); day = rt.values.astype("datetime64[h]").astype(np.int64)
for s in np.unique(st):
    i = np.flatnonzero(st == s); la, lo = cs.lat.iloc[i[0]], cs.lon.iloc[i[0]]; d = np.hypot(pl[:, 0] - la, (((pl[:, 1] - lo + 180) % 360) - 180) * np.cos(np.radians(la))); dist[i] = d.min(); r = np.flatnonzero(rp == up[d.argmin()])
    if not len(r): continue
    for k in i:
        q = np.abs(day[r] - tm.values[k].astype("datetime64[h]").astype(np.int64)); j = q.argmin()
        if q[j] <= 1: hit[k] = r[j]
ok = (hit >= 0) & (dist < .3); print("cases", len(c), "matched to a training row within 1 h", ok.sum(), "stations", len(np.unique(st[ok])))
a = np.stack([np.array(targ[int(r)][:132], float) for r in hit[ok]]).reshape(-1, 3, 44); a = np.cumsum(a, -1)
B = {"1-5": (8, 17), "5-11": (17, 29), "11-15.5": (29, 38), "15.5-18": (38, 43)}
for k, v in enumerate("uvT"):
    t = y[v][ok]; f = np.isfinite(t).all(1); t, m = t[f], a[f, k]; dt, dm = np.diff(t, axis=-1), np.diff(m, axis=-1); st_ = lambda d: np.abs(np.diff(d, axis=-1)) < .05
    print(v, len(t), "  ".join(f"{b}: med|step| target {np.median(np.abs(dm[:, i:j])):.2f} truth {np.median(np.abs(dt[:, i:j])):.2f}, step var ratio {dm[:, i:j].var()/dt[:, i:j].var():.2f}, straight {st_(dm[:, i:j]).mean():.2f}/{st_(dt[:, i:j]).mean():.2f}, level rms diff {np.sqrt(((t-m)[:, i:j]**2).mean()):.2f}, step corr {np.corrcoef(dm[:, i:j].ravel(), dt[:, i:j].ravel())[0,1]:.2f}" for b, (i, j) in B.items()))
