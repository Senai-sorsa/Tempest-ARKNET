"""Write Tempest-ARKNET profiles out for other tools (same as earthgram/export.py)."""
from pathlib import Path

import numpy as np
import pandas as pd

M_TO_FT = 1 / 0.3048
MS_TO_MPH = 1 / 0.44704


def openrocket_wind_csv(profile_df: pd.DataFrame, path: Path, altitude_ref: str = "msl", ground_m: float | None = None,
                        stddev: str = "spread", day: bool | None = None) -> Path:
    """Multi-level wind table for OpenRocket's wind-profile CSV import (OpenRocket 24.12+, multi-level wind model).

    `profile_df` is Profile.mean, Profile.sigma(k) or MonteCarlo.run_profile(i).
    Columns: altitude (m), speed (m/s), direction (deg, blowing FROM),
    standard deviation (m/s; 0 when the frame has none): the importer's default column
    names and units (SI, degrees). V3 s2.06 (R-B2): the CSV carries no height reference;
    OpenRocket applies the wind model's "altitude reference" setting (MSL by default,
    AGL selectable; MultiLevelPinkNoiseWindModel.getWindVelocity). altitude_ref="msl"
    (default, unchanged output) writes heights above MSL for the default setting;
    altitude_ref="agl" writes heights above the launch ground for the AGL setting
    (ground_m, default the frame's lowest row, which is the site ground in profile frames).
    stddev="spread" (default, unchanged output): the frame's speed_sd, the spread between days / runs. stddev="gust" (s1.224 +
    mr.12, opt-in): the gust sd within one flight, which is what OpenRocket's column means (gust_sigma; needs day=True / False).
    """
    if stddev not in ("spread", "gust"):
        raise ValueError(f"stddev must be 'spread' or 'gust', got {stddev!r}")
    if altitude_ref not in ("msl", "agl"):
        raise ValueError(f"altitude_ref must be 'msl' or 'agl', got {altitude_ref!r}")
    alt = profile_df["alt_m"]
    if altitude_ref == "agl":
        alt = alt - (float(alt.iloc[0]) if ground_m is None else float(ground_m))
    out = pd.DataFrame({
        "altitude": alt,
        "speed": profile_df["speed"],
        "direction": profile_df["dir_from"],
        "stddev": profile_df.get("speed_sd", 0.0) if stddev == "spread" else gust_sigma(profile_df, day, ground_m),
    })
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(path, index=False, float_format="%.3f")
    return path


def gust_sigma(profile_df: pd.DataFrame, day: bool, ground_m: float | None = None) -> np.ndarray:
    """Along-wind gust sd (m/s) at each row of one profile: sigma_u of tempest.gust.turbulence.profile_scales (Dryden form).

    day: True when the sun heats the ground (local daytime), False at night. Heights above ground_m (default: the lowest row).
    The ground row of a frame carries the 10 m wind, so it stands in as the 10 m level; with a 10 m row (low_rows=True) that
    row is used and the ground repeats it.
    """
    from tempest.gust.turbulence import profile_scales
    if day is None:
        raise ValueError("the gust sd needs day=True (local daytime) or day=False")
    miss = [c for c in ("alt_m", "u", "v", "temp") if c not in profile_df]
    if miss:
        raise ValueError(f"the gust sd needs columns {miss} in the profile")
    z = profile_df["alt_m"].to_numpy(float)
    z = z - (z[0] if ground_m is None else float(ground_m))
    if len(z) < 3 or z[0] < -1e-6 or (np.diff(z) <= 0).any():
        raise ValueError("the gust sd needs at least 3 rows, increasing, none below the ground")
    k = 1 if z[0] < 10.0 and z[1] <= 10.0 + 1e-6 else 0    # a real 10 m row is there: leave the ground row out
    z = np.r_[max(z[k], 10.0), z[k + 1:]]
    u, v, T = (profile_df[c].to_numpy(float)[k:] for c in ("u", "v", "temp"))
    s = profile_scales(z, u[None], v[None], T[None], day=bool(day))["sigma_u"][0]
    return np.r_[np.full(k, s[0]), s]


def summary_table(profile_df: pd.DataFrame, every_m: float = 1000) -> pd.DataFrame:
    """Rows roughly every `every_m` metres, with altitude also in ft and speed in mph, for printing."""
    alts = profile_df["alt_m"]
    rem = (alts - alts.iloc[0]) % every_m
    keep = (rem.round(6) == 0) | ((every_m - rem).round(6) == 0)       # audit AUD-017: 30.48-m multiples left a remainder of every_m - 1e-13
    t = profile_df[keep].copy()
    t.insert(1, "alt_ft", t["alt_m"] * M_TO_FT)
    if "speed" in t:
        t["speed_mph"] = t["speed"] * MS_TO_MPH
    return t
