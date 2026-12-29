"""CERRA 2014-2018, month by month: download the raw GRIBs, extract point profiles, check them, delete the raw files, next month.

    python -u scripts/track5a/download_cerra_le2018.py --selftest
    python -u scripts/track5a/download_cerra_le2018.py --start-year 2014 --end-year 2018     (resumes: months with a .npz are skipped)

One cerra_YYYY_MM.npz a month: height (var, level, time, point) and single (var, time, point), float32, own 16-bit precision.
Points: the GHCNh fit stations plus every 12th grid cell (66 km), all more than 60 km from every judge anchor and locked holdout place.
Winds are speed and direction as CERRA gives them. A raw GRIB is deleted only after its .npz was read back complete and finite.
"""
import argparse
import calendar
import os
import shutil
import sys
from pathlib import Path

import cdsapi
import eccodes as ec
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "global"))
from fetch_open_pulls import allowed, columns, km  # noqa: E402  allowed() runs check_lso_buffer.filter_lso_clean

STEP, MIN_KM, RAW_GB = 12, 60.0, 11.5   # RAW_GB: one month of both raw files

HEIGHT_VARS = [
    "wind_speed",
    "wind_direction",
    "temperature",
    "relative_humidity",
]   # turbulent_kinetic_energy exists only as a forecast, not in the analyses pulled here
HEIGHT_LEVELS = ["15_m", "30_m", "50_m", "100_m", "150_m", "200_m", "300_m", "500_m"]

SINGLE_VARS = [
    "10m_wind_speed",
    "10m_wind_direction",
    "2m_temperature",
    "2m_relative_humidity",
    "surface_pressure",
    "skin_temperature",
    "surface_roughness",
    "orography",
    "land_sea_mask",
]

TIMES = ["00:00", "06:00", "12:00", "18:00"]
DAYS = [f"{d:02d}" for d in range(1, 32)]


def free_gb(path: Path) -> float:
    path.mkdir(parents=True, exist_ok=True)
    return shutil.disk_usage(path).free / (1024 ** 3)


def messages(path):
    with open(path, "rb") as f:
        while (g := ec.codes_grib_new_from_file(f)) is not None:
            try:
                yield g
            finally:
                ec.codes_release(g)


def points(g):
    """Flat grid index, lat, lon and name of the wanted cells."""
    la, lo = ec.codes_get_array(g, "latitudes"), (ec.codes_get_array(g, "longitudes") + 180) % 360 - 180
    nx, ny = ec.codes_get(g, "Nx"), ec.codes_get(g, "Ny")
    idx = np.arange(nx * ny).reshape(ny, nx)[STEP // 2::STEP, STEP // 2::STEP].ravel(); name = [""] * len(idx)
    for s, a, o, _ in columns():
        near = np.flatnonzero((abs(la - a) < 0.1) & (abs(lo - o) < 0.3))
        if len(near):
            d = km(la[near], lo[near], [a], [o])
            if d.min() < 5:
                idx = np.append(idx, near[d.argmin()]); name.append(s)
    ok = allowed(la[idx], lo[idx], MIN_KM)
    return idx[ok], la[idx][ok], lo[idx][ok], np.array(name)[ok]


def extract(path, idx):
    """{(name, level): {time: values}} of one GRIB."""
    d = {}
    for g in messages(path):
        ec.codes_set(g, "missingValue", 1e20)
        v = ec.codes_get_values(g)[idx].astype(np.float32)
        t = f"{ec.codes_get(g, 'validityDate')}{ec.codes_get(g, 'validityTime'):04d}"
        d.setdefault((ec.codes_get(g, "shortName"), ec.codes_get(g, "level")), {})[t] = np.where(v < 1e19, v, np.nan)
    return d


def convert(h_raw, s_raw, npz, y, m):
    """Extract both raw files to npz and read it back. Raises, and leaves the raw files alone, when anything is missing."""
    times = [f"{y}{m}{d:02d}{h[:2]}00" for d in range(1, calendar.monthrange(y, int(m))[1] + 1) for h in TIMES]
    first = messages(h_raw)   # kept in a name: the message is released when the generator goes
    idx, la, lo, name = points(next(first)); first.close()
    h, s = extract(h_raw, idx), extract(s_raw, idx)
    for d in (h, s):
        for k, x in d.items():
            if sorted(x) != times:
                raise ValueError(f"{k}: {len(x)} of {len(times)} times")
    hv, lv, sv = sorted({k[0] for k in h}), sorted({k[1] for k in h}), sorted(s)
    if (len(hv), len(lv), len(sv)) != (len(HEIGHT_VARS), len(HEIGHT_LEVELS), len(SINGLE_VARS)):
        raise ValueError(f"variables or levels missing: {hv} {lv} {sv}")
    part = str(npz) + ".part"
    with open(part, "wb") as f:
        np.savez_compressed(f, time=np.array(times), lat=la, lon=lo, station=name, height_vars=hv, levels=lv, single_vars=[k[0] for k in sv],
                            height=np.array([[[h[v, z][t] for t in times] for z in lv] for v in hv]), single=np.array([[s[k][t] for t in times] for k in sv]))
    with np.load(part) as z:
        a, b = z["height"], z["single"]
        n = len(times), len(idx)
        if not n[1] or a.shape != (len(hv), len(lv), *n) or b.shape != (len(sv), *n) or not np.isfinite(a).all() or not np.isfinite(b).all():
            bad = {str(k): int((~np.isfinite(x)).sum()) for k, x in [*zip(hv, a), *zip(sv, b)]}
            raise ValueError(f"read-back check failed: {a.shape} {b.shape}, not finite {bad}")
    os.replace(part, npz)
    return a, b, hv, lv


def selftest():
    """One real CERRA-like Lambert field: point choice, values and the refusal of a short file."""
    import tempfile
    g = ec.codes_grib_new_from_samples("GRIB2")
    for k, v in dict(gridType="lambert", Nx=1069, Ny=1069, DxInMetres=5500, DyInMetres=5500, LaDInDegrees=50, LoVInDegrees=8, Latin1InDegrees=50, Latin2InDegrees=50,
                     latitudeOfFirstGridPointInDegrees=20.292281, longitudeOfFirstGridPointInDegrees=342.514094, jScansPositively=1, dataDate=20180101, dataTime=0).items():
        ec.codes_set(g, k, v)
    v = np.arange(1069 * 1069) % 1000 + .5; ec.codes_set(g, "bitsPerValue", 24); ec.codes_set_values(g, v)
    p = Path(tempfile.mkdtemp()) / "t.grib"
    with open(p, "wb") as f:
        ec.codes_write(g, f)
    i, la, lo, name = points(g)
    assert allowed(la, lo, MIN_KM).all() and 4000 < len(i) < 7922 and (name != "").sum() > 20 and 20 < la.min() < la.max() < 76, (len(i), la.min(), la.max())
    q = ec.codes_grib_find_nearest(g, float(la[-1]), float(lo[-1]))[0]; assert q.index == i[-1]
    (d,), = [list(extract(p, i).values())]; assert np.allclose(d["201801010000"], v[i], atol=1e-3)
    try:
        convert(p, p, p.with_suffix(".npz"), 2018, "01"); raise SystemExit("a short file passed")
    except ValueError:
        pass
    assert p.exists() and not p.with_suffix(".npz").exists()
    print("selftest ok:", len(i), "points,", (name != "").sum(), "stations")


def fetch(client, dataset, request, target):
    if not target.exists():
        print(f"[CDS] Downloading {target.name} ...", flush=True)
        client.retrieve(dataset, request, str(target) + ".part")
        os.replace(str(target) + ".part", target)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="D:/tempest_data/cerra_le2018")
    ap.add_argument("--start-year", type=int, default=2014)
    ap.add_argument("--end-year", type=int, default=2018)
    ap.add_argument("--months", type=int, nargs="+", choices=range(1, 13), default=list(range(1, 13)))
    ap.add_argument("--min-free-gb", type=float, default=15.0)
    ap.add_argument("--smoke", action="store_true", help="2018-01 only")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()

    if args.selftest:
        return selftest()
    if args.end_year > 2018:
        raise SystemExit("ABORT: end-year must be <= 2018 (temporal firewall)")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    client = cdsapi.Client(progress=False)

    years = [2018] if args.smoke else list(range(args.end_year, args.start_year - 1, -1))
    months = ["01"] if args.smoke else [f"{m:02d}" for m in args.months]

    bad = []
    for y in years:
        for m in months:
            npz = out_dir / f"cerra_{y}_{m}.npz"
            if npz.exists():
                continue
            h_out, s_out = out_dir / f"cerra_hl_{y}_{m}.grib", out_dir / f"cerra_sl_{y}_{m}.grib"
            need = args.min_free_gb + RAW_GB - sum(p.stat().st_size for p in (h_out, s_out) if p.exists()) / 1024 ** 3
            if not (h_out.exists() and s_out.exists()) and free_gb(out_dir) < need:   # converting files already here frees space
                raise SystemExit(f"STOP: free space on {out_dir} < {need:.1f} GB ({args.min_free_gb:.1f} GB must stay free)")
            common = {"data_type": ["reanalysis"], "product_type": ["analysis"], "year": [str(y)], "month": [m],
                      "day": DAYS, "time": TIMES, "data_format": "grib"}
            try:
                fetch(client, "reanalysis-cerra-height-levels", {"variable": HEIGHT_VARS, "height_level": HEIGHT_LEVELS, **common}, h_out)
                fetch(client, "reanalysis-cerra-single-levels", {"variable": SINGLE_VARS, "level_type": "surface_or_atmosphere", **common}, s_out)
                a, _, hv, lv = convert(h_out, s_out, npz, y, m)
            except Exception as e:   # the raw files stay; two failures in a row stop the run so they cannot pile up
                print(f"FAILED {y}-{m}: {type(e).__name__} {str(e)[:300]}", flush=True)
                if bad and bad[-1][1] == "last":
                    raise SystemExit("STOP: two months in a row failed")
                bad.append((f"{y}-{m}", "last")); continue
            bad = [(k, "") for k, _ in bad]
            raw = (h_out.stat().st_size + s_out.stat().st_size) / 1e9
            h_out.unlink(); s_out.unlink()
            print(f"{npz.name}: {a.shape[3]} points, {npz.stat().st_size / 1e6:.0f} MB from {raw:.1f} GB raw (deleted), D: {free_gb(out_dir):.0f} GB free;",
                  {v: [round(float(x), 2) for x in a[i].mean((1, 2))] for i, v in enumerate(hv)}, lv, flush=True)
    print("[DONE] CERRA pull complete, failed:", [k for k, _ in bad])


if __name__ == "__main__":
    main()
