"""Round 6: member link (correlation over members, own mean removed) of u, v, T along a corridor and over a launch window.
Default settings, climate mode. Also: does a point 3000 km off the track return silently through Corridor.at()."""
import sys
import numpy as np
sys.path.insert(0, ".")
from tempest_arknet.corridor import Corridor
def link(a, b): return np.mean([np.corrcoef(a[i], b[i])[0, 1] for i in range(len(a))])
def show(c, A, B, name):
    for z in (1500, 5500, 10000, 16000, 22000, 30000, 45000, 60000):
        i = int(np.argmin(abs(c.Z - z)))
        print(f"{name:22s} {z/1000:5.1f} km  u {np.corrcoef(A[5][:, i], B[5][:, i])[0,1]:.2f}  v {np.corrcoef(A[6][:, i], B[6][:, i])[0,1]:.2f}  T {np.corrcoef(A[0][:, i], B[0][:, i])[0,1]:.2f}", flush=True)
if sys.argv[1] == "track":
    lon = np.linspace(-80.6, -20, 60); lat = np.linspace(28.5, 45, 60)
    c = Corridor(lat, lon, np.linspace(0, 65000, 60), np.linspace(0, 500, 60), "2022-01-15 12:00", tz="UTC", n=300, anchor_km=1000)
    for j in (1, 3, len(c.sa) - 1): show(c, c.cols[0], c.cols[j], f"{c.sa[j]:.0f} km along track")
    x = c.at(-30.0, 100.0, 5000.0); print("at(-30, 100) on a Florida track returns T mean", round(float(x[0].mean()), 1), "K, flags", c.info["flags"])
else:
    c = Corridor([28.5], [-80.6], [65000.0], [0.0], "2022-01-15 12:00", tz="UTC", n=300, launch_s=[0, 24 * 3600., 240 * 3600.])
    for l, h in ((1, "1 day later"), (2, "10 days later")): show(c, c.wcols[0][0], c.wcols[l][0], h)
