"""Earth-GRAM 2024b (GRAM Suite 2.1.1, NASA MSFC) driver for the rebuild bench: one GRAM run per case, M Monte Carlo profiles at the case's
44 heights above sea level, same trajectory convention as the 2016 driver (new_plan_kit/b9_earthgram_run.py: time 0, geocentric latitude).

The GRAM Suite and its data are NOT in the repo (licence + size). Point EARTHGRAM2024_DIR at a folder holding
    GRAM_Suite_2.1.1/GRAM Suite 2.1.1/GRAM/...      (the unzipped suite, Windows/EarthGRAM.exe)
    MERRA2data/{00Z,...,21Z,All Mean}/              (the 2-deg MERRA-2 monthly climatology bins)
    EarthGRAM_NCEPdata/NCEPdata/FixedBin/           (NCEP 1997-2015 monthly climatology)
Default: ~/EarthGRAM_local.

source "merra2": MERRA-2 climatology at the case's 3-hourly UTC slot (M2Hour = 0 -> from the input hour); "ncep": NCEP 1997-2015 at the
6-hourly slot (the 2016 setup, for a same-data check of the code change 2016 -> 2024b).
"""
import os
import shutil
import subprocess

import numpy as np
import pandas as pd

from b9_earthgram_run import geocentric

BASE = os.environ.get("EARTHGRAM2024_DIR", os.path.expanduser("~/EarthGRAM_local"))
SUITE = os.environ.get("EARTHGRAM_SUITE", "2.1.1")   # opt-in "2.2.0" = Earth-GRAM 2026 (same MERRA-2/NCEP data and namelist)
GRAM = os.path.join(BASE, f"GRAM_Suite_{SUITE}", f"GRAM Suite {SUITE}", "GRAM")
EXE = os.path.join(GRAM, "Windows", "EarthGRAM.exe")
OUTCOLS = {"u": "PerturbedEWWind_ms", "v": "PerturbedNSWind_ms", "T": "PerturbedTemperature_K"}

NAMELIST = """ $INPUT
  SpicePath = '{gram}/SPICE'
  DataPath = '{gram}/Earth/data'
  M2Path = '{base}/MERRA2data'
  NCEPPath = '{base}/EarthGRAM_NCEPdata/NCEPdata/FixedBin'
  ListFileName = 'out_LIST'
  ColumnFileName = 'out'
  Month = {mn}
  Day = {day}
  Year = {yr}
  Hour = {hr}
  Minute = 0
  Seconds = 0.0
  InitialRandomSeed = {seed}
  RandomPerturbationScale = 1.0
  HorizontalWindPerturbationScale = 1.0
  VerticalWindPerturbationScale = 1.0
  NumberOfMonteCarloRuns = {mc}
  AP = 16.3
  DailyF10 = 150.0
  MeanF10 = 150.0
  ThermosphereModel = 1
  M2Hour = 0
  M2MinimumLatitude = -90
  M2MaximumLatitude = 90
  M2MinimumLongitude = -180
  M2MaximumLongitude = 180
  UseNCEP = {ncep}
  NCEPYear = 9715
  NCEPHour = 0
  UseRRA = 0
  Patchy = 0
  SurfaceRoughness = -1
  InitializePerturbations = 0
  UseTrajectoryFile = 1
  TrajectoryFileName = 'trj.txt'
  EastLongitudePositive = 1
  UseAuxiliaryAtmosphere = 0
  FastModeOn = 1
  ExtraPrecision = 1
  UseLegacyOutputs = 0
 $END
"""


def _fc_lines(forecast):
    """RK2: namelist lines that switch on UseForecast, inserted after UseNCEP (None -> "", the namelist is unchanged)."""
    if not forecast:
        return ""
    if not os.path.exists(forecast):
        raise FileNotFoundError(f"UseForecast binary not found: {forecast}")
    d, f = os.path.split(os.path.abspath(forecast))
    return f"  UseForecast = 1\n  ForecastPath = '{d.replace(chr(92), '/')}'\n  ForecastFileName = '{f}'\n"


def _run(wd, nl, hts, lat, lon, mc, tag):
    """one EarthGRAM.exe call on the trajectory hts (m ASL) -> its output table (strings kept, e.g. '-nan(ind)')."""
    with open(os.path.join(wd, "trj.txt"), "w") as f:
        for z in hts:
            f.write(f"{0.0:10.3f} {z / 1000:10.4f} {lat:10.4f} {lon:10.4f}\n")
    with open(os.path.join(wd, "nl.txt"), "w") as f:
        f.write(nl)
    out = os.path.join(wd, "out.csv")
    if os.path.exists(out):
        os.remove(out)
    r = subprocess.run([EXE, "-file", "nl.txt"], capture_output=True, text=True, cwd=wd, timeout=1800)
    if r.returncode or not os.path.exists(out):
        raise RuntimeError(f"{tag}: Earth-GRAM 2024 failed (rc {r.returncode})\n{(r.stdout + r.stderr)[-800:]}")
    d = pd.read_csv(out, dtype={"Height_km": float})
    if len(d) != mc * len(hts):
        raise RuntimeError(f"{tag}: {len(d)} rows, expected {mc} x {len(hts)}")
    assert np.allclose(d["Height_km"].to_numpy().reshape(mc, -1), hts / 1000, atol=1e-3), f"{tag}: heights out of order"
    return d


def run_case24(i, row, hts_asl, source, mc, workroot, keep=False, forecast=None):
    """-> {"u","v","T"}: arrays (mc, len(hts_asl)) of perturbed (mean + perturbation) profiles.
    forecast (RK2, opt-in): path to a UseForecast binary (scripts/gfs_to_gram_bin.py); GRAM then takes its mean from the forecast
    and keeps its climatological perturbations (UseForecast = 1). None = the climate run, namelist unchanged."""
    assert source in ("merra2", "ncep"), source
    if not os.path.exists(EXE):
        raise SystemExit(f"Earth-GRAM 2024 not found at {EXE}: set EARTHGRAM2024_DIR")
    wd = os.path.join(workroot, f"{i:04d}")
    os.makedirs(wd, exist_ok=True)
    t = pd.Timestamp(row.time_utc)
    lat = geocentric(row.lat)
    lon = ((row.lon + 180) % 360) - 180
    nl = NAMELIST.format(gram=GRAM.replace("\\", "/"), base=BASE.replace("\\", "/"), mn=t.month, day=t.day, yr=t.year, hr=t.hour,
                         seed=1000 + 7919 * i, mc=mc, ncep=int(source == "ncep"))
    nl = nl.replace("  NCEPYear = ", _fc_lines(forecast) + "  NCEPYear = ", 1)
    hts = np.asarray(hts_asl, float)
    d = _run(wd, nl, hts, lat, lon, mc, f"case {i} ({row.case})")
    # GRAM 2024b MERRA-2 bug: a band of heights ~200-300 m above its surface (e.g. Perth 316-389 m ASL) returns NaN *mean* p/u/v, and the
    # AR(1) perturbation chain then carries the NaN to every height above. Fix: rerun without the NaN-mean heights, interpolate them back.
    get = lambda d: {v: pd.to_numeric(d[c], errors="coerce").to_numpy(float).reshape(mc, -1) for v, c in OUTCOLS.items()}
    num = lambda d, c: pd.to_numeric(d[c], errors="coerce").to_numpy(float).reshape(mc, -1)

    def flags(d):
        """heights that trigger a GRAM NaN. Bug 3 (MERRA-2): the small-scale T/p perturbation turns NaN at one height (e.g. Yakutat
        100 m, Cape Town 500 m); GRAM then clamps T and p to -90 % and the AR(1) chain keeps them there above -> drop the first NaN."""
        f = ~np.isfinite(num(d, "Pressure_Pa")[0])                                   # bug 2: NaN mean band (propagates up)
        sm = np.zeros((mc, len(f)), bool)
        for c in ("TempPertSmall_pct", "PresPertSmall_pct", "DensPertSmall_pct", "EWWindPertSmall_ms", "NSWindPertSmall_ms"):
            sm |= ~np.isfinite(num(d, c))
        for r in sm[sm.any(1)]:
            f[np.argmax(r)] = True
        if not f.any():
            f = ~np.isfinite(np.stack(list(get(d).values()))).all((0, 1))           # bug 1: e.g. McMurdo 20 m NaN WindCorrelation
        return f

    res, bad = get(d), flags(d)
    for k in range(6):   # a retry can expose another trigger (e.g. Antarctic T at the lowest 2 heights after a pressure-band retry)
        if not bad.any() or (~bad).sum() < 2:
            break
        d = _run(wd, nl, hts[~bad], lat, lon, mc, f"case {i} ({row.case}) retry {k + 1}")
        good, nb = get(d), flags(d)
        res = {v: np.stack([np.interp(hts, hts[~bad], g) for g in good[v]]) for v in good}   # ends: nearest value
        with open(os.path.join(workroot, "nan_band.log"), "a") as f:
            f.write(f"{i},{row.case},{','.join(f'{z:.0f}' for z in hts[bad])}\n")
        if not nb.any():
            break
        bad[np.flatnonzero(~bad)[nb]] = True
    else:
        if bad.any():
            raise RuntimeError(f"case {i} ({row.case}): GRAM NaN heights not resolved after 6 retries")
    if not np.isfinite(np.stack(list(res.values()))).all() or (abs(num(d, "TemperaturePerturbation_pct")) >= 89.99).any():
        raise RuntimeError(f"case {i} ({row.case}): NaN or -90 % clamped GRAM output left after retries")
    if not keep:
        shutil.rmtree(wd, ignore_errors=True)
    return res
