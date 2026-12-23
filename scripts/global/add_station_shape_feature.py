"""GX-CS1 (MASTER_PLAN 0iq): copy an overlay store (base_npz + cond + cond_names) and append 12 station-balloon anomaly-shape columns
ss_{u,v,T}_{sd,q10,q50,q90}: for the row's own IGRA station, same month, launch hour within +-2 h, the 1991-2020 soundings' 0-1 km mean
of u / v / T; columns = SD and the 10 / 50 / 90 % quantiles of that sample minus its mean (width, skew, tails; the mean itself is not fed).
Training rows use leave-own-year-out samples (a launch never sees its own year); bench cases (values() with loo=None) use the full bank.
Fallback when < 10 launches: same month all hours, then the station's whole bank, then 0. Never overwrites; no row may be 2022+.

    python scripts/global/add_station_shape_feature.py SRC_OVERLAY.npz DST.npz
"""
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
VARS = ("u", "v", "T")
STATS = ("sd", "q10", "q50", "q90")
NAMES = [f"ss_{v}_{s}" for v in VARS for s in STATS]
NMIN = 10


def shape(x):
    """(k,) sample -> [sd, q10, q50, q90] of x - mean(x)."""
    a = x - x.mean()
    return [a.std(ddof=1), *np.quantile(a, [0.1, 0.5, 0.9])]


def station_bank(sid, igra_dir=os.path.join(ROOT, "data", "igra_heights")):
    """-> times (S,), {v: (S,) 0-1 km mean} for 1991-2020 soundings with all three vars."""
    import earthgram_global as EG
    t, _, _, _, p = EG.load_station(os.path.join(igra_dir, sid + ".npz"))
    low = EG.heights() < 1000
    x = {v: np.nanmean(np.where(np.isfinite(p[v][:, low]), p[v][:, low], np.nan), 1) for v in VARS}
    k = (t.year <= 2020) & np.all([np.isfinite(x[v]) for v in VARS], 0)
    return t[k], {v: x[v][k] for v in VARS}


def values_for(tb, xb, times, loo):
    """one station: bank (tb, xb), query times (n,), loo True -> exclude each query's own year. -> (n, 12) float32."""
    out = np.zeros((len(times), len(NAMES)), np.float32)
    t = pd.DatetimeIndex(times)
    key = pd.DataFrame({"m": t.month, "h": t.hour, "y": t.year if loo else 0})
    for (mo, hr, yr), g in key.groupby(["m", "h", "y"]).groups.items():
        dh = np.abs(((tb.hour - hr) + 12) % 24 - 12)
        notyr = tb.year != yr if loo else np.ones(len(tb), bool)
        for sel in ((tb.month == mo) & (dh <= 2) & notyr, (tb.month == mo) & notyr, notyr):
            if sel.sum() >= NMIN:
                out[np.asarray(g)] = np.concatenate([shape(xb[v][sel]) for v in VARS]); break
    return out


def values(stations, times, loo):
    """(n,) station ids, (n,) times -> (n, 12); loo: leave-own-year-out (training rows only)."""
    stations, times = np.asarray(stations), np.asarray(times)
    out = np.zeros((len(stations), len(NAMES)), np.float32)
    for s in np.unique(stations):
        k = np.flatnonzero(stations == s)
        if not os.path.exists(os.path.join(ROOT, "data", "igra_heights", s + ".npz")):
            continue
        tb, xb = station_bank(s)
        out[k] = values_for(tb, xb, times[k], loo)
    return out


def selfcheck():
    r = np.random.default_rng(0)
    tb = pd.DatetimeIndex(pd.date_range("1991-01-01", "2020-12-31 12:00", freq="12h"))
    xb = {v: r.gamma(2.0, 2.0, len(tb)) for v in VARS}               # skewed: q50 below the mean
    q = pd.DatetimeIndex(["2021-01-15 00:00", "2005-07-01 12:00", "2005-07-01 11:00"])
    a, b = values_for(tb, xb, q, True), values_for(tb, xb, q, False)
    assert np.all(a[:, 0] > 0) and np.all(a[:, 2] < 0) and np.all(a[:, 1] < a[:, 2]) and np.all(a[:, 2] < a[:, 3])
    assert np.allclose(a[0], b[0])                                    # 2021 is outside the bank: loo changes nothing
    assert not np.allclose(a[1], b[1]) and np.allclose(a[1], a[2], atol=0.3)   # loo drops 2005; 11 h is within +-2 h of 12 h
    assert len(NAMES) == 12 and len(shape(np.arange(20.0))) == 4
    print("selfcheck ok")


def main(src, dst):
    selfcheck()
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten")
    from tempest.geo import global_store as gs
    z = np.load(src, allow_pickle=False)
    names = [str(x) for x in z["cond_names"]]
    assert not set(NAMES) & set(names), f"ss columns already in {src}"
    cond = z["cond"]
    base = str(z["base_npz"]) if "base_npz" in z.files else src
    zb = np.load(base, allow_pickle=False)
    t = pd.DatetimeIndex(pd.to_datetime(zb["row_time"]))
    assert len(t) == len(cond), "base row count differs from overlay"
    assert t.max() < pd.Timestamp("2022-01-01"), "training rows must be <= 2021 (fit lock)"
    sid = np.array([str(s) for s in gs.points()["igra"]])[zb["row_point"]]
    assert all(sid), "a training row has no IGRA station"
    v = values(sid, t.to_numpy(), loo=True)
    full = values(sid[::50], t.to_numpy()[::50], loo=False)          # check: loo vs full bank differ only by one year's launches
    d = np.abs(v[::50] - full).mean(0) / np.maximum(np.abs(full).mean(0), 1e-6)
    print("loo vs full-bank mean rel. diff per column: " + " ".join(f"{n} {x:.3f}" for n, x in zip(NAMES, d)))
    assert np.all(d < 0.25), "leave-year-out stats far from the full bank"
    assert np.isfinite(v).all()
    out = {k: z[k] for k in z.files}
    out["cond"] = np.concatenate([cond, v], 1).astype(cond.dtype)
    out["cond_names"] = np.array(names + NAMES)
    np.savez(dst, **out)
    print(f"wrote {dst}: {len(v)} rows, zero (no bank) rows {(v == 0).all(1).sum()}; " + ", ".join(f"{n} {v[:, i].mean():+.2f}/{v[:, i].std():.2f}" for i, n in enumerate(NAMES)))


if __name__ == "__main__":
    main(*sys.argv[1:3])
