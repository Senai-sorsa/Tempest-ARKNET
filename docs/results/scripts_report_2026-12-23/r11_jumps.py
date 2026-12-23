"""Does the 0-80 km answer jump where nature does not? Ensemble mean of api.monte_carlo, same seed, over small moves in time or place, against the largest
ordinary step of the same size next to it. Plus physical checks on the members. Usage: python r11_jumps.py <time|place|years>"""
import sys, os
import numpy as np, pandas as pd
sys.path[:0] = [os.getcwd()]
from tempest_arknet import api
Z = np.array([10, 1000, 5000, 12000, 20000, 30000, 45000, 60000, 75000.])
bad = []
def mean(la, lo, t, el=10.):
    m = api.monte_carlo(api.LaunchSite("x", la, lo, el), pd.Timestamp(t).to_pydatetime(), "UTC", n=60, seed=5, top_m=80000, step_m=500, mode="climatology" if MODE else None)
    r = m.runs; a = [c for c in r if c.startswith("alt")][0]; z = np.unique(r[a]); K = len(r) // len(z); g = {c: r[c].to_numpy(float).reshape(K, len(z)) for c in ("u", "v", COL["T"], COL["rho"], COL["p"])}
    rho, p, T = g[COL["rho"]], g[COL["p"]], g[COL["T"]]
    if not all(np.isfinite(x).all() for x in g.values()): bad.append(("not finite", la, lo, t))
    if (np.diff(p, axis=1) >= 0).any(): bad.append(("pressure rises with height", la, lo, t))
    if (np.diff(rho, axis=1) >= 0).any(): bad.append((f"density rises with height in {100*(np.diff(rho, axis=1) >= 0).any(1).mean():.0f} % of members", la, lo, t))
    if (np.diff(T, axis=1) < -9.8 * .5 * 1.05).any(): bad.append((f"steeper than the dry limit over 500 m in {100*(np.diff(T, axis=1) < -9.8*.5*1.05).any(1).mean():.0f} % of members", la, lo, t))
    f = lambda x: np.interp(Z, z, x.mean(0)); return np.stack([f(g["u"]), f(g["v"]), f(T), 100 * np.log(f(rho))])
import inspect
MODE = "mode" in inspect.signature(api.monte_carlo).parameters
m0 = api.monte_carlo(api.LaunchSite("x", 40., 0., 10.), pd.Timestamp("2022-01-01").to_pydatetime(), "UTC", n=2, seed=1, top_m=80000, step_m=2000)
c = list(m0.runs.columns); COL = {"T": next(k for k in c if k in ("T", "T_K", "temp", "temperature", "t")), "rho": next(k for k in c if "rho" in k), "p": next(k for k in c if k in ("p", "p_pa", "p_hpa", "pressure", "p_Pa", "p_hPa"))}
def show(n, a, b, base=None):
    d = mean(*b) - mean(*a); print(n)
    for i, v in enumerate(("u m/s", "v m/s", "T K", "rho %")): print("   ", f"{v:6s}", " ".join(f"{x:+6.1f}" for x in d[i]), flush=True)
print("heights km", Z / 1000, "columns", COL)
w = sys.argv[1]
if w == "time":
    for la, lo in ((60., 10.), (5., -50.)):
        show(f"{la} {lo}: 31 Dec 23 h to 1 Jan 01 h", (la, lo, "2022-12-31 23:00"), (la, lo, "2023-01-01 01:00")); show("   ordinary: 10 Jan 23 h to 11 Jan 01 h", (la, lo, "2023-01-10 23:00"), (la, lo, "2023-01-11 01:00"))
if w == "place":
    show("date line at 50 N: 179.95 to -179.95", (50., 179.95, "2022-01-15 12:00"), (50., -179.95, "2022-01-15 12:00")); show("   ordinary: 170.0 to 170.1", (50., 170., "2022-01-15 12:00"), (50., 170.1, "2022-01-15 12:00"))
    show("pole: 89.95 N at 0 E to 89.95 N at 180 E (11 km apart)", (89.95, 0., "2022-01-15 12:00"), (89.95, 180., "2022-01-15 12:00")); show("   equator crossing: -.05 to .05", (-.05, -30., "2022-01-15 12:00"), (.05, -30., "2022-01-15 12:00"))
if w == "years":
    for y in (2030, 2050): show(f"47 N 8 E, July {y} minus July 2022", (47., 8., "2022-07-15 12:00", 500.), (47., 8., f"{y}-07-15 12:00", 500.))
    show("   ordinary: July 2021 minus July 2022", (47., 8., "2022-07-15 12:00", 500.), (47., 8., "2021-07-15 12:00", 500.))
for k in sorted({(b[0].split(" in ")[0]) for b in bad}): print("CHECK", k, sum(b[0].startswith(k) for b in bad), "calls;", [b for b in bad if b[0].startswith(k)][:2])
