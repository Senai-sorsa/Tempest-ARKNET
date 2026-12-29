# Snapshot manifest

Added by hand on 2026-12-29: `CURRENT_STATE.md` and `docs/results/VERDICT_INDEX.md`. The name of the locked-years raw folder is shown as `<locked-years>` throughout, also inside code (`scripts/queue/validate_queue.py`, `scripts/wave12/check_wave3_mr90_gate.py`): those two are review copies and their path checks do not work as published.

- Made: 2026-12-29T00:14-06:00
- Source commit: `4d145806015615944eee298f7e1c885f28b0d15a` (`earthgram-comparison`), plus uncommitted working-tree code, configs, tests and docs, and outbox receipts
- C: free: 84 GB
- D: free: 24 GB
- Branch: 4627 files, 37.34 MB (without this file)
- `.npz`, `.png`, `.pdf` and similar files were dropped at this snapshot; `DATA_GUIDE.md` still names them, they are in the previous commit `3b512df2`
- `[GRAM value removed]` = absolute Earth-GRAM value; ratios, percentages, intervals and win / tie / loss counts are kept. `[removed: test-year result]` = 2024+ result. `<REPO>`, `<HOME>`, `<private>`, `<email>` = scrubbed text

## `data/raw/` top-level folders (not in this branch)

| Folder | GB | Note |
| --- | --- | --- |
| era5_ml | 33.226 |  |
| era5_em | 31.605 |  |
| dl_gfs_gram_d3 | 26.921 |  |
| dl_igra2_c8 | 23.582 |  |
| merra2_d6 | 21.304 |  |
| era5_global | 11.521 |  |
| arm_sgp | 7.315 |  |
| wb2_hres_global | 6.901 |  |
| cosmic1_le2018 | 6.875 |  |
| era5_d22_ts | 6.624 |  |
| aura_mls_v5 | 6.349 |  |
| cloudnet | 4.529 |  |
| ghcnh | 3.789 |  |
| sat_d8 | 2.470 |  |
| era5_global_extra | 2.292 |  |
| cgls_lc100 | 1.710 |  |
| etopo2022_30s | 1.642 |  |
| tall_towers | 1.395 |  |
| dl_bufr_202101 | 0.883 |  |
| asos_global | 0.776 |  |
| merra2_m2iu_s1171 | 0.653 |  |
| era5_sshf | 0.483 |  |
| tidi_d31 | 0.480 |  |
| dl_ndacc_lidar | 0.409 |  |
| gefs_rf_long_aligned | 0.377 |  |
| era5_ml_z | 0.343 |  |
| ro_d7_40km | 0.334 |  |
| gefs_rf_long | 0.331 |  |
| igra_2026 | 0.292 |  |
| igra | 0.292 |  |
| era5_2026h2 | 0.285 |  |
| era5_gust_sites | 0.281 |  |
| pirep | 0.270 |  |
| era5_em_2026h2 | 0.251 |  |
| merra2_d6l | 0.220 |  |
| rocketsonde_d855000 | 0.198 |  |
| era5_cds_2026h2 | 0.178 |  |
| igra_denver | 0.123 |  |
| igra_denver_2026 | 0.123 |  |
| igra_denver_full | 0.123 |  |
| wira_c | 0.123 |  |
| satclip_l10 | 0.103 |  |
| isd | 0.099 |  |
| uscrn_monahans | 0.099 |  |
| era5_fsr | 0.099 |  |
| om_previous_runs | 0.081 |  |
| asos | 0.079 |  |
| asos_dev_2016_21 | 0.050 |  |
| nexrad_nvw | 0.017 |  |
| asos_dev | 0.017 |  |
| era5_static | 0.015 |  |
| igra_history | 0.013 |  |
| wtk | 0.010 |  |
| indices_i17 | 0.006 |  |
| spacewx | 0.003 |  |
| asos_2026 | 0.002 |  |
| dl_gfz_kp | 0.002 |  |
| dl_bom_rmm | 0.002 |  |
| asos1min_denver_probe | 0.001 |  |
| indices_vortex | 0.001 |  |
| _dl_v45 | 0.001 |  |
| dl_cpc_ao | 0.000 |  |
| dl_psl_omi | 0.000 |  |
| igra_list | 0.000 |  |
| igra_meta | 0.000 |  |
| indices_2026h2 | 0.000 |  |
| indices_2026h2.run1 | 0.000 |  |
| indices | 0.000 |  |
| indices_v3 | 0.000 |  |
| qbo_fub_d23 | 0.000 |  |
| qbo_fub_d23_sing | 0.000 |  |
| jornada_csis | 0.000 |  |
| innov_eesc_20261205 | 0.000 |  |
| dl_ozonewatch | 0.000 |  |
| dl_gruan |  | locked, not measured |
| empty_cds | 0.000 |  |
| igra2_data | 0.000 |  |
| nexrad_nvw_t3 |  | locked, not measured |

## Branch contents

| Folder | Files | MB |
| --- | --- | --- |
| docs/results | 118 | 6.42 |
| data/kit | 638 | 5.78 |
| docs/ideas | 965 | 4.76 |
| configs/rebuild | 639 | 3.11 |
| scripts/global | 430 | 2.87 |
| docs/plans | 22 | 1.89 |
| scripts | 441 | 1.47 |
| tests | 294 | 1.24 |
| data/condensed | 10 | 1.14 |
| new_plan_kit | 150 | 0.99 |
| (root) | 26 | 0.86 |
| archive/docs | 74 | 0.69 |
| scripts/queue | 11 | 0.68 |
| tempest/generator | 17 | 0.47 |
| configs/scoring | 5 | 0.38 |
| docs/notes | 11 | 0.32 |
| tempest_arknet | 12 | 0.30 |
| tempest/output | 42 | 0.29 |
| docs/reviews | 14 | 0.29 |
| tempest_weather_v2 | 24 | 0.29 |
| docs | 13 | 0.25 |
| docs/assets | 3 | 0.20 |
| tempest/scoring | 15 | 0.19 |
| results/H9 | 30 | 0.19 |
| docs/pages | 7 | 0.16 |
| tempest_weather | 15 | 0.16 |
| docs/gemini | 11 | 0.15 |
| tempest/calibrate | 20 | 0.15 |
| docs/data | 12 | 0.13 |
| docs/labs | 4 | 0.12 |
| scripts/track5b | 6 | 0.12 |
| tempest_weather_v2/tests | 20 | 0.12 |
| tempest/ingest | 21 | 0.11 |
| tempest/forecast | 9 | 0.11 |
| configs | 78 | 0.11 |
| results/G4_v3 | 5 | 0.10 |
| archive | 3 | 0.07 |
| tempest/geo | 13 | 0.06 |
| tempest_weather/flight | 5 | 0.05 |
| tempest | 7 | 0.05 |
| scripts/wave12 | 9 | 0.05 |
| tempest_arknet/tests | 2 | 0.04 |
| tempest/profiles | 9 | 0.04 |
| docs/research | 4 | 0.04 |
| docs/specs | 3 | 0.04 |
| configs/s25 | 111 | 0.03 |
| scripts/track5a | 2 | 0.02 |
| tempest/physics | 7 | 0.02 |
| tempest/ops | 4 | 0.02 |
| archive/Code-Modifications | 11 | 0.02 |
| results/G2 | 12 | 0.02 |
| configs/v4 | 14 | 0.02 |
| tempest_weather/distributions | 8 | 0.01 |
| scripts/track1 | 3 | 0.01 |
| docs/global | 3 | 0.01 |
| tempest_weather/sources | 3 | 0.01 |
| tempest/gust | 3 | 0.01 |
| paper | 3 | 0.01 |
| docs/final_test | 128 | 0.01 |
| tempest/eval | 2 | 0.01 |
| results/G3 | 4 | 0.01 |
| results/G4 | 3 | 0.01 |
| tempest_arknet/examples | 1 | 0.01 |
| tempest/nearterm | 2 | 0.01 |
| tempest_weather/coupling | 3 | 0.00 |
| notebooks | 3 | 0.00 |
| results/G3_v2 | 2 | 0.00 |
| examples | 2 | 0.00 |
| scripts/track2 | 2 | 0.00 |
| results | 2 | 0.00 |
| results/G1 | 2 | 0.00 |
| tempest_weather_v2/data | 2 | 0.00 |
| docs/templates | 1 | 0.00 |
| docs/final_test_2026h2 | 8 | 0.00 |
| tempest/runtime | 2 | 0.00 |
| results/G5_v3 | 1 | 0.00 |
| docs/tests | 2 | 0.00 |
| tempest/past | 1 | 0.00 |
| tempest/analogs | 1 | 0.00 |
| tempest/drivers | 1 | 0.00 |
| docs/paper | 1 | 0.00 |
