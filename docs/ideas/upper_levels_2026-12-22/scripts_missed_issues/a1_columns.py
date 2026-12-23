"""Part A: shipped column code on the stored climate members (members.py). Nothing is scored.
Pass rules, set before the run (FAIL = bug or inconsistency proven):
 A1 gas law: |p/(rho R T) - 1| <= 0.5 % at 18-70 km; 70-85 km reported (MSIS gas constant is within 0.2 % of dry air there)
 A2 hydrostatic: |dlnp/dz + g/(R T)| / (g/RT) mean over runs <= 1 % in 18-70, 70-85 km
 A3 step: values at common heights with step_m 250 against 1000 and 2000 differ <= 0.1 K, 0.1 % p, 0.1 m/s
 A4 water: vapour pressure implied by the rh column above the model top <= 20 ppmv where real air has 3-7 ppmv
 A5 high ground: T just under / over 34 km geopotential and the inputs given to F1a equal the run's own profile (<= 0.5 K, 0.5 m/s)
 A6 poles and date line: finite; +-179.99 E same mean within 1 K / 2 m/s at 19-80 km
 A7 extremes: T in 130-330 K, |u|,|v| <= 220 m/s below 80 km
 A8 pressure monotonic, density monotonic (allow none rising) 18-80 km
 A9 month edge: mean T, u at 40-75 km, 31 Mar 23 UTC against 1 Apr 00 UTC (same members): real change in 1 h about 0; <= 1 K, 2 m/s"""
import pickle, sys
import numpy as np, pandas as pd
from tempest_arknet import api
from tempest_weather import _core
from tempest.output import upper_f1a as uf
P = pickle.load(open(sys.argv[1], "rb"))
RD, G0, RE = _core.RD, _core.G0, _core.R_EARTH
def run(k, step=250.0, seed=7, t=None, top=100000.0, z=None):
    site, tt, atm, _ = P[k]
    z = np.arange(np.ceil(site.elev_m / step) * step, top + 1, step) if z is None else z
    c, i = api._site_columns(atm, site, tt if t is None else t, z, seed, api.DEFAULT_EXTENSION, None, dict(quality=[]))
    return z, c, i
keys = [k for k in P if isinstance(k, tuple)]
print("site mon | A1 gas% 18-70, 70-85 | A2 hyd% 18-70, 70-85 | A6 finite | A7 Tmin Tmax |u|max |v|max | A8 p up, rho up (runs)")
for k in keys:
    el = P[k][0].elev_m; z, c, i = run(k)
    gas = np.abs(c["p"] / (c["rho"] * RD * c["temp"]) - 1) * 100
    zm = (z[1:] + z[:-1]) / 2; g = G0 * (RE / (RE + zm)) ** 2; Tm = (c["temp"][:, 1:] + c["temp"][:, :-1]) / 2
    h = -np.diff(np.log(c["p"]), axis=1) / np.diff(z) * RD * Tm / g
    a, b = (z > el + 18000) & (z <= 70000), (z > 70000) & (z <= 85000); am, bm = (zm > el + 18000) & (zm < 70000), (zm > 70000) & (zm < 85000)
    s = (z > el + 18000) & (z <= 80000)
    print(*k, "| %.2f %.2f | %.2f %.2f max mean-over-runs %.2f %.2f | %s | %.0f %.0f %.0f %.0f | %d %d" % (gas[:, a].max(), gas[:, b].max(), np.abs(h[:, am] - 1).mean() * 100, np.abs(h[:, bm] - 1).mean() * 100,
          np.abs(h[:, am].mean(0) - 1).max() * 100, np.abs(h[:, bm].mean(0) - 1).max() * 100, all(np.isfinite(v[:, z < 80000]).all() for n, v in c.items() if n != "w"),
          c["temp"][:, s].min(), c["temp"][:, s].max(), np.abs(c["u"][:, s]).max(), np.abs(c["v"][:, s]).max(), (np.diff(c["p"][:, s], axis=1) >= 0).any(1).sum(), (np.diff(c["rho"][:, s], axis=1) >= 0).any(1).sum()))
print("\nA3 step dependence: max over runs |diff| at common heights 18-80 km, bands 18-36 / 36-70 / 70-80")
for k in [("mid", "jan"), ("high", "jan")]:
    z0, c0, _ = run(k, 250.0)
    for st in (1000.0, 2000.0, 5000.0):
        z1, c1, _ = run(k, st); j = np.searchsorted(z0, z1); el = P[k][0].elev_m; r = []
        for lo, hi in ((el + 18000, 36000), (36000, 70000), (70000, 80000)):
            m = (z1 > lo) & (z1 <= hi); r.append("T %.2f p%% %.2f u %.2f" % (np.abs(c1["temp"] - c0["temp"][:, j])[:, m].max(), 100 * np.abs(c1["p"] / c0["p"][:, j] - 1)[:, m].max(), np.abs(c1["u"] - c0["u"][:, j])[:, m].max()))
        print(*k, st, " | ".join(r))
    for lo in (20000.0, 36000.0, 40000.0):
        z1, c1, _ = run(k, z=np.arange(lo, 80001, 250.0)); j = np.searchsorted(z0, z1); print(*k, "request starting at", lo, "T %.2f p%% %.2f u %.2f v %.2f" % (np.abs(c1["temp"] - c0["temp"][:, j]).max(), 100 * np.abs(c1["p"] / c0["p"][:, j] - 1).max(), np.abs(c1["u"] - c0["u"][:, j]).max(), np.abs(c1["v"] - c0["v"][:, j]).max()))
print("\nA4 rh column above the top: water ppmv implied (median, max over runs)")
def es(T): return 611.2 * np.exp(17.62 * (T - 273.15) / (T - 30.03))
for k in [("trop", "jan"), ("mid", "jul"), ("arct", "jan")]:
    z, c, _ = run(k); x = c["rh"] / 100 * es(c["temp"]) / c["p"] * 1e6
    print(*k, " ".join("%dkm rh %.1f: %.3g (%.3g)" % (h, np.median(c["rh"][:, np.searchsorted(z, h * 1000)]), np.median(x[:, np.searchsorted(z, h * 1000)]), x[:, np.searchsorted(z, h * 1000)].max()) for h in (17, 20, 25, 30, 40, 50)))
print("\nA5 high ground: F1a inputs against the run's own profile, and the strat knots thrown away")
for k in keys:
    site, t, atm, _ = P[k]; el = site.elev_m
    if el < 500: continue
    strat, _f = api._balloon_extension(site, t, atm, 7); H = _core.HEIGHTS.astype(float)
    zf = el + np.concatenate([H, strat["ext_m"]]); zk = el + np.concatenate([[18000.0], strat["ext_m"]]); zin = uf.geometric(uf.Z[uf.IN_K]); o = []
    for v in ("T", "u", "v"):
        full = np.column_stack([atm[v], strat[v]]); kn = np.column_stack([atm[v][:, -1], strat[v]])
        A = np.stack([np.interp(zin, zf, r) for r in full]); B = np.stack([np.interp(zin, zk, r) for r in kn]); o.append(np.abs(A - B).mean(0))
    n = (zin < el + 18000).sum()
    print(*k, "inputs below the model top:", n, "of", len(zin), "| mean abs input error per clamped level T", o[0][:n].round(1), "u", o[1][:n].round(1), "v", o[2][:n].round(1), "| knots above 34 km gp thrown away:", (zk > zin[-1]).sum())
    z, c, _ = run(k); top = zk > zin[-1]
    for v, n2 in (("T", "temp"), ("u", "u"), ("v", "v")):
        d = np.stack([np.interp(zk[top], z, r) for r in c[n2]]) - strat[v][:, top[1:]]
        print("     served minus own balloon-net knot", v, "at", zk[top], "mean", d.mean(0).round(2), "sd", d.std(0).round(2))
print("\nA6 date line")
for m in ("jan", "jul"):
    z, a, _ = run(("dlE", m)); _, b, _ = run(("dlW", m)); s = (z > 19000) & (z <= 80000); print(m, *("%s %.2f" % (v, np.abs(a[v].mean(0) - b[v].mean(0))[s].max()) for v in ("temp", "u", "v")))
print("\nA9 month edge, same members, 1 hour apart; largest change of the mean, per band 36-50, 50-66, 66-80 km")
for s in ("trop", "mid", "south", "arct"):
    for d in ("2021-02-01", "2021-04-01", "2021-05-01", "2021-10-01", "2021-11-01"):
        t1 = pd.Timestamp(d, tz="UTC"); z, a, _ = run((s, "jan"), t=t1 - pd.Timedelta(hours=1)); _, b, _ = run((s, "jan"), t=t1); _, c, _ = run((s, "jan"), t=t1 + pd.Timedelta(hours=1)); r = []
        for lo, hi in ((36000, 50000), (50000, 66000), (66000, 80000)):
            m = (z > lo) & (z <= hi); q = lambda x, y, v: np.abs(x[v].mean(0) - y[v].mean(0))[m].max()
            r.append("T %.1f u %.1f v %.1f (next hour %.1f %.1f %.1f)" % (*[q(a, b, v) for v in ("temp", "u", "v")], *[q(b, c, v) for v in ("temp", "u", "v")]))
        print(s, d, " | ".join(r))
