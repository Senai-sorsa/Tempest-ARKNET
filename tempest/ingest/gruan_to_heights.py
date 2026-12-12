"""GRUAN GDP radiosonde files (data/raw/dl_gruan, RS41-GDP.1 and RS92-GDP.2) -> one npz per product and site on EXT_HEIGHTS.

    python -m tempest.ingest.gruan_to_heights [--raw data/raw/dl_gruan] [--out data/gruan_heights] [--workers 2]
    python -m tempest.ingest.gruan_to_heights --check FILE.nc [FILE.nc ...]    # print gridded vs raw values at a few heights

Use (New_Plan T8): the balloon's own error model. GRUAN gives a measured uncertainty per level; the sites are mostly far
from the bench. First used for the error model only; since 2026-12-06 (user) also as training targets (GR1 A/B,
scripts/global/gruan_pairs.py) and as DEV 2022-23 test truth (rebuild_bench.py cases --tag gru).

Formats differ: RS41-GDP.1 files are NetCDF-4 (HDF5, read with h5py), RS92-GDP.2 files are NetCDF-3 classic (scipy).
Units and coverage: RS41 rh is %, RS92 rh is a fraction (x100 here). RS41 *_uc are k=2 (variable attribute
g_coverage_factor), RS92 u_* are k=1 (stated in the comment): every stored uncertainty is the standard uncertainty (k=1).
RS92 has no u / v uncertainties: they are propagated from u_wspeed and u_wdir (independent errors assumed).
Heights: geometric metres above the launch level (RS41 alt_amsl, RS92 alt, GPS altitude above sea level, minus the first
valid sample), as igra_to_heights. Uncertainties are interpolated to the grid like the values (an approximation).

Output <PRODUCT>_<SITE>.npz: time (S,) datetime64[s] nominal launch (file name stamp); lat, lon, elev (S,) float32;
heights (H,); file (S,) names; wmo (str); u, v, T, RH as int16 x10 and lnp = round(2000 ln(p/Pa)) as igra_to_heights;
u_unc, v_unc, T_unc, RH_unc as int16 x UNC_SCALE; MISSING marks gaps. load() decodes.
Duplicate versions of a flight (same site and stamp): only the highest v-vvv-vvv is read. Never reads a holdout station
(WMO id vs points.npz held_igra) or a year after 2025.
"""
import argparse
import ctypes
import glob
import os
import re
import sys
from collections import defaultdict
from multiprocessing import Pool

import numpy as np

from tempest.calibrate.station import to_grid
from tempest.geo.holdout import locked_mask
from tempest.ingest.igra_to_heights import EXT_HEIGHTS, MISSING, enc

UNC_SCALE = {"u_unc": 100, "v_unc": 100, "T_unc": 1000, "RH_unc": 100}
NAME = re.compile(r"^(?P<site>[A-Z]{3}-RS-\d\d)_\d_(?P<prod>RS\d\d-GDP)_\d+_(?P<stamp>\d{8}T\d{6})_(?P<ver>\d+-\d+-\d+)\.nc$")


def parse_name(path):
    m = NAME.match(os.path.basename(path))
    if m is None:
        return None
    s = m["stamp"]
    t = np.datetime64(f"{s[:4]}-{s[4:6]}-{s[6:8]}T{s[9:11]}:{s[11:13]}:{s[13:15]}", "s")
    return m["site"], m["prod"], t, tuple(int(x) for x in m["ver"].split("-"))


def latest_versions(paths):
    """-> paths with only the highest version of each (site, product, stamp)."""
    best = {}
    for p in paths:
        k = parse_name(p)
        if k is None:
            continue
        key = k[:3]
        if key not in best or k[3] > best[key][0]:
            best[key] = (k[3], p)
    return sorted(p for _, p in best.values())


def wind_unc_from_polar(spd, wdir_deg, u_spd, u_dir_deg):
    """Standard uncertainty of u = -s sin d, v = -s cos d from those of speed and direction (independent, first order)."""
    d, ud = np.deg2rad(wdir_deg), np.deg2rad(u_dir_deg)
    su = np.hypot(np.sin(d) * u_spd, spd * np.cos(d) * ud)
    sv = np.hypot(np.cos(d) * u_spd, spd * np.sin(d) * ud)
    return su, sv


def _txt(a):
    return a.decode("latin1") if isinstance(a, bytes) else str(np.asarray(a).ravel()[0]) if np.ndim(a) else str(a)


def _k_from_comment(comment):
    m = re.search(r"k\s*=\s*([0-9.]+)", comment or "")
    return float(m[1]) if m else None


def _fill_nan(x, attrs):
    """audit AUD-104: NetCDF _FillValue / missing_value (GRUAN GDPs use -999) -> NaN; they passed np.isfinite as data."""
    for key in ("_FillValue", "missing_value"):
        f = attrs.get(key)
        if f is not None:
            x[np.isin(x, np.ravel(np.asarray(f, np.float64)))] = np.nan
    return x


def read_rs41(path):
    import h5py
    with h5py.File(path, "r") as h:
        r = {v: _fill_nan(h[v][()].astype(np.float64), h[v].attrs) for v in ("press", "temp", "rh", "wzon", "wmeri", "alt_amsl", "lat", "lon")}
        unc = {}
        for v in ("temp_uc", "rh_uc", "wzon_uc", "wmeri_uc"):
            k = h[v].attrs.get("g_coverage_factor")
            assert k is not None, f"{v}: no g_coverage_factor"
            unc[v] = _fill_nan(h[v][()].astype(np.float64), h[v].attrs) / float(np.ravel(k)[0])
        wmo = _txt(h.attrs.get("g.MeasurementSystem.WmoCode", b""))
    return dict(z=r["alt_amsl"], p=r["press"] * 100, T=r["temp"], RH=r["rh"], u=r["wzon"], v=r["wmeri"], lat=r["lat"], lon=r["lon"],
                u_unc=unc["wzon_uc"], v_unc=unc["wmeri_uc"], T_unc=unc["temp_uc"], RH_unc=unc["rh_uc"], wmo=wmo.strip())


def read_rs92(path):
    from scipy.io import netcdf_file
    with netcdf_file(path, "r", mmap=False) as h:
        V = h.variables
        g = lambda v: _fill_nan(np.array(V[v][:], np.float64), V[v]._attributes)  # noqa: E731
        k = {}
        for v in ("u_temp", "u_rh", "u_wspeed", "u_wdir"):
            kv = _k_from_comment(_txt(V[v]._attributes.get("comment", b"")))
            assert kv is not None, f"{v}: coverage factor not stated"
            k[v] = kv
        r = {v: g(v) for v in ("press", "temp", "rh", "u", "v", "wspeed", "wdir", "alt", "lat", "lon", "u_temp", "u_rh", "u_wspeed", "u_wdir")}
        wmo = _txt(h._attributes.get(b"g.General.SiteWmoId", h._attributes.get("g.General.SiteWmoId", b"")))
    su, sv = wind_unc_from_polar(r["wspeed"], r["wdir"], r["u_wspeed"] / k["u_wspeed"], r["u_wdir"] / k["u_wdir"])
    return dict(z=r["alt"], p=r["press"] * 100, T=r["temp"], RH=r["rh"] * 100, u=r["u"], v=r["v"], lat=r["lat"], lon=r["lon"],
                u_unc=su, v_unc=sv, T_unc=r["u_temp"] / k["u_temp"], RH_unc=r["u_rh"] * 100 / k["u_rh"], wmo=wmo.strip())


def read_flight(path):
    with open(path, "rb") as f:
        sig = f.read(4)
    if sig == b"\x89HDF":
        return read_rs41(path)
    if sig[:3] == b"CDF":
        return read_rs92(path)
    raise ValueError(f"unknown file signature {sig!r}")


def grid_flight(r, grid=EXT_HEIGHTS):
    """Raw flight dict -> (profiles {var: (H,)}, lat, lon, launch altitude) on heights above the first valid altitude."""
    z = r["z"]
    i0 = np.flatnonzero(np.isfinite(z))
    if len(i0) < 2:
        return None
    i0 = i0[0]
    h = z - z[i0]
    prof = {v: to_grid(h, r[v], grid) for v in ("u", "v", "T", "RH", "u_unc", "v_unc", "T_unc", "RH_unc")}
    with np.errstate(invalid="ignore", divide="ignore"):
        prof["lnp"] = to_grid(h, np.log(r["p"]), grid)
    first = lambda x: float(x[np.flatnonzero(np.isfinite(x))[0]]) if np.isfinite(x).any() else np.nan  # noqa: E731
    return prof, first(r["lat"]), first(r["lon"]), float(z[i0])


def convert_group(files, dst, held_wmo, grid=EXT_HEIGHTS):
    """One product + site -> dst npz. -> (n flights, failures [(file, error)], note)."""
    if os.path.exists(dst):
        return -1, [], "exists"
    rows, bad = defaultdict(list), []
    wmo = ""
    for p in files:
        t = parse_name(p)[2]
        assert t.astype("datetime64[Y]").astype(int) + 1970 <= 2025, "2026 is never used"
        try:
            r = read_flight(p)
            wmo = wmo or r["wmo"]
            if r["wmo"] and r["wmo"].zfill(5) in held_wmo:
                return 0, [], f"holdout WMO {r['wmo']}: skipped"
            g = grid_flight(r, grid)
            if g is None:
                bad.append((os.path.basename(p), "no altitude"))
                continue
        except Exception as e:  # one broken file must not stop the rest
            bad.append((os.path.basename(p), repr(e)[:200]))
            continue
        prof, la, lo, el = g
        if np.isfinite(la) and np.isfinite(lo) and locked_mask(np.array([la]), np.array([lo])).any():   # audit AUD-103: only exact WMO ids were checked
            return 0, [], f"holdout radius ({la:.2f}, {lo:.2f}): skipped"
        rows["time"].append(t); rows["lat"].append(la); rows["lon"].append(lo); rows["elev"].append(el)
        rows["src_file"].append(os.path.basename(p))
        for k, x in prof.items():
            rows[k].append(x)
    if not rows["time"]:
        return 0, bad, "no flights"
    if not wmo:
        return 0, bad, "no WMO id in any file: holdout cannot be checked, skipped"
    out = dict(time=np.array(rows["time"], "datetime64[s]"), lat=np.float32(rows["lat"]), lon=np.float32(rows["lon"]),
               elev=np.float32(rows["elev"]), heights=grid, src_file=np.array(rows["src_file"]), wmo=np.array(wmo))
    for k in ("u", "v", "T", "RH"):
        out[k] = enc(np.array(rows[k], np.float32), 10)
    out["lnp"] = enc(np.array(rows["lnp"], np.float32), 2000)
    for k, s in UNC_SCALE.items():
        out[k] = enc(np.array(rows[k], np.float32), s)
    tmp = dst + ".part.npz"
    np.savez_compressed(tmp, **out)
    os.replace(tmp, dst)
    return len(rows["time"]), bad, f"WMO {wmo}"


def load(path):
    """npz -> dict with u, v, T, RH, p (Pa) and the *_unc fields as float32 (NaN missing)."""
    with np.load(path) as d:
        out = {k: d[k] for k in d.files}
    for k in ("u", "v", "T", "RH"):
        out[k] = np.where(out[k] == MISSING, np.nan, out[k] / np.float32(10)).astype(np.float32)
    for k, s in UNC_SCALE.items():
        out[k] = np.where(out[k] == MISSING, np.nan, out[k] / np.float32(s)).astype(np.float32)
    lnp = out.pop("lnp")
    out["p"] = np.where(lnp == MISSING, np.nan, np.exp(lnp / 2000.0)).astype(np.float32)
    return out


def _low_priority():
    if sys.platform == "win32":  # BELOW_NORMAL_PRIORITY_CLASS; pool workers inherit it
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)


def _job(args):
    key, files, out, held = args
    try:
        n, bad, note = convert_group(files, os.path.join(out, f"{key}.npz"), held)
    except Exception as e:
        return key, -2, [], f"FAILED {e!r}"
    return key, n, bad, note


def check(paths, heights=(10, 1000, 5000, 10000, 16000, 25000)):
    """Self-check: gridded values vs the nearest raw sample at a few heights."""
    for p in paths:
        r = read_flight(p)
        prof, la, lo, el = grid_flight(r)
        h = r["z"] - el
        print(f"{os.path.basename(p)}: launch {el:.1f} m, {la:.3f} {lo:.3f}, WMO {r['wmo']}")
        for hh in heights:
            i = np.nanargmin(np.abs(h - hh)); j = int(np.flatnonzero(EXT_HEIGHTS == hh)[0])
            print(f"  {hh:5d} m (raw at {h[i]:7.1f}): T {r['T'][i]:.2f}/{prof['T'][j]:.2f} K  RH {r['RH'][i]:.1f}/{prof['RH'][j]:.1f} %  "
                  f"u {r['u'][i]:.1f}/{prof['u'][j]:.1f}  T_unc {r['T_unc'][i]:.3f}/{prof['T_unc'][j]:.3f}  RH_unc {r['RH_unc'][i]:.2f}/{prof['RH_unc'][j]:.2f}  "
                  f"u_unc {r['u_unc'][i]:.2f}/{prof['u_unc'][j]:.2f}")


def _selftest():
    assert parse_name("x/LIN-RS-01_2_RS92-GDP_002_20131107T000000_1-000-001.nc")[:2] == ("LIN-RS-01", "RS92-GDP")
    fs = ["a/LIN-RS-01_2_RS41-GDP_001_20200101T000000_1-000-001.nc", "a/LIN-RS-01_2_RS41-GDP_001_20200101T000000_2-000-001.nc",
          "a/LIN-RS-01_2_RS41-GDP_001_20200102T000000_1-000-001.nc"]
    assert latest_versions(fs) == fs[1:]
    # propagation against a Monte Carlo of independent speed / direction errors
    rng = np.random.default_rng(0)
    s, d = 20 + 0.5 * rng.standard_normal(200000), 250 + 2.0 * rng.standard_normal(200000)
    su, sv = wind_unc_from_polar(20.0, 250.0, 0.5, 2.0)
    r = np.deg2rad(d)
    assert abs(np.std(-s * np.sin(r)) / su - 1) < 0.02 and abs(np.std(-s * np.cos(r)) / sv - 1) < 0.02
    assert _k_from_comment("Standard uncertainty (k=1) of x") == 1.0 and _k_from_comment("none") is None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", default="data/raw/dl_gruan")
    ap.add_argument("--out", default="data/gruan_heights")
    ap.add_argument("--points", default="data/raw/era5_global/points.npz")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--check", nargs="+")
    a = ap.parse_args()
    _selftest()
    if a.check:
        return check(a.check)
    _low_priority()
    held = {str(x)[-5:] for x in np.load(a.points)["held_igra"]}
    files = latest_versions(glob.glob(os.path.join(a.raw, "*", "*", "*", "*.nc")))
    groups = defaultdict(list)
    for p in files:
        site, prod = parse_name(p)[:2]
        groups[f"{prod}_{site}"].append(p)
    os.makedirs(a.out, exist_ok=True)
    print(f"{len(files)} flights (latest versions) in {len(groups)} product x site groups -> {a.out}", flush=True)
    failed = []
    with Pool(a.workers) as pool:
        for i, (key, n, bad, note) in enumerate(pool.imap_unordered(_job, [(k, v, a.out, held) for k, v in sorted(groups.items())]), 1):
            failed += [(key, f, e) for f, e in bad]
            print(f"{i}/{len(groups)} {key}: {n} flights, {len(bad)} bad, {note}", flush=True)
    with open(os.path.join(a.out, "failures.txt"), "a", encoding="utf-8") as f:
        f.writelines(f"{k}\t{fn}\t{e}\n" for k, fn, e in failed)
    print(f"gruan_to_heights done: {len(failed)} bad files", flush=True)


if __name__ == "__main__":
    main()
