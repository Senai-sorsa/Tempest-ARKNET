"""V3 s1.105 (T25): copy an overlay store (base_npz + cond + cond_names) and append one column ohl1 = LAST year's
Antarctic ozone-hole area (NASA ozonewatch, 7 Sep - 13 Oct mean, million km2, / 10) at rows south of 50 S, else 0.
The year-1 lag keeps the season's own hole (a stand-in for the target vortex T) out of the input. Only file years
<= 2022 are read (DEV 2023 needs 2022; nothing from 2024+). Bench cases use the same values(lat, time).
Never overwrites; no training row may be 2022+.

    python scripts/global/add_ozone_hole_feature.py SRC_OVERLAY.npz DST.npz
    python scripts/global/add_ozone_hole_feature.py --self-test
"""
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
SRC = os.path.join(ROOT, "data", "raw", "dl_ozonewatch", "annual_ozone_hole_1979_2025.txt")
NAMES = ["ohl1"]
LAT_MAX = -50.0
LAST_YEAR = 2022


def table(path=SRC):
    """-> {year: hole area (million km2)} for years <= LAST_YEAR."""
    a = np.loadtxt(path, comments="#")
    a = a[a[:, 0] <= LAST_YEAR]
    ys = np.arange(int(a[0, 0]), LAST_YEAR + 1)            # the file skips years with no satellite (1995): linear fill
    return {int(y): float(v) for y, v in zip(ys, np.interp(ys, a[:, 0], a[:, 1]))}


def values(lat, times, tab=None):
    """(n,) lat, (n,) times -> (n, 1) float32: area(year - 1) / 10 where lat <= LAT_MAX, else 0."""
    tab = table() if tab is None else tab
    y = pd.DatetimeIndex(times).year - 1
    missing = sorted(set(y[np.asarray(lat) <= LAT_MAX]) - set(tab))
    if missing:
        raise ValueError(f"ozone-hole years {missing} not in the table (<= {LAST_YEAR} only)")
    v = np.array([tab.get(int(k), 0.0) for k in y]) / 10.0
    return np.where(np.asarray(lat) <= LAT_MAX, v, 0.0).astype(np.float32)[:, None]


def self_test():
    t = table()
    assert min(t) == 1979 and max(t) == LAST_YEAR and 20 < t[2021] < 26 and abs(t[1995] - (t[1994] + t[1996]) / 2) < 1e-9
    v = values(np.array([-70.0, -70.0, 40.0, -50.0]), pd.to_datetime(["2022-10-01", "1991-09-01", "2022-10-01", "2023-01-01"]), t)
    assert np.allclose(v[:, 0], [t[2021] / 10, t[1990] / 10, 0.0, t[2022] / 10]), v
    try:
        values(np.array([-70.0]), pd.to_datetime(["2024-10-01"]), t); raise AssertionError("2023 must be refused")
    except ValueError:
        pass
    print("self-test ok")


def main(src, dst):
    self_test()
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten")
    z = np.load(src, allow_pickle=False)
    names = [str(x) for x in z["cond_names"]]
    assert not set(NAMES) & set(names), f"ohl columns already in {src}"
    base = str(z["base_npz"]) if "base_npz" in z.files else src
    zb = np.load(base, allow_pickle=False)
    t = pd.DatetimeIndex(pd.to_datetime(zb["row_time"]))
    assert len(t) == len(z["cond"]), "base row count differs from overlay"
    assert t.max() < pd.Timestamp("2022-01-01"), "training rows must be <= 2021 (fit lock)"
    v = values(np.asarray(z["cond"][:, names.index("lat")]), t)
    out = {k: z[k] for k in z.files}
    out["cond"] = np.concatenate([z["cond"], v], 1).astype(z["cond"].dtype)
    out["cond_names"] = np.array(names + NAMES)
    np.savez(dst, **out)
    print(f"wrote {dst}: {len(v)} rows, nonzero {(v[:, 0] != 0).mean():.4f}, mean where nonzero {v[v[:, 0] != 0, 0].mean():.3f}")


if __name__ == "__main__":
    self_test() if sys.argv[1:] == ["--self-test"] else main(*sys.argv[1:3])
