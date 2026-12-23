"""rocketry.global_monte_carlo against api.monte_carlo at the same place, hour and seed: with and without a site height."""
import sys; sys.path[:0] = ["."]
from tempest_arknet import rocketry as rk, api
W = dict(tz="UTC", n=48, top_m=80000, step_m=2000)
try: rk.global_monte_carlo(47., 8., "2022-01-15 12:00", **W); print("no site height: runs")
except Exception as e: print("no site height:", type(e).__name__, e)
a = rk.global_monte_carlo(47., 8., "2022-01-15 12:00", elevation=500., **W); b = api.monte_carlo(api.LaunchSite("x", 47., 8., 500.), "2022-01-15 12:00", **W)
for nme, m in (("rocketry bridge", a), ("api.monte_carlo", b)):
    print(nme, m.info.get("quality")); z = m.mean.alt_m.to_numpy()
    for h in (10000, 16000, 20000, 30000, 46000, 60000, 80000):
        i = int(abs(z - h).argmin()); print("  %5.0f km " % (z[i] / 1000), "  ".join("%s mean %.5g sd %.3g" % (c, m.values(c)[:, i].mean(), m.values(c)[:, i].std()) for c in ("u", "temp", "rho")))
