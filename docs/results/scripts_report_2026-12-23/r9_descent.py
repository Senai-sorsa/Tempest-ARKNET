"""Landing drift with the constant descent rates of rocketry.landing_dispersion against rates that grow as 1/sqrt(density) (same drag, same mass).
Usage: python r9_descent.py"""
import sys, os
import numpy as np
sys.path[:0] = [os.getcwd()]
import datetime as dt
from tempest_arknet import api
for nm, la, lo, el in (("dry plains", 32.0, -102.2, 870.), ("mid-latitude", 47.0, 8.0, 500.), ("tropics", 5.2, -52.7, 10.)):
    for mo in (1, 7):
        mc = api.monte_carlo(api.LaunchSite("x", la, lo, el), dt.datetime(2022, mo, 15, 18), "UTC", n=100, seed=3, top_m=32000, mode="climatology") if "mode" in api.monte_carlo.__code__.co_varnames else api.monte_carlo(api.LaunchSite("x", la, lo, el), dt.datetime(2022, mo, 15, 18), "UTC", n=100, seed=3, top_m=32000)
        r = mc.runs; c = [k for k in r.columns if k.startswith("rho") or "dens" in k][0]; a = [k for k in r.columns if k.startswith("alt")][0]
        z = np.unique(r[a].to_numpy()); K = len(r) // len(z); g = {k: r[k].to_numpy(float).reshape(K, len(z)) for k in ("u", "v", c)}; agl = z - el
        for ap in (3000, 10000, 30000):
            m = np.arange(5, ap, 10.); f = lambda x: np.stack([np.interp(m, agl, y) for y in x]); rho = f(g[c]); u, v = f(g["u"]), f(g["v"])
            w0 = np.where(m > 300, 20., 6.); fac = np.sqrt(rho / rho[:, :1]); d0 = np.hypot((u * 10 / w0).sum(1), (v * 10 / w0).sum(1)); d1 = np.hypot((u * 10 / w0 * fac).sum(1), (v * 10 / w0 * fac).sum(1))
            print(f"{nm:13s} month {mo} apogee {ap/1000:4.0f} km  drift tool {d0.mean()/1000:6.1f} km  density-corrected {d1.mean()/1000:6.1f} km  tool too long by {100*(d0.mean()/d1.mean()-1):+4.0f} %")
