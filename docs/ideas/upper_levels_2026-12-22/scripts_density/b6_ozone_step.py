"""Leftover steps of s1.188 abc above 34 km: is it the ozone input of F1a (calendar month; 00 UTC table until 06, 12 UTC table until 18)?
Whole tool, one seed, change over one hour: month end 00 UTC, mid-month 00 UTC, mid-month 06 UTC (table hour switches), mid-month 09 UTC (no switch).
Arms: abc = both slide switches on; o3 = also ozone as a line in month (keep-mean weights) and in hour (cosine between the two hours).
Patches the tool in memory only. Usage: b6_ozone_step.py <base|abc|o3>"""
import sys; sys.path.insert(0, ".")
import numpy as np, pandas as pd
from tempest_arknet import api
from tempest.output import upper_f1a as uf, month_slide as ms
arm = sys.argv[1]; NOW = {}
if arm != "base": api.MONTH_SLIDE = api.MONTH_SLIDE_F1A = True
def o3(B, lat, lon, month, hour):
    la, lo = B["o3_lat"], B["o3_lon"]; i = int(np.argmin(np.abs(la - lat))); j = int(np.argmin(np.abs(((lo - lon + 180) % 360) - 180)))
    g = np.tensordot(ms.weights(ms.doy_of(NOW["t"]), keep=True)[0], B["o3"][:, :, :, i * lo.size + j].astype(float), 1); w = .5 + .5 * np.cos(2 * np.pi * hour / 24)
    return w * g[0] + (1 - w) * g[1]
if arm == "o3": uf.o3_column = o3
S = api.LaunchSite; Z = np.array([28, 34, 40, 50, 60, 70, 76]); out = {}
def prof(la, lo, t):
    NOW["t"] = t.tz_convert(None); c = api._sample(S("p", la, lo, 0.), t, None, 12, 7, 80000., 500., dict(extension="balloon_msis_f1a", obs=False))
    k = [int(np.argmin(abs(np.asarray(c[1]) - z * 1e3))) for z in Z]; return np.stack([np.asarray(c[2][v])[:, k] for v in (("u", "v", "T") if "T" in c[2] else ("u", "v", "temp"))])
h = pd.Timedelta(minutes=30)
for la, lo in ((60, 60), (30, 20), (-5, 30), (-45, -70)):
    for m in range(1, 13):
        for nm, a in (("end 00", pd.Timestamp(2019, m, 1, 0, tz="UTC")), ("mid 00", pd.Timestamp(2019, m, 15, 0, tz="UTC")), ("mid 06", pd.Timestamp(2019, m, 15, 6, tz="UTC")), ("mid 09", pd.Timestamp(2019, m, 15, 9, tz="UTC"))):
            out.setdefault(nm, []).append(prof(la, lo, a + h) - prof(la, lo, a - h))
print("arm", arm, "km", Z)
for i, v in enumerate("uvT"):
    for k, x in out.items(): print(" ", v, k, np.sqrt(np.mean(np.square(x), axis=(0, 2)))[i].round(2))
