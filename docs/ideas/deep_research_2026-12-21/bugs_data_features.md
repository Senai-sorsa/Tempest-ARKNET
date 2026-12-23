# Training tables and input features: audit (bugs_data_features)

Scripts: `scripts_bugs_data_features/d1`-`d8` (all under a minute). Scored numbers use the `b5` bench only (2019-21, stations not trained on). No 2024+ data read. No papers were read for this report. Wrapped up early on request.

Labels: **measured**, **read in code**, **inferred**, **guess**.

## 1. Bottom line
1. The random balloon-minus-ERA5 departure ignores the row's own weather. At 17-18 km this over-widens tropical wind (measured in bank and in the trained arm). A departure conditioned on the ERA5 profile removes it offline.
2. The trained arm's wind is too narrow at 13-14.5 km (spread/error 0.81-0.86, all 3 seeds). This is a larger error than the top-level excess. Cause not found.
3. Fine-tune T targets below 1 km are already balloon values, yet the full T departure is added again. Tropical T at 100-1000 m is over-spread, 1.31-1.36. The causal link is untested.
4. Leaks: `clim_2deg.npz` is fitted 1991-2023, and the base still uses the 1991-2023 tropopause table. Fix both before Grace.

## 2. Findings

### F1. State-blind departures and the 100-50 hPa gap. Severity medium. Measured.
The ERA5 store has no level between 150 and 100 hPa or between 100 and 50 hPa (`tempest/geo/global_store.py:10`), so targets there are interpolated (d3, d4; 1991-2021 pairs).
- Tropics, correlation of ERA5 anomaly with departure at 18 km: u -0.40, v -0.53. It is about 0 from 0.5 to 14 km.
- sd(ERA5 + random departure) / sd(balloon), tropics, 17.5 / 18 km: u 1.20 / 1.29, v 1.33 / 1.42.
- Tropical T bias (ERA5 correction) is -0.20 K at 16.5 km but -1.18 at 15.5 and -2.09 at 17.5: it dips at the stored level.
- d5: ridge on the row's own ERA5 profile + season + latitude, fitted on half the stations, checked on the other half: tropical v 18 km ratio 1.42 -> 1.01, u 1.21 -> 0.99, 10-100 m wind 1.22-1.33 -> 1.00-1.03. Tropical T at 15-16 km got slightly worse (1.12 -> 1.17).

Trained arm `gxs_lr4nf4k`, b5, station bootstrap (d7), spread/error by seed 100 / 200 / 300:

| cell | ratio | s100 95 % CI | stations |
|---|---|---|---|
| v tropics 17.5-18 km | 1.14 / 1.15 / 1.16 | 1.03-1.31 | 7 |
| u tropics 17.5-18 km | 1.13 / 1.13 / 1.12 | 1.08-1.21 | 7 |
| v mid 17.5-18 km | 1.10 / 1.10 / 1.09 | 1.03-1.18 | 23 |
| v tropics 13-14 km | 0.81 / 0.82 / 0.82 | 0.74-0.90 | 7 |
| u mid 13.5-14.5 km | 0.84 / 0.84 / 0.85 | 0.80-0.89 | 23 |
| v mid 13.5-14.5 km | 0.85 / 0.86 / 0.86 | 0.80-0.92 | 23 |
| T polar 15.5-17.5 km | 0.80 / 0.78 / 0.79 | 0.73-0.89 | 14 |
| T mid 17-18 km | 0.86 / 0.85 / 0.86 | 0.81-0.91 | 23 |
| T tropics 100-1000 m | 1.32 / 1.31 / 1.36 | 1.19-1.61 | 7 |

The match at 17.5-18 km supports the mechanism but does not prove it. Error includes station bias (only the zone mean is removed). b5 years lie inside the training years.

### F2. Wind too narrow at 13-14.5 km. Severity medium. Measured, cause unknown.
See the table. Not explained by F1, where the correlation is about 0. Candidates (guess): the anchor and its 4.5 km taper starting at 11 km; ERA5 smoothing between levels; too little member disagreement. Unfinished: the same ratio for the base alone, which would separate base from anchor.

### F3. T departure applied to balloon T below 1 km. Severity medium. Read in code; effect inferred.
- The table uses balloon T up to about 1 km (`T:1000` in its `correction` field).
- `configs/rebuild/gxs_lr4nf4k_s100.toml:60` keeps T in `depart_vars`. Line 73 (`depart_var_zmin`) fades only u and v near the ground. So T gets the full x1 departure plus its cell mean.
- Tropics are over-spread there, but mid-latitudes (0.97-1.00) and polar (0.95-1.02) are not (d6). A global cut would probably under-spread those zones, so the fix should be tropics only.
- Unfinished: size check (does removing the added variance bring 1.32 to about 1?), and whether this was tried before.

### F4. `clim_2deg.npz` is fitted 1991-2023. Severity: protocol. Measured.
File header: first 1991, last 2023, 12 EOFs, in both the pack and `models/global/bundle_v3`. Source: `tempest/geo/clim_global.py:109`, `scripts/global/g4.sh:33`. It feeds 51 inputs (48 `clim_*` EOF, `clim_t2m`, `clim_sp_off`, `clim_rh2m`) in training, bench and runtime, so DEV years 2022-23 are inside an input. Effect probably small (guess). I found no ledger entry.

### F5. The base still carries the tropopause leak. Severity: protocol, low effect. Measured (d8).
- Base table `ztrop_clim` equals the 1991-2023 table on 100 % of 20,000 rows; the `_tle` fine-tune table equals the <= 2021 table on 100 %.
- So 0o6 removed the leak from the fine-tune only. `i5e_base` was trained on the old column and supplies the anchor above 11 km.
- The two tables differ on 5-6 % of rows, rms 109-145 m, max 4.3-7 km. The base therefore also sees slightly different values as anchor than in training.
- 0o6 found a runtime-only swap changed every cell by 0.0 %, so expect little score effect.
- Bench scripts checked pass `--ztrop` with the <= 2021 table: no skew there. The shipped bundle still holds the 2023 table.

### F6. `depart_prob = 0.7` also drops 30 % of the mean correction. Read in code (`train.py` 1381-1395). Downgraded.
Predicts a warm T bias aloft of about 0.35 K mid-latitude and 0.6 K tropics at 18 km. b5 shows mid 17-18 km **+0.67 K [0.23, 1.05]**, all seeds alike, but tropics **-0.06 K [-0.82, 0.68]**. It can explain about half the mid-latitude bias and is not supported in the tropics.

### F7. Smaller items
- `elev_site` = `elev_grid` = `oro_m` exactly, and their 16 `ple_` columns are duplicated (measured). Low.
- `sdor`/`slor` correlate at 0.98 (0.985 in base); `tfd_sx25`/`tfd_sy25` 0.98 in base. Low.
- `anor` is a raw angle that wraps at +-pi/2. Low.
- `keep_last = true` means the ~10 % validation blocks and their 3-day gaps choose nothing but are withheld from training. Low to medium.
- Bank T departures differ by era: tropical day minus night at 16-18 km +0.6 to +1.0 K in 1991-2000, +0.2 to +0.3 in 2011-21. Part of the bank spread looks like early-sonde error (inferred).
- MAX_DEP (u, v 30; T 15) admits gross outliers; low-level kurtosis is tens to hundreds. Possible false tails (guess).
- IGRA hour is nominal; release time and balloon drift are not stored (read in code).
- Solar hour ignores the equation of time (up to ~16 min). `ztrop_clim` steps by calendar month.
- Balloon departures are held constant above burst in 13 % (wind) and 17.5 % (T) of bank rows at 17.5-18 km.

### Tables
| | base | fine-tune |
|---|---|---|
| rows / inputs / points | 999,598 / 86 / 7,483 | 667,358 / 168 / 854 |
| years in file | 1991-2023, cut by `--max-year 2021` | 1991-2021 |
| duplicate (point, hour) | 0 | 47 |
| rows filled below top | 5.9 % | 0.4 % |
| hours | uniform | mostly 00/01, 11-13, 23 UTC |

No constant column in either. Day of year and hour are sin/cos, so no wrap.

### Inputs (range in fine-tune sample, 5,000 rows)
| inputs | range | note |
|---|---|---|
| lat, lon | -78..83, -178..179 | hidden (`ignore_inputs`) |
| elev_site, elev_grid, oro_m | -33..4626 m | identical |
| doy, hour sin/cos | -1..1 | hour is local solar |
| year; eesc | 1991-2021; 1544-1935 | also straight-line terms |
| oni; wwv; qbo30; qbo50 | -1.8..2.6; -4.6e14..3.1e14; -30..16; -19..12 | monthly |
| sdor, slor, anor | 0..575; 0..0.09; -1.56..1.48 | |
| lsm, coast_km, tpi_m | 0..1; -4705..1341; -567..584 | |
| ztrop_clim | 8250..18250 m | F5 |
| clim_mum/muh/lvm/lvh 0-11 | EOF scores | F4 |
| clim_t2m, sp_off, rh2m | 241..313 K; -3223..1202; 5..101 | F4 |
| vf50, ad | -13..18; -5.3..4.9 | 0 before their tables start |
| tf_sd2/sd8/tpi8, tfd_* (8) | terrain | |
| ple_* (78) | encodings of elevation, tpi, sdor, slor | 16 duplicated |
| ixnao, ixpna, ixrmm1/2 | about -3.4..3.5 | 5-day mean ending 2 days back |

## 3. Ideas, ranked
1. **Conditional departure** (opt-in `depart_cond`, base first, because the anchor copies the base above 11 km). `d = B x(row's ERA5 profile, season, lat) + r`, with r a random bank residual from the same ridge, fitted <= 2021 per variable and zone; off for tropical T at 15-16 km. Files: `balloon_cov.py`, `train.py` `depart_tables`. Size: about 0.1 % on headline cells, 1-2 % in tropical wind at 17-18 km (inferred). Pass: seeds 100/200, no crps or tw cell > 0.5 % worse (CI > 0), and tropical 17.5-18 km wind ratio nearer 1. Likely to worsen: tropical T 12-18 km. Closest closed: T6b, keyed on 1-5 km shear, where the correlation is about 0. Before Grace.
2. **Fade the T departure near the ground, tropics only.** Let `depart_var_zmin` take three zone heights, as `depart_var_zmax` already does. Finish F3's size check first. Pass: tropical T 0-1 km ratio nearer 1 and CRPS better in both seeds; tw T>q90 0-1 km not worse. Before Grace.
3. **Leak-free rebuild:** `clim_2deg` and `ztrop_clim` fitted <= 2021, in both tables and the bundle, then retrain base and fine-tune. Pass: no cell > 0.3 pt worse; if worse, report it as DEV optimism. Before Grace.
4. **Always add the mean departure, gate only the anomaly**, mid-latitudes above 12 km first. Pass: mid T 17-18 km bias halved, warm tails not worse. Caution: s1.80 (`depart_prob` 0.85) failed on warm tails.
5. **Bank from >= 2005 rows** (rebuild with a year field). Pass: T 12-18 km CRPS better, cold tails not worse.
6. **`val_block_frac` 0.03**: about 7 % more rows. Gain probably small (guess).

Derived inputs worth one cheap arm: sin/cos of 2 x `anor`, equation-of-time solar hour, `ztrop_clim` interpolated in time. All unproven.

## 4. Killed or closed
Fade-top above burst (S5-006 failed), AGL frame (AUD-E2), latitude-aware heights (C8), sonde-type input (s1.104a), `fill_mask` (0.4 % of rows), duplicate rows (47), fine-tune wind double count (about 0.04 % CRPS).

## 5. Unfinished / open
- F2 cause: spread/error of the base alone at 12-15 km.
- F3 size and history check.
- Train uses the grid point's lat/lon for statics and climate, the bench uses the station's: skew not measured.
- Bench truth may favour high-burst soundings: suspected, not checked.
