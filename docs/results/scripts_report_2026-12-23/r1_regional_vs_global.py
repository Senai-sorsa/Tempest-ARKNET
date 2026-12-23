"""Report P-issue: inside the US launch-site boxes climatology comes from another model than everywhere else. How different, and which is closer to balloons?
Balloons 2022-23 (look only) at three stations inside the boxes; fair CRPS of served regional set, served global set, and the station's own <=2021 past.
Limits: the regional net was trained on data that may include 2022-23 (helps it); one station per box.
Usage: python r1_regional_vs_global.py <station> <n cases>"""
import sys, os
import numpy as np, pandas as pd
sys.path[:0] = [os.getcwd()]
import tempest_weather.api as tw
from tempest.output.global_atmosphere import GlobalAtmosphere as GA
from tempest.geo.holdout import locked_mask
s, m = sys.argv[1], int(sys.argv[2])
z = dict(np.load(f"data/igra_heights/{s}.npz")); t = pd.DatetimeIndex(z["time"])
la, lo, el = float(z["lat"][-1]), float(z["lon"][-1]), float(z["elev"][-1])
assert not locked_mask(np.array([la]), np.array([lo]))[0]
nh, N = 44, 64
X = {k: np.where(z[k][:, :nh] < -9000, np.nan, z[k][:, :nh] / 10.) for k in "uvT"}
rng = np.random.default_rng(0)
main = np.isin(t.hour, (0, 12))
dev = np.flatnonzero(main & t.year.isin((2022, 2023)) & (np.isfinite(X["T"]).sum(1) > 35)); dev = np.sort(rng.choice(dev, min(m, len(dev)), replace=False))
fit = main & (t.year >= 2005) & (t.year <= 2021)
ga = GA()
def crps(x, y):  # fair, members on axis 0
    n = len(x); xs = np.sort(x, 0); w = (2 * np.arange(1, n + 1) - n - 1)[:, None]
    return np.abs(x - y).mean(0) - (w * xs).sum(0) / (n * (n - 1))
R = {a: {k: [] for k in "uvT"} for a in ("regional", "global", "station")}; B = {a: {k: [] for k in "uvT"} for a in R}; step = {k: [] for k in "uvT"}
for i in dev:
    tt = t[i]
    try: a, info = tw.atmosphere_set(la, lo, tt.tz_localize("UTC").to_pydatetime(), n=N, seed=int(i), elevation=el, mode="ai")
    except Exception as e: print("regional failed", type(e).__name__, str(e)[:200]); raise SystemExit
    g, _ = ga.sample(la, lo, tt, N, int(i), elevation=el)
    dd = np.abs(t.dayofyear - tt.dayofyear); j = np.flatnonzero(fit & (t.hour == tt.hour) & (np.minimum(dd, 365 - dd) <= 20)); j = rng.choice(j, N, replace=False)
    for q, k in enumerate("uvT"):
        y = X[k][i]; M = dict(regional=np.asarray(a[k], float), global_=np.asarray(g)[:, q * nh:(q + 1) * nh].astype(float), station=X[k][j])
        M["global"] = M.pop("global_")
        for n_, x in M.items():
            if n_ == "station": x = np.where(np.isfinite(x), x, np.nanmean(x, 0))
            R[n_][k].append(crps(x, y)); B[n_][k].append(x.mean(0) - y)
        step[k].append(M["global"].mean(0) - M["regional"].mean(0))
print(s, len(dev), "cases; regional mode:", info["mode"], "|", info["source"], "|", info["quality"])
H = z["heights"][:nh]; lay = [("0-100 m", 0, 100), ("0.1-1 km", 101, 1000), ("1-5", 1001, 5000), ("5-12", 5001, 12000), ("12-18", 12001, 18000)]
bi = [np.random.default_rng(b).integers(0, len(dev), len(dev)) for b in range(400)]
for k in "uvT":
    for nm, a_, b_ in lay:
        h = (H >= a_) & (H <= b_); c = {n_: np.nanmean(np.array(R[n_][k])[:, h], 1) for n_ in R}
        def r(p, q):
            f = lambda ii: 100 * (np.nanmean(c[p][ii]) / np.nanmean(c[q][ii]) - 1); v = [f(ii) for ii in bi]
            return f"{f(slice(None)):+5.1f} [{np.percentile(v, 2.5):+.1f},{np.percentile(v, 97.5):+.1f}]"
        print(f"{k} {nm:8s} regional/station {r('regional','station')} | global/station {r('global','station')} | regional/global {r('regional','global')} | bias reg {np.nanmean(np.array(B['regional'][k])[:, h]):+.2f} glo {np.nanmean(np.array(B['global'][k])[:, h]):+.2f} | mean gap glo-reg {np.mean(np.array(step[k])[:, h]):+.2f}, rms {np.sqrt(np.mean(np.array(step[k])[:, h]**2)):.2f}")
