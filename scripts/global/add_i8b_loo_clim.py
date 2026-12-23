"""V3 s1.33 (I8b, replaces the GX-CS1 station-shape zero fallback, bug ledger S-B5): leave-one-station-out climatology of
the 0-1 km balloon anomaly shape, as 12 opt-in input columns i8b_{u,v,T}_{sd,q10,q50,q90}.

Bank (fit, 1991-2020 soundings only): for every IGRA station of the store that is not a holdout station and not inside a
locked radius, the GX-CS1 table per calendar month and UTC hour (add_station_shape_feature.values_for: same month and
launch hour +-2 h, then the month, then the whole bank; NaN under 10 launches). A row's value is the Gaussian-kernel mean
(sigma 600 km, great circle) of the OTHER stations' tables at its month and hour: its own station never enters (by id), so
a training row looks like an unseen site, and a new launch site gets the same kind of value. No station id is an input.
Rows with no usable neighbour weight (sum of weights < 1e-12) get 0 and are counted.

    python scripts/global/add_i8b_loo_clim.py bank [--out models/global/i8b_bank_le2020.npz]
    python scripts/global/add_i8b_loo_clim.py overlay SRC_OVERLAY.npz DST.npz [--bank models/global/i8b_bank_le2020.npz]
    python scripts/global/add_i8b_loo_clim.py --test
Never overwrites; training rows must be <= 2021.
"""
import argparse
import os
import sys
import tomllib

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import add_station_shape_feature as SS  # noqa: E402

NAMES = [n.replace("ss_", "i8b_") for n in SS.NAMES]
SIGMA_KM = 600.0
RE_KM = 6371.0
BANK = os.path.join(ROOT, "models", "global", "i8b_bank_le2020.npz")


def unit(lat, lon):
    la, lo = np.radians(np.asarray(lat, float)), np.radians(np.asarray(lon, float))
    return np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1)


def station_table(tb, xb):
    """one station's bank -> (12 months, 24 h, 12) float32, NaN where < 10 launches even in the whole bank."""
    q = pd.DatetimeIndex([pd.Timestamp(2021, m, 15, h) for m in range(1, 13) for h in range(24)])   # 2021: outside the bank
    v = SS.values_for(tb, xb, q, loo=False)
    v[(v == 0).all(1)] = np.nan                                         # values_for's "no sample" zero
    return v.reshape(12, 24, len(NAMES))


def bank_stations():
    """store IGRA stations, minus holdout ids and locked radii -> (ids, lat, lon)."""
    from tempest.geo import global_store as gs
    from tempest.geo.holdout import locked_mask
    p = gs.points()
    ids = np.array([str(s) for s in p["igra"]])
    _, first = np.unique(ids, return_index=True)
    first = np.array([i for i in sorted(first) if ids[i]])
    sid, lat, lon = ids[first], np.asarray(p["lat"], float)[first], np.asarray(p["lon"], float)[first]
    h = tomllib.load(open(os.path.join(ROOT, "configs", "global_holdout.toml"), "rb"))
    ok = ~np.isin(sid, list(h["igra"])) & ~locked_mask(lat, lon)
    return sid[ok], lat[ok], lon[ok]


def build_bank(out):
    if os.path.exists(out):
        raise SystemExit(f"{out} exists: never overwritten")
    sid, lat, lon = bank_stations()
    tabs, keep = [], []
    for i, s in enumerate(sid):
        if not os.path.exists(os.path.join(ROOT, "data", "igra_heights", s + ".npz")):
            continue
        tb, xb = SS.station_bank(s)
        assert len(tb) == 0 or tb.max().year <= 2020, s
        if len(tb) < SS.NMIN:
            continue
        tabs.append(station_table(tb, xb)); keep.append(i)
        if len(keep) % 100 == 0:
            print(f"  {len(keep)} stations", flush=True)
    keep = np.array(keep)
    np.savez(out, sid=sid[keep], lat=lat[keep], lon=lon[keep], tab=np.stack(tabs).astype(np.float32),
             names=np.array(NAMES), sigma_km=SIGMA_KM, last_year=2020)
    print(f"wrote {out}: {len(keep)} stations of {len(sid)}")


def values(bank, lat, lon, times, own):
    """(n,) lat, lon, times, own station ids -> (n, 12) float32 and the number of zero-fallback rows."""
    lat, lon, own = np.asarray(lat, float), np.asarray(lon, float), np.asarray(own).astype(str)
    t = pd.DatetimeIndex(pd.to_datetime(np.asarray(times)))
    mo, hr = t.month.to_numpy() - 1, t.hour.to_numpy()
    xs = unit(bank["lat"], bank["lon"])
    tab = bank["tab"].astype(np.float64)
    fin = np.isfinite(tab)
    tab0 = np.where(fin, tab, 0.0)
    out = np.zeros((len(lat), len(NAMES)), np.float32)
    nzero = 0
    key = pd.DataFrame({"la": lat, "lo": lon, "s": own})
    for (la, lo, s), g in key.groupby(["la", "lo", "s"], sort=False).groups.items():
        g = np.asarray(g)
        d = RE_KM * np.arccos(np.clip(xs @ unit(la, lo), -1.0, 1.0))
        w = np.exp(-0.5 * (d / SIGMA_KM) ** 2) * (bank["sid"] != s)        # leave the own station out
        num = np.tensordot(w, tab0[:, mo[g], hr[g]], 1)                    # (len(g), 12)
        den = np.tensordot(w, fin[:, mo[g], hr[g]].astype(float), 1)
        ok = den > 1e-12
        out[g] = np.where(ok, num / np.where(ok, den, 1.0), 0.0)
        nzero += int((~ok.all(1)).sum())
    return out, nzero


def selftest():
    rng = np.random.default_rng(0)
    n = 5
    bank = {"sid": np.array([f"S{i}" for i in range(n)]), "lat": np.array([0.0, 0.0, 0.0, 30.0, -60.0]),
            "lon": np.array([0.0, 3.0, 6.0, 0.0, 120.0]), "tab": rng.normal(size=(n, 12, 24, len(NAMES))).astype(np.float32)}
    bank["tab"][1, 6, 12] = np.nan                                       # a hole: skipped, not counted as zero
    tm = np.array(["2005-07-01 12:00"] * 3, "datetime64[ns]")
    v, nz = values(bank, [0.0, 0.0, 0.0], [0.0, 0.0, 0.0], tm, ["S0", "S9", "S0"])
    assert nz == 0 and np.allclose(v[0], v[2])
    # own row: S0 never enters -> perturbing S0's table changes nothing for the S0 row, but changes the unseen-site row
    b2 = dict(bank, tab=bank["tab"].copy()); b2["tab"][0] += 100.0
    v2, _ = values(b2, [0.0, 0.0], [0.0, 0.0], tm[:2], ["S0", "S9"])
    assert np.allclose(v2[0], v[0]) and not np.allclose(v2[1], v[1])
    # with S1 missing at this cell, the S0 row is S2's value weighted by S3 (3335 km away: tiny weight)
    w2, w3 = np.exp(-0.5 * (RE_KM * np.radians(6.0) / SIGMA_KM) ** 2), np.exp(-0.5 * (RE_KM * np.radians(30.0) / SIGMA_KM) ** 2)
    want = (w2 * bank["tab"][2, 6, 12] + w3 * bank["tab"][3, 6, 12]) / (w2 + w3)
    assert np.allclose(v[0], want, atol=1e-5), (v[0], want)
    # a point far from every bank station except its own -> zero fallback, counted
    far = dict(bank, lat=np.array([0.0, 80.0, 80.0, 80.0, 80.0]), lon=np.zeros(n))
    _, nz = values(far, [0.0], [0.0], tm[:1], ["S0"])
    assert nz == 1
    print("add_i8b_loo_clim selftest ok")


def overlay(src, dst, bankf):
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten")
    from tempest.geo import global_store as gs
    bank = dict(np.load(bankf))
    assert int(bank["last_year"]) <= 2020 and float(bank["sigma_km"]) == SIGMA_KM
    z = np.load(src, allow_pickle=False)
    names = [str(x) for x in z["cond_names"]]
    assert not set(NAMES) & set(names), f"i8b columns already in {src}"
    cond = z["cond"]
    base = str(z["base_npz"]) if "base_npz" in z.files else src
    zb = np.load(base, allow_pickle=False)
    t = pd.DatetimeIndex(pd.to_datetime(zb["row_time"]))
    assert len(t) == len(cond), "base row count differs from overlay"
    # rows carry DEV 2022-23 too (train.py drops them via --max-year); the bank itself is <= 2020
    assert t.max() < pd.Timestamp("2024-01-01"), "rows must be <= 2023 (2024+ locked)"
    p = gs.points()
    rp = zb["row_point"]
    sid = np.array([str(s) for s in p["igra"]])[rp]
    v, nz = values(bank, np.asarray(p["lat"], float)[rp], np.asarray(p["lon"], float)[rp], t.to_numpy(), sid)
    assert np.isfinite(v).all()
    out = {k: z[k] for k in z.files}
    out["cond"] = np.concatenate([cond, v], 1).astype(cond.dtype)
    out["cond_names"] = np.array(names + NAMES)
    np.savez(dst, **out)
    print(f"wrote {dst}: {len(v)} rows, zero-fallback rows {nz}; "
          + ", ".join(f"{n} {v[:, i].mean():+.2f}/{v[:, i].std():.2f}" for i, n in enumerate(NAMES)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", nargs="?", choices=["bank", "overlay"])
    ap.add_argument("src", nargs="?")
    ap.add_argument("dst", nargs="?")
    ap.add_argument("--out", default=BANK)
    ap.add_argument("--bank", default=BANK)
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    selftest()
    if a.test or a.cmd is None:
        return
    if a.cmd == "bank":
        build_bank(a.out)
    else:
        overlay(a.src, a.dst, a.bank)


if __name__ == "__main__":
    main()
