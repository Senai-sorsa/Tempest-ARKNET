# Handover 2026-12-05: process the GRUAN GDP radiosonde download

## What exists (download is COMPLETE, do not re-download)

- `data/raw/dl_gruan/` holds 20,349 NetCDF-4 files, 48 GB in total. It was downloaded from gruan.org on 2026-12-05.
  - `RS41-GDP.1/`: 10,794 files, 42 GB, about 4 MB each.
  - `RS92-GDP.2/`: 9,555 files, 6.5 GB, about 0.6 MB each.
- Layout: `data/raw/dl_gruan/<PRODUCT>/<SITE>/<YEAR>/<SITE>_2_<PRODUCT>_<ver>_<YYYYMMDD>T<HHMMSS>_<v-vvv-vvv>.nc`.
  - Example: `RS92-GDP.2/LIN-RS-01/2013/LIN-RS-01_2_RS92-GDP_002_20131107T000000_1-000-001.nc`.
  - The stamp in the filename is the nominal launch time in UTC.
- `data/raw/dl_gruan/SOURCE.txt` is the manifest. It gives the date, the filters, and the file count for every site and year. Read it first.
- Subsample: at most 80 flights per site-year, evenly spaced in time. Years are limited to 2023 or earlier. EDT products and RS92-GDP.1 are excluded.
- Sites: BAR-RS-01/02, BEL, BOU, CAB, DAR, GRA, GVN, LAU, LIN, MAN, NAU, NYA, PAY, PMO, POT, REU, SGP, SOD-RS-01/02, TAT, TEN. RS41 has a similar list; see SOURCE.txt. Most sites are far from the Tempest domain.
- Every file was checked to start with the HDF5 signature before it was saved, but no file has been opened for content checks. Expect a few broken files and catch the errors per file.
- **30 flights exist in two versions**, for example `_1-000-001` and `_2-000-001` with the same site and time stamp. Keep the highest version only.
- Downloader: `scripts/download_gruan.py` (not committed yet). Do not run it again; the login cookie will have expired.
- `data/raw/gruan_cookie.txt` is a secret. It is gitignored. Never commit, print or upload it.

## Why we have it (New_Plan.md, item T8)

GRUAN gives reference soundings with **measured uncertainty for each level**. The goal is an error model: split a score into the tool's error and the balloon's own error. Because the sites are far from ours, use them **only for the error model**, not as training or verification targets.

## Reader

- netCDF4 1.7.5.1 and cftime are installed in the global Python 3.12.
- Run without `python -I`. netCDF4 needs `packaging` from the user site-packages, and `-I` hides that folder.
- `xarray` also works if it is installed, but plain netCDF4 uses less memory. Open each file, read only the variables you need, then close it.

## Variables (read from sample files; the two products differ)

**RS41-GDP.1** (one dimension, `time`, about 5,000 levels; about 200 variables, most of them not needed):

| Quantity | Variable | Units | Uncertainty |
|---|---|---|---|
| Time | `time` | seconds since launch, as a units string | |
| Pressure | `press` | hPa | `press_uc` |
| Temperature | `temp` | K | `temp_uc` |
| Relative humidity | `rh` | **percent** | `rh_uc` |
| Wind | `wspeed`, `wdir`, `wzon` (u), `wmeri` (v) | m/s, degrees | `wspeed_uc`, `wzon_uc`, `wmeri_uc` |
| Height | `alt`, `alt_amsl`, `alt_gph` | m | `alt_uc` |
| Position | `lat`, `lon` | degrees | |

- Station position: attributes `g.MeasurementSystem.Latitude`, `.Longitude` and `.Altitude`. These are strings with units, for example `"71.3233 °N"`, so take the first token as a float.
- Launch time: attribute `g.Measurement.StandardTime`.
- The `*_uc` variables are GRUAN's combined uncertainty. The `_ucor`, `_scor` and `_tcor` parts split it into uncorrelated, spatially correlated and temporally correlated pieces.

**RS92-GDP.2** (one dimension, `time`, about 4,000 levels; 30 variables):

| Quantity | Variable | Units | Uncertainty |
|---|---|---|---|
| Pressure | `press` | hPa | `u_press` |
| Temperature | `temp` | K | `u_temp` |
| Relative humidity | `rh` | **fraction, 0 to 1** | `u_rh` |
| Wind | `wspeed`, `wdir`, `u`, `v` | m/s, degrees | `u_wspeed`, `u_wdir` |
| Height | `alt`, `geopot` | m | `u_alt` |
| Position | `lat`, `lon` | degrees | |

- Station position: `g.MeasuringSystem.Latitude`, `.Longitude` and `.Altitude`.
- Launch time: `g.Ascent.StandardTime`.
- **Units trap:** RS92 `rh` is a fraction and RS41 `rh` is a percentage. Convert RS92 RH to percent by multiplying by 100, and multiply `u_rh` by 100 as well.
- RS92 has no separate u and v uncertainties, only speed and direction ones.
- Before trusting the RS92 `u_*` uncertainties, check whether they are k=1 or k=2. Read the variable attributes and GRUAN TD-4 (Dirksen et al. 2014). RS41: check the attributes too (Sommer et al., RS41-GDP.1 TD).
- Check the `alt` reference (above sea level or above launch) from the variable attributes before you grid. Tempest heights are metres above the launch surface.

## Suggested processing (low memory; experiments are using the RAM)

Mirror `tempest/ingest/igra_to_heights.py`, so that the output loads like IGRA:

1. Create a new module, `tempest/ingest/gruan_to_heights.py`.
   - Write one npz per site and product to `data/gruan_heights/<PRODUCT>_<SITE>.npz`.
   - Grid every flight onto `EXT_HEIGHTS` with `tempest.calibrate.station.to_grid`. Use height above launch: subtract the launch altitude.
   - Store u, v, T, RH and lnp, plus their uncertainties (u_unc, v_unc or ws_unc, T_unc, RH_unc), and time, lat, lon and elev.
   - Reuse `enc()` and `MISSING` for the int16 packing.
   - Uncertainties are not on the measured grid points. Interpolate them with `to_grid` the same way as the values; this is an approximation.
2. Skip duplicate versions: group by (site, stamp) and keep the highest `v-vvv-vvv`.
3. Wrap each file in try/except, log failures, and continue.
4. Write `.part.npz`, then `os.replace` to the final name, and skip outputs that already exist. Then every stop can be resumed.
5. **Keep memory small:**
   - Process one file at a time and read only about 12 variables.
   - Use `--workers 1` or 2. RS41 files are about 4 MB, so each worker needs only about 100 to 200 MB.
   - Do not load the whole set into xarray with `open_mfdataset`.
   - Run at low process priority. The user's limits are: at least 2 GB of RAM always free (4 GB while downloads run), at most 16 CPU threads, and never 2 Mode F evals at the same time.
   - Expect the conversion to take tens of minutes and the output to be a few hundred MB.
6. Holdout: GRUAN sites are also IGRA stations (LIN is 10393, for example). Before any use beyond the error model, check each site against `held_igra` in `data/raw/era5_global/points.npz`, the same check `igra_to_heights.main()` does. Never use 2026 data.
7. Self-check: convert 2 files, one RS41 and one RS92, then compare the gridded T and RH profiles with the raw values at a few heights. Run this before the full run.
8. Then the T8 analysis: the balloon error variance for each height and variable, pooled by sonde type and latitude band. Log the results in New_Plan.md under T8.

## Do NOT

- Do not delete or modify the raw `.nc` files.
- Do not commit anything under `data/`.
- Do not use `rm`, because a hook blocks it; use `trash`.
- Do not add Co-Authored-By Claude lines to commits.
