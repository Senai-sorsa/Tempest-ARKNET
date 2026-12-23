"""Whole served tool, one seed: change of each run over one hour across a month end (23:30 -> 00:30) against the same hour at mid-month.
Ratio near 1 = no hard step. Places in general open areas of the globe, 2019; nothing is scored. Reads the tool, changes nothing."""
import sys, time; sys.path.insert(0, ".")
import numpy as np, pandas as pd
from tempest_arknet import api
S = api.LaunchSite; Z = np.array([1, 5, 10, 14, 18, 22, 28, 34, 40, 50, 60, 70, 76]); out = {"end": [], "mid": []}; t0 = time.time()
def prof(la, lo, t):
    c = api._sample(S("p", la, lo, 0.), t, None, 12, 7, 80000., 500., dict(extension="balloon_msis_f1a", obs=False))
    alt, cols = c[1], c[2]
    k = [int(np.argmin(abs(np.asarray(alt) - z * 1e3))) for z in Z]
    return np.stack([np.asarray(cols[v])[:, k] for v in "uvT"] if "T" in cols else [np.asarray(cols[v])[:, k] for v in ("u", "v", "temp")])
for la, lo in ((60, 60), (45, 90), (30, 20), (10, 0), (-5, 30), (-25, 130), (-45, -70), (68, -110)):
    for m in range(1, 13):
        for nm, a in (("end", pd.Timestamp(2019, m, 1, tz="UTC")), ("mid", pd.Timestamp(2019, m, 15, tz="UTC"))):
            h = pd.Timedelta(minutes=30); out[nm].append(prof(la, lo, a + h) - prof(la, lo, a - h))
print("km", Z, "secs", round(time.time() - t0))
r = {k: np.sqrt(np.mean(np.square(v), axis=(0, 2))) for k, v in out.items()}
for i, v in enumerate("uvT"):
    for k in r: print(v, k, r[k][i].round(2))
