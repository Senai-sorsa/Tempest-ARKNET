"""T34 vortex driver: vx50 = polar-cap (60-90 deg) 50 hPa T anomaly (K) of a latitude's hemisphere for a month, vs the 1991-2020 calendar-month mean.
Table from scripts/global/vortex_index.py (ERA5 store, years <= 2025)."""
import os

import numpy as np
import pandas as pd

INDEX = "data/raw/indices_vortex/polar_cap_era5.csv"
INDEX_DAILY = "data/raw/indices_vortex/polar_cap_era5_daily.csv"  # T38, scripts/global/vortex_index.py --daily
INDEX_JET = "data/raw/indices_vortex/jet_u300_era5_daily.csv"  # T43b, scripts/global/vortex_index.py --jet
AM_DIR = "data/raw/dl_cpc_ao"   # CPC daily AO / AAO, cut to 1991-2025 at download


def vx_table(path=INDEX, kind="T"):  # kind "U": T37 ux50 = 50 hPa zonal-mean u anomaly at 55-65 deg (m/s), vortex strength
    """{(hemisphere 'N'/'S', 'YYYY-MM'): anomaly K}; climatology from 1991-2020 only."""
    d = pd.read_csv(path)
    d = d[d.month.str[:4].astype(int) <= 2025]  # audit AUD-051: 2026 is the locked final-test window (as am_table / ad_table / ix_table)
    d["m"] = d.month.str[5:].astype(int)
    base = d[d.month.str[:4].astype(int) <= 2020]
    out = {}
    for hem, col in ((("N", "T50_NH"), ("S", "T50_SH")) if kind == "T" else (("N", "U50_60N"), ("S", "U50_60S"))):
        a = d[col] - d.m.map(base.groupby("m")[col].mean())
        out.update({(hem, mo): float(v) for mo, v in zip(d.month, a)})
    return out


def vx50(lat, times, table=None, lag=0):  # lag: months back (T34b vx50_l1 = last month's value, known at forecast time)
    """vx50 for arrays of latitude and times (anything pandas reads); NaN where the month is outside the table."""
    table = vx_table() if table is None else table  # audit AUD-063: {} read the CSV
    mo = (pd.DatetimeIndex(pd.to_datetime(np.asarray(times))).to_period("M") - lag).strftime("%Y-%m")
    return np.array([table.get(("N" if la >= 0 else "S", m), np.nan) for la, m in zip(np.asarray(lat), mo)], np.float32)


def am_table(d=AM_DIR):
    """T37 annular mode: {(hem, 'YYYY-MM'): monthly mean of the CPC daily AO (N) / AAO (S)}; already standardised, no anomaly step."""
    out = {}
    for hem, f in (("N", "ao_daily_1991_2025.txt"), ("S", "aao_daily_1991_2025.txt")):
        x = pd.read_fwf(os.path.join(d, f), widths=[4, 3, 3, 7], header=None, names=["y", "m", "d", "v"])  # fixed width: "2003  4 30-99.000"
        x = x[(x.v > -90) & (x.y <= 2025)]
        out.update({(hem, f"{y:04d}-{m:02d}"): float(v) for (y, m), v in x.groupby(["y", "m"]).v.mean().items()})
    return out


def vd_table(path=INDEX_DAILY, window=10, gap=5, cols=("T50_NH", "T50_SH")):  # T43b uj: cols U300_NH / U300_SH (m/s)
    """T38 sub-monthly vortex: {(hem, 'YYYY-MM-DD'): mean polar-cap 50 hPa T anomaly (K) over the `window` days ending `gap` days
    before that date} (known at run time, ERA5T lags ~5 days). Anomaly vs a 31-day-smoothed 1991-2020 day-of-year mean."""
    d = pd.read_csv(path, parse_dates=["date"]).set_index("date")
    d = d[d.index.year <= 2025].asfreq("D")  # audit AUD-051: 2026 is locked
    doy = np.minimum(d.index.dayofyear, 365)  # Feb 29 / Dec 31 of leap years share day 365
    out = {}
    for hem, col in zip("NS", cols):
        clim = d[col][d.index.year <= 2020].groupby(doy[d.index.year <= 2020]).mean()
        clim = pd.concat([clim.iloc[-15:], clim, clim.iloc[:15]]).rolling(31, center=True).mean().iloc[15:-15]  # circular smoothing
        a = (d[col] - clim.reindex(doy).to_numpy()).rolling(window, min_periods=window - 2).mean().shift(gap)
        out.update({(hem, k): float(v) for k, v in zip(d.index.strftime("%Y-%m-%d"), a) if np.isfinite(v)})
    return out


def ad_table(d=AM_DIR, window=5, gap=2):
    """T43 daily annular mode: {(hem, 'YYYY-MM-DD'): mean CPC daily AO (N) / AAO (S) over the `window` days ending `gap` days before
    that date} (same timing as vf50; CPC posts these daily). Already standardised, no anomaly step."""
    out = {}
    for hem, f in (("N", "ao_daily_1991_2025.txt"), ("S", "aao_daily_1991_2025.txt")):
        x = pd.read_fwf(os.path.join(d, f), widths=[4, 3, 3, 7], header=None, names=["y", "m", "d", "v"])
        x = x[(x.v > -90) & (x.y <= 2025)]
        v = pd.Series(x.v.to_numpy(), pd.to_datetime(dict(year=x.y, month=x.m, day=x.d))).asfreq("D")
        a = v.rolling(window, min_periods=window - 1).mean().shift(gap)
        out.update({(hem, k): float(w) for k, w in zip(v.index.strftime("%Y-%m-%d"), a) if np.isfinite(w)})
    return out


IX_DIR = "data/raw/indices_i17"   # GX-I17c: CPC daily NAO / PNA (csv) and BoM RMM (rmm.txt), downloaded for I17


def ix_table(name, d=IX_DIR, window=5, gap=2, last_year=2025):
    """GX-I17c opt-in daily teleconnection index: {(hem, 'YYYY-MM-DD'): `window`-day mean ending `gap` days before that date} (vf50 / ad
    timing), standardised on 1991-2020. One global value: the same for N and S. name in nao, pna, rmm1, rmm2. Rows after `last_year`
    are dropped on read (2026 lock)."""
    if name in ("nao", "pna"):
        x = pd.read_csv(os.path.join(d, f"{name}_daily.csv"))
        y, m, dd, v = (x.iloc[:, i].to_numpy() for i in range(4))
    else:
        x = pd.read_csv(os.path.join(d, "rmm.txt"), sep=r"\s+", skiprows=2, header=None, usecols=[0, 1, 2, 3, 4])
        y, m, dd, v = x[0].to_numpy(), x[1].to_numpy(), x[2].to_numpy(), x[3 if name == "rmm1" else 4].to_numpy(float)
        v = np.where(np.abs(v) > 100, np.nan, v)   # 1e36 / 999 = missing
    k = (y <= last_year) & (y >= 1979)
    s = pd.Series(v[k].astype(float), pd.to_datetime(dict(year=y[k], month=m[k], day=dd[k]))).groupby(level=0).first().asfreq("D")
    ref = s["1991":"2020"]
    s = (s - ref.mean()) / ref.std()
    a = s.rolling(window, min_periods=window - 2).mean().shift(gap)
    out = {}
    for day, w in zip(s.index.strftime("%Y-%m-%d"), a):
        if np.isfinite(w):
            out[("N", day)] = out[("S", day)] = float(w)
    return out


TABLES = {"vd50": vd_table, "vf50": lambda: vd_table(window=5, gap=2), "vx50": vx_table, "ux50": lambda: vx_table(kind="U"), "am": am_table,
          "ad": ad_table, "uj": lambda: vd_table(INDEX_JET, window=5, gap=2, cols=("U300_NH", "U300_SH")),
          # AUD-E1 opt-in: same as vf50 / uj but ending 5 days back, the ERA5T operational availability (audit S1-004)
          "vf50g5": lambda: vd_table(window=5, gap=5), "ujg5": lambda: vd_table(INDEX_JET, window=5, gap=5, cols=("U300_NH", "U300_SH")),
          # AUD-E3 opt-in: a second gap-5-honest vortex column 5 days older, so the model can see the tendency
          "vf50g10": lambda: vd_table(window=5, gap=10),
          # GX-I17c opt-in: daily NAO / PNA / MJO RMM1-2 (I17 / I17b analog gain beyond ad)
          "ixnao": lambda: ix_table("nao"), "ixpna": lambda: ix_table("pna"), "ixrmm1": lambda: ix_table("rmm1"), "ixrmm2": lambda: ix_table("rmm2")}
DAILY = ("vd50", "vf50", "ad", "uj", "vf50g5", "ujg5", "vf50g10", "ixnao", "ixpna", "ixrmm1", "ixrmm2")   # day-keyed tables; T42 vf50 = 5-day mean ending 2 days before (faster than T38 vd50); T43 ad = daily AO / AAO


def parse(name):
    """input column name -> (table, lag months): 'vx50' -> ('vx50', 0), 'ux50_l1' -> ('ux50', 1), 'am_l1' -> ('am', 1)."""
    base, _, lag = name.partition("_l")
    if base not in TABLES or not (lag == "" or lag.isdigit()):
        raise ValueError(f"not a vortex input: {name}")
    if base in DAILY and lag:
        raise ValueError(f"{base} already carries its own day gap: no _l lag")
    return base, int(lag or 0)


def lookup(name, lat, times, table=None):
    """value of input column `name` (see parse) for arrays of latitude and times; NaN outside the table."""
    base, lag = parse(name)
    table = TABLES[base]() if table is None else table
    if base in DAILY:  # keyed by day, no month lag
        day = pd.DatetimeIndex(pd.to_datetime(np.asarray(times))).strftime("%Y-%m-%d")
        return np.array([table.get(("N" if la >= 0 else "S", k), np.nan) for la, k in zip(np.asarray(lat), day)], np.float32)
    return vx50(lat, times, table, lag)
