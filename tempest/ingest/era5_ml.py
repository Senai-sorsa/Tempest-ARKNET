"""ERA5 model-level reader for the V3 F1 18-80 km core (stage 2 data from scripts/global/fetch_v3_era5_ml.py).

Reads one GRIB file of t, u, v on model levels (top part of L137) + lnsp, computes the level pressures from the hybrid a / b
coefficients in the GRIB (pv), integrates the hypsometric equation upward (dry: q < 1e-5 kg/kg above ~110 hPa, the bottom
of the pulled levels) and fixes the unknown constant with an anchor geopotential at one pressure level (ERA5 z at 100 hPa,
scripts/global/fetch_v3_era5_z.py), then converts geopotential to geometric height and interpolates to fixed heights.
Full-level geopotential follows the IFS discretisation (alpha_k; ln 2 for the top level).  numpy + eccodes only.

    d = read("data/raw/era5_ml/2021/2021-01.grib")              # dict(time, level, lat, lon, t, u, v, lnsp, a, b)
    ph = half_pressure(d["a"], d["b"], np.exp(d["lnsp"]), d["level"])
    phi = full_geopotential(d["t"], ph)                             # relative to the bottom half level of the pull
    phi = anchor(phi, ph, z100 * 1.0, 10000.0)                      # z100: ERA5 geopotential (m2 s-2) at 100 hPa
    zg = geometric_height(phi)                                      # m above the geoid
    T18_80 = on_heights(zg, d["t"], np.arange(18e3, 80001, 1e3))
"""
import numpy as np

RD = 287.0597        # J kg-1 K-1, IFS dry-air gas constant
G0 = 9.80665         # m s-2, standard gravity (ERA5 geopotential height = phi / G0)
RE = 6371008.8       # m, mean Earth radius for geopotential -> geometric height


def read(path):
    """one GRIB file -> dict of arrays (nt, nl, nlat, nlon) for t, u, v, (nt, nlat, nlon) lnsp, plus a, b (nlev + 1,)."""
    import eccodes as ec
    msgs, lat, lon, pv = {}, None, None, None
    with open(path, "rb") as f:
        while True:
            g = ec.codes_grib_new_from_file(f)
            if g is None:
                break
            try:
                sn, lev = ec.codes_get(g, "shortName"), int(ec.codes_get(g, "level"))
                key = (int(ec.codes_get(g, "dataDate")), int(ec.codes_get(g, "dataTime")))
                nj, ni = ec.codes_get(g, "Nj"), ec.codes_get(g, "Ni")
                if lat is None:
                    lat = np.asarray(ec.codes_get_array(g, "distinctLatitudes"), float)
                    lon = np.asarray(ec.codes_get_array(g, "distinctLongitudes"), float)
                    pv = np.asarray(ec.codes_get_array(g, "pv"), float)
                    if ec.codes_get(g, "jScansPositively") == 0:
                        lat = lat[::-1] if lat[0] < lat[-1] else lat
                msgs[(sn, lev, key)] = np.asarray(ec.codes_get_values(g), float).reshape(nj, ni)
            finally:
                ec.codes_release(g)
    times = sorted({k[2] for k in msgs})
    levels = sorted({k[1] for k in msgs if k[0] == "t"})
    out = {"time": np.array([np.datetime64(f"{d // 10000:04d}-{d // 100 % 100:02d}-{d % 100:02d}T{t // 100:02d}:00")
                             for d, t in times]),
           "level": np.array(levels), "lat": lat, "lon": lon}
    for sn in ("t", "u", "v"):
        out[sn] = np.stack([np.stack([msgs[(sn, l, k)] for l in levels]) for k in times])
    out["lnsp"] = np.stack([msgs[("lnsp", 1, k)] for k in times])
    n = len(pv) // 2
    out["a"], out["b"] = pv[:n], pv[n:]
    return out


def half_pressure(a, b, ps, levels):
    """a, b (138,) hybrid coefficients of the half levels 0..137; ps (...,) Pa; levels (nl,) consecutive model levels
    (1-based, top first) -> (..., nl + 1) half-level pressures, index 0 = top of the first level."""
    levels = np.asarray(levels)
    if np.any(np.diff(levels) != 1):
        raise ValueError("levels must be consecutive, top first")
    k = np.arange(levels[0] - 1, levels[-1] + 1)
    return a[k] + b[k] * np.asarray(ps, float)[..., None]


def full_geopotential(t, ph):
    """t (..., nl, ...) is handled as (nt, nl, nlat, nlon) or (..., nl) with the level axis LAST in ph; here t has the level
    axis at position -3 (nt, nl, nlat, nlon) and ph (nt, nlat, nlon, nl + 1). Returns phi (nt, nl, nlat, nlon), relative to
    the bottom half level of the pulled block (phi_half = 0 there). Dry hypsometric, IFS alpha discretisation."""
    tl = np.moveaxis(np.asarray(t, float), -3, -1)                    # (nt, nlat, nlon, nl)
    nl = tl.shape[-1]
    lo, hi = ph[..., :-1], ph[..., 1:]                                # top and bottom half level of each full level
    with np.errstate(divide="ignore", invalid="ignore"):
        dln = np.where(lo > 0, np.log(hi / np.where(lo > 0, lo, 1.0)), np.nan)
        alpha = np.where(lo > 0, 1.0 - lo / (hi - lo) * dln, np.log(2.0))
    dphi = RD * tl * np.where(np.isfinite(dln), dln, 0.0)             # half-level increments (top level unused above)
    phih = np.zeros(tl.shape[:-1] + (nl + 1,))
    for k in range(nl - 1, -1, -1):
        phih[..., k] = phih[..., k + 1] + dphi[..., k]
    phif = phih[..., 1:] + alpha * RD * tl
    return np.moveaxis(phif, -1, -3)


def full_pressure(ph):
    """(..., nl + 1) half -> (..., nl) full-level pressure (mean of the bounding half levels)."""
    return 0.5 * (ph[..., :-1] + ph[..., 1:])


def anchor(phi, ph, phi_anchor, p_anchor):
    """shift phi (nt, nl, nlat, nlon) so that its value interpolated (linear in ln p) at p_anchor equals phi_anchor
    (nt, nlat, nlon) or a scalar. Raises if p_anchor is outside the pulled full levels anywhere."""
    pf = np.moveaxis(full_pressure(ph), -1, 0)                        # (nl, nt, nlat, nlon)
    f = np.moveaxis(phi, -3, 0)
    lp, la = np.log(pf), np.log(p_anchor)
    if np.any(lp[-1] < la) or np.any(lp[0] > la):
        raise ValueError("anchor pressure outside the pulled levels")
    k = np.clip(np.sum(lp < la, 0), 1, len(lp) - 1)                   # first level below the anchor
    l0, l1 = np.take_along_axis(lp, k[None] - 1, 0)[0], np.take_along_axis(lp, k[None], 0)[0]
    f0, f1 = np.take_along_axis(f, k[None] - 1, 0)[0], np.take_along_axis(f, k[None], 0)[0]
    at = f0 + (la - l0) / (l1 - l0) * (f1 - f0)
    return phi + np.expand_dims(np.asarray(phi_anchor, float) - at, -3)


def geometric_height(phi):
    """geopotential (m2 s-2) -> geometric height above the geoid (m), spherical Earth: z = RE H / (RE - H), H = phi / G0."""
    h = np.asarray(phi, float) / G0
    return RE * h / (RE - h)


def on_heights(z, x, zt):
    """z, x (nt, nl, nlat, nlon), z decreasing with level index -> (nt, len(zt), nlat, nlon), linear in z; NaN outside."""
    zt = np.asarray(zt, float)
    zz = np.moveaxis(z, 1, -1).reshape(-1, z.shape[1])[:, ::-1]
    xx = np.moveaxis(x, 1, -1).reshape(-1, x.shape[1])[:, ::-1]
    out = np.empty((len(zz), len(zt)))
    for i in range(len(zz)):
        out[i] = np.interp(zt, zz[i], xx[i], left=np.nan, right=np.nan)
    sh = (z.shape[0], z.shape[2], z.shape[3], len(zt))
    return np.moveaxis(out.reshape(sh), -1, 1)
