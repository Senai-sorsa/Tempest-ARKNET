"""w2.4: training file of step 2.3 + BARRA2 rows (ground_swap kind 4: own wind at 10, 50, 100 m; data only, years <= 2018).

    PY scripts/wave12/build_meso_rows.py --out data/train/rebuild_g4v3_1M_sonde_sfc_meso_v1_tle2018.npz

Row = BARRA2 point x hour of the ERA5 store (one a day). u, v at 10-100 m = BARRA2; T and RH = ERA5 of the nearest store point moved to the
point's elevation, T + one bank departure of its zone x month (the trainer adds none here: depart_skip is True, the wind is not ERA5).
u, v above 100 m = ERA5, never scored (kind 4). Points within 60 km of a judge, inside a locked area, over 100 km from a store point or
over 300 m off its elevation are left out. CONUS404 is not used: it has only 10 m wind and 22 usable points x 24 hours.
Exits 2 and writes nothing when a check fails. Never overwrites.
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import build_airport_rows as AR  # noqa: E402
from check_lso_buffer import assert_lso_clean, filter_lso_clean, haversine_km  # noqa: E402
from tempest.generator.train import depart_key  # noqa: E402
from tempest.geo import global_store as gs, koppen  # noqa: E402
from tempest.geo.holdout import locked_mask  # noqa: E402
from tempest.geo.statics import statics  # noqa: E402

SRC = "data/external_zero_auth/barra2_columns"
MONTHS = ("2018-01", "2018-04", "2018-07", "2018-10")
LEV = (("uas", "vas"), ("ua50m", "va50m"), ("ua100m", "va100m"))     # 10, 50, 100 m


def barra(name, month):
    z = np.load(f"{SRC}/{name}_{month.replace('-', '')}.npz", allow_pickle=True)
    t = np.datetime64("1950-01-01T00") + np.round(z["time"] * 24).astype("timedelta64[h]")
    assert "days since 1950-01-01" in str(z["time_units"]) and (t.astype("datetime64[M]") == np.datetime64(month)).all(), (name, month)
    return z["z"], t, z["grid_latlon"].astype(float)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", default="data/train/rebuild_g4v3_1M_sonde_sfc_v1_tle2018.npz")
    ap.add_argument("--bank", default="data/train/depart_bank_le2018_siteT10.npz")
    ap.add_argument("--smoke", action="store_true", help="all checks, nothing written")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists: never overwritten")
    rng = np.random.default_rng(a.seed)
    ll = barra("uas", MONTHS[0])[2]
    lat, lon = ll[:, 0], (ll[:, 1] + 180) % 360 - 180
    J = np.load("data/kit/track5a/judge_anchors_189.npz", allow_pickle=True)
    b5 = pd.read_csv("data/kit/rebuild/b5_cases.csv").drop_duplicates("station")
    jlat, jlon = np.r_[J["lat"], b5.lat], np.r_[J["lon"], b5.lon]
    p = gs.points()
    d = haversine_km(lat, lon, p["lat"], p["lon"]); pt = d.argmin(1)
    oro = statics(lat, lon)["oro_m"].astype(float)
    dz = oro - statics(p["lat"][pt], p["lon"][pt])["oro_m"].astype(float)
    cuts = {"judge within 60 km": ~filter_lso_clean(lat, lon, jlat, jlon, 60.0), "locked": locked_mask(lat, lon),
            "store point > 100 km": d.min(1) > 100, "elevation > 300 m off": np.abs(dz) > 300}
    q = np.flatnonzero(~np.any(list(cuts.values()), 0))
    print("points left out: " + ", ".join(f"{k} {int(v.sum())}" for k, v in cuts.items()) + f"; kept {len(q)} of {len(lat)}", flush=True)
    assert_lso_clean(lat[q], lon[q], jlat, jlon, 60.0)

    S, T_, W = [], [], []
    for m in MONTHS:
        hours = gs.month(m)["valid_time"].astype("datetime64[h]")
        w = []
        for name in (n for pair in LEV for n in pair):
            z, t, g = barra(name, m)
            assert np.allclose(g, ll), "another point order"
            i = np.searchsorted(t, hours); assert (t[i] == hours).all()
            w.append(z[np.ix_(q, i)])                                        # (point, hour)
        w = np.stack(w, -1).reshape(len(q), len(hours), 3, 2)
        S.append(np.repeat(q, len(hours))); T_.append(np.tile(hours, len(q))); W.append(w.reshape(-1, 3, 2))
    s, time, W = np.concatenate(S), np.concatenate(T_), np.concatenate(W).astype(float)
    ok = np.isfinite(W).all((1, 2)); s, time, W = s[ok], time[ok], W[ok]
    assert time.max() < np.datetime64("2019-01-01")

    def era(pts, tt, off):                                                   # ERA5 rows by the same function as every other row
        mon, tgt, top = tt.astype("datetime64[M]").astype(str), np.empty((len(pts), 4 * AR.NH + 3), np.float32), np.empty((len(pts), 4), np.int8)
        for x in np.unique(mon):
            r = np.flatnonzero(mon == x)
            tgt[r], top[r] = AR.month_targets((x, pts[r], tt[r], off[r], None, None, None, None))
        return tgt, top

    A_t, A_top = era(pt[s], time, dz[s])
    L = AR.levels(A_t); E = L[:, [AR.IU, AR.IV], :3].transpose(0, 2, 1).copy()
    L[:, [AR.IU, AR.IV], :3] = W.transpose(0, 2, 1)
    with np.load(a.bank) as B:
        dT, bkey = B["depart"][:, AR.IT], depart_key(B["lat"], (B["month"] - 1) * 30.44 + 15)
    key = depart_key(lat[s], pd.DatetimeIndex(time.astype("datetime64[ns]")).dayofyear.to_numpy())
    for c in np.unique(key):
        r, b = np.flatnonzero(key == c), np.flatnonzero(bkey == c)
        assert len(b), f"no bank row in cell {c}"
        L[r, AR.IT] += dT[rng.choice(b, len(r))]
    A_t[:, :4 * AR.NH] = np.diff(L, axis=-1, prepend=0.0).reshape(len(L), -1)

    base = np.load(a.base)
    names = [str(x) for x in base["cond_names"]]; assert str(base["rh_target"]) == "dpd" and base["year"].max() <= 2018
    A_c = AR.conditions(names, lat[s], lon[s], time)
    # self-check: ERA5 rows of the file rebuilt by the same functions
    n0 = len(base["year"])
    clean = np.flatnonzero((base["airport_station"] < 0) & ~base["is_balloon"] & ~base["depart_skip"] & np.isin(base["row_time"].astype("datetime64[M]").astype(str), MONTHS))
    k = np.sort(rng.choice(clean, 300, replace=False)); bp, bt = base["row_point"][k], base["row_time"][k].astype("datetime64[h]")
    dc = np.abs(AR.conditions(names, p["lat"][bp], p["lon"][bp], bt) - base["cond"][k]).max()
    de = np.abs(era(bp, bt, np.zeros(len(k)))[0] - base["target"][k]).max()
    sp, es, a_ = np.hypot(W[..., 0], W[..., 1]), np.hypot(E[..., 0], E[..., 1]), AR.levels(A_t)
    corr = [np.corrcoef(np.r_[W[:, i, 0], W[:, i, 1]], np.r_[E[:, i, 0], E[:, i, 1]])[0, 1] for i in range(3)]
    print(f"{len(s):,} rows ({len(s) / n0:.2%} of the base), {len(np.unique(s))} points; self-check 300 base rows |cond| {dc:.1e} |target| {de:.1e} (<= 1e-3)")
    print("wind speed 10 / 50 / 100 m, BARRA2 " + " ".join(f"{x:.2f}" for x in sp.mean(0)) + " | ERA5 " + " ".join(f"{x:.2f}" for x in es.mean(0)) +
          " | vector r " + " ".join(f"{x:.2f}" for x in corr) + " (>= .7)")
    print("10 m > 8 m/s share, BARRA2 / ERA5: %.4f / %.4f" % ((sp[:, 0] > 8).mean(), (es[:, 0] > 8).mean()))
    err = np.abs(a_[:, [AR.IU, AR.IV], :3] - W.transpose(0, 2, 1)).max()
    good = dc <= 1e-3 and de <= 1e-3 and min(corr) >= .7 and err < 1e-3 and np.isfinite(A_c).all() and np.isfinite(A_t).all()
    print("checks:", "PASS" if good else "FAIL", flush=True)
    if not good:
        return 2
    if a.smoke:
        return 0
    n = len(s); kop = koppen.lookup(dict(np.load(f"{AR.G4}/koppen.npz")), lat, lon)[s]
    add = dict(cond=A_c, target=A_t, year=np.full(n, 2018), fill_top_idx=A_top, row_point=pt[s], row_time=time, row_group=kop, ground_swap=np.full(n, 4),
               ground_swap_censored=np.full(n, 4), depart_skip=np.ones(n, bool), airport_station=np.full(n, -1), is_balloon=np.zeros(n, bool), deadband_censored=np.zeros(n, bool))
    left = [f for f in base.files if base[f].ndim and len(base[f]) == n0 and f not in add]
    assert not left, f"row arrays without a value for the new rows: {left}"
    out = {f: np.concatenate([base[f], add[f].astype(base[f].dtype)]) if f in add else base[f] for f in base.files}
    out["correction"] = np.array(str(base["correction"]) + "; + BARRA2 rows, kind 4, see build_meso_rows.py")
    with open(a.out, "xb") as fh:
        np.savez(fh, **out)
    print(f"wrote {a.out}: {n0 + n:,} rows, {n:,} BARRA2")
    return 0


if __name__ == "__main__":
    sys.exit(main())
