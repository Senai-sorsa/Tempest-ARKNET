"""0r1: tropical MERRA-2 wind climatology bundle for the api upper-wind layer (E11 eq_e10 PASS, e11_wind_v1.log).

From the fit-year (<= 2021) D6 climatology (build_d6_clim.py, data/kit/v3/d6/merra2_clim.npz) keep U, V mean for
|lat| <= 26 deg and z >= 34 km (month x 00/12 UTC x z x lat x lon) -> models/global/upper_wind_eq_v1/upper_wind_eq.npz.
The api (UPPER_WIND_EQ) blends it in for |lat| < 25 with the E11 taper (1 at <= 15, 0 at >= 25), knot offset e-fold 10 km.

    PYTHONPATH=. python scripts/global/build_upper_wind_eq.py [--clim ...] [--out ...]
    PYTHONPATH=. python scripts/global/build_upper_wind_eq.py --test
"""
import argparse
import os
import sys

import numpy as np

CLIM = "data/kit/v3/d6/merra2_clim.npz"
OUT = "models/global/upper_wind_eq_v1/upper_wind_eq.npz"
LAT_MAX = 26.0
Z_MIN = 34000.0


def cut(mean, vs, z, lat, lon):
    """mean (12, 2, nv, nz, nlat*nlon) -> dict of the tropical U, V slab (12, 2, nz', nlat', nlon)."""
    iu, iv = vs.index("U"), vs.index("V")
    kz = z >= Z_MIN - 1e-6
    jl = np.abs(lat) <= LAT_MAX + 1e-6
    m = mean.reshape(mean.shape[0], mean.shape[1], mean.shape[2], mean.shape[3], lat.size, lon.size)
    u = m[:, :, iu][:, :, kz][:, :, :, jl].astype(np.float32)
    v = m[:, :, iv][:, :, kz][:, :, :, jl].astype(np.float32)
    return dict(u=u, v=v, z=z[kz], lat=lat[jl], lon=lon)


def selftest():
    z = np.array([30000.0, 34000.0, 36000.0])
    lat = np.array([-30.0, -20.0, 0.0, 20.0, 30.0])
    lon = np.array([-180.0, 0.0])
    mean = np.zeros((12, 2, 3, 3, lat.size * lon.size), np.float32)
    mean[:, :, 1] = 1.0
    mean[:, :, 2] = 2.0
    mean[3, 1, 1, 2, 2 * lon.size + 1] = 7.0                     # month 4, 12 UTC, U, 36 km, lat 0, lon 0
    c = cut(mean, ["T", "U", "V"], z, lat, lon)
    assert c["u"].shape == (12, 2, 2, 3, 2) and np.allclose(c["v"], 2.0)
    assert c["u"][3, 1, 1, 1, 1] == 7.0 and list(c["lat"]) == [-20.0, 0.0, 20.0] and list(c["z"]) == [34000.0, 36000.0]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--clim", default=CLIM)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    selftest()
    if a.test:
        print("selftest ok")
        return
    if os.path.exists(a.out):
        sys.exit(f"{a.out} exists: give a new --out")
    with np.load(a.clim, allow_pickle=False) as z:
        if int(z["fit_last"]) > 2021:
            sys.exit("climatology is not fit-year only")
        assert [int(h) for h in z["hours"]] == [0, 12]
        c = cut(z["mean"], [str(v) for v in z["vars"]], z["z"].astype(float), z["lat"].astype(float), z["lon"].astype(float))
        fit_last = int(z["fit_last"])
    assert np.isfinite(c["u"]).all() and np.isfinite(c["v"]).all(), "non-finite tropical cells"
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    np.savez_compressed(a.out, **c, hours=np.array([0, 12]), fit_last=np.array(fit_last), taper=np.array([15.0, 25.0]),
                        efold_m=np.array(10_000.0), source=np.array("D6 MERRA-2 fit<=2021 build_d6_clim (0py), E11 eq_e10 (0r1)"))
    print("wrote", a.out, {k: v.shape for k, v in c.items()}, f"{os.path.getsize(a.out) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
