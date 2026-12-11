"""RA77r: pair DEV bench launches with a real 10 m observation (ASOS / METAR wind + temperature, data/raw/asos_global, on disk)
-> data/kit/rebuild/ra77_asos_pad_<year>.csv (case, u, v, T in m/s and K, NaN where missing, dist_km, dt_min). Read-only on the raw data.
Pairing: nearest ASOS station within --max-km of the balloon site, report closest in time within --max-min of the nominal launch.
    python scripts/global/ra77_asos_pairs.py [--year 2022]    (no 2024-26: DEV / selection years only)
"""
import argparse, os, sys
import numpy as np
import pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import rebuild_bench as RB

ASOS = os.path.join(ROOT, "data", "raw", "asos_global")
KT = 0.514444


def wind_uv(sknt, drct):
    """speed (kt) and direction the wind blows FROM (deg) -> u, v (m/s)."""
    s, d = np.asarray(sknt, float) * KT, np.radians(np.asarray(drct, float))
    return -s * np.sin(d), -s * np.cos(d)


def km(lat1, lon1, lat2, lon2):
    p1, p2, dl = np.radians(lat1), np.radians(lat2), np.radians(lon2 - lon1)
    return 6371.0 * np.arccos(np.clip(np.sin(p1) * np.sin(p2) + np.cos(p1) * np.cos(p2) * np.cos(dl), -1, 1))


def _check():
    u, v = wind_uv([10.0, 10.0, 0.0], [270.0, 0.0, 0.0])   # west wind blows toward +x; north wind toward -y; calm
    assert np.allclose([u[0], v[0]], [10 * KT, 0], atol=1e-9) and np.allclose([u[1], v[1]], [0, -10 * KT], atol=1e-9) and u[2] == 0 == v[2]
    assert abs(km(0, 0, 0, 1) - 111.19) < 0.1


def main(a):
    assert a.year in (2021, 2022, 2023), "DEV / selection years only"
    dst = os.path.join(ROOT, "data", "kit", "rebuild", f"ra77_asos_pad_{a.year}{a.suffix}.csv")
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten")
    c, _, _, _ = RB.load()
    c = c[pd.to_datetime(c.time_utc).dt.year == a.year]
    st = pd.concat([pd.read_csv(os.path.join(d, "stations.csv")).assign(dir=d) for d in [ASOS] + a.extra_dir])   # DP2: --extra-dir adds D25 METAR
    st = st[[os.path.exists(os.path.join(d, s, f"{a.year}.csv")) for s, d in zip(st.id, st.dir)]].drop_duplicates("id").reset_index(drop=True)
    rows, cache = [], {}
    for r in c.itertuples():
        d = km(r.lat, r.lon, st.lat.to_numpy(), st.lon.to_numpy())
        j = int(np.argmin(d))
        if d[j] > a.max_km:
            continue
        sid = st.id.iloc[j]
        if sid not in cache:
            o = pd.read_csv(os.path.join(st.dir.iloc[j], sid, f"{a.year}.csv"), na_values=["M", "VRB", "T"], low_memory=False)
            o["t"] = pd.to_datetime(o.valid)
            for k in ("sknt", "drct", "tmpf"):
                o[k] = pd.to_numeric(o[k], errors="coerce")
            cache[sid] = o.sort_values("t").reset_index(drop=True)
        o = cache[sid]
        dt = (o.t - pd.Timestamp(r.time_utc)).dt.total_seconds() / 60
        ok = dt.abs() <= a.max_min
        if not ok.any():
            continue
        k = dt[ok].abs().idxmin()
        u, v = wind_uv(o.sknt[k], o.drct[k] if o.sknt[k] > 0 else 0.0)   # calm reports carry drct 0 or missing
        T = (o.tmpf[k] - 32) / 1.8 + 273.15
        rows.append(dict(case=r.case, u=float(u), v=float(v), T=float(T), asos=sid, dist_km=round(float(d[j]), 1), dt_min=float(dt[k])))
    out = pd.DataFrame(rows)
    out.to_csv(dst, index=False)
    print(f"{len(out)} of {len(c)} {a.year} cases paired (<= {a.max_km} km, <= {a.max_min} min); u/v finite {np.isfinite(out.u).mean():.2f}, "
          f"T finite {np.isfinite(out['T']).mean():.2f}; stations {out.asos.nunique()}; median dist {out.dist_km.median():.1f} km -> {dst}")


if __name__ == "__main__":
    _check()
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", type=int, default=2022)
    ap.add_argument("--max-km", type=float, default=25.0)
    ap.add_argument("--max-min", type=float, default=40.0)
    ap.add_argument("--extra-dir", nargs="*", default=[], help="DP2, opt-in: more METAR folders (id/<year>.csv + stations.csv), e.g. data/raw/asos_dev")
    ap.add_argument("--suffix", default="", help="output name suffix, e.g. _d25 (default: the original file name)")
    main(ap.parse_args())
