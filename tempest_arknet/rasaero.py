"""V3 s2.07 (R-B3): RASAero II launch-site export, imperial units.

RASAero II keeps its atmosphere inputs in the design file's (.CDX1, XML) <LaunchSite> element, next to the rod settings:
    <Altitude> ft (site elevation, MSL)   <Pressure> inHg (sea-level altimeter setting)   <Temperature> deg F
    <WindSpeed> mph (one constant wind; RASAero II has no wind-by-height table)   <RodAngle> deg   <RodLength> ft
(tags as written by RASAero II itself, FileVersion 2; units from the RASAero II users manual's Launch Site inputs). This module
turns a Tempest profile frame into those four atmosphere numbers, writes them into a copy of the user's .CDX1 (rod settings and
the rocket untouched) or a bare <LaunchSite> fragment, and reads them back. Values are written with repr() precision, so
SI -> file -> SI is exact to float rounding (round-trip test 1e-9).
"""
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd

from tempest_weather_v2.weather_calc import altimeter_setting_hpa, drift_wind, station_pressure_hpa

FT = 0.3048
MPH = 0.44704
INHG_HPA = 33.86389            # hPa per inHg (NWS)
ATMOS = ("Altitude", "Pressure", "Temperature", "WindSpeed")


def to_imperial(elev_m, p_station_pa, t_k, wind_ms):
    """SI site values -> RASAero II LaunchSite numbers {Altitude ft, Pressure inHg altimeter setting, Temperature F, WindSpeed mph}."""
    a_hpa = float(altimeter_setting_hpa(p_station_pa / 100.0, elev_m))
    return {"Altitude": elev_m / FT, "Pressure": a_hpa / INHG_HPA, "Temperature": (t_k - 273.15) * 9.0 / 5.0 + 32.0,
            "WindSpeed": wind_ms / MPH}


def to_si(ls):
    """Inverse of to_imperial: -> (elev_m, p_station_pa, t_k, wind_ms)."""
    elev = ls["Altitude"] * FT
    p = float(station_pressure_hpa(ls["Pressure"] * INHG_HPA, elev)) * 100.0
    return elev, p, (ls["Temperature"] - 32.0) * 5.0 / 9.0 + 273.15, ls["WindSpeed"] * MPH


def launch_site(profile_df: pd.DataFrame, wind: str = "ground", **drift) -> dict:
    """RASAero II LaunchSite numbers from Profile.mean / MonteCarlo.run_profile(i) (lowest row = the site ground).
    wind="ground": the ground-row wind speed (RASAero's launch-site wind); wind="drift": the drift-equivalent uniform wind
    (weather_calc.drift_wind, descent-weighted vector mean to apogee; drift= apogee_m, main_m, v_drogue, v_main)."""
    g = profile_df.iloc[0]
    if wind == "ground":
        w = float(g["speed"])
    elif wind == "drift":
        z = profile_df["alt_m"].to_numpy(float) - float(g["alt_m"])
        w = float(drift_wind(profile_df["u"].to_numpy(float), profile_df["v"].to_numpy(float), z, **drift)[0][0])
    else:
        raise ValueError(f"wind must be 'ground' or 'drift', got {wind!r}")
    vals = to_imperial(float(g["alt_m"]), float(g["p"]), float(g["temp"]), w)
    if not all(np.isfinite(v) for v in vals.values()):
        raise ValueError(f"non-finite launch-site value {vals}")
    return vals


def _set(el, vals):
    for k in ATMOS:
        c = el.find(k)
        if c is None:
            c = ET.SubElement(el, k)
        c.text = repr(float(vals[k]))


def write_cdx1(vals: dict, template: Path, out: Path) -> Path:
    """Copy of the RASAero II design `template` with its LaunchSite atmosphere values replaced (rod and rocket kept). out != template."""
    template, out = Path(template), Path(out)
    if out.resolve() == template.resolve():
        raise ValueError("write to a new file, not over the template")
    tree = ET.ElementTree(ET.fromstring(template.read_text(encoding="utf-8-sig")))
    ls = tree.getroot().find("LaunchSite")
    if ls is None:
        raise ValueError(f"{template}: no <LaunchSite> element (not a RASAero II design file?)")
    _set(ls, vals)
    out.parent.mkdir(parents=True, exist_ok=True)
    tree.write(out, encoding="utf-8", xml_declaration=False)
    return out


def write_fragment(vals: dict, out: Path) -> Path:
    """A bare <LaunchSite> element with the four atmosphere values (for pasting or scripting)."""
    el = ET.Element("LaunchSite")
    _set(el, vals)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(el).write(out, encoding="utf-8", xml_declaration=False)
    return out


def read(path: Path) -> dict:
    """LaunchSite atmosphere values of a .CDX1 or a fragment file (imperial, as stored)."""
    root = ET.fromstring(Path(path).read_text(encoding="utf-8-sig"))
    ls = root if root.tag == "LaunchSite" else root.find("LaunchSite")
    return {k: float(ls.findtext(k)) for k in ATMOS}
