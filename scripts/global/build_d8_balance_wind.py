"""V3 stage 2 (0q0): MLS balance winds 16-97 km from the D8 Aura MLS v5 day files (geopotential height).

Per MLS day and pressure level (100 .. 0.001 hPa):
  1. screen profiles per the MLS v5 DQ document (GPH: status even, quality > 0.7, convergence < 2.0; the GPH
     convergence is not in the D8 files, so the T convergence < 1.03 is used - stricter; T status even too),
  2. bin by 5 deg latitude, least-squares fit of zonal waves 0..2 in longitude (one 4-sigma clip pass),
  3. zonal mean wind from gradient-wind balance  u^2 tan(phi)/a + f u + (g0/a) dZbar/dphi = 0
     (root that tends to geostrophy; radicand floored at 0), waves 1..2 geostrophic:
     u' = -(g0/(f a)) dZ'/dphi,  v' = (g0/(f a cos phi)) dZ'/dlambda,
  4. |lat| < 15 deg masked (f -> 0); geometric height of each level from the band zonal-mean Z.

Out (one npz, refuses to overwrite): day (yyyyddd), p_hpa, lat (band centres), uc / vc (nday, nlev, nlat, 5):
Fourier coefficients [mean, cos1, sin1, cos2, sin2] of u and v (m/s), z_km (geometric, zonal mean),
n (profiles per band), plus  winds_at()  to evaluate u, v at any (lat, lon).  Years <= 2023 only.

Run: python -I scripts/global/build_d8_balance_wind.py [--years 2004 2023] [--out data/kit/v3/d8/balance_wind_v1.npz]
     python -I scripts/global/build_d8_balance_wind.py --test
"""
import argparse
import glob
import os
import sys

import numpy as np

G0 = 9.80665
A = 6.371e6
OMEGA = 7.292115e-5
R_GEOID = 6356766.0                       # m, geopotential -> geometric height
LAST_YEAR = 2023
P_TOP, P_BOT = 0.001, 100.0               # hPa, inside the 261-0.001 hPa useful GPH range
LAT_EDGES = np.arange(-85.0, 85.0 + 0.1, 5.0)
LAT_C = 0.5 * (LAT_EDGES[:-1] + LAT_EDGES[1:])
EQ_MASK = 15.0
MIN_N = 20
FILL = -999.0


def screen(d):
    """Boolean profile mask per MLS v5 DQ (GPH + T flags)."""
    ok = (d["gph_status"] % 2 == 0) & (d["gph_quality"] > 0.7)
    ok &= (d["status"] % 2 == 0) & (d["convergence"] < 1.03)
    ok &= np.isfinite(d["lat"]) & np.isfinite(d["lon"])
    return ok


def fit_waves(lon_rad, z, dlat=None):
    """LSQ zonal waves 0..2 (+ in-band latitude slope, so the mean sits at the band centre)
    -> coefficients [mean, c1, s1, c2, s2]; 4-sigma clip passes."""
    cols = [np.ones_like(lon_rad), np.cos(lon_rad), np.sin(lon_rad), np.cos(2 * lon_rad), np.sin(2 * lon_rad)]
    if dlat is not None:
        cols.append(dlat)
    X = np.stack(cols, 1)
    keep = np.ones(len(z), bool)
    for _ in range(2):
        if keep.sum() < MIN_N:
            return None
        c, *_ = np.linalg.lstsq(X[keep], z[keep], rcond=None)
        r = z - X @ c
        sd = np.std(r[keep])
        new = np.abs(r) <= 4 * sd if sd > 0 else keep
        if (new == keep).all():
            break
        keep = new
    return c[:5] if keep.sum() >= MIN_N else None


def band_coeffs(lat, lon, gph):
    """gph (n, nlev) -> Zc (nlev, nlat, 5), n per band."""
    nlev = gph.shape[1]
    Zc = np.full((nlev, len(LAT_C), 5), np.nan)
    nb = np.zeros(len(LAT_C), int)
    lon_r = np.deg2rad(lon)
    for j in range(len(LAT_C)):
        sel = (lat >= LAT_EDGES[j]) & (lat < LAT_EDGES[j + 1])
        nb[j] = sel.sum()
        if nb[j] < MIN_N:
            continue
        for k in range(nlev):
            zk = gph[sel, k]
            good = np.isfinite(zk) & (zk > FILL)
            c = fit_waves(lon_r[sel][good], zk[good].astype(float), (lat[sel][good] - LAT_C[j]) / 5.0)
            if c is not None:
                Zc[k, j] = c
    return Zc, nb


def balance(Zc, lat_c=LAT_C):
    """Zc (nlev, nlat, 5) geopotential-height Fourier coefficients -> uc, vc (nlev, nlat, 5)."""
    phi = np.deg2rad(lat_c)
    dZ = np.gradient(Zc, phi, axis=1)                         # NaN neighbours propagate -> NaN
    f = 2 * OMEGA * np.sin(phi)
    cphi = np.cos(phi)
    with np.errstate(divide="ignore", invalid="ignore"):
        ug = -(G0 / (f * A))[None, :, None] * dZ              # geostrophic, all 5 coefficients
        u0 = ug[..., 0]
        rad = np.maximum(1 + 4 * u0 / (2 * OMEGA * A * cphi)[None, :], 0.0)
        ugr = 2 * u0 / (1 + np.sqrt(rad))                     # gradient-wind zonal mean
        k = np.array([0, 1, 1, 2, 2])
        fac = (G0 / (f * A * cphi))[None, :, None] * k[None, None, :]
        # dZ'/dlambda: c cos(k l) + s sin(k l) -> k(-c sin + s cos): cos coef = k s, sin coef = -k c
        vc = np.zeros_like(Zc)
        vc[..., 1] = fac[..., 1] * Zc[..., 2]
        vc[..., 2] = -fac[..., 2] * Zc[..., 1]
        vc[..., 3] = fac[..., 3] * Zc[..., 4]
        vc[..., 4] = -fac[..., 4] * Zc[..., 3]
    uc = ug.copy()
    uc[..., 0] = ugr
    eq = np.abs(lat_c) < EQ_MASK
    uc[:, eq] = np.nan
    vc[:, eq] = np.nan
    vc[np.isnan(Zc)] = np.nan
    return uc, vc


def winds_at(uc, vc, lat_c, lat, lon):
    """Evaluate u, v (..., nlev) at points: linear in band latitude, Fourier in longitude."""
    lat = np.atleast_1d(np.asarray(lat, float))
    lon_r = np.deg2rad(np.atleast_1d(np.asarray(lon, float)))
    B = np.stack([np.ones_like(lon_r), np.cos(lon_r), np.sin(lon_r), np.cos(2 * lon_r), np.sin(2 * lon_r)], -1)
    j = np.clip(np.searchsorted(lat_c, lat) - 1, 0, len(lat_c) - 2)
    w = np.clip((lat - lat_c[j]) / (lat_c[j + 1] - lat_c[j]), 0, 1)
    out = []
    for c in (uc, vc):                                        # c: (nlev, nlat, 5)
        cj = (1 - w)[:, None, None] * c[:, j].transpose(1, 0, 2) + w[:, None, None] * c[:, j + 1].transpose(1, 0, 2)
        out.append(np.einsum("plk,pk->pl", cj, B))
    return out[0], out[1]


def build_day(path, lev):
    d = np.load(path, allow_pickle=False)
    ok = screen(d)
    gph = d["gph_m"][ok][:, lev].astype(float)
    Zc, nb = band_coeffs(d["lat"][ok].astype(float), d["lon"][ok].astype(float) % 360.0, gph)
    uc, vc = balance(Zc)
    zbar = Zc[..., 0]
    z_km = (R_GEOID * zbar / (R_GEOID - zbar)) / 1000.0
    return uc, vc, z_km, nb


def selftest():
    # gradient-wind solid body u = U0 cos(phi): Z = Z0 - (Omega a U0 + U0^2/2) sin^2(phi) / g0, plus a wave 1
    U0, Z0, Aw = 60.0, 50e3, 300.0
    rng = np.random.default_rng(0)
    n = 6000
    lat = np.rad2deg(np.arcsin(rng.uniform(-0.99, 0.99, n)))
    lon = rng.uniform(0, 360, n)
    phi, lam = np.deg2rad(lat), np.deg2rad(lon)
    zbar = Z0 - (OMEGA * A * U0 + U0 ** 2 / 2) * np.sin(phi) ** 2 / G0
    zw = Aw * np.cos(phi) ** 2 * np.sin(lam)
    gph = np.stack([zbar + zw, zbar + 2 * zw], 1)
    Zc, nb = band_coeffs(lat, lon, gph)
    uc, vc = balance(Zc)
    # zonal mean at |lat| in [20, 75]
    m = (np.abs(LAT_C) > 20) & (np.abs(LAT_C) < 75)
    err = np.nanmax(np.abs(uc[0, m, 0] - U0 * np.cos(np.deg2rad(LAT_C[m]))))
    assert err < 0.5, f"gradient wind error {err}"
    # wave-1 v: v' = g0/(f a cos phi) * Aw cos^2 phi cos(lam)
    la, lo = np.array([45.0, -50.0]), np.array([0.0, 0.0])
    u, v = winds_at(uc, vc, LAT_C, la, lo)
    vt = G0 / (2 * OMEGA * np.sin(np.deg2rad(la)) * A) * Aw * np.cos(np.deg2rad(la))
    assert np.allclose(v[:, 0], vt, rtol=0.03), (v[:, 0], vt)
    assert np.allclose(v[:, 1], 2 * vt, rtol=0.03)
    assert np.isnan(uc[0, np.abs(LAT_C) < EQ_MASK]).all()
    # screening
    d = {"gph_status": np.array([0, 1, 0, 0]), "gph_quality": np.array([1.0, 1.0, 0.5, 1.0]),
         "status": np.array([0, 0, 0, 0]), "convergence": np.array([1.0, 1.0, 1.0, 1.1]),
         "lat": np.zeros(4), "lon": np.zeros(4)}
    assert screen(d).tolist() == [True, False, False, False]
    print(f"selftest ok (gradient-wind err {err:.3f} m/s, wave-1 v {v[0, 0]:.2f} vs {vt[0]:.2f})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="data/raw/sat_d8/mls")
    ap.add_argument("--years", type=int, nargs=2, default=(2004, LAST_YEAR))
    ap.add_argument("--out", default="data/kit/v3/d8/balance_wind_v1.npz")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.test:
        selftest()
        return
    if a.years[1] > LAST_YEAR:
        sys.exit("years > 2023 refused")
    if os.path.exists(a.out):
        sys.exit(f"{a.out} exists; pick a new tag")
    files = sorted(f for f in glob.glob(os.path.join(a.src, "*.npz"))
                   if a.years[0] <= int(os.path.basename(f)[:4]) <= a.years[1])
    if not files:
        sys.exit("no MLS day files")
    p = np.load(files[0])["p_hpa"].astype(float)
    lev = np.where((p >= P_TOP * 0.999) & (p <= P_BOT * 1.001))[0]
    days, U, V, Zk, N = [], [], [], [], []
    for i, f in enumerate(files):
        y, ddd = os.path.basename(f)[:-4].split("_")
        uc, vc, z_km, nb = build_day(f, lev)
        days.append(int(y) * 1000 + int(ddd))
        U.append(uc.astype(np.float32)); V.append(vc.astype(np.float32))
        Zk.append(z_km.astype(np.float32)); N.append(nb)
        if i % 20 == 0:
            print(f"{i + 1}/{len(files)} {y}_{ddd} u0 range at 1 hPa "
                  f"{np.nanmin(uc[np.argmin(abs(p[lev] - 1)), :, 0]):.0f}..{np.nanmax(uc[np.argmin(abs(p[lev] - 1)), :, 0]):.0f}",
                  flush=True)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    tmp = a.out + ".part.npz"
    np.savez_compressed(tmp, day=np.array(days), p_hpa=p[lev], lat=LAT_C, uc=np.stack(U), vc=np.stack(V),
                        z_km=np.stack(Zk), n=np.stack(N),
                        note="MLS v5 GPH gradient (zonal mean) + geostrophic (waves 1-2) winds; |lat|<15 masked")
    os.replace(tmp, a.out)
    print(f"wrote {a.out}: {len(days)} days, {len(lev)} levels {p[lev][0]:.0f}-{p[lev][-1]:.3f} hPa")


if __name__ == "__main__":
    main()
