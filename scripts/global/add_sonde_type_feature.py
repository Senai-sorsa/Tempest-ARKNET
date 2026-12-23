"""V3 s1.104a (RA8 / RA42): copy an overlay store (base_npz + cond + cond_names) and append sonde-type columns
sty_<code> (one-hot of the most common WMO table 3685 radiosonde codes in the training rows) + sty_oth (any other
known code). Unknown type (no history at the station, or before its first period, e.g. all of 1991-1999) = all zero.
Source: data/raw/igra_history/wmo-sonde-history.txt (IGRA per-station code periods, 2000-2020). The code at time t is
the last period begun at or before t (carried forward past 2020 into 2021-23: metadata, not truth); periods shorter
than MIN_DAYS (single-sounding flips) and code -1 are ignored. Bench cases use the same values() (station, time).
shortcut: WMO reassigns some codes over the years (e.g. 52); one column per code number, upgrade to (code, era) if a
reassigned code ranks in the top list. Never overwrites; no training row may be 2022+.

    python scripts/global/add_sonde_type_feature.py SRC_OVERLAY.npz DST.npz
    python scripts/global/add_sonde_type_feature.py --self-test
"""
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
HIST = os.path.join(ROOT, "data", "raw", "igra_history", "wmo-sonde-history.txt")
CODES = (80, 61, 52, 27, 79, 32, 41, 87, 81, 82)   # top codes in the s1.104 training rows (2026-12-20 count; 90 = "not specified" left in sty_oth)
NAMES = [f"sty_{c}" for c in CODES] + ["sty_oth"]
MIN_DAYS = 30


def periods(path=HIST):
    """-> DataFrame id, b (begin time), c (code), sorted by id, b; short periods and code -1 dropped."""
    h = pd.read_fwf(path, widths=[11, 5, 3, 3, 3, 5, 3, 3, 3, 4], names="id by bm bd bh ey em ed eh c".split())
    h["b"] = pd.to_datetime(dict(year=h.by, month=h.bm, day=h.bd, hour=h.bh))
    h["e"] = pd.to_datetime(dict(year=h.ey, month=h.em, day=h.ed, hour=h.eh))
    h = h[(h.c >= 0) & ((h.e - h.b) >= pd.Timedelta(days=MIN_DAYS))]
    return h[["id", "b", "c"]].sort_values(["id", "b"]).reset_index(drop=True)


def codes_at(h, stations, times):
    """(n,) station ids, (n,) times -> (n,) int code, -9 where unknown."""
    stations, times = np.asarray(stations).astype(str), pd.DatetimeIndex(times).values
    out = np.full(len(stations), -9, int)
    for s, g in h.groupby("id"):
        k = np.flatnonzero(stations == s)
        if not len(k):
            continue
        j = np.searchsorted(g.b.values, times[k], side="right") - 1
        out[k[j >= 0]] = g.c.values[j[j >= 0]]
    return out


def onehot(code):
    """(n,) codes -> (n, len(NAMES)) float32."""
    out = np.zeros((len(code), len(NAMES)), np.float32)
    for i, c in enumerate(CODES):
        out[code == c, i] = 1
    out[(code >= 0) & ~np.isin(code, CODES), -1] = 1
    return out


def values(stations, times, h=None):
    return onehot(codes_at(periods() if h is None else h, stations, times))


def self_test():
    h = pd.DataFrame(dict(id=["A", "A", "B"], b=pd.to_datetime(["2001-01-01", "2010-06-01", "2005-01-01"]), c=[80, 41, 7]))
    q = pd.to_datetime(["1999-01-01", "2005-01-01", "2010-06-01", "2023-05-01", "2006-01-01", "2006-01-01"])
    c = codes_at(h, ["A", "A", "A", "A", "B", "Z"], q)
    assert list(c) == [-9, 80, 41, 41, 7, -9], c          # before first period unknown; carried forward; unknown station
    v = onehot(c)
    assert v.shape == (6, len(NAMES)) and v[0].sum() == 0 and v[1, CODES.index(80)] == 1 and v[4, -1] == 1 and v[5].sum() == 0
    assert (v.sum(1) <= 1).all()
    p = periods()
    assert len(p) > 1000 and (p.c >= 0).all() and p.b.max() < pd.Timestamp("2021-01-01")
    print("self-test ok")


def main(src, dst):
    self_test()
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten")
    from tempest.geo import global_store as gs
    z = np.load(src, allow_pickle=False)
    names = [str(x) for x in z["cond_names"]]
    assert not set(NAMES) & set(names), f"sty columns already in {src}"
    base = str(z["base_npz"]) if "base_npz" in z.files else src
    zb = np.load(base, allow_pickle=False)
    t = pd.DatetimeIndex(pd.to_datetime(zb["row_time"]))
    assert len(t) == len(z["cond"]), "base row count differs from overlay"
    assert t.max() < pd.Timestamp("2022-01-01"), "training rows must be <= 2021 (fit lock)"
    sid = np.array([str(s) for s in gs.points()["igra"]])[zb["row_point"]]
    assert all(sid), "a training row has no IGRA station"
    v = values(sid, t)
    out = {k: z[k] for k in z.files}
    out["cond"] = np.concatenate([z["cond"], v], 1).astype(z["cond"].dtype)
    out["cond_names"] = np.array(names + NAMES)
    np.savez(dst, **out)
    print(f"wrote {dst}: {len(v)} rows, unknown {(v.sum(1) == 0).mean():.3f}; " + ", ".join(f"{n} {v[:, i].mean():.3f}" for i, n in enumerate(NAMES)))


if __name__ == "__main__":
    self_test() if sys.argv[1:] == ["--self-test"] else main(*sys.argv[1:3])
