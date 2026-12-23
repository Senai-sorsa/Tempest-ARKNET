"""RV8: pooled vs within-station regression slope of truth anomaly on ensemble-mean anomaly (anomaly vs own-station clim).
Within-station = both anomalies demeaned per station (removes fixed station offsets, the rep_bias part). Read-only."""
import os, sys
import numpy as np, pandas as pd
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import rebuild_bench as RB
from tempest.profiles.to_heights import HEIGHTS
K = "data/kit/rebuild/"; BANDS = {"0-1": (0, 1000), "1-5": (1000, 5000), "5-12": (5000, 12000), "12-18": (12000, 18001)}

def slopes(a, t, st):   # a, t (n, L) anomalies; st (n,) -> pooled, within-station slope
    st2 = np.repeat(st, a.shape[1]); a, t = a.ravel(), t.ravel(); g = np.isfinite(a) & np.isfinite(t); a, t, st2 = a[g], t[g], st2[g]
    pooled = np.polyfit(a, t, 1)[0]
    df = pd.DataFrame({"a": a, "t": t, "s": st2}); d = df[["a", "t"]] - df.groupby("s")[["a", "t"]].transform("mean")
    return pooled, (d.a * d.t).sum() / (d.a ** 2).sum()

def selfcheck():   # offsets per station plus true slope 1 inside: pooled < 1, within = 1
    r = np.random.default_rng(0); st = np.repeat(np.arange(20), 50); off = r.normal(0, 3, 20)[st]
    sig = r.normal(0, 1, 1000); a = (sig + off)[:, None]; t = (sig + r.normal(0, .3, 1000))[:, None]
    p, w = slopes(a, t, st); assert p < 0.3 and abs(w - 1) < 0.05, (p, w); print(f"selfcheck ok (pooled {p:.2f}, within {w:.2f})")

selfcheck()
for MODEL in ("ra78h_tz1k", "gx19b_ple16"):
    cb = pd.read_csv(K + "b5_cases.csv"); assert (cb.year <= 2021).all()
    zb, tb, zc = np.load(K + f"b5_{MODEL}.npz"), np.load(K + "b5_truth.npz"), np.load(K + "b5_clim.npz")
    c, y, _, cl = RB.load(); m = RB.load_model(MODEL, c); dev = c.year.isin([2022, 2023]).to_numpy()
    for v in "uv":
        for b, (lo, hi) in BANDS.items():
            k = (HEIGHTS >= lo) & (HEIGHTS < hi); out = []
            cmb = np.nanmean(zc[v].astype(float), 1); cmd = np.nanmean(cl[v][dev].astype(float), 1)
            for X, t, cm, st in ((zb[v].astype(float), tb[v].astype(float), cmb, cb.station.to_numpy()),
                                 (m[v][dev].astype(float), y[v][dev], cmd, c.station.to_numpy()[dev])):
                out += slopes((np.nanmean(X, 1) - cm)[:, k], (t - cm)[:, k], st)
            print(f"{MODEL} {v} {b:5s}: B5 pooled {out[0]:.3f} within {out[1]:.3f} | DEV pooled {out[2]:.3f} within {out[3]:.3f}")
