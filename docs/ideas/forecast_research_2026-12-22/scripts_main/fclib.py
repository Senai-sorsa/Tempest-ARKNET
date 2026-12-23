"""Loader and scores for the forecast research sample (build_cube.py). FC = environment variable with the sample folder.

C = load(2021): err (= forecast - ERA5), mu (net shift, add to the forecast), sd: float32 (case, lead, point, 176); obs (case, point, 176);
valid (case,); lead_h (case, lead); lat, lon, oro (point,). Valid times at 00/12 UTC have leads 24..240 h, at 06/18 UTC 18..234 h.
Residual after the served net: r = err + mu, z = r / sd; forecast = obs + err. 176 = u, v, T, RH x 44 HEIGHTS (above ground).
"""
import os

import numpy as np
from scipy.stats import norm

from tempest.profiles.to_heights import HEIGHTS

VAR = dict(u=slice(0, 44), v=slice(44, 88), T=slice(88, 132), RH=slice(132, 176))
BANDS = {"0-1": (0, 1000), "1-5": (1001, 5000), "5-12": (5001, 12000), "12-18": (12001, 18000)}


def load(year, months=range(1, 13), keep=("err", "mu", "sd")):
    assert year in (2021, 2022)
    out = {k: [] for k in (*keep, "obs", "valid", "lead_h")}
    for m in months:
        with np.load(f"{os.environ['FC']}/cube_{year}{m:02d}.npz") as z:
            n = len(z["valid"])
            assert (z["vi"] == np.repeat(np.arange(n), 10)).all()
            out["obs"].append(z["obs"]); out["valid"].append(z["valid"]); out["lead_h"].append(z["lead_h"].reshape(n, 10))
            for k in keep:
                a = z[k]
                out[k].append(a.reshape(n, 10, *a.shape[1:]).astype(np.float32))
            st = {k: z[k] for k in ("lat", "lon", "oro")}
    return {**{k: np.concatenate(v) for k, v in out.items()}, **st}


def crps(r, sd):
    z = r / sd
    return sd * (z * (2 * norm.cdf(z) - 1) + 2 * norm.pdf(z) - 1 / np.sqrt(np.pi))


def cells(x, fn=np.nanmean):
    """x (..., 176) -> {'u 0-1': value, ...}"""
    return {f"{v} {b}": float(fn(x[..., s][..., (HEIGHTS >= lo) & (HEIGHTS <= hi)]))
            for v, s in VAR.items() for b, (lo, hi) in BANDS.items()}


def boot(num, den, n=400, seed=0):
    """Ratio of means with a 95 % interval; axis 0 = valid time, which is resampled whole (points at one time are not independent)."""
    ok = np.isfinite(num) & np.isfinite(den)
    ax = tuple(range(1, num.ndim))
    a, b = np.where(ok, num, 0).sum(ax, dtype=float), np.where(ok, den, 0).sum(ax, dtype=float)
    j = np.random.default_rng(seed).integers(0, len(a), (n, len(a)))
    q = a[j].sum(1) / b[j].sum(1)
    return a.sum() / b.sum(), *np.quantile(q, [.025, .975])
