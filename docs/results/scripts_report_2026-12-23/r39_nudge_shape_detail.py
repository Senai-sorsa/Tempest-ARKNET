"""(1) lapse rate after the airport temperature shift; (2) is the fine T detail the same size at every place, and does one run depend on its batch?"""
import sys, numpy as np
sys.path.insert(0, ".")
from tempest_weather import _core
from tempest_arknet import subgrid as sg
z = np.asarray(_core.HEIGHTS, float); tp = np.clip(1 - (z - z[0]) / (300 - z[0]), 0, 1)
for name, lap in (("afternoon, 9.8 K/km", .0098), ("standard, 6.5 K/km", .0065)):
    for s in (1, 2, 3): T = 300 - lap * z + s * tp; print(f"{name}, nudge +{s} K: lapse 10-300 m {-(T[5]-T[0])/(z[5]-z[0])*1000:.1f} K/km (dry limit 9.8)")
F = sg.FINE; rng = lambda i: np.random.default_rng(i)
def case(n, lap, shear, seed): 
    Tl = sg._node_interp(np.tile(290 - lap * np.minimum(F, 11000.), (n, 1))); u = sg._node_interp(np.tile(shear * F, (n, 1))) + sg.draw(n, rng(seed), sg.PARAMS_RAW); v = sg.draw(n, rng(seed + 1), sg.PARAMS_RAW)
    return sg.tprime(u, v, Tl, rng(seed + 2))
s1, s2 = F < 1900, (F > 2100) & (F < 9900); rms = lambda x, s: np.sqrt((x[:, s] ** 2).mean(1))
for nm, lap, sh in (("stable polar air, strong shear", .002, .005), ("well mixed desert, weak shear", .0095, .0005)):
    b = case(200, lap, sh, 5); print(nm, "| batch rms 0-2, 2-10 km", [round(float(np.sqrt((b[:, s] ** 2).mean())), 3) for s in (s1, s2)], "| run-to-run sd of the rms", [round(float(rms(b, s).std()), 3) for s in (s1, s2)])
    o = np.concatenate([case(1, lap, sh, 100 + 3 * i) for i in range(60)]); print("   single runs (n=1): sd of the rms", [round(float(rms(o, s).std()), 3) for s in (s1, s2)])
