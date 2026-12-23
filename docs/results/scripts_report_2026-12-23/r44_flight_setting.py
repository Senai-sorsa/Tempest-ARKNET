"""Does realism='flight' (fine detail on) repair the missing shear of the served model? Same bench balloons as r42 (2022-23, look only), rows every 50 m, change of wind over 500 m at 1-18 km."""
import sys; sys.path[:0] = [".", "scripts/global"]
import numpy as np, pandas as pd, rebuild_bench as RB, earthgram_global as EG
from tempest_arknet import api
H = np.asarray(EG.heights(), float); c, y, _, _ = RB.load(); c = c.reset_index(drop=True); s = c.year.isin([2022, 2023]).to_numpy(); G = np.arange(1000, 18001, 500.); j = [int(np.argmin(abs(H - g))) for g in G]
d = lambda u, v: np.hypot(np.diff(u), np.diff(v)); rng = np.random.default_rng(1); R = {}; n = 0
for i in rng.permutation(np.flatnonzero(s)):
    if n >= 40: break
    o = d(np.asarray(y["u"][i])[j], np.asarray(y["v"][i])[j])
    if not np.isfinite(o).all(): continue
    n += 1; e = max(float(c.elev[i]), 0.); t = str(pd.Timestamp(c.time_utc[i]).tz_localize(None))
    for tag, kw in (("tables (default)", {}), ("flight", dict(realism="flight"))):
        m = api.monte_carlo(api.LaunchSite("s", float(c.lat[i]), float(c.lon[i]), e), t, "UTC", n=40, seed=int(i), top_m=e + 18500, step_m=50, **kw); A = m.mean.alt_m.to_numpy(float) - e; u, v = m.values("u"), m.values("v")
        a = d(*(np.array([np.interp(G, A, r) for r in q]) for q in (u, v))); b = d(*(np.array([np.interp(np.arange(1000, 18001, 50.), A, r) for r in q])[:, 5::10] for q in (u, v)))
        R.setdefault(tag, []).append([np.median(a.max(-1)), np.median(b.max(-1)), 100. * ((a.max(-1) >= o.max()).mean() < .05)])
print(n, "cases. strongest change of wind over 500 m: between model heights | between points halfway | % of balloons above the 95 % limit"); [print(f"{k:18s}", np.round(np.median(np.array(r)[:, :2], 0), 2), round(np.mean([x[2] for x in r]), 1)) for k, r in R.items()]
