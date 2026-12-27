"""V3 s1.219 check (d): rocketry.landing_dispersion(descent="density") on served climatology runs against an independent
density-rule drift (the peer's formula, docs/results/scripts_report_2026-12-23/r9_descent.py: 10 m layers, rates x
sqrt(rho / rho_ground) in time), and the old rule's excess. Rule (plan row s1.219): mean drift within 1 % of the
reference at every site, month and apogee 3 / 10 / 30 km; off (descent="constant", the default until 2026-12-24) unchanged = the old rule's numbers.
usage: v3_s1219_descent_check.py OUT.json
"""
import datetime as dt
import json
import os
import sys

sys.path[:0] = ["."]
import numpy as np

from tempest_arknet import api
from tempest_arknet import rocketry as rk

SITES = (("dry plains", 32.0, -102.2, 870.0), ("mid-latitude", 47.0, 8.0, 500.0), ("tropics", 5.2, -52.7, 10.0))


def reference(mc, ap, main=300.0, vd=20.0, vm=6.0):
    r = mc.runs; z = np.unique(r["alt_m"].to_numpy()); K = len(r) // len(z)
    g = {k: r[k].to_numpy(float).reshape(K, len(z)) for k in ("u", "v", "rho")}; agl = z - mc.site.elev_m
    m = np.arange(5, ap, 10.0); f = lambda x: np.stack([np.interp(m, agl, y) for y in x])
    rho0 = np.stack([np.interp(0.0, agl, y) for y in g["rho"]])[:, None]
    fac = np.sqrt(f(g["rho"]) / rho0); w0 = np.where(m > main, vd, vm)
    return np.hypot((f(g["u"]) * 10 / w0 * fac).sum(1), (f(g["v"]) * 10 / w0 * fac).sum(1))


def main():
    out, rows, ok = sys.argv[1], [], True
    for nm, la, lo, el in SITES:
        for mo in (1, 7):
            mc = api.monte_carlo(api.LaunchSite("x", la, lo, el), dt.datetime(2022, mo, 15, 18), "UTC", n=100, seed=3, top_m=32000)
            for ap in (3000.0, 10000.0, 30000.0):
                kw = dict(apogee_agl_m=ap, main_agl_m=300.0, v_drogue=20.0, v_main=6.0)
                on = rk.landing_dispersion(mc, descent="density", **kw)[0]
                off = rk.landing_dispersion(mc, descent="constant", **kw)[0]
                d1 = np.hypot(on["east_m"], on["north_m"]).mean(); d0 = np.hypot(off["east_m"], off["north_m"]).mean()
                ref = reference(mc, ap).mean(); gap = 100 * (d1 / ref - 1); ok &= abs(gap) <= 1.0
                rows.append(dict(site=nm, month=mo, apogee_km=ap / 1000, drift_old_km=d0 / 1000, drift_density_km=d1 / 1000,
                                 reference_km=ref / 1000, gap_pct=gap, old_too_long_pct=100 * (d0 / d1 - 1)))
                print(f"{nm:13s} month {mo} apogee {ap / 1000:4.0f} km  old {d0 / 1000:6.2f}  density {d1 / 1000:6.2f}  reference {ref / 1000:6.2f} km"
                      f"  gap {gap:+.2f} %  old too long {100 * (d0 / d1 - 1):+.0f} %", flush=True)
    verdict = "PASS (d)" if ok else "FAIL (d): density drift more than 1 % from the reference"
    print("s1.219 check verdict:", verdict)
    with open(out + ".tmp", "w", encoding="utf-8") as f:
        json.dump(dict(verdict=verdict, rows=rows), f, indent=1)
    os.replace(out + ".tmp", out)


if __name__ == "__main__":
    main()
