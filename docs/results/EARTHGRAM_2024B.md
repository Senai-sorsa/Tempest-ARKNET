# Earth-GRAM 2024b: what we got, what it adds, what we must beat (2026-12-03)

## What the gift is
- **GRAM Suite 2.1.1 → Earth-GRAM 2024b.** The banner reads "EarthGRAM 2024b :: GRAMLib 2024 :: GRAM Suite 2.1.1". There is no "2026" release. 2024b is the newest public Earth-GRAM, so it replaces "Earth-GRAM 2026" as the target everywhere ([MASTER_PLAN §1.1](../plans/MASTER_PLAN.md)).
- **The data comes with it:**
  - the MERRA-2 climatology at 2°, 9 slots (00Z … 21Z plus "All Mean");
  - NCEP 1997-2015 (FixedBin + ASCII);
  - RRA 1983/2006/2013/2019;
  - SPICE.
- **Size and location:** 14.7 GB uncompressed, unpacked **outside the repo** to `~/EarthGRAM_local` (override with `EARTHGRAM2024_DIR`). Run directories go under `data/earthgram/runs/` (git-ignored). Nothing from the gift is in git.
- **Verified:** the shipped reference case reproduces `sample_inputs/ref_OUTPUT.csv` exactly; the only difference is CRLF line endings.

## How to run it here
- **Driver:** `scripts/global/earthgram2024.py` → `run_case24(i, row, heights_asl, "merra2"|"ncep", mc, workdir)`.
  - One `EarthGRAM.exe -file nl.txt` call per case, with a trajectory file holding the 44 heights. The trajectory uses geocentric latitude and time 0, the same convention as the 2016 driver.
  - It returns perturbed u, v, T as (mc, 44) arrays.
- **Bench:** `python scripts/global/rebuild_bench.py gram --gram24 merra2|ncep --jobs 3` → `data/kit/rebuild/dev_gram24{m,n}.npz`.
  - It covers DEV 2022-23 only (n = 1056) and never touches 2024 (`--confirm` is refused). Outputs are never overwritten.
- **Cost:** about 0.6 s per 5-member case with MERRA-2 and 0.3 s with NCEP.
- **GRAM bug found:** at McMurdo (case 12, 20 m ASL, right at the ice-shelf surface) GRAM writes `-nan(ind)` for WindCorrelation.
  - This NaNs the N-S wind in 52 of 100 members at that one height.
- **Second, bigger GRAM 2024b bug (MERRA-2 path only):** a band of heights about 200-300 m above GRAM's model surface returns a NaN *mean* (pressure, u, v). Example: Perth, case 416, 316-389 m ASL.
  - GRAM's AR(1) perturbation chain then carries the NaN to **every height above**.
  - In the first full run, 575 of 1056 DEV cases lost their whole wind profile above the band. That file is kept as `dev_gram24m_nanbug.npz`.
  - NCEP and GRAM 2016 do not have this bug. Shifting the heights by −1 m dodges it in one case but not in general.
- **Third GRAM 2024b bug (MERRA-2 path, found 2026-12-03 15:4x):** at one height, GRAM's *small-scale* T/p perturbation turns NaN (`TempPertSmall_pct`, `PresPertSmall_pct`). Examples: Yakutat 100 m, Cape Town 500 m, Chile coast 2 km.
  - GRAM then clamps the T and p perturbations to **−90 %**, and the AR(1) chain holds them there for every height above. The result is temperatures of about 25 K, with no NaN in the output.
  - In run 3 this hit 171 of 1056 DEV cases, many of them coastal; the T CRPS was about 5× too high. That file is kept as `dev_gram24m_tclampbug.npz`.
  - The density perturbation is unaffected. Dropping the one trigger height and rerunning gives a clean profile in every case tested.
  - Side symptom: from the second trajectory point on, `TemperatureSDAtSurface_pct` prints about 300 %. In `EarthModel.cpp` the non-init branch computes T·√SD, which is in K, but the value is printed as a %. It is output only; nothing uses it.
- **Driver fix, the workaround any user would apply:**
  - Rerun the profile without the NaN heights, so GRAM's own vertical correlation is kept.
  - Then fill the skipped heights by linear interpolation per member (nearest value at the ends).
  - The trigger heights are: NaN-mean heights (bug 2), the first NaN height of any small-scale perturbation in any member (bug 3), and any other NaN output (bug 1).
  - It repeats up to 6 times, because a retry can expose another trigger.
  - A case still clamped at −90 % or still NaN afterwards raises an error, giving NaN rows rather than silent garbage.
  - The same handling covers the McMurdo single-height NaN. Skipped heights are logged per case in `data/earthgram/runs/rebuild_dev_g24m/nan_band.log`.
  - A failed case leaves NaN rows instead of killing the run.

## What changed since 2016 (from the 2024 User Guide and change log)

| Change | What it is | Does it matter for us? |
|---|---|---|
| **MERRA-2 lower/middle atmosphere** (default since 2023) | Monthly mean and SD for 1999-2018. 42 levels to 0.1 hPa. 8 UTC slots + all-mean. Shipped at 2° (the 0.5° original is too large). Fields include u-v correlation, dew point, RH, vapour pressure. Fairs into MAP above ~65 km. | **Yes.** This is the new baseline we must beat: a modern reanalysis climatology with a diurnal cycle, replacing NCEP-R1 at 2.5° / 4 slots / 17 levels. |
| **Gridded Forecast option** (2024) | `UseForecast=1`: a 0.25° GFS forecast file (41 levels to 0.01 hPa, converted with wgrib2 to a 1.163 GB binary) **replaces the means** of p, T, ρ, u, v, w. Perturbation SDs still come from climatology. | **Yes: this is GRAM's answer to Mode F.** It is "GFS mean + climatological spread". Mode F must beat it at every lead (sharper, calibrated, flow-dependent spread). No sample file is shipped. See the data note below. |
| UTC timescale fix (2024b), NCEP vertical-wind and initial-SD fixes, EarthCorrelator fix, SD initialisation above the data top | Bug fixes | Our 2016 numbers were against the buggy version. Re-score against 2024b. |
| Woomera RRA 2019 | A new site | Only if a Woomera case exists (RRA off in the bench, as before). |
| CorrMonte / EarthCorrTraj (since 2010, now part of the Suite) | Correlated Monte Carlo: hourly dispersions about a random or mean profile, validated against Jimsphere and radar-profiler 3-h wind pairs at the Cape | **Feature to match:** time-correlated profile pairs (a 3-h wind change). We have nothing like it. → new idea T51. |
| Boundary-layer σw model, patchy turbulence | Vertical-wind SD from surface roughness, stability and time of day; severe-turbulence patches | OPEN-04 (BL wind output) is still unbuilt. GRAM outputs it; we don't. |
| Outputs | Dew point, RH, vapour pressure, species (H2O, O3, …), speed of sound, density bands | We don't output humidity. Not scored yet. |
| Perturbation model | Small scale: AR(1) Gaussian along the trajectory. Large scale: sinusoidal waves with amplitude factor AQ = 0.48 + 0.96·Q for > √2σ tails. | Unchanged in kind since 2016. Its tails come from AQ, not from the flow. |

## "Beat Earth-GRAM" list (2024b edition)

**Already measured vs GRAM 2016:**
1. **Below 18 km, DEV CRPS, generator T46c:**
   - vs GRAM 2016 / 2024b-NCEP: all cells tie or win; the 1-5 km speed tail is +1.5 %.
   - **vs 2024b-MERRA-2 (run 4, clean, 2026-12-03 16:1x): 25 better / 9 ties / 1 loss, v 12-18 km +1.2 %.** Wins include T −3.5 to −10 %, variograms −7 to −12 %, the 0-1 km strong-wind tail −23 %. Miss 5-95 .12-.13, closer to the ideal rate than GRAM, which misses too many.
   - 2024b-MERRA-2 itself vs 2016: slightly better per-height CRPS (T 0-1 km −4.3 %) and miss rates, but worse variograms (+1-3 %) and 0-1 km strong-wind tail (+28 %).
   - **Seed check (T55b):** the same recipe with seed 4 (T46d) ties v 12-18 km (+0.6 %) and loses no cell, so the generator ties or beats 2024b-MERRA-2 everywhere below 18 km. v 12-18 km is the thinnest margin (T54).
2. **2024b-NCEP vs 2016: identical.**
   - Every u/v/T member matches GRAM 2016 to the print precision (0.01). 99.999 % of cells are bit-equal and every metric is ±0.0 %.
   - The 2024 code fixes change nothing on this bench, so all the 2024b difference comes from the MERRA-2 data. Our T46c verdict vs 2016 carries over unchanged to 2024b-NCEP.

**Not yet compared:**

3. **GRAM 2024b + GFS gridded forecast vs Mode F** at leads 0-10 d. This is the real 2024 competitor for the forecast product.
4. **CorrMonte 3-h pairs vs our sampler:** time-correlated dispersions (T51).
5. **Humidity (dew point, RH)** profiles vs IGRA: a whole output variable we don't make.
6. **BL vertical-wind σ** (OPEN-04).
7. **18-30 km and 30-80 km** with MERRA-2 to 0.1 hPa (OPEN-12/13/14).

## Is the MERRA-2 data useful?
- **What it is:** GRAM's own **2° monthly climatology (1999-2018) of mean and SD per 3-h UTC slot**. It is not raw reanalysis, so it cannot train or condition the generator, and it cannot drive Mode F.
- **Use 1:** it is required for the GRAM 2024b baseline above (MERRA-2 is GRAM's default source).
- **Use 2:** an independent cross-check of our ERA5 climatology tables (`clim_1deg_*`) by month and UTC slot: mean and SD bias by level and region. This is cheap and needs no download.
- **Use 3, worth trying:** a diurnal prior. Our clim tables have one rotating hour per day; MERRA-2 has 8 slots. Our 0-1 km T diurnal amplitude could be checked against it.
- **Tested (T52, [log](REBUILD_LOCAL_EXPERIMENTS.md)):** the bins decode to 19 3-D fields (42 p × 90 lat × 180 lon) + 20 surface fields, float64 (layout from `MERRA2Data.cpp`).
  - As a plain Gaussian ensemble on DEV, it ties GRAM 2016 on per-height CRPS everywhere.
  - It ties our generator T46c on u/v at 1-12 km, which makes it a model-side target (T54).
- **Not useful for:** training (no daily states), anything after 2018, or replacing ERA5.
- **D6** (raw MERRA-2 `inst3_3d_asm_Nv`) is still the item for a second-reanalysis spread. This gift does not replace it.

## Data note: the Gridded Forecast competitor
- **What it needs:** one GFS 0.25° file per forecast time (grib2 ≈ 0.5 GB, binary 1.163 GB).
- **Where to get it:** NOMADS keeps only about 10 days. The archive is on AWS open data (`noaa-gfs-bdp-pds`, 2021 onward, no account needed).
- **Budget:** a fair test on 30 DEV case-times × 3 leads ≈ 45 GB of grib2. That fits the 100 GB allowance only if nothing else is pulled.
- → DATA_TO_GET **D3** (GFS archive) now also feeds this comparison. I'll ask the user before downloading.
