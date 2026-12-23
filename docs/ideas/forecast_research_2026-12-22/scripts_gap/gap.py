"""Shared: zones, cells, per-lead residuals."""
import numpy as np
from fclib import load, crps, VAR, BANDS, boot
from tempest.profiles.to_heights import HEIGHTS
CO = {f"{v} {b}": np.arange(176)[s][(HEIGHTS >= lo) & (HEIGHTS <= hi)] for v, s in VAR.items() for b, (lo, hi) in BANDS.items()}


def zones(lat):
    a = np.abs(lat)
    return {"all": a < 91, "trop": a < 23.5, "mid": (a >= 23.5) & (a <= 60), "polar": a > 60}


def pc(x, y, k):
    """k leading principal components of x (n, d), fitted on x, applied to x and y, unit variance; NaN = mean."""
    m, s = np.nanmean(x, 0), np.nanstd(x, 0) + 1e-6
    a, b = (np.nan_to_num((q - m) / s) for q in (x, y))
    w, V = np.linalg.eigh(a.T @ a / len(a)); V = V[:, ::-1][:, :k] / np.sqrt(w[::-1][:k] + 1e-9)
    return a @ V, b @ V


def ridge(X, Y, a):
    return np.linalg.solve(X.T @ X + a * np.eye(X.shape[1]), X.T @ Y)


def g(p):
    return f"{100*(p[0]-1):+6.2f} [{100*(p[1]-1):+6.2f} {100*(p[2]-1):+6.2f}]"
