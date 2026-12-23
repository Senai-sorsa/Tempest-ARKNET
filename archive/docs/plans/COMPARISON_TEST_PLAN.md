# Comparison test plan: Earth-GRAM vs Tempest V1 vs Tempest V2 vs climatology (CMP, 2026-12-12)

This plan was written before any comparison score was seen. Rows are logged from 0op onward.

## Sources (one case set, `data/kit/cmp/cmp_cases.csv`)
| key | what |
|---|---|
| V2 | the frozen climate path: `StackAtmosphere()` (models/global/bundle_v3_gx22le: GX22le generator + RV1 V3 shrink + CM1c station-launch mix) |
| V2raw | the V2 generator alone (no shrink, no mix). This is the ablation, and also what V2 gives at a site with no balloon station |
| V1 | `GlobalAtmosphere(models/global/bundle_v3)` with the site elevation (as the dev_model run) |
| clim | the station's own balloons, 1991-2020, same month, hour ±2 h, 100 launches. These are the same launches that feed V2's mix |
| G24m / G24n | Earth-GRAM 2024b, MERRA-2 mode / NCEP mode (user note 2026-12-12: compare both modes) |
| G16n | Earth-GRAM 2016 (NCEP; it has no MERRA-2 mode) |
| G26m / G26n | Earth-GRAM 2026 (suite 2.2.0), MERRA-2 / NCEP, as a version check |

**User direction 2026-12-13: Earth-GRAM 2026 is the GRAM for these tests.** G26m (MERRA-2) and G26n (NCEP) are the primary GRAM arms in every table. In Mode F the GRAM arms are UFm / UFn, Earth-GRAM 2026 UseForecast. G24m / G24n / G16n are kept only as a version check (one line each, and D1 shows the NCEP side is identical anyway).

All GRAM runs are new files with the seeds of the earlier DEV runs. The smoke runs were bit-identical to dev_gram / dev_gram24m / dev_gram24n / dev_gram26m.

## Cases and truth
- DEV 2022-23: 1056 cases, 44 stations, IGRA truth, at 44 heights 0-18 km above the site.
- 2024: 528 cases at the same stations.
- 2025: 352 cases, the 2025 rows of global_cases.
- No holdout stations (checked with rebuild_bench.check_not_holdout). No 2026 data.

## Order
1. DEV 2022-23 first.
2. Then the locked years: 2024, then 2025 (user go 2026-12-12: "score the locked years as necessary after the full run").

Each period is scored once with this scorer. Diagnostics added later are labelled post hoc.

## Metrics (scripts/global/cmp_score.py, base V2, station-block bootstrap 95 % CI)
- CRPS per var (u, v, T) x band (0-1, 1-5, 5-12, 12-18 km).
- Variogram score (vertical structure).
- Derived quantities: minT 5-18 km, jet max 5-16 km, u / v shear 0-1 km, ballistic wind low / high.
- Threshold-weighted tails: speed > q90, T > q90, T < q10.
- Miss rates 5-95 / 1-99.
- Strata: zone, local season, hour, station elevation.
- Bias, spread / skill, rank-histogram shape.

## Questions to answer
1. V2 vs V1: how much better, where, and is it uniform?
2. V2 vs Earth-GRAM 2026: does it beat both GRAM 2026 modes (MERRA-2, NCEP) in every cell and stratum?
3. MERRA-2 vs NCEP mode: which GRAM mode is better, and where?
4. Do Tempest's gains over clim hold up out of sample (2024, 2025)?
5. How much of V2 is the generator, and how much the station shrink and mix (V2raw)?
6. Failure modes: tails, structure, bias by zone or terrain.

## Data issues log (live; every Earth-GRAM / input problem met during the runs)
| # | when | what | effect on the comparison | handling |
|---|---|---|---|---|
| D1 | 2026-12-12 | Earth-GRAM NCEP mode is **bit-identical** across GRAM2016.exe, 2024b (2.1.1) and 2026 (2.2.0): max diff 0.0 in u, v, T on every member. Checked on the smoke files and by a direct rerun of both executables on cases 0-1 (scratch, M = 20). Same seed (1000 + 7919 i), same NCEP 1997-2015 data. | G16n = G24n = G26n. The NCEP side is **one** source, not three. The version question only applies to MERRA-2 (G24m vs G26m differ by up to about 2-7 units in single members). | Not corruption. All three full runs are kept as a whole-set identity check; results quote one "GRAM-NCEP" line. **Full-set check 2026-12-13 00:51 (1936 cases x 100 members x 44 heights): G26n − G24n max 0.0 exactly; G16n differs by at most 0.01 (u, v, T): the 2016 executable writes its output with 2 decimals, so that is rounding, not a model difference. No NaN in any NCEP file.** |
| D2 | 2026-12-12 | Earth-GRAM 2024b **MERRA-2 NaN bug**: 203 of 1936 cases (10.5 %) at 17 of 44 stations returned NaN at 1-5 heights (Santiago-area CIM00085586 44/44, Cape Town SFM00068816 34/44, Delhi INM00042182 28/44, Antarctic coast and others). Mostly the lowest 0-1 km. | Those profiles are GRAM rerun without the NaN heights, then interpolated back (earthgram2024.run_case24, `nan_band.log`). This is not raw GRAM output. | Main score keeps them, as in all earlier GRAM tables. Sensitivity: `cmp_score.py --drop-repaired` leaves them out. G26m count goes here when its run ends. |
| D3 | 2026-12-12 23:5x | UseForecast NCEP 2023 run: one `WinError 5 Access is denied` when replacing `ufbin_n_b.bin` (a handle held, probably by an antivirus or backup scan). | None. The convert retried after 15 s and succeeded. A second case: `ufbin_m2024_b.bin` (UF MERRA-2 2024, file 36/90), also fixed on the first retry. Running totals (2026-12-13 ~00:40): UF NCEP 2023 5 retries (one needed a 2nd try), UF MERRA-2 2024 2, UF NCEP 2024 6; no file ever reached the 5-try limit, so every case was converted. The .bin is written to `.part` and swapped atomically, so GRAM never reads a half-written file. | Retry loop (5 tries) already in cmp_gram_uf.py. |
| D4 | 2026-12-12 | `cmp_gram{16n,24n,26m,26n}_smoke.npz` are 2-case smoke files padded to 1936 rows with NaN (1934 NaN rows). | They look corrupted if opened directly, but they are not used by the scorer. The full files have no `_smoke` suffix. | None. |
| D5 | 2026-12-13 | Earth-GRAM **2026 MERRA-2 still hits the NaN bug, but rarely**. The earlier rebuild DEV run (`data/earthgram/runs/rebuild_dev_g26m/nan_band.log`) has 2 repaired cases, both Delhi INM00042182 (2022-05-20 12Z, 2023-05-01 12Z), at heights 291-433 m. The 2024b DEV run on the same cases has 123. | 2026 (2.2.0) fixed most of the 2024b MERRA-2 NaN band but not all. The NaN heights are near the 300-450 m band over Delhi in May. | Same repair as D2. **Full CMP G26m run (2026-12-13 00:38): 4 of 1936 cases repaired, all Delhi INM00042182 at 12Z in May** (2022-05-20, 2023-05-01, 2024-05-13, 2025-05-13), heights 281-433 m. 2024b on the same set: 203 cases. The file has no NaN left; G26m differs from G24m by a mean 0.28 / 0.27 m/s (u / v) and 0.11 K (T) per member value, max 35 m/s / 17 K in single members. |
| D6 | 2026-12-13 | The **clim** arm has NaN members: 82 % of case-heights miss at least one of the 100 balloons (a launch that did not reach that height or lacks that level). Median 95 finite members for u, 98 for T; 81-83 at 18 km; 1.4 % of case-heights have < 10. | CRPS (`EG.crps`) ignores NaN members per column and gives NaN below 10 members, so those 1.4 % of case-heights drop out of clim's score only: clim is scored on a slightly smaller set. The climate scorer uses the standard (not fair) ensemble CRPS; with ~83-98 members instead of 100 that adds a finite-ensemble penalty to clim of the order of 0.1-0.3 %, so clim is very slightly disadvantaged. Its spread/skill shows NaN in cells where some case has ≤ 1 member (a display artefact of `np.mean` in the ss table; CRPS is unaffected). | Not corrected (it is how clim is served to V2's mix too). Read clim ties within ±0.3 % as ties. |

## Reporting
- Earth-GRAM is reported only as ratios to Tempest in repo files. Absolute GRAM numbers stay in data/kit/cmp logs.
- Results go in docs/results/COMPARISON_RESULTS.md.
