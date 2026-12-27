"""mr.44: surface report x ERA5 store pairs at the same hour (data only, no training and no score).

    PY scripts/global/airport_pairs.py --role fit   --first-year 2006 --last-year 2018 --out data/train/airport_pairs_fit_le2018.npz
    PY scripts/global/airport_pairs.py --role judge --first-year 2019 --last-year 2021 --out data/kit/v3/mr44/pairs_judge_1921.npz

The store holds one hour per day for all its points, and that hour moves through the clock, so a station with hourly reports gives
every hour of the day. Pair = the report nearest the store hour (within 30 min) x the nearest LAND store point within --max-km.
Stations with role "judge" are never written by --role fit, so no training file can hold them. All stations and points lie
outside the locked places (checked again here). GHCNh is CC0.
Arrays: station (index into ids), point, km, time, w (m/s), wdir (deg, NaN = calm or variable), tc, td (C), era_u, era_v, era_T
(n, len(H)) at the grid heights up to 200 m, era_t2m (K). Never overwrites.
"""
import argparse
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT]
from tempest.profiles.to_heights import HEIGHTS  # noqa: E402

GH = os.path.join(ROOT, "data/raw/ghcnh")
OKQ = "('0','1','4','5')"   # same as the mr.18 judge (tested)
H = np.asarray(HEIGHTS)[np.asarray(HEIGHTS) <= 200]
COLS = ("w", "wdir", "tc", "td")


def nearest_land(lat, lon, plat, plon, lsm):
    """station -> (index of the nearest store point with land share >= .5, km)"""
    r = np.pi / 180
    k = np.full(len(lat), -1); km = np.full(len(lat), np.inf)
    for i, (a, b) in enumerate(zip(lat, lon)):
        h = np.sin((plat - a) * r / 2) ** 2 + np.cos(plat * r) * np.cos(a * r) * np.sin((plon - b) * r / 2) ** 2
        d = np.where(lsm >= .5, 12742 * np.arcsin(np.sqrt(np.clip(h, 0, 1))), np.inf)
        k[i], km[i] = d.argmin(), d.min()
    return k, km


def match(t_rep, t_store, tol_min=30):
    """report times (sorted, ns) and store hours -> index of the nearest report, -1 when none lies within tol_min"""
    t_rep, t_store = (np.asarray(x).astype("datetime64[s]").astype(np.int64) for x in (t_rep, t_store))
    if not len(t_rep):
        return np.full(len(t_store), -1)
    j = np.searchsorted(t_rep, t_store).clip(1, len(t_rep) - 1) if len(t_rep) > 1 else np.zeros(len(t_store), int)
    if len(t_rep) > 1:
        j = np.where(np.abs(t_rep[j - 1] - t_store) <= np.abs(t_rep[j] - t_store), j - 1, j)
    return np.where(np.abs(t_rep[j] - t_store) <= tol_min * 60, j, -1)


def station_pairs(a):
    """(station id, years, store hours) -> (positions in the store hours, values (n, 4))"""
    sid, years, hours = a
    import duckdb
    fs = [p for p in (f"{GH}/{y}/{sid}.parquet" for y in years) if os.path.exists(p)]
    if not fs:
        return np.zeros(0, int), np.zeros((0, 4), np.float32)
    ok = lambda c: f"({c}_Quality_Code is null or cast({c}_Quality_Code as varchar) in {OKQ})"  # noqa: E731
    con = duckdb.connect(); con.execute("set threads=1")
    d = con.execute(f"""select try_cast("DATE" as timestamp) t,
        case when {ok('wind_speed')} then try_cast(wind_speed as double) end w,
        case when {ok('wind_direction')} then try_cast(wind_direction as double) end wdir,
        case when {ok('temperature')} then try_cast(temperature as double) end tc,
        case when {ok('dew_point_temperature')} then try_cast(dew_point_temperature as double) end td
        from read_parquet(?, union_by_name=true)""", [fs]).df()
    d = d[d.t.notna() & (d.w.notna() | d.tc.notna())].drop_duplicates("t").sort_values("t")
    v = d[list(COLS)].to_numpy(float, copy=True)
    v[~((v[:, 0] >= 0) & (v[:, 0] < 60)), :2] = np.nan
    v[~((v[:, 1] > 0) & (v[:, 1] <= 360)), 1] = np.nan
    for c in (2, 3):
        v[~((v[:, c] > -90) & (v[:, c] < 60)), c] = np.nan
    j = match(d.t.to_numpy(), hours)
    k = np.flatnonzero(j >= 0)
    return k, v[j[k]].astype(np.float32)


def era_month(a):
    """store month, points -> (u, v, T at H, t2m) per (day, point)"""
    name, pts_idx, oro = a
    from tempest.geo import global_store as gs
    p = gs.points()
    m = gs.month(name)
    prof, _ = gs.profiles(m, p, pts_idx, oro_m=oro)
    return name, m["valid_time"].astype("datetime64[h]"), [np.asarray(prof[k][..., :len(H)], np.float32) for k in ("u", "v", "T")], np.asarray(m["t2m"][:, pts_idx], np.float32)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--role", choices=("fit", "judge"), required=True)
    ap.add_argument("--first-year", type=int, required=True)
    ap.add_argument("--last-year", type=int, required=True)
    ap.add_argument("--max-km", type=float, default=120.0)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0, help="smoke: only this many stations")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.last_year > 2021:
        raise SystemExit("no report or store year after 2021 here")
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists")
    from tempest.geo import global_store as gs
    from tempest.geo.holdout import locked_mask
    from tempest.geo.statics import statics
    st = pd.read_csv(os.path.join(GH, "stations.csv"))
    st = st[st.role == a.role].reset_index(drop=True)
    assert not locked_mask(st.lat.to_numpy(), st.lon.to_numpy()).any(), "locked station"
    p = gs.points(); s = statics(p["lat"], p["lon"])
    k, km = nearest_land(st.lat.to_numpy(), st.lon.to_numpy(), p["lat"], p["lon"], s["lsm"])
    st = st.assign(point=k, km=km)[km <= a.max_km].reset_index(drop=True)
    if a.limit:
        st = st.iloc[:a.limit].reset_index(drop=True)
    up, inv = np.unique(st.point, return_inverse=True)
    years = range(a.first_year, a.last_year + 1)
    names = gs.months(a.first_year, a.last_year)
    print(f"{len(st)} {a.role} stations on {len(up)} land points, {len(names)} months", flush=True)
    with ProcessPoolExecutor(a.jobs) as ex:
        E = list(ex.map(era_month, [(n, up, s["oro_m"][up]) for n in names]))
        hours = np.concatenate([e[1] for e in E])
        assert (np.diff(hours).astype(int) > 0).all(), "store hours out of order"
        era = [np.concatenate([e[2][i] for e in E]) for i in range(3)]
        t2m = np.concatenate([e[3] for e in E])
        print(f"ERA5 read: {len(hours)} hours", flush=True)
        R = list(ex.map(station_pairs, [(i, years, hours) for i in st.id], chunksize=4))
    si = np.concatenate([np.full(len(r[0]), i) for i, r in enumerate(R)]).astype(np.int32)
    ti = np.concatenate([r[0] for r in R]); v = np.concatenate([r[1] for r in R]); q = inv[si]
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    np.savez_compressed(a.out, ids=st.id.to_numpy(str), st_lat=st.lat.to_numpy(np.float32), st_lon=st.lon.to_numpy(np.float32), st_km=st.km.to_numpy(np.float32),
                        st_point=st.point.to_numpy(np.int32), station=si, time=hours[ti], **{c: v[:, i] for i, c in enumerate(COLS)},
                        era_u=era[0][ti, q], era_v=era[1][ti, q], era_T=era[2][ti, q], era_t2m=t2m[ti, q], heights=H, role=np.array(a.role))
    print(f"wrote {a.out}: {len(si):,} pairs, wind {np.isfinite(v[:, 0]).mean():.1%}, stations with pairs {len(np.unique(si))}")


if __name__ == "__main__":
    main()
