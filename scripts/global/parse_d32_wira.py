"""V3 stage 2 D32 (0q0): WIRA-C Doppler wind radiometer (Univ. Bern, 142 GHz O3 line) u / v profiles, 30-80 km, from the
Zenodo record 10.5281/zenodo.3468900 (Hagen et al. 2018 AMT; aggregated retrievals used for the tide study):
Maido, La Reunion (21.08 S, 55.38 E, 2160 m) 2017 Apr-Jun and ALOMAR, Andoya (69.28 N, 16.01 E) 2018 Sep-Nov.

    python scripts/global/parse_d32_wira.py --test        # selftest + census of the two files, nothing written
    python scripts/global/parse_d32_wira.py [--src data/raw/wira_c] [--out data/raw/wira_d32.npz]

Each record is one retrieval every 2 h from spectra aggregated over a 12-day window (agg_start_time / agg_end_time), so
the winds are ~12-day means at a fixed hour of day (they keep the diurnal / semidiurnal tide, not day-to-day waves). Kept per
(record, level): x (m/s), eo (observation error, m/s) and mr (measurement response); values with mr < MR_MIN (0.8, the usual
WIRA-C cut) -> NaN. Heights wind_*_z (m, geometric). The obs_lat / obs_lon fields in the files are 0 (unused), so the site
coordinates are set here from the site_name attribute. Both periods are fit years (<= 2021): this is an outside check of the
18-80 km wind layers, never DEV scoring and never fitted on. Refuses to overwrite.
"""
import argparse
import glob
import os
import sys

import numpy as np

SITES = {"MAIDO": (-21.08, 55.38, 2160.0), "ALOMAR": (69.28, 16.01, 380.0), "ANDOYA": (69.28, 16.01, 380.0)}
MR_MIN = 0.8
LAST_YEAR = 2023


def read(path, mr_min=MR_MIN):
    import h5py
    with h5py.File(path, "r") as f:
        site = f.attrs["site_name"].decode() if isinstance(f.attrs["site_name"], bytes) else str(f.attrs["site_name"])
        if site.upper() not in SITES:
            raise ValueError(f"unknown WIRA-C site {site!r}")
        t0, t1 = f["start_time"][:], f["end_time"][:]
        out = {"site": site.upper(), "time": ((t0 + t1) // 2).astype(np.int64),
               "agg_start": f["agg_start_time"][:].astype(np.int64), "agg_end": f["agg_end_time"][:].astype(np.int64)}
        for c in ("u", "v"):
            x = f[f"wind_{c}_x"][:, :, 0, 0]
            mr = f[f"wind_{c}_mr"][:, :, 0, 0]
            keep = np.isfinite(x) & np.isfinite(mr) & (mr >= mr_min)
            out[c] = np.where(keep, x, np.nan).astype(np.float32)
            out["eo_" + c] = np.where(keep, f[f"wind_{c}_eo"][:, :, 0, 0], np.nan).astype(np.float32)
            out["z_" + c] = f[f"wind_{c}_z"][:].astype(np.float32)
    yr = out["time"].astype("datetime64[s]").astype("datetime64[Y]").astype(int) + 1970
    if (yr > LAST_YEAR).any():
        raise ValueError("records after 2023: locked")
    return out


def selftest():
    import tempfile
    import h5py
    d = tempfile.mkdtemp()
    p = os.path.join(d, "t.nc")
    with h5py.File(p, "w") as f:
        f.attrs["site_name"] = np.bytes_(b"MAIDO")
        f["start_time"] = np.array([0, 7200]); f["end_time"] = np.array([7200, 14400])
        f["agg_start_time"] = np.array([0, 0]); f["agg_end_time"] = np.array([1, 1])
        for c in ("u", "v"):
            f[f"wind_{c}_x"] = np.array([[1.0, 2.0], [3.0, np.nan]]).reshape(2, 2, 1, 1)
            f[f"wind_{c}_mr"] = np.array([[0.9, 0.5], [1.0, 1.0]]).reshape(2, 2, 1, 1)
            f[f"wind_{c}_eo"] = np.full((2, 2, 1, 1), 5.0)
            f[f"wind_{c}_z"] = np.array([[40e3, 50e3], [40e3, 50e3]])
    o = read(p)
    assert o["site"] == "MAIDO" and list(o["time"]) == [3600, 10800]
    assert o["u"][0, 0] == 1 and np.isnan(o["u"][0, 1]) and o["u"][1, 0] == 3 and np.isnan(o["u"][1, 1])
    assert o["eo_u"][0, 0] == 5 and np.isnan(o["eo_u"][0, 1])
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", default="data/raw/wira_c")
    ap.add_argument("--out", default="data/raw/wira_d32.npz")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    selftest()
    files = sorted(glob.glob(os.path.join(a.src, "wira-c_*.nc")))
    if not files:
        sys.exit(f"no WIRA-C files in {a.src}")
    parts = [read(p) for p in files]
    for o in parts:
        z = np.nanmedian(o["z_u"], 0) / 1e3
        ok = np.isfinite(o["u"]).mean(0) > 0.5
        print(f"{o['site']}: {len(o['time'])} records {np.datetime64(int(o['time'][0]), 's')} - "
              f"{np.datetime64(int(o['time'][-1]), 's')}; u valid (>50 % of records) {z[ok].min():.1f}-{z[ok].max():.1f} km; "
              f"median eo_u {np.nanmedian(o['eo_u']):.1f} m/s")
    if a.test:
        return
    if os.path.exists(a.out):
        sys.exit(f"{a.out} exists: refusing to overwrite (use a new --out)")
    rec = {}
    for k in ("time", "agg_start", "agg_end"):
        rec[k] = np.concatenate([o[k] for o in parts])
    nz = max(o["u"].shape[1] for o in parts)
    for k in ("u", "v", "eo_u", "eo_v", "z_u", "z_v"):
        rec[k] = np.concatenate([np.pad(o[k], ((0, 0), (0, nz - o[k].shape[1])), constant_values=np.nan) for o in parts])
    site = np.concatenate([np.full(len(o["time"]), o["site"]) for o in parts])
    rec["site"] = site
    rec["lat"] = np.array([SITES[s][0] for s in site], np.float32)
    rec["lon"] = np.array([SITES[s][1] for s in site], np.float32)
    rec["elev_m"] = np.array([SITES[s][2] for s in site], np.float32)
    rec["mr_min"] = np.array(MR_MIN)
    tmp = a.out + ".part"
    with open(tmp, "wb") as fh:
        np.savez_compressed(fh, **rec)
    os.replace(tmp, a.out)
    print(f"wrote {a.out}: {len(site)} records")


if __name__ == "__main__":
    main()
