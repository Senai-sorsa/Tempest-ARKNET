"""Shared: rows from g0_prep, scores, cells."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import crps_g, boot_ratio, bi, BANDS, ZO, np, uf
Q = bi(36, 70)


def rows(w, nm):
    with np.load(os.path.join(w, nm + ".npz")) as z:
        d = {k: z[k].astype(float) if z[k].dtype.kind == "f" else z[k] for k in z.files}
    assert d["year"].max() <= (2021 if nm == "fit" else 2023)
    d["month"] = d["month"].astype(int); return d


def cell(d):
    z = np.digitize(np.abs(d["lat"]), [20, 40, 60]); m = (d["month"] + np.where(d["lat"] < 0, 6, 0)) % 12
    return z * 4 + ((m + 1) % 12) // 3


def table(d, e2, q):
    """error sd by |lat| zone x local season x level, shrunk to the all-row value with 40 rows; const = all rows."""
    c = np.nanmean(e2, 0); k = cell(d); n = np.stack([np.isfinite(e2[k == j]).sum(0) for j in range(16)]); s = np.stack([np.nansum(e2[k == j], 0) for j in range(16)])
    return np.sqrt((s + 40 * c) / (n + 40))[cell(q)], np.sqrt(np.broadcast_to(c, (len(q["lat"]), 21)))


def score(y, m, s):
    return np.where(np.isfinite(y), crps_g(y, m, s), np.nan)


def line(nm, C, R, day, extra=""):
    p, r = np.nanmean(C[:, Q], 1), np.nanmean(R[:, Q], 1)
    print(f"  {nm:22s} %6.2f %% [%6.2f, %6.2f] | " % boot_ratio(p, r, day) + " ".join("%6.1f" % (100 * np.nanmean(C[:, bi(*B)]) / np.nanmean(R[:, bi(*B)]) - 100) for B in BANDS), extra, flush=True)


def cover(y, m, s):
    c = np.where(np.isfinite(y), np.abs(y - m) < 1.645 * s, np.nan)
    return "| cover90 " + " ".join("%.2f" % np.nanmean(c[:, bi(*B)]) for B in BANDS)
