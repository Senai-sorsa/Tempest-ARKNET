"""Split T4's roughness gap (wind) into station mix, era, ERA5 fill above the sonde top, and sparse reports. Truth is NOT filtered on completeness here."""
from common import *
import pandas as pd
c, y = bench("dev_truth"); cs = pd.read_csv(os.path.join(KIT, "dev_cases.csv")).set_index("case").loc[c]; st = np.array([a.split("|")[0] for a in c])
rp, yr, ft = np.array(mm(BASE, "row_point")), np.array(mm(BASE, "year")), np.array(mm(BASE, "fill_top_idx")); cond, targ = mm(BASE, "cond"), mm(BASE, "target"); nm = list(np.load(BASE)["cond_names"])
print("fill_top_idx quantiles", np.quantile(ft, [0, .05, .25, .5, .75, 1]))
up, first = np.unique(rp, return_index=True); pl = np.stack([np.array(cond[int(f)][[nm.index("lat"), nm.index("lon")]]) for f in first]); own = set()
for s in np.unique(st):
    i = np.flatnonzero(st == s)[0]; d = np.hypot(pl[:, 0] - cs.lat.iloc[i], (((pl[:, 1] - cs.lon.iloc[i] + 180) % 360) - 180) * np.cos(np.radians(cs.lat.iloc[i])))
    if d.min() < .3: own.add(up[d.argmin()])
O = np.isin(rp, list(own)); print("DEV stations with training rows", len(own), "rows", O.sum()); rng = np.random.default_rng(0)
B = {"1-5": (8, 17), "5-11": (17, 29), "11-15.5": (29, 38), "15.5-18": (38, 43)}
def show(lab, x):
    for k, v in enumerate("uv"):
        d = np.diff(x[:, k], axis=-1); q = np.diff(d, axis=-1); out = []
        for b, (i, j) in B.items():
            s, z = d[:, i:j], q[:, i:j - 1]; s, z = s[np.isfinite(s)], z[np.isfinite(z)]; out.append(f"{b}: med {np.median(np.abs(s)):.2f} rms {s.std():.2f} straight {np.mean(np.abs(z) < .05):.2f}")
        print(f"  {lab:34s} {v} n {len(x):5d}  " + "  ".join(out))
def take(m, n=6000):
    r = np.flatnonzero(m); r = np.sort(rng.choice(r, min(n, len(r)), replace=False)); return r, np.cumsum(np.asarray(targ[r], np.float32)[:, :132].reshape(-1, 3, 44), -1)
show("DEV truth, all finite pairs", np.stack([y[v] for v in "uvT"], 1))
for lab, m in {"train all": yr > 0, "train DEV stations": O, "train other stations": ~O, "DEV stations 1991-2004": O & (yr < 2005), "DEV stations 2015-21": O & (yr >= 2015), "other stations 2015-21": ~O & (yr >= 2015)}.items():
    show(lab, take(m)[1])
r, x = take(yr > 0, 20000); q = (np.abs(np.diff(x[:, :2, 9:], 2, axis=-1)) < .05).mean((1, 2)); e = np.quantile(q, [0, .25, .5, .75, 1]); print("row straight share quartiles", e.round(2))
for i in range(4):
    m = (q >= e[i]) & (q <= e[i + 1]); show(f"quartile {i+1} of straight share", x[m]); print("      year mean %.0f, |lat| %.0f, fill idx median %.0f, wind sd 12 km %.1f" % (yr[r][m].mean(), np.abs(np.asarray(cond[r[m]])[:, 0]).mean(), np.median(ft[r][m]), x[m][:, 0, 31].std()))
