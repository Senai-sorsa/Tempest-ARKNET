"""Follow-up of r11. (a) Pole: two points 11 km apart across the pole, winds turned into one fixed frame, so only a real step is left.
(b) New Year against other month turns and against mid-month days, same seed. (c) Height of the too steep layers in members, by band.
Usage: python r13_pole_newyear.py <pole|turns|steep>"""
import sys, os
import numpy as np, pandas as pd
sys.path[:0] = [os.getcwd()]
from tempest_arknet import api
Z = np.array([10, 1000, 5000, 12000, 20000, 30000, 45000, 60000, 75000.])
def runs(la, lo, t, el=10., n=60):
    r = api.monte_carlo(api.LaunchSite("x", la, lo, el), pd.Timestamp(t).to_pydatetime(), "UTC", n=n, seed=5, top_m=80000, step_m=500).runs
    a = [c for c in r if c.startswith("alt")][0]; z = np.unique(r[a]); K = len(r) // len(z); return z, {c: r[c].to_numpy(float).reshape(K, len(z)) for c in ("u", "v", "temp")}
def mean(*a):
    z, g = runs(*a); return np.stack([np.interp(Z, z, g[c].mean(0)) for c in ("u", "v", "temp")])
def line(n, x): print(f"{n:42s}", " ".join(f"{v:6.1f}" for v in x), flush=True)
line("height km", Z / 1000); w = sys.argv[1]
if w == "pole":
    for hemi in (1, -1):
        for d in ("01", "07"):
            m = []
            for lo in (0., 90., 180., 270.):
                a = mean(hemi * 89.95, lo, f"2022-{d}-15 12:00"); L = np.radians(lo) * hemi
                e = (-np.sin(L), np.cos(L)); nn = (-np.cos(L), -np.sin(L))   # polar plane, x to 0 E, y to 90 E (N) / 90 W (S)
                m.append([a[0] * e[0] + a[1] * nn[0], a[0] * e[1] + a[1] * nn[1], a[2]])
            m = np.array(m); s = np.hypot(m[:, 0] - m[:, 0].mean(0), m[:, 1] - m[:, 1].mean(0)).max(0)
            line(f"{'N' if hemi > 0 else 'S'} pole month {d}: wind speed of the mean", np.hypot(m[:, 0].mean(0), m[:, 1].mean(0))); line("   largest vector departure of 4 meridians", s); line("   T range over 4 meridians, K", np.ptp(m[:, 2], axis=0))
if w == "turns":
    for la, lo in ((60., 10.), (5., -50.), (32.5, -100.)):
        for n, a, b in (("New Year 22/23", "2022-12-31 23:00", "2023-01-01 01:00"), ("New Year 21/22", "2021-12-31 23:00", "2022-01-01 01:00"), ("1 Feb", "2023-01-31 23:00", "2023-02-01 01:00"), ("1 Jul", "2022-06-30 23:00", "2022-07-01 01:00"), ("10 Jan", "2023-01-10 23:00", "2023-01-11 01:00")):
            d = mean(la, lo, b) - mean(la, lo, a); line(f"{la:.0f} {lo:.0f} {n}: |wind| step", np.hypot(d[0], d[1])); line("     T step", d[2])
if w == "steep":
    B = [(0, 1), (1, 3), (3, 6), (6, 12), (12, 18), (18, 34), (34, 60), (60, 80)]; print("bands km", B)
    for la, lo, t, el in ((50., 180., "2022-01-15 12:00", 10.), (47., 8., "2022-07-15 12:00", 500.), (60., 10., "2023-01-01 01:00", 10.), (5., -50., "2022-07-15 12:00", 10.)):
        z, g = runs(la, lo, t, el, 100); s = np.diff(g["temp"], axis=1) < -9.8 * np.diff(z) / 1000 * 1.05
        print(la, lo, t, "% of members with a layer:", " ".join(f"{100*s[:, (z[:-1] >= a*1000) & (z[:-1] < b*1000)].any(1).mean():5.0f}" for a, b in B), flush=True)
