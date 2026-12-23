"""Pressure and density 0-18 km as SERVED (default climate bundle, its own surface pressure per member) against the DEV balloons, 2022-23 only, look only.
Earlier density scores gave balloon and members the same surface pressure, so this part was never scored. Real pressure: balloon lnp at 16 km (strat_rows), carried
down to the ground with the balloon's own T and RH (hydrostatic). Writes members' sp, T, RH to <out> once. Usage: g1_pressure.py <out.npz>"""
import sys, os; sys.path[:0] = [".", "scripts/global"]
import numpy as np, pandas as pd
import rebuild_bench as RB, earthgram_global as EG
from tempest_arknet import api
c, y, m, cl = RB.load(); H = np.asarray(EG.heights(), float); yr = c.year.to_numpy(); dev = np.flatnonzero((yr == 2022) | (yr == 2023)); d = c.iloc[dev].reset_index(drop=True); assert d.year.max() == 2023
s = dict(np.load("data/train/strat_rows.npz")); hh = s["heights"]; name = s["station"].astype(str); tt = pd.to_datetime(d.time_utc).to_numpy().astype("datetime64[h]")
k16 = [int(np.flatnonzero(hh == z)[0]) for z in (16000, 17000, 18000)]; lp = np.full((len(d), 3), np.nan); sy = s["time"].astype("datetime64[Y]").astype(int) + 1970; q = np.flatnonzero((sy >= 2022) & (sy <= 2023))
pos = {n: i for i, n in enumerate(name)}; key = {}
for i in q: key.setdefault((int(s["st"][i]), s["time"][i]), i)
for i in range(len(d)):
    for h in (0, -1, 1):
        r = key.get((pos.get(d.station[i], -1), tt[i] + np.timedelta64(h, "h")))
        if r is not None and s["lnp"][r, k16[0]] > -32768:
            lp[i] = np.where(s["lnp"][r, k16] > -32768, s["lnp"][r, k16], np.nan); break
v = lp[np.isfinite(lp)]; print("matched", np.isfinite(lp[:, 0]).sum(), "of", len(d), "raw lnp median", np.median(v))
f = sys.argv[1]; N = 60
if not os.path.exists(f):
    ga = api._global_runtime(api.GLOBAL_BUNDLE); X = []
    for i in range(len(d)):
        x, info = ga.sample(d.lat[i], d.lon[i], pd.Timestamp(tt[i]), N, 1000 + i, elevation=float(d.elev[i])); X.append(np.asarray(x, np.float32))
    np.savez(f, x=np.stack(X), lp=lp, case=d.case.to_numpy().astype(str))
print("members", np.load(f)["x"].shape)
