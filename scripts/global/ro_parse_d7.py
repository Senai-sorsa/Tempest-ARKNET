"""D7: parse Metop atmPrf radio-occultation tarballs into one table of dry temperature (K) on the profile HEIGHTS between 8 and 18 km MSL.

Usage: python -I scripts/global/ro_parse_d7.py <repo root> <tarball dir> <out .npz>
Keeps every latitude (filter later); drops profiles flagged bad. Dry temperature equals true temperature only where water vapour is negligible
(polar / upper troposphere and above), so use the 8-18 km polar rows for the cold-tail checks.
Rows carry their year: 2022 is Mode F's once-only test year (evaluation only), 2023 is DEV; neither may be used to fit anything that a DEV verdict judges.
"""
import io
import os
import sys
import tarfile

import numpy as np
import scipy.io

root, src, out = sys.argv[1:4]
sys.path.insert(0, root)
from tempest.profiles.to_heights import HEIGHTS  # noqa: E402

Z = np.asarray([h for h in HEIGHTS if 8000 <= h <= 18000], np.float64)


def profile_T(z_km, t_c):
    """Dry T (K) at the Z levels (m); NaN outside the profile's valid range. Linear in height."""
    ok = (t_c > -900) & np.isfinite(t_c) & np.isfinite(z_km)
    z, t = z_km[ok] * 1000.0, t_c[ok] + 273.15
    if len(z) < 10:
        return None
    o = np.argsort(z)
    z, t = z[o], t[o]
    r = np.interp(Z, z, t, left=np.nan, right=np.nan)
    return r if np.isfinite(r).sum() >= 3 else None


assert np.allclose(profile_T(np.linspace(5, 20, 50), np.linspace(-20, -80, 50)), np.interp(Z, np.linspace(5000, 20000, 50), np.linspace(253.15, 193.15, 50)))

if os.path.exists(out):
    sys.exit(f"{out} exists; not overwriting")
rows, meta = [], []
tars = sorted(f for f in os.listdir(src) if f.endswith(".tar.gz"))
nbad = 0
for i, fn in enumerate(tars):
    sat = fn.split("_")[0]
    try:
        with tarfile.open(os.path.join(src, fn), "r:gz") as tf:
            for m in tf:
                if not m.isfile():
                    continue
                f = scipy.io.netcdf_file(io.BytesIO(tf.extractfile(m).read()), "r", mmap=False)
                a = f._attributes
                if a.get("bad", b"1") not in (b"0", "0"):
                    nbad += 1
                    continue
                r = profile_T(np.asarray(f.variables["MSL_alt"][:], np.float64), np.asarray(f.variables["Temp"][:], np.float64))
                if r is None:
                    nbad += 1
                    continue
                rows.append(r.astype(np.float32))
                meta.append((float(a["lat"]), float(a["lon"]), int(a["year"]), int(a["month"]), int(a["day"]), int(a["hour"]) + int(a["minute"]) / 60.0, 0 if sat == "metopb" else 1))
    except Exception as e:  # a broken tarball is reported and skipped, never fatal
        print("FAIL", fn, e, flush=True)
    print(f"{i + 1}/{len(tars)} {fn} profiles {len(rows)} dropped {nbad}", flush=True)
meta = np.asarray(meta, np.float64)
np.savez_compressed(out, T=np.stack(rows), z=Z, lat=meta[:, 0], lon=meta[:, 1], year=meta[:, 2].astype(int), month=meta[:, 3].astype(int),
                    day=meta[:, 4].astype(int), hour=meta[:, 5], sat=meta[:, 6].astype(int), note="dry T (K), metop atmPrf postProc; sat 0=metopb 1=metopc")
print("done", out, len(rows), "dropped", nbad)
