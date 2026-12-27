"""s1.211 (mr.24) opt-in: the 19-34 km draw takes real balloon columns. A column is one balloon's 19-34 km departure from the strat_ext mean in
units of its predicted spread, each height, variable and |lat| belt mapped to a standard normal, so spread and tails stay with strat_ext and
s1.185 and only the coupling between heights and variables is the balloon's. Each member takes the column of one of the NEAR balloons of the same
latitude and season whose 14-18 km state (departure from its station's month mean) is most like the member's own (departure from the set's mean).
Table: scripts/global/v3_s1211_column.py fit (balloons up to 2018). api.STRAT_COLUMNS / api.set_column_recipe use it; off = nothing changes."""
import functools, json, os

import numpy as np

STATE_M = np.arange(14_000., 18_001., 1000.)        # heights of the likeness state, m above ground
BELTS = (25., 50.)                                  # |lat| edges of the normal mapping (as heavy_tails)
NEED, NEAR = 600, 20
WIDEN = ((5, 30), (10, 45), (15, 60), (20, 92), (30, 183), (180, 183))      # degrees latitude, days
KEYS = ("lat", "doy", "state", "z")


@functools.lru_cache(maxsize=2)
def _load(path, mtime):
    with np.load(path) as f:
        miss = [k for k in (*KEYS, "recipe") if k not in f.files]
        if miss:
            raise ValueError(f"upper column table {path}: {miss} missing")
        b = {k: f[k].astype(np.float32) for k in KEYS}; b["recipe"] = json.loads(str(f["recipe"]))
    n = len(b["lat"])
    if b["state"].shape != (n, 3, len(STATE_M)) or b["z"].shape != (n, 42) or n < NEED or not all(np.isfinite(b[k]).all() for k in KEYS):
        raise ValueError(f"upper column table {path}: wrong shape, too few rows or non-finite values")
    return b


def load(path):
    if not os.path.exists(path):
        raise FileNotFoundError(f"upper column table {path} is missing: fit it with scripts/global/v3_s1211_column.py, or switch the recipe off")
    return _load(str(path), os.path.getmtime(path))


def normal(z, lat):
    """rows z (n, 42) -> same ranks, standard normal per column and |lat| belt"""
    from scipy.special import ndtri
    out = np.empty(z.shape, np.float32); g = np.digitize(np.abs(lat), BELTS)
    for b in range(len(BELTS) + 1):
        k = np.flatnonzero(g == b)
        if len(k):
            r = np.argsort(np.argsort(z[k], 0, kind="stable"), 0, kind="stable"); out[k] = ndtri((r + .5) / len(k))
    return out


def pool(b, lat, doy):
    """rows near in latitude and season, widened until there are NEED of them"""
    dd = np.abs((b["doy"] - doy + 182.625) % 365.25 - 182.625); dl = np.abs(b["lat"] - lat)
    for w, s in WIDEN:
        k = np.flatnonzero((dl <= w) & (dd <= s))
        if len(k) >= NEED:
            return k
    return np.arange(len(dl))


def pick(b, lat, doy, state, seed, like=True):
    """state (n, 3, 5): the members' u, v, T at STATE_M -> row numbers (n,). like=False: any row of the pool."""
    k = pool(b, float(lat), float(doy)); rng = np.random.default_rng([int(seed), 1211]); n = len(state)
    if not like:
        return k[rng.integers(0, len(k), n)]
    s = b["state"][k].reshape(len(k), -1); sd = s.std(0); m = np.asarray(state, float).reshape(n, -1); m = (m - m.mean(0)) / sd; s = s / sd
    d = (m ** 2).sum(1)[:, None] + (s ** 2).sum(1)[None] - 2 * m @ s.T; q = np.argpartition(d, NEAR, 1)[:, :NEAR]
    q = np.take_along_axis(q, np.argsort(np.take_along_axis(d, q, 1), 1, kind="stable"), 1)
    return k[q[np.arange(n), rng.integers(0, NEAR, n)]]
