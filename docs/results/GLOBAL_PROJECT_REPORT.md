# Tempest-ARKNET global extension: project report (2026-11-30)

## Summary

- Tempest-ARKNET now has a **global climate generator**.
  - Give it any place and UTC time, and it returns n sampled atmospheres.
  - Each atmosphere has u, v, T and RH at 44 heights from 10 m to 18 km, plus t2m, sp and rh2m.
  - It is shipped as a 72 MB INT8 bundle that runs on a laptop in about 15 s per query (199 draws).
- **Against real 2024–25 radiosondes at 44 stations worldwide:**
  - It beats Earth-GRAM 2016 (NCEP) in u, v and T (CRPS −1.2 / −1.9 / −1.9 %).
  - In the 12 variable-and-band comparisons, it is never significantly worse than GRAM.
  - It beats GRAM at 35 of 44 stations.
  - Above 1 km, it ties each station's own 30-year balloon climatology.
- **It did not pass the G4 "unseen places" gate.** Far from its training data (Antarctic interior extrapolation, ocean moisture, surface pressure at held-out stations) it is worse than local climatology. Two things mitigate this:
  - The shipped climatology blend pulls it toward a 2° table outside its area of applicability (AOA), which cuts the failing bands from 39 to 19.
  - Every output carries an AOA flag.
- **Update 2026-12-01: global corrected forecast (mode F), 0–10 days, gate PASS.** An HRES→ERA5 MLP corrector (`models/global/modeF_v1`) beats bias-corrected HRES by 7–16 % (u, v, T) on the 2022 test year and real balloons by 4–12 %. Outside NM/TX it now answers `profile` and `monte_carlo` for launches 0–10 days ahead. Details: `docs/results/GLOBAL_MODEF.md`.
- **Update 2026-12-01: site elevation.** `elevation=` (API, runtime, both CLIs) gives heights above the launch site instead of the grid ground; without it the output is unchanged. Over the 704 cases, T CRPS falls from 2.155 to 2.054 (GRAM 2.196, station climatology 2.099), T vs GRAM is better in three of four bands, and Tenerife / Réunion close their gap to GRAM. Durban got slightly worse in the 2025 test. Details: `GLOBAL_EARTHGRAM_COMPARISON.md` §7.
- **Cost:** about 10,400 of the 20,000 SU of TAMU HPRC FASTER allocation (§4). G6, the final 2026 holdout test, has not been run, by design.

## 1. Stages

| Stage | Question | Result |
|---|---|---|
| G1 Denver | Can an NM/TX-trained architecture transfer to an unseen box? | Met only with a local fit, not zero-shot. p2f kept as the base. |
| G2 8 boxes | Leave-one-box-out across North America | **FAIL** at all 8 boxes. A climate generator's ceiling is local climatology; transfer to dissimilar climates (Hilo, Fairbanks) is poor. The Student-t ("studt") config was the most robust, so it became the G3 base. |
| G3 continent | Block CV plus unseen IGRA stations | Unseen stations PASS (T −0.02 K, wind ≤ 0.12 m/s). Block CV FAIL. **v2** adds local-climatology inputs and wins all 5 folds. |
| G4 global | Köppen, continent, kNNDM and rotate-longitude holdouts | **FAIL** (v2 and v3). v3 drops raw lat/lon and adds climatology surface inputs: better than v2 in every failing fold, with rotate-longitude 0.259 → 0.000 K. PASS: Köppen C and D, North America, Europe, kNNDM. |
| Climatology blend | Can a DI-gated blend toward the 2° table repair the extrapolation? | Bands below climatology 39 → 19. Antarctic T 0–1 km goes from −1.20 to −0.004. It does not pass the gate. A bias shift cannot help: the signs differ by region. |
| G5 packaging | INT8 ONNX bundle | **PASS**: CRPS +0.003 % vs FP32, shear −0.13 %, 2.8 ms per 100 members, 72.4 MB |
| Runtime | `tempest/output/global_atmosphere.py`, `python -m tempest_arknet global` | Cluster smoke PASS. Laptop output matches the cluster: AOA r is identical, t2m within 0.2 K. |
| Earth-GRAM | Global comparison on 2024–25 balloons | See §2 |
| Global mode F (2026-12-01) | Corrected HRES forecast anywhere, days 0–10 | **PASS** on all gates (2021 choice, 2022 test once). Shipped as `models/global/modeF_v1` and the default outside NM/TX. See `docs/results/GLOBAL_MODEF.md`. |
| G6 | Final 2026 holdout test | **Not run** (reserved, by design) |

Detail: the decision log in `docs/plans/GLOBAL_PLAN.md` §7, and the narrative in `docs/notes/Global work on supercomputer.md`.

## 2. Accuracy vs Earth-GRAM and climatology

From `GLOBAL_EARTHGRAM_COMPARISON.md`. There are 44 stations and 704 cases, 100 draws per source, with the truth being the balloon at the case time.

| Source | CRPS u | CRPS v | CRPS T |
|---|---|---|---|
| **Tempest global** | 4.448 | **4.342** | 2.155 |
| Earth-GRAM 2016 NCEP | 4.504 | 4.425 | 2.196 |
| Station 1991–2020 balloons | **4.436** | 4.353 | **2.099** |

- **Where it wins:** wind in the troposphere (v 0–12 km, u 5–12 km), and polar temperature 1–18 km (−0.12 to −0.31 vs GRAM).
- **Where it loses:** 0–1 km against station climatology. Most of this is a height-reference mismatch: the global model's ground is the 0.25° grid orography, not the launch pad. At Tenerife, Réunion and Durban the grid is 300–690 m too high. With |dz| < 300 m it ties station climatology.
- **Compared with the regional tool (NM/TX):**
  - The regional tool beats GRAM by more (T −12.6 %). It has a site-elevation input and balloon-fitted corrections the global runtime lacks.
  - The global model is a broader, weaker-per-site product.
- **Caveat:** the comparison is blind to the years (2024–25), not to the places. These IGRA sites were in the ERA5 training grid, and every case is inside the AOA.

## 3. How to use it locally

```
python -m tempest_arknet global --lat 38.5 --lon -98.0 --when "2024-07-15 18:00" --n 199 --out kansas.npz
```

- **Needs:** `models/global/bundle_v3`, `data/raw/era5_static` and `data/raw/indices`. All three are on the laptop now (gitignored).
- **Dates:** past dates use the observed climate indices through 2025-12. Later dates use ridge-forecast index draws, so they stay a climate answer, not a forecast.
- **Read `info`:**
  - `aoa` and `aoa_r`: r > 1 means outside the training domain. The blend weight is then high, and the result is close to the 2° climatology.
  - `ground_m`: heights are above this.
- **Regional (NM/TX) use and forecasts** keep going through the existing `tempest_arknet` API. It has the ensemble, mode F and METAR paths; see §5.

## 4. Cost and data

| | |
|---|---|
| SU | 20,000 at the start. About 7,900 went on G1/G2 (including a 39 h G2), then about 550 on the studt trials, about 2,000 on G3/G4 (v2 and v3), and about 15 on the blend, G5 and the smoke test. That leaves roughly 9,600 by the notes' estimates; run `myproject` for the exact figure. |
| Results brought home | 9 tars, 680 MB, in `data/pack_home/pack_20261130/` (SHA256 verified, 0 files with 2026 dates). Another 118 checkpoints (5.6 GB) were left on scratch. |
| Backup | `C:/Users/Senai/Tempest-ARKNET_backups/tempest_arknet_backup_20261130.tar`, 1.6 GB: code with uncommitted changes, bundle, statics and packs. Copy it off the laptop. |

## 5. Limitations

1. **Unseen places** (G4 FAIL): polar and ocean moisture, and surface pressure at held-out stations. The AOA flag and the blend reduce this but do not remove it.
2. **Site elevation is a fixed shift, and winds are not shifted.** Without `elevation=` heights are above the grid ground. With it, T and humidity are re-read at the site's altitude (2026-12-01); u, v 0–1 km remain the loss to station climatology, and a site where the model is already warm low down can get worse (Durban 2025).
3. **18 km top:** see §6.
4. **The climate generator is not a forecast.** Forecasts come from the existing near-term paths, and those are regional or uncorrected. *(2026-12-01: outside NM/TX, days 0–10 are now corrected by global mode F. Beyond 10 days they are still the raw ensemble.)*
5. **RH was not checked against GRAM,** because GRAM's output here has no RH column.
6. The work is uncommitted on branch `earthgram-comparison`.

## 6. Next steps (ranked)

1. ~~**Site-elevation shift for the global runtime.**~~ **Done 2026-12-01** (`elevation=`, comparison §7). Left open: a near-surface wind adjustment, and a learned or per-site correction for cases like Durban. Original note: this is a laptop job with no SU. Shift the bottom levels from grid ground to station height (hydrostatic plus lapse rate, or reuse the regional tool's elevation handling). It addresses the main loss in §2.
2. **Above 18 km**, if a vehicle needs it.
   - The IGRA store already holds balloons to 19–30 km. ERA5 reaches about 48 km, MERRA-2 about 80 km, and the MERRA-2 fetcher exists (`tempest/ingest/fetch_merra2.py`).
   - Cheapest useful version: splice a climatological layer above 18 km (MERRA-2 or ERA5 per site and month, or Earth-GRAM, which already covers it). Join it to each sample's 18 km value and check it against the 19–30 km balloons.
   - Training the generator to 30 km or more would need a new store and GPU time. Only do it if a mission flies above about 15 km for long.
3. **Global forecast correction (mode F):**
   - Today, forecasts anywhere come from the live ECMWF and WeatherNext ensembles (raw members, up to 15 days). The corrected mode F exists only for NM/TX.
   - A global mode F needs the WeatherBench2 HRES pull plus a GPU training run.
   - **Done 2026-12-01** for 0–10 days (`docs/results/GLOBAL_MODEF.md`). Still open: days 10–15 (R10, needs an ENS archive) and live-skill checks on 2026 data.
4. **Station-climatology blend near the surface** where a long IGRA record exists. It is as good as the model aloft and better at 0–1 km.
5. **Commit** the G-stage work, after `git checkout -- results/G3/run.log`.
6. **G6 holdout test,** once, when the model is frozen.
