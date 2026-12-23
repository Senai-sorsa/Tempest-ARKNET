# Global Tempest-ARKNET (G5 v3 bundle) vs Earth-GRAM 2016 vs station climatology

> **Target changed 2026-12-01:** this compares against the runnable Earth-GRAM 2016. The goal is now Earth-GRAM 2026 (2016 + documented upgrades, credited at their published values): see `docs/plans/MASTER_PLAN.md` §1.1. The numbers below stay valid as the 2016 baseline.

Run 2026-11-30 on the laptop with `scripts/global/earthgram_global.py` (cases → gram → model → score). Outputs are in `docs/results/global_gram/`: `scores.csv`, `paired.csv`, `stations.csv` and `cases.csv`. The regional (NM/TX) comparison is `EARTHGRAM_COMPARISON.md`.

## Setup

| | |
|---|---|
| Truth | IGRA radiosondes from 2024 and 2025, at 44 stations: one per 30° latitude × 45° longitude cell that has a station, picked as the station with the most usable 2024–25 soundings (u, v and T at ≥ 36 of the 44 heights; ≥ 60 soundings). There are 6 Antarctic stations, plus Arctic, ocean-island, desert, monsoon and mid-latitude sites. |
| Cases | 704: 16 per station, 8 per year, spread over the months and launch hours |
| Model | `GlobalAtmosphere.sample` with the shipped G5 v3 bundle (INT8 ONNX, spread calibration, AOA and the climatology blend), 199 draws per case with the first 100 kept. Drivers are the observed indices (all cases fall before 2026). |
| Earth-GRAM | The real Earth-GRAM 2016 v2.0 with NCEP climatology, 100 Monte Carlo profiles per case at the station's month and hour, on heights of station elevation + H |
| Station climatology | The station's own balloons from 1991–2020, same calendar month, launch hour within 2 h: 100 draws. This is a strong local baseline: it knows the exact site, the instrument and the station elevation. |
| Scores | CRPS (NaN-aware), bias and 90 % coverage for u, v and T in 4 bands. Paired differences have a station-block bootstrap (2,000 draws, 95 % interval); "better" or "worse" means the interval excludes 0. |

**Caveats.**

- **Blind to time, not to place.** The model never saw the 2024–25 balloons, but it trained on ERA5 at these IGRA sites through 2023. Every case is inside the AOA (r = 0.37–0.71), so this measures in-domain skill. The G4 gate covers unseen places, and it failed.
- **Heights.** Model heights are above the model's grid orography; balloon and GRAM heights are above the station. `dz_ground` (grid minus station) is under 150 m at 38 of 44 stations, but it is 296–688 m at Réunion, Tenerife and Durban.
- **RH is not compared,** because GRAM's output table here has no RH. Surface values (t2m, sp, rh2m) are not compared either.

## 1. Overall (mean over the 4 bands)

| Source | CRPS u | CRPS v | CRPS T | cov90 u / v / T |
|---|---|---|---|---|
| **Tempest global** | 4.448 | **4.342** | 2.155 | 0.863 / 0.840 / 0.812 |
| Earth-GRAM NCEP | 4.504 | 4.425 | 2.196 | 0.840 / 0.823 / 0.795 |
| Station climatology | **4.436** | 4.353 | **2.099** | 0.859 / 0.856 / 0.845 |

The model is better than GRAM in all three variables (u −1.2 %, v −1.9 %, T −1.9 %) and level with the station's own 30-year balloon climatology.

## 2. By band (paired differences, all 704 cases)

| | 0-1 km | 1-5 km | 5-12 km | 12-18 km |
|---|---|---|---|---|
| **model − GRAM**, u | tie (−0.09) | tie | **better** (−0.09) | tie |
| v | **better** (−0.15) | **better** (−0.07) | **better** (−0.07) | tie |
| T | tie (−0.11) | tie | tie | tie |
| **model − station clim**, u | **worse** (+0.21) | tie | **better** (−0.10) | tie |
| v | **worse** (+0.10) | tie | tie | tie |
| T | **worse** (+0.21) | tie | tie | tie |
| **GRAM − station clim**, u | worse (+0.30) | worse | tie | tie |
| v | worse (+0.25) | tie | tie | tie |
| T | worse (+0.32) | worse | tie | tie |

- **Against GRAM**, the model wins 4 band cells, ties 8 and loses none. The point estimates are all negative except T 1-5 km (+0.005). GRAM's biggest problem is the bottom kilometre, as in the regional study.
- **Against station climatology**, the model wins 1 cell, ties 8 and loses 3, all three in 0–1 km.
  - GRAM loses the same 0–1 km cells by about 1.5 times more.
  - The 0–1 km loss follows the height mismatch: the station-mean model − clim CRPS correlates with `dz_ground` at r = 0.65.
  - Leaving out the 3 stations with |dz| ≥ 300 m, the model − clim mean is −0.001 (a tie), and the model − GRAM mean is −0.087 (34 of 41 stations better).
- **The u 12–18 km bias** (−0.35 to −0.67 m/s) is shared by all three sources, so it is a 2024–25 or balloon feature, not a model error.
- **Coverage.** All sources are under 0.90. The model sits between GRAM and climatology, closest to nominal for u. T is the least covered (0.81), mostly 0–1 km: this is the same height mismatch.

## 3. By zone (model − GRAM)

| Zone (stations) | better | tie | worse | Notes |
|---|---|---|---|---|
| Tropics, \|lat\| < 23.5 (7) | 0 | 12 | 0 | Small, flat errors everywhere: GRAM's tropical climatology is fine. |
| Mid-latitudes (23) | 3 | 8 | 1 | Better at u 5-12 km (−0.18), v 0-1 km and v 5-12 km; worse at T 12-18 km (+0.12). |
| Polar, \|lat\| ≥ 60 (14) | 5 | 6 | 1 | Better at T 1-5 km, T 5-12 km and T 12-18 km (−0.31), v 0-1 km and v 1-5 km; worse at u 12-18 km (+0.16). |

Against station climatology, the model wins 2 polar and 2 tropical cells and loses 2–4 near-surface cells in every zone. The AOA split has only one group, because every case is inside the AOA.

## 4. Per station

- The model's mean CRPS beats GRAM at **35 of 44** stations and beats the station climatology at 20 of 44.
- **Largest wins over GRAM:**
  - McMurdo, Antarctica: 3.50 vs 4.08.
  - Delhi: 3.31 vs 3.58.
  - Yakutat, Alaska: 4.18 vs 4.44.
  - Corpus Christi: 3.27 vs 3.51.
  - Akita, Japan: 3.96 vs 4.12.
- **Losses:**
  - Tenerife: 3.33 vs 2.69, dz 688 m.
  - Réunion: 3.24 vs 2.85, dz 478 m.
  - Durban: 4.01 vs 3.87, dz 296 m.
  - Hilo: 2.90 vs 2.85, dz 164 m.
  - Perth: 3.83 vs 3.76, dz 128 m.
  - Lerwick: tiny (+0.03).
  - Neumayer: tiny (+0.02).

  The three clear losses are the steep-island and coastal-escarpment sites. There, the 0.25° grid ground is hundreds of metres above the launch pad, so the model's "0–1 km" is a different air layer.

## 5. Compared with the regional result (NM/TX, EARTHGRAM_COMPARISON.md)

| | Regional tool (EPZ / MAF) | Global bundle (44 stations) |
|---|---|---|
| CRPS gain over GRAM, u / v / T | 4.3 % / 1.5 % / 12.6 % | 1.2 % / 1.9 % / 1.9 % |
| cov90, tool vs GRAM | ≈ 0.88 vs 0.82 | 0.81–0.86 vs 0.80–0.84 |

- The global model keeps its edge over GRAM, but the edge is smaller.
- The regional tool has a site-elevation input, station-fitted balloon corrections and a range calibration fitted on balloons. The global runtime has none of these: it is one model for the whole Earth, with a climatology blend.
- The T gap closes most, because GRAM's NCEP T is already good away from the complex NM/TX terrain, and the global model's 0–1 km T suffers from the height mismatch.

## 6. What would improve it

1. ~~**A site-elevation input or shift**~~ **Done 2026-12-01 (§7).** The global runtime takes `elevation=`; re-indexing T and
   humidity to the site's altitude cuts T CRPS by 4.7 % and turns T vs GRAM better in three bands. The remaining 0–1 km loss
   to climatology is the wind, which is not shifted.
2. **A station-climatology option** where a long IGRA record exists, since it is as good as the model aloft. A blend toward it near the surface, like the 2° table blend already shipped, would combine the two.
3. **RH and surface comparison** against the balloons (no GRAM column needed): a model-vs-climatology table only.

## 7. With the site-elevation input (2026-12-01, laptop, 0 SU)

The global runtime now takes an optional site elevation (`GlobalAtmosphere.sample(..., elevation=)`,
`tempest_arknet.global_atmosphere(..., elevation=)`, `--elevation` in both CLIs). The default shift, `"reindex"`, reads each
sample's T and humidity at the same altitude above sea level (the value at h above the site is the sample's value at h + dz
above the grid, dz = site - grid). Below the model's lowest level it extrapolates with the standard lapse rate and keeps the
dew-point depression. Winds are left as the model gave them; t2m and rh2m follow the 10 m change, and sp is hypsometric. Without
`elevation`, the output is bit-identical to before. Code: `tempest/output/site_shift.py`; run log:
`docs/agent/handovers/PROGRESS_2026-12-01_site_elevation.md`.

**How it was chosen.** Six variants were scored on the 2024 cases only (352): the regional fade rule (`fade1500`, T moves
in the lowest ~1.5 km), the regional const / pbl options, re-index with winds re-read (`reindex_all`, plus own-lapse and
log-wind variants), and re-index of T / humidity only. The cold bias at the high-dz stations runs through the whole
troposphere (Tenerife T bias −3.6 / −5.1 / −5.4 K in 0-1 / 1-5 / 5-12 km), so only the re-index variants could remove it
(dz correlation 0.58 → 0.03-0.06; the fade rules 0.40-0.45). Re-reading the winds gave only tie-level u gains, while v 0-1 km
came close to significantly worse and u / v 0-1 km coverage dropped by 0.02-0.03, so the default leaves winds alone.

**The 2025 test (352 cases, scored once, the default plus one runner-up):** T Δ CRPS −0.112 / −0.119 / −0.100 / −0.048 in the
four bands (the 0-1 km interval just touches 0; the other three are significantly better), with no significantly worse cell.
Tenerife 3.437 → 2.865 (GRAM 2.825), Réunion 3.195 → 2.776 (GRAM 2.820), Rothera 4.019 → 3.902. **Durban got slightly worse
(3.949 → 3.962)**: in 2025 its 0-1 km T bias was already +0.9 K, and re-indexing makes it +2.9 K. The runner-up `reindex_all`
had the same T and again lower 0-1 km wind coverage.

**All 704 cases** (`docs/results/global_gram_elev/`; the baseline in `docs/results/global_gram/` is unchanged):

| Source | CRPS u | CRPS v | CRPS T | cov90 T |
|---|---|---|---|---|
| Tempest global, grid heights (§1) | 4.448 | 4.342 | 2.155 | 0.812 |
| **Tempest global, site elevation** | 4.448 | 4.342 | **2.054** | 0.836 |
| Earth-GRAM NCEP | 4.504 | 4.425 | 2.196 | 0.795 |
| Station climatology | 4.436 | 4.353 | 2.099 | 0.845 |

| T, paired Δ CRPS | 0-1 km | 1-5 km | 5-12 km | 12-18 km |
|---|---|---|---|---|
| model − GRAM, grid → site | −0.11 tie → **−0.22 better** | +0.00 tie → **−0.11 better** | −0.05 tie → **−0.17 better** | −0.01 tie → −0.05 tie |
| model − station clim, grid → site | **+0.21 worse** → +0.10 tie | +0.05 tie → **−0.07 better** | −0.05 tie → **−0.17 better** | +0.02 tie → −0.03 tie |

- T against GRAM goes from −1.9 % to **−6.5 %**, and against station climatology from +2.7 % to −2.1 %.
- Over all 12 variable-and-band cells: model vs GRAM 4 better / 8 tie / 0 worse → **7 / 5 / 0**; model vs climatology
  1 / 8 / 3 → 3 / 7 / 2. The two cells still worse than climatology are u and v 0-1 km (winds are not shifted).
- Per station (mean CRPS over var × band): Tenerife 3.331 → 2.732 (GRAM 2.692), Réunion 3.237 → 2.752 (2.847), Durban
  4.005 → 3.934 (3.865), Rothera 3.810 → 3.750. Stations beating GRAM 35 → 37 of 44. The 38 stations with |dz| < 150 m move by
  −0.006 on average (largest single station 0.05). The station-mean (model − clim) correlation with dz falls from 0.65 to 0.21.
- **Limits.** Winds still use grid heights (0-1 km wind is the remaining loss to climatology). The shift is a fixed
  post-processing step, not learned: it assumes the model's column is right in absolute altitude, which fails where the model is
  already warm low down (Durban 2025). Past |dz| > 1000 m it is an extrapolation and `info["site_shift_note"]` says so.
