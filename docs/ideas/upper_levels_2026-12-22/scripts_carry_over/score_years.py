"""Follow-up of stack.py (chosen AFTER the b5 fail, so a diagnosis, not a pass): is RV's gain hidden in 2019-20, the years the shipped net was trained on? CRPS 19-30 km vs shipped, by year; 3 seeds."""
import sys; av = sys.argv; sys.argv = ["x", "ship"]
from co import *
def get(v, nm, c, tp):
    if v == "ship": S = ext(c, tp, 11); return np.stack([S[k] for k in VARS], 2)
    a, b = v.split(":"); z = np.load(f"{CACHE}/net_{a}_{b}.npz"); n = len(c); return z[f"{nm}_a_mu"] + z[f"{nm}_a_sd"] * (np.random.default_rng(11).standard_normal((n * 100, 3 * E)) @ EXT.L.T).reshape(n, 100, 3, E)
for nm in ("b5", "dev"):
    c, X, tp, ot, oe, B = cases(nm, "a"); X = None; O = np.stack([oe[k] for k in VARS], 1); yr = pd.DatetimeIndex(c.t).year.to_numpy(); lb = lat_band(c.lat); st = c.station.to_numpy()
    f = lambda v: (lambda q: np.stack([cr(q[:, :, i], O[:, i]) for i in range(3)], 1))(get(v, nm, c, tp)); P0 = f("ship")
    for v in av[1:]:
        P = f(v)
        for y in np.unique(yr):
            for g, m in (("all", yr == y), ("50-90", (yr == y) & (lb == 2))):
                ch = boots(st[m]); print(nm, v, y, g, m.sum(), " ".join(f"{k} {ch(np.nanmean(P[m][:, i, :12], 1), np.nanmean(P0[m][:, i, :12], 1))}" for i, k in enumerate(VARS)))
