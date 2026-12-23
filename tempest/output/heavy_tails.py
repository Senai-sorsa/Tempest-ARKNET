"""V3 s1.185 (opt-in): calm and stormy members at 19-34 km.

One extra random number per member scales its whole 19-34 km departure from the mean: y = mu + sd * scale * z, with z the unchanged
served noise. scale = a(|lat|, height, variable) * exp(tau g - tau^2), g one standard normal per member from its own stream
default_rng([seed, 1185]), so the same member gets the same g at every corridor anchor and the served normals are not touched.
Tables (tails.npz: a, tau, each (3, 42) in strat_ext VARS-major order) hold three belts; values are linear in |lat| between the
belt middles 12.5, 37.5, 62.5 deg, so there is no jump at a belt border. Served port of
docs/ideas/upper_levels_2026-12-22/scripts_extremes/heavy_tails.py (t5 repair). numpy only, no refit.
"""
import numpy as np

MID = np.array([12.5, 37.5, 62.5])
STREAM = 1185


def load(path):
    t = np.load(path)
    return {k: np.asarray(t[k], np.float64) for k in ("a", "tau")}


def tables(t, lat):
    """-> (a, tau), each (len(lat), 42), linear in |lat| between the belt middles, held beyond them."""
    x = np.clip((np.abs(np.atleast_1d(np.asarray(lat, np.float64))) - MID[0]) / 25, 0, 2)
    i = np.minimum(x.astype(int), 1)
    w = (x - i)[:, None]
    return tuple((1 - w) * t[k][i] + w * t[k][i + 1] for k in ("a", "tau"))


def scale(t, lat, n, seed):
    """(n, 42) member factors; lat a scalar or (n,). E[(scale / a)^2] = 1."""
    a, tau = tables(t, lat)
    g = np.random.default_rng([seed, STREAM]).standard_normal((n, 1))
    return a * np.exp(tau * g - tau ** 2)
