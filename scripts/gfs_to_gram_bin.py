"""D3: convert one GFS subset grib2 (scripts/download_gfs_gram.py) into Earth-GRAM's UseForecast binary.

Layout follows Forecast.cpp::readForecastFile (GRAM Suite 2.1.1): Fortran-sequential float32 721x1440 blocks,
lat south->north from -90, lon 0->360 east; record order
  dummy, dummy, for p = 1 Pa .. 975 hPa: gh t r u v, then 1000 hPa: t r u v gh,
  sp, orog, 2t, dummy, 2r, 10u, 10v.
Replaces NASA's wgrib2 preprocessing. Output is ~904 MB per file, so convert on demand.

  python -P scripts/gfs_to_gram_bin.py IN.grib2 OUT.bin
"""
import os, struct, sys

import eccodes
import numpy as np

# GRAM pn[], 1000 hPa first, in Pa (Forecast.cpp line 25)
PN = [100000, 97500, 95000, 92500, 90000, 85000, 80000, 75000, 70000, 65000, 60000, 55000, 50000, 45000,
      40000, 35000, 30000, 25000, 20000, 15000, 10000, 7000, 5000, 4000, 3000, 2000, 1500, 1000, 700, 500,
      300, 200, 100, 70, 40, 20, 10, 7, 4, 2, 1]
NI, NJ = 1440, 721


def read_fields(path):
    out = {}
    with open(path, "rb") as fh:
        while (h := eccodes.codes_grib_new_from_file(fh)) is not None:
            try:
                name, lt, lev = (eccodes.codes_get(h, k) for k in ("shortName", "typeOfLevel", "level"))
                assert (eccodes.codes_get(h, "Ni"), eccodes.codes_get(h, "Nj")) == (NI, NJ), path
                assert eccodes.codes_get(h, "latitudeOfFirstGridPointInDegrees") == 90.0, "expect N->S grid"
                pa = lev * 100 if lt == "isobaricInhPa" else lev if lt == "isobaricInPa" else None
                key = (name, pa) if pa is not None else name
                # flip N->S to S->N; float32 like GRAM's buffers
                out[key] = eccodes.codes_get_values(h).reshape(NJ, NI)[::-1].astype("<f4")
            finally:
                eccodes.codes_release(h)
    return out


def order(f):
    z = np.zeros((NJ, NI), "<f4")
    seq = [z, z]
    for p in PN[:0:-1]:  # 1 Pa .. 975 hPa
        seq += [f[("gh", p)], f[("t", p)], f[("r", p)], f[("u", p)], f[("v", p)]]
    seq += [f[("t", 100000)], f[("r", 100000)], f[("u", 100000)], f[("v", 100000)], f[("gh", 100000)]]
    seq += [f["sp"], f["orog"], f["2t"], z, f["2r"], f["10u"], f["10v"]]
    return seq


def main(src, dst):
    seq = order(read_fields(src))
    n = NI * NJ * 4
    with open(dst + ".part", "wb") as fo:
        for a in seq:
            assert a.shape == (NJ, NI) and np.isfinite(a).all()
            fo.write(struct.pack("<i", n)); fo.write(a.tobytes()); fo.write(struct.pack("<i", n))
    assert os.path.getsize(dst + ".part") == len(seq) * (n + 8) == 214 * (n + 8)
    os.replace(dst + ".part", dst)
    print(f"wrote {dst} {os.path.getsize(dst)/1e6:.0f} MB ({len(seq)} records)")


if __name__ == "__main__":
    main(*sys.argv[1:3])
