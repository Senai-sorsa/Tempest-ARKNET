"""Shared helpers. Rows of DEV files after 2023 are dropped on load and never used."""
import os, struct, sys, zipfile
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 4)); sys.path.insert(0, ROOT)
from tempest.profiles.to_heights import HEIGHTS
H = np.asarray(HEIGHTS, float); NH = len(H)
BASE = os.path.join(ROOT, "data/train/rebuild_balloon_ft_uvrhT1kdb.npz")
KIT = os.path.join(ROOT, "data/kit/rebuild")
BANDS = {"0-1": (0, 1000), "1-5": (1000, 5000), "5-12": (5000, 12000), "12-18": (12000, 18001)}
BJ = {b: np.flatnonzero((H >= lo) & (H < hi)) for b, (lo, hi) in BANDS.items()}


def mm(path, name):
    """np.memmap of a stored (uncompressed) npz member."""
    with zipfile.ZipFile(path) as z:
        i = z.getinfo(name + ".npy"); assert i.compress_type == 0
    with open(path, "rb") as f:
        f.seek(i.header_offset); h = f.read(30); a, b = struct.unpack("<HH", h[26:30]); f.seek(a + b, 1)
        v = np.lib.format.read_magic(f)
        sh, fo, dt = (np.lib.format.read_array_header_1_0 if v[0] == 1 else np.lib.format.read_array_header_2_0)(f)
        return np.memmap(path, dt, "r", f.tell(), sh, "F" if fo else "C")


def bench(name):
    """-> case, {v: (n, m, 44)} with years <= 2023 only."""
    with np.load(os.path.join(KIT, name + ".npz")) as d:
        c = d["case"].astype(str); k = np.array([int(x.split("|")[1][:4]) <= 2023 for x in c])
        return c[k], {v: d[v][k].astype(np.float32) for v in ("u", "v", "T")}


def crps(x, y):
    """fair CRPS; x (n, m, h), y (n, h), NaN-safe where y is NaN."""
    x = np.sort(x, 1); m = x.shape[1]; w = (2 * np.arange(1, m + 1) - m - 1)[None, :, None]
    return np.abs(x - y[:, None]).mean(1) - (w * x).sum(1) / (m * (m - 1))


def boot(d, st, n=1000):
    """station-block bootstrap 95 % CI of the mean of d."""
    r = np.random.default_rng(0); u, i = np.unique(st, return_inverse=True); ok = np.isfinite(d)
    s, c = np.bincount(i[ok], d[ok], len(u)), np.bincount(i[ok], minlength=len(u)); j = r.integers(0, len(u), (n, len(u)))
    return np.quantile(s[j].sum(1) / c[j].sum(1), [.025, .975])
