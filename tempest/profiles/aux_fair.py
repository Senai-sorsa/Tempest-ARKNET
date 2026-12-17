"""V3-05 (row 0ov): fair a measured (auxiliary) profile into model columns, Earth-GRAM AuxAtmosphere style (opt-in).

    from tempest.profiles.aux_fair import fair_auxiliary_profile
    new = fair_auxiliary_profile(z, cols, z_obs, obs)            # cols {var: (n, k) or (k,)}, obs {var: (m,)}

Inside the observed height range the columns follow the observation; above its top (and below its bottom) a cosine
weight w = (1 + cos(pi d / fair_m)) / 2, d = distance outside the range, fades the pull to 0 over fair_m (default 5 km,
as GRAM's fairing to the model above an auxiliary profile). mode="shift" (default) moves every run by (obs - run mean),
so the ensemble spread is kept; mode="replace" sets every run to the observation inside the range (spread collapses
there, as a single measured profile). NaN observations are dropped per variable. Pressure / density are faired in log.
tempest.output.global_atmosphere.aux_override (F2, linear 1 km taper, gridded 179-column output) is unchanged.
"""
import numpy as np

LOG_VARS = ("p", "rho")


def fair_weight(z, z_lo, z_hi, fair_m=5000.0):
    z = np.asarray(z, float)
    d = np.maximum(z_lo - z, z - z_hi).clip(min=0.0)
    return np.where(d >= fair_m, 0.0, 0.5 * (1 + np.cos(np.pi * np.minimum(d, fair_m) / fair_m)))


def fair_auxiliary_profile(z, cols, z_obs, obs, fair_m=5000.0, mode="shift"):
    if mode not in ("shift", "replace"):
        raise ValueError("mode must be 'shift' or 'replace'")
    if fair_m <= 0:
        raise ValueError("fair_m must be positive")
    z = np.asarray(z, float)
    out = dict(cols)
    for v, x in obs.items():
        if v not in cols:
            raise ValueError(f"obs variable {v!r} not in the columns")
        zo, xo = np.asarray(z_obs, float), np.asarray(x, float)
        ok = np.isfinite(zo) & np.isfinite(xo)
        zo, xo = zo[ok], xo[ok]
        if zo.size < 2 or np.any(np.diff(zo) <= 0):
            raise ValueError(f"obs[{v!r}]: needs >= 2 finite values at increasing heights")
        lg = v in LOG_VARS
        if lg and (xo <= 0).any():
            raise ValueError(f"obs[{v!r}] must be positive")
        c = np.asarray(cols[v], float)
        c2 = np.atleast_2d(np.log(c) if lg else c)
        target = np.interp(z, zo, np.log(xo) if lg else xo)
        w = fair_weight(z, zo[0], zo[-1], fair_m)
        if mode == "shift":
            new = c2 + w * (target - c2.mean(0))
        else:
            new = (1 - w) * c2 + w * target
        new = np.exp(new) if lg else new
        out[v] = new.reshape(c.shape)
    return out


GRAM_STYLE_COLUMNS = {"alt_m": "Height_m", "temp": "Temperature_K", "p": "Pressure_Pa", "rho": "Density_kgm3",
                      "u": "EastWind_ms", "v": "NorthWind_ms", "w": "VerticalWind_ms", "rh": "RelHumidity_pct",
                      "sos": "SpeedOfSound_ms", "temp_sd": "TemperatureSD_K", "p_sd": "PressureSD_Pa",
                      "rho_sd": "DensitySD_kgm3", "u_sd": "EastWindSD_ms", "v_sd": "NorthWindSD_ms"}


def gram_style_csv(profile_df, path, lat=None, lon=None):
    """Profile.mean (or any frame with those columns) -> CSV with GRAM-style named, unit-suffixed columns (one row per
    height; columns that are missing are skipped). Names are descriptive, not a byte copy of any GRAM file format."""
    import pandas as pd
    from pathlib import Path
    keep = [c for c in GRAM_STYLE_COLUMNS if c in profile_df.columns]
    out = profile_df[keep].rename(columns=GRAM_STYLE_COLUMNS)
    if lat is not None:
        out.insert(1, "Latitude_deg", float(lat))
    if lon is not None:
        out.insert(2 if lat is not None else 1, "Longitude_deg", float(lon))
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(path, index=False, float_format="%.6g")
    return path
