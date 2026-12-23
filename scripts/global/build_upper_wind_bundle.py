"""V3 upper wind bundle (0q4): fit-year (<= 2021) wind climatology 34-90 km for tempest_arknet/api.py.

  34-80 km  MLS v5 balance winds (0q3 PASS vs WIRA-C): month x 5 deg band mean of the Fourier coefficients
            [mean, cos1, sin1, cos2, sin2] of u and v on a 2 km grid. Bands inside |lat| < 15 (no balance wind) are filled
            linearly in latitude between the nearest valid bands of the same month and height (flagged by the caller).
  82.5-90 km TIDI (0q2): month x 10 deg lat x 3 h LST mean u, v (e12b_tidi_v1_clim.npz).
Writes <out>/upper_wind.npz (refuses to overwrite).

Run: python -I scripts/global/build_upper_wind_bundle.py --bal data/kit/v3/d8/balance_wind_fit_v1.npz
         --tidi data/kit/v3/e12/e12b_tidi_v1_clim.npz --out models/global/upper_wind_v1
     python -I scripts/global/build_upper_wind_bundle.py --test
"""
import argparse
import os
import sys

import numpy as np

ZM = np.arange(34.0, 80.1, 2.0)


def month_of(yyyyddd):
    y, d = divmod(int(yyyyddd), 1000)
    return int((np.datetime64(f"{y}-01-01") + np.timedelta64(d - 1, "D")).astype("datetime64[M]").astype(int) % 12)


def _interp(z, x, zt):
    o = np.isfinite(z) & np.isfinite(x)
    if o.sum() < 3:
        return np.full(len(zt), np.nan)
    s = np.argsort(z[o])
    return np.interp(zt, z[o][s], x[o][s], left=np.nan, right=np.nan)


def coeff_clim(B, years=(2004, 2021)):
    """-> (2, 12, nlat, nZ, 5) month means of u / v coefficients on ZM, and day counts (12,)."""
    nlat = len(B["lat"])
    S = np.zeros((2, 12, nlat, len(ZM), 5)); N = np.zeros((2, 12, nlat, len(ZM), 5)); days = np.zeros(12, int)
    for i, d in enumerate(B["day"]):
        y = int(d) // 1000
        if not (years[0] <= y <= years[1]) or y > 2021:
            continue
        m = month_of(d); days[m] += 1
        for ci, c in enumerate(("uc", "vc")):
            for j in range(nlat):
                for k in range(5):
                    x = _interp(B["z_km"][i][:, j].astype(float), B[c][i][:, j, k].astype(float), ZM)
                    g = np.isfinite(x)
                    S[ci, m, j, g, k] += x[g]; N[ci, m, j, g, k] += 1
    with np.errstate(invalid="ignore"):
        C = np.where(N >= 3, S / np.maximum(N, 1), np.nan)
    return C, days


def fill_lat(C, lat):
    """Linear in latitude across missing bands (per month / height / coefficient); ends stay NaN only if all missing."""
    out = C.copy()
    for idx in np.ndindex(C.shape[0], C.shape[1]):
        for z in range(C.shape[3]):
            for k in range(C.shape[4]):
                x = C[idx][:, z, k]
                g = np.isfinite(x)
                if 2 <= g.sum() < len(x):
                    out[idx][:, z, k] = np.interp(lat, lat[g], x[g])
    return out


def selftest():
    lat = np.arange(-82.5, 83, 5.0)
    C = np.full((2, 12, len(lat), len(ZM), 5), np.nan)
    C[..., :] = 0.0
    C[:, :, :, :, 0] = lat[None, None, :, None]                     # mean coefficient = lat
    C[:, :, np.abs(lat) < 15] = np.nan
    F = fill_lat(C, lat)
    assert np.allclose(F[0, 0, :, 0, 0], lat) and np.isfinite(F).all()
    B = dict(day=np.array([2010001, 2010011, 2010021, 2022001]), lat=lat[:2],
             uc=np.ones((4, 3, 2, 5), np.float32), vc=np.zeros((4, 3, 2, 5), np.float32),
             z_km=np.tile(np.array([20.0, 60.0, 100.0])[None, :, None], (4, 1, 2)).astype(np.float32))
    Cc, days = coeff_clim(B)
    assert days[0] == 3 and np.allclose(Cc[0, 0], 1.0) and np.isnan(Cc[0, 1]).all()   # 2022 day not used
    assert month_of(2021365) == 11
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bal", default="data/kit/v3/d8/balance_wind_fit_v1.npz")
    ap.add_argument("--tidi", default="data/kit/v3/e12/e12b_tidi_v1_clim.npz")
    ap.add_argument("--out", default="models/global/upper_wind_v1")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.test:
        selftest()
        return
    path = os.path.join(a.out, "upper_wind.npz")
    if os.path.exists(path):
        sys.exit(f"{path} exists; pick a new tag")
    B = dict(np.load(a.bal, allow_pickle=False))
    C, days = coeff_clim(B)
    if (days < 3).any():
        sys.exit(f"months with < 3 fit days: {days.tolist()}")
    lat = B["lat"].astype(float)
    filled = ~np.isfinite(C[0, 0, :, 0, 0])
    F = fill_lat(C, lat)
    T = dict(np.load(a.tidi, allow_pickle=False))
    if int(T["fit_years"][1]) > 2021:
        sys.exit("TIDI climatology is not fit-year only")
    os.makedirs(a.out, exist_ok=True)
    tmp = path + ".part.npz"
    np.savez_compressed(tmp, mls_z_km=ZM, mls_lat=lat, mls_u=F[0].astype(np.float32), mls_v=F[1].astype(np.float32),
                        mls_filled_lat=filled, mls_days=days,
                        tidi_z_km=T["levels"].astype(float), tidi_lat_edges=T["lat_edges"], tidi_nlst=int(T["nlst"]),
                        tidi_u=np.where(np.isfinite(T["u_mlt"]), T["u_mlt"], T["u_ml"][:, :, None, :]).astype(np.float32),
                        tidi_v=np.where(np.isfinite(T["v_mlt"]), T["v_mlt"], T["v_ml"][:, :, None, :]).astype(np.float32),
                        note=np.array("fit <= 2021: MLS v5 balance-wind month x band Fourier coefficients 34-80 km "
                                      "(|lat|<15 filled linearly) + TIDI month x lat x LST 82.5-90 km"))
    os.replace(tmp, path)
    print(f"wrote {path}: MLS days per month {days.tolist()}, filled bands {lat[filled].tolist()}")


if __name__ == "__main__":
    main()
