"""mr.44: base training file + airport rows (10 m wind = the surface report) + the ground_swap array (data only).

    PY scripts/global/build_airport_rows.py --out data/train/rebuild_g4v3_1M_airport_tle2018.npz

ERA5 holds too little of the 10 m wind's day cycle, so the ERA5 rows may not teach it where airports can (record 0x83, 0x86).
ground_swap (int8, read by tempest.generator.train, ground_swap_array): the loss sees the row's own target instead of the member at
    0  nothing (every level scored)
    1  u, v at 10 m               land rows whose place lies inside the airports' own range (RANGE_COLS)
    2  u, v, T, RH from 100 m up  airport rows: only 10 and 50 m and the surface columns are scored
Airport row: conditions at the station's own position, as the serving code builds them; ERA5 profile of the pair's store point,
temperature and pressure moved to the station's model elevation (6.5 K/km); 10 m wind = report; 50 m wind and 10-50 m T = ERA5 +
the departure of a bank balloon with nearly the same 10 m departure (30-degree zone x month, one of the 8 nearest). depart_skip is
True there: the departure is already inside. Fit stations only, years <= 2018. Rebuilt base rows must equal the base file.
Prints the checks of plan row mr.44 (1-3) and exits 2 when one fails. Never overwrites.
"""
import argparse
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
from tempest.generator.train import depart_key  # noqa: E402
from tempest.profiles.to_heights import HEIGHTS, PROFILE  # noqa: E402

G4 = "data/pack_home/x/results_G4_v3_generator_global_v3_20261130/models/global"
ZTROP = "data/kit/v3/q7/tropo_clim_le2018.npz"      # the table behind ztrop_clim in the tle2018 base (v3_mr16_tables.py --step swap)
NH = len(HEIGHTS)
IU, IV, IT = (PROFILE.index(k) for k in ("u", "v", "T"))
RANGE_COLS = ("elev_grid", "sdor", "slor", "lat", "clim_t2m", "tf_sd8")
LAPSE = 0.0065


def solar_bin(time, lon):
    """hour of the UTC time + longitude -> 3-hour solar bin 0..7"""
    h = (np.asarray(time).astype("datetime64[h]").astype(np.int64) % 24 + np.asarray(lon, float) / 15) % 24
    return np.minimum(h // 3, 7).astype(int)


def pick_rows(station, sbin, per_bin, rng):
    """up to per_bin random rows of every (station, solar bin), sorted"""
    r = rng.permutation(len(station))
    key = (station.astype(np.int64) * 8 + sbin)[r]
    o = np.argsort(key, kind="stable"); k = key[o]
    first = np.r_[True, k[1:] != k[:-1]]
    rank = np.arange(len(k)) - np.maximum.accumulate(np.where(first, np.arange(len(k)), 0))
    return np.sort(r[o[rank < per_bin]])


def match_bank(d10, key, bank10, bank_key, rng, k=8):
    """(n, 2) 10 m wind departures -> bank rows: one of the k nearest in the same key; also the distance"""
    from scipy.spatial import cKDTree
    out, dist = np.full(len(d10), -1), np.full(len(d10), np.nan)
    for c in np.unique(key):
        a, b = np.flatnonzero(key == c), np.flatnonzero(bank_key == c)
        if not len(b):
            continue
        kk = min(k, len(b))
        d, j = cKDTree(bank10[b]).query(d10[a], k=kk)
        d, j = d.reshape(len(a), kk), j.reshape(len(a), kk)
        p = rng.integers(0, kk, len(a))
        out[a], dist[a] = b[j[np.arange(len(a)), p]], d[np.arange(len(a)), p]
    return out, dist


def levels(target):
    """raw targets -> (n, 4, NH) levels (RH as dew point depression)"""
    return target[:, :4 * NH].reshape(len(target), 4, NH).cumsum(-1, dtype=np.float64)


def month_targets(a):
    """store month, points, hours, dz (row elevation - point elevation), corrections -> training targets and fill tops"""
    name, pt, time, dz, u10, v10, d50, dT = a
    from tempest.generator.build_global import targets
    from tempest.geo import global_store as gs
    from tempest.geo.statics import statics
    p, m = gs.points(), gs.month(name)
    vt = m["valid_time"].astype("datetime64[h]")
    day = np.searchsorted(vt, time)
    assert (vt[day] == time).all(), f"{name}: not a store hour"
    up, inv = np.unique(pt, return_inverse=True)
    prof, rh2m = gs.profiles(m, p, up, oro_m=statics(p["lat"][up], p["lon"][up])["oro_m"])
    era = {k: np.array(v[day, inv]) for k, v in prof.items()}
    t2m, sp = np.array(m["t2m"][day, pt]), np.array(m["sp"][day, pt])
    sp = sp * (1 - LAPSE * dz / t2m) ** 5.2559
    t2m, era["T"] = t2m - LAPSE * dz, era["T"] - (LAPSE * dz)[:, None]
    if u10 is not None:
        era["u"][:, 0], era["v"][:, 0] = u10, v10
        era["u"][:, 1] += d50[:, 0]; era["v"][:, 1] += d50[:, 1]
        era["T"][:, :2] += dT
    return targets(era, rh2m[day, inv].astype(np.float32), t2m.astype(np.float32), sp.astype(np.float32))


def all_targets(pt, time, dz, jobs, u10=None, v10=None, d50=None, dT=None):
    mon = time.astype("datetime64[M]").astype(str)
    sel = [np.flatnonzero(mon == x) for x in np.unique(mon)]
    cut = lambda x, s: None if x is None else x[s]  # noqa: E731
    args = [(mon[s[0]], pt[s], time[s], dz[s], cut(u10, s), cut(v10, s), cut(d50, s), cut(dT, s)) for s in sel]
    with ProcessPoolExecutor(jobs) as ex:
        R = list(ex.map(month_targets, args))
    tgt, top = np.empty((len(pt), 4 * NH + 3), np.float32), np.empty((len(pt), 4), np.int8)
    for s, (t, f) in zip(sel, R):
        tgt[s], top[s] = t, f
    return tgt, top


def conditions(names, lat, lon, time):
    """inputs at any place, columns as in the base file; elev_site = elev_grid = model orography there, as served"""
    import add_eesc_feature as EE
    import add_terrain_fine_feature as TF
    from tempest.generator import features as feat
    from tempest.generator.build_global import CLIM_INPUTS, SFC_INPUTS, STATICS, sfc_inputs, sp0_grid
    from tempest.geo import global_store as gs
    from tempest.geo.clim_global import inputs as clim_inputs
    from tempest.geo.statics import statics
    from tempest.geo.tropo_clim import lookup as ztrop_lookup, month_of
    from tempest.ingest import indices
    from tempest.ingest.vortex import TABLES, lookup
    core = list(feat.BASE_FEATURES) + STATICS + ["ztrop_clim"] + CLIM_INPUTS + SFC_INPUTS
    assert names[:len(core)] == core, "base file has another layout"
    feat.set_active(core)
    p = gs.points()
    tab, ctab, tbl = dict(np.load(ZTROP)), dict(np.load(f"{G4}/clim_2deg.npz")), indices.load("data/raw/indices")
    sp0 = sp0_grid(ctab, p["lat"], p["lon"], statics(p["lat"], p["lon"])["oro_m"])
    st, tt = statics(lat, lon), pd.DatetimeIndex(time.astype("datetime64[ns]"))
    oro = st["oro_m"]
    oni, qbo30, qbo50, wwv = indices.at(tbl, tt).T
    ex = {k: st[k] for k in STATICS}
    ang = 2 * np.pi * tt.dayofyear.to_numpy() / 365.25      # month from the season angle, as the base's column was made (calendar months differ at month edges)
    ex["ztrop_clim"] = ztrop_lookup(tab, lat, lon, month_of(np.stack([np.sin(ang), np.cos(ang)], 1).astype(np.float32), ["doy_sin", "doy_cos"]))
    ex.update(zip(CLIM_INPUTS, clim_inputs(ctab, lat, lon, tt.to_numpy()).T))
    ex.update(zip(SFC_INPUTS, sfc_inputs(ctab, lat, lon, tt.to_numpy(), oro, sp0).T))
    X = feat.features(lat, lon, oro, oro, tt.dayofyear.to_numpy(), (tt.hour.to_numpy() + lon / 15.0) % 24, tt.year.to_numpy(), oni, wwv, qbo30, qbo50,
                      **indices.feature_extras(feat.BASE_FEATURES, tbl, None, tt), **ex)
    more = dict(zip(TF.TF_NAMES, TF.values(lat, lon).T))
    more.update(zip(TF.TFD_NAMES, TF.dir_values(lat, lon, 8.0).T))
    more.update(zip(TF.TFD25_NAMES, TF.dir_values(lat, lon, 25).T))
    more["eesc"] = EE.values(time)
    for n in ("vf50", "ad"):
        more[n] = np.nan_to_num(lookup(n, np.asarray(lat, np.float32), time.astype("datetime64[h]"), TABLES[n]()), nan=0.0)
    return np.concatenate([X] + [np.asarray(more[n], float)[:, None] for n in names[len(core):]], 1).astype(np.float32)


def swap_of_base(cond, names, air):
    """base rows -> 1 where land and inside the airports' 1-99 % range of every RANGE_COLS column, else 0"""
    ok = cond[:, names.index("lsm")] >= .5
    land = ok.copy()
    for c in RANGE_COLS:
        j = names.index(c); lo, hi = np.quantile(air[:, j], [.01, .99])
        ok &= (cond[:, j] >= lo) & (cond[:, j] <= hi)
    return ok.astype(np.int8), land


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", default="data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25_tle2018.npz")
    ap.add_argument("--pairs", default="data/train/airport_pairs_fit_le2018.npz")
    ap.add_argument("--bank", default="data/train/depart_bank_le2018_siteT10.npz")
    ap.add_argument("--first-year", type=int, default=1991)
    ap.add_argument("--per-bin", type=int, default=90)
    ap.add_argument("--max-dz", type=float, default=300.0)
    ap.add_argument("--d50", choices=("value", "step"), default="value", help="50 m departure: the bank row's own, or the report's 10 m one + the bank row's 50-10 m step")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--limit", type=int, default=0, help="smoke: only this many stations, nothing written")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists: never overwritten")
    from tempest.geo import global_store as gs, koppen
    from tempest.geo.holdout import locked_mask
    from tempest.geo.statics import statics
    from v3_mr18_lowlevel_judge import etopo
    rng = np.random.default_rng(a.seed)
    z = dict(np.load(a.pairs))
    assert str(z["role"]) == "fit" and z["time"].max() < np.datetime64("2019-01-01"), "fit stations and years <= 2018 only"
    assert not locked_mask(z["st_lat"], z["st_lon"]).any(), "locked station"
    si, n_st = z["station"], len(z["ids"])
    g = pd.read_csv("data/raw/ghcnh/stations.csv", dtype={"id": str}).set_index("id").loc[z["ids"]]
    assert (g.role == "fit").all()
    slat, slon, elev = z["st_lat"].astype(float), z["st_lon"].astype(float), g.elev.to_numpy(float).copy()
    no_z = elev < -430
    elev[no_z] = etopo(slat[no_z], slon[no_z])
    oro = statics(slat, slon)["oro_m"].astype(float)
    p = gs.points(); poro = statics(p["lat"], p["lon"])["oro_m"].astype(float)
    dz_pt = oro - poro[z["st_point"]]
    nw = np.bincount(si, np.isfinite(z["w"]), n_st)
    calm = np.bincount(si, z["w"] == 0, n_st) / np.maximum(nw, 1)
    cuts = {"model - true elevation": np.abs(oro - elev) > a.max_dz, "model - store point elevation": np.abs(dz_pt) > a.max_dz, "over half calm": calm > .5, "no wind": nw < 100}
    good = ~np.any(list(cuts.values()), 0)
    print("stations dropped: " + ", ".join(f"{k} {int(v.sum())}" for k, v in cuts.items()) + f"; kept {good.sum()} of {n_st}", flush=True)
    if a.limit:
        good &= np.isin(np.arange(n_st), rng.choice(np.flatnonzero(good), a.limit, replace=False))
    w, wd = z["w"].astype(float), np.radians(z["wdir"].astype(float))
    use = np.flatnonzero(good[si] & ((w == 0) | (np.isfinite(w) & np.isfinite(wd))) & np.isfinite(z["era_u"]).all(1) & np.isfinite(z["era_T"]).all(1))
    use = use[pick_rows(si[use], solar_bin(z["time"][use], slon[si[use]]), a.per_bin, rng)]
    s, time, w, wd = si[use], z["time"][use].astype("datetime64[h]"), w[use], np.where(w[use] == 0, 0.0, wd[use])
    lat, lon = slat[s], slon[s]
    u10, v10 = -w * np.sin(wd), -w * np.cos(wd)
    d10 = np.stack([u10 - z["era_u"][use, 0], v10 - z["era_v"][use, 0]], 1)
    B = np.load(a.bank); D = B["depart"]
    b10, b50 = (np.stack([D[:, IU, i], D[:, IV, i]], 1).astype(float) for i in (0, 1))
    doy = pd.DatetimeIndex(time.astype("datetime64[ns]")).dayofyear.to_numpy()
    j, dist = match_bank(d10, depart_key(lat, doy), b10, depart_key(B["lat"], (B["month"] - 1) * 30.44 + 15), rng)
    if (j < 0).any():
        print(f"{(j < 0).sum()} rows without a bank cell dropped")
        q = j >= 0; use, s, time, w, lat, lon, u10, v10, d10, j, dist = (x[q] for x in (use, s, time, w, lat, lon, u10, v10, d10, j, dist))
    print(f"{len(s):,} airport rows, {np.median(np.bincount(s)[np.unique(s)]):.0f} per station; bank match distance median {np.median(dist):.2f}, 99 % {np.quantile(dist, .99):.2f} m/s", flush=True)
    d50 = b50[j] if a.d50 == "value" else d10 + b50[j] - b10[j]      # step: no jump at 50 m where the match is far
    A_t, A_top = all_targets(z["st_point"][s], time, dz_pt[s], a.jobs, u10, v10, d50, D[j, IT, :2].astype(float))

    from tempest.generator.train import _load
    full = _load(a.base)                                   # follows an overlay to its root file; later years stay out of the new file
    yr = np.asarray(full["year"]); keep = np.flatnonzero((yr >= a.first_year) & (yr <= 2018)); n_all = len(yr)
    base = {k: (np.asarray(v[keep]) if np.ndim(v) and len(v) == n_all else np.asarray(v)) for k, v in full.items()}
    assert str(base["rh_target"]) == "dpd" and not len(base["held_igra"])
    print(f"base rows {a.first_year}-2018: {len(keep):,} of {n_all:,}", flush=True)
    names = [str(x) for x in base["cond_names"]]
    A_c = conditions(names, lat, lon, time)
    # self-check: base rows rebuilt by the same two functions
    mon = base["row_time"].astype("datetime64[M]").astype(str)
    pick = np.sort(rng.choice(np.flatnonzero(np.isin(mon, ["2006-01", "2012-07", "2018-10"])), 600, replace=False))
    bp, bt = base["row_point"][pick], base["row_time"][pick].astype("datetime64[h]")
    c2 = conditions(names, p["lat"][bp], p["lon"][bp], bt)
    t2, top2 = all_targets(bp, bt, np.zeros(len(pick)), a.jobs)
    dc, dt = np.abs(c2 - base["cond"][pick]).max(0), np.abs(t2 - base["target"][pick]).max()
    print(f"self-check, 600 base rows: max |cond diff| {dc.max():.1e} ({names[int(dc.argmax())]}), |target diff| {dt:.1e}, tops equal {(top2 == base['fill_top_idx'][pick]).all()}", flush=True)
    if not (dc.max() <= 1e-3 and dt <= 1e-3 and (top2 == base["fill_top_idx"][pick]).all()):
        raise SystemExit("self-check failed: nothing written")
    ok = np.isfinite(A_c).all(1) & np.isfinite(A_t).all(1)
    print(f"{(~ok).sum()} airport rows with missing values dropped")
    A_c, A_t, A_top, use, s, time, w = (x[ok] for x in (A_c, A_t, A_top, use, s, time, w))
    sw, land = swap_of_base(base["cond"], names, A_c)
    print(f"base land rows that lose their 10 m wind target: {sw.sum() / land.sum():.1%} of {land.sum():,}; sea rows {(sw[~land] > 0).sum()}")

    # checks 1-3, on what the file will hold
    L = levels(A_t); sp = np.hypot(L[:, IU, :2], L[:, IV, :2]); E = np.hypot(z["era_u"][use, :2], z["era_v"][use, :2]); b = solar_bin(time, slon[s])
    c1 = max(abs(sp[b == i, 0].mean() - w[b == i].mean()) for i in range(8))
    step = np.stack([L[:, i, 1] - L[:, i, 0] - (z[k][use, 1] - z[k][use, 0]) for i, k in ((IU, "era_u"), (IV, "era_v"))], 1)
    rms, brms = np.sqrt((step ** 2).mean(0)), np.sqrt(((b50 - b10) ** 2).mean(0))
    c3 = {n: ((sp[q, 1] - sp[q, 0]).mean(), (E[q, 1] - E[q, 0]).mean()) for n, q in (("day", np.isin(b, [3, 4])), ("night", np.isin(b, [7, 0])))}
    print(f"check 1, 10 m speed by solar bin, file - report: max {c1:.3f} m/s (<= .02)")
    print(f"check 2, 50-10 m departure step rms u {rms[0]:.2f} v {rms[1]:.2f} m/s (<= 1.2; bank {brms[0]:.2f}, {brms[1]:.2f})")
    print("check 3, 50-10 m speed difference, file | ERA5 (within .15): " + ", ".join(f"{k} {x:.2f} | {y:.2f}" for k, (x, y) in c3.items()))
    good = c1 <= .02 and rms.max() <= 1.2 and all(abs(x - y) <= .15 for x, y in c3.values())
    print("checks 1-3:", "PASS" if good else "FAIL", flush=True)
    if a.limit:
        return 0
    kop = koppen.lookup(dict(np.load(f"{G4}/koppen.npz")), slat, slon).astype(np.int16)[s]
    print("airport rows per group", np.bincount(kop, minlength=5), "of", np.bincount(base["row_group"], minlength=5))
    n0 = len(base["cond"])
    add = dict(cond=A_c, target=A_t, year=(time.astype("datetime64[Y]").astype(int) + 1970).astype(np.int16), fill_top_idx=A_top, row_point=z["st_point"][s].astype(np.int32),
               row_time=time, row_group=kop)
    out = {}
    for k, v in add.items():
        x = base.pop(k); out[k] = np.concatenate([x, v.astype(x.dtype)])
    air = np.r_[np.zeros(n0, bool), np.ones(len(s), bool)]
    assert all(len(v) == len(air) for v in out.values())
    with open(a.out, "wb") as fh:
        np.savez(fh, **out, **{k: v for k, v in base.items() if k != "correction"}, ground_swap=np.r_[sw, np.full(len(s), 2, np.int8)], depart_skip=air,
                 airport_station=np.r_[np.full(n0, -1, np.int16), s.astype(np.int16)], airport_ids=z["ids"], checks_ok=np.array(good),
                 correction=np.array("mr.44: base rows + airport rows (10 m wind = surface report), see build_airport_rows.py"))
    print(f"wrote {a.out}: {len(air):,} rows, {len(s):,} airport")
    return 0 if good else 2


if __name__ == "__main__":
    sys.exit(main())
