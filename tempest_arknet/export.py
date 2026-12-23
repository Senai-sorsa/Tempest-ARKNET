"""Write Tempest-ARKNET profiles out for other tools (same as earthgram/export.py)."""
from pathlib import Path

import pandas as pd

M_TO_FT = 1 / 0.3048
MS_TO_MPH = 1 / 0.44704


def openrocket_wind_csv(profile_df: pd.DataFrame, path: Path, altitude_ref: str = "msl", ground_m: float | None = None) -> Path:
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
    """
    if altitude_ref not in ("msl", "agl"):
        raise ValueError(f"altitude_ref must be 'msl' or 'agl', got {altitude_ref!r}")
    alt = profile_df["alt_m"]
    if altitude_ref == "agl":
        alt = alt - (float(alt.iloc[0]) if ground_m is None else float(ground_m))
    out = pd.DataFrame({
        "altitude": alt,
        "speed": profile_df["speed"],
        "direction": profile_df["dir_from"],
        "stddev": profile_df.get("speed_sd", 0.0),
    })
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(path, index=False, float_format="%.3f")
    return path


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
