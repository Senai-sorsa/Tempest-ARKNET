"""Real served 0-18 km model (GlobalAtmosphere, bundle_v3, as api.monte_carlo uses it) on the bench cases of 2022-23, 100 members; saved outside the repo. Arguments: part, parts, out.npz"""
import sys; sys.path[:0] = [".", "scripts/global"]
import numpy as np, pandas as pd, rebuild_bench as RB
from tempest.output.global_atmosphere import GlobalAtmosphere as GA
p, P, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; c, y, _, _ = RB.load(); c = c.reset_index(drop=True); I = np.flatnonzero(c.year.isin([2022, 2023]).to_numpy())[p::P]; ga = GA(threads=2)
X = np.stack([np.asarray(ga.sample(float(c.lat[i]), float(c.lon[i]), pd.Timestamp(c.time_utc[i]).tz_localize(None), 100, int(i), elevation=max(float(c.elev[i]), 0.))[0], np.float32) for i in I]); np.savez(out, I=I, X=X); print(X.shape)
