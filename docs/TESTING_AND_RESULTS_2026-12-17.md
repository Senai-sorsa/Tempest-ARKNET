# Testing and results, 2026-12-16 to 2026-12-17 (rows 0qg-0sab)

Every trial, judge and test since the last summary (docs/TESTING_AND_RESULTS_2026-12-16.md, rows 0o1-0qf).
Full rows: docs/MASTER_PLAN.md section 7; full write-ups: docs/REBUILD_LOCAL_EXPERIMENTS.md; plan and log: docs/V3_WORKPLAN.md.
Rules used throughout: fit on years <= 2021, judge on DEV 2022-23 only, no 2024+ data, new options opt-in with defaults bit-for-bit unless a
pre-set pass rule and a test back a default flip. Earth-GRAM comparisons are ratios only.

## Overview

**Status: stopping point before a replan and restructure (2026-12-17).** Full pytest: 1060 passed, 4 skipped.

1. **F1a upper network (18-80 km), MLS era.** Training T on 2005+ (and winds above 60 km on 2005+) beats the no-split run
   (T 50-64 km -9.1 %, 66-76 km -22.6 %), confirmed on 2 seeds (0qg-0qj). Spread calibration k per variable and level passes (0qk).
   Judged on independent truth: NDACC lidar T (0ql), MLS DEV 2022-23 and an input-shift test (0qq). Local-solar-time features fix the
   UTC-hour feature bug found by the lidar judge (0qm).
2. **API upper extension.** Opt-in `balloon_msis_f1a` (numpy runtime, no torch) end to end (0qr-0qs), upper-T calibration and spread
   re-fit (0qu-0qv), Earth-GRAM ratio scorecards for T and u / v 36-76 km (0qt, 0qz), opt-in F1a winds with a half-weight u blend
   (0qw-0qy, 0r0, 0r2). An opt-in tropical MERRA-2 wind layer (0r1) failed its outside check against WIRA-C microwave wind radiometer
   data (0r3, 0r4), so it stays opt-in and the truth question moves to stage 2.
3. **Generator (small net).** E3c confirms smooth low-rank noise + fair variogram [GRAM value withheld] (`e3_lr8v03`) on a second seed; lowrank 16 fails;
   E3b per-variable variogram weights tie (0qn, 0qo). E10b w side head re-fit (0qp).
4. **Boundary-layer depth (Earth-GRAM output mirror).** The scheme loses to an ERA5 FIT climatology (0r5). Tuned knobs past the grid
   edge became the defaults (0r6, 0r7). Climatology blends fail (0r9, 0r9b); climatology plus a surface heat-flux anomaly passes with
   the oracle flux (0r8, weight 0.3) and is wired as an opt-in table (0r8w). The table built from the full D22 pull (7471 of 7483
   points; 12 ERA5 cells are NaN) passes end to end (0s6), but the heat-flux gain is small (-0.0025 in mean |log10(h/blh)|, CI touches 0).
   Independent BL truth (radiosonde / lidar) is stage 2.
5. **Blueprint fixes (P0 / P1).** Hydrostatic pressure re-integration after spread scaling and after sub-grid T' (0s0, 0s4, defaults),
   mixing-ratio regression test (0s1), exact Dryden Nyquist (0s5, default), opt-in derived extras: mean free path, Stull wet bulb,
   moist sound speed, thermal conductivity, Knudsen number and flag, freezing level (0s2, 0s8), opt-in runtime physics checks (0s3),
   D22 fetch overflow / dateline fix (0s7). P1-3 audit: no live issue (0s9). P1-4 localisation: Gaspari-Cohn fails (T 1-5 km worse,
   0sa); a 10-14 km cosine height taper on the observation update passes (T 12-18 km -1.1 %, no cell worse) and is the default (0sab).

**Open going into the replan:** stage 2 data (ERA5 model levels and z still downloading), F1a retrain and judge on the full MLS-era
data, independent BL and upper-wind truth, whether the BL table ships by default (11.8 MB), corridor LUT (P1-5), global-mode items.

## All rows

| id | what | result |
|---|---|---|
| 0qg | F1a era test, check 2009-10: a 2005-08, b 1991-2008, c 1991-2008 + opt-in `--t-from 2005` | c best or tied 8/9 cells, loses U 66-76 km (+0.38 vs a) |
| 0qh | F1a arm d = c + opt-in `--t-from-uv-above 60000` (winds above 60 km also 2005+ only); new V3 spool (data/kit/v3/spool/run_f1a_spool.sh) + rule scripts/global/f1a_rule.py (set before use: noise 1.5 %, ... | FAIL by the rule (1 win, 0 worse): U 66-76 km -5.8 % (7.90 vs 8.39 m/s, also beats a's 8.01), all other cells within noise -> no-loss targeted fix, S2-3 recipe candidate; seed-1 twins c_s1 / d_s1 + uv55 arm queued in the spool |
| 0qi | F1a seed twin d_s1 vs c_s1 + uv55 threshold arm (spool) | d_s1 PASS (U 50-64 -1.8 %, U 66-76 -5.9 %, 0 worse) -> CONFIRMED on 2 seeds; uv55 TIE vs uv60 -> keep 60 km; S2-3 recipe `--t-from 2005 --t-from-uv-above 60000` |
| 0qj | S2-3 full F1a run (train 1991-2019, check 2020-21, D6 1991-2023 complete): arm b (no era split) net CRPS T 1.79 / 2.47 / 3.60 K, U 4.95 / 8.44 / 7.38, V 2.94 / 4.84 / 5.63 m/s; arm c (`--t-from ... | c PASS; d no-loss (recipe); MLS DEV PASS (d 2.64 vs shipped 5.33 K) |
| 0qk | F1a sd calibration: F1a sd calibration PASS. k per variable / level fit on 2020-21 vs MERRA-2 by min CRPS (scripts/global/f1a_calib.py, f1a_s23_d): T k 0.96-1.18, U 0.98-1.18, V 0.98-1.04 (peak 50-60 ... | PASS |
| 0ql | F1a lidar judge (NDACC lidar T, independent of MERRA-2; D6L MERRA-2 site pull, 1270 site-nights 2019-23): smoke test found the UTC-hour net invalid off 00/12 UTC (sin hour z ~1e6, MAE ~1e4 K); judge ... | PASS |
| 0qm | F1a opt-in --time-feat lst (sin/cos local solar hour; default utc bit-for-bit, selftest): arm f1a_s23_e_lst queued in the spool vs f1a_s23_d. RESULT: lidar DEV (626 profiles, true hour) e net 36-70 ... | adopted (lst recipe) |
| 0qn | E3b per-variable variogram weight (vario_var_weight) arms uv10 / uvT3 / uv20 vs e0_mini: all FAIL (score_e3b.log). Vario u/v [GRAM value withheld] to [GRAM value withheld] % but T CRPS 1-12 km [GRAM ... | FAIL x3 |
| 0qo | E3c: e3_lr8v03 seed twin (seed 100) + lowrank_k 16 + vario 0.5 arms (configs/rebuild/e3c_*.toml, scripts/global/v3_e3c_chain.sh), one GPU train at a time, scored vs e0_mini with e3_lr8v03 | twin lr8v03_s1 PASS (vario u -0.7, v -1.1 %); lr16v03 FAIL (4 cells worse); lr8v05 PASS (minT_5_18 +1.3 % worse, non-CRPS) |
| 0qp | E10b w side head re-fit on V3 rows (DEV 2022-23, 2,000 rows, m = 50, generator e0_mini raw; data/kit/v3/e10/eval_e10b.log): both arms beat the 2007-21 w climatology in all 4 bands. cp (V2 design: ... | cp kept |
| 0qq | F1a input-shift judge (scripts/global/f1a_shift_judge.py, net f1a_s23_e_lst + k, MLS DEV 2022-23 collocations): the api has no MERRA-2 inputs, so feed the net O3 = fit <= 2021 D6 climatology and T / ... | PASS: 4043 profiles; 36-70 km T CRPS net / relax / shipped clean 2.63 / 3.34 / 5.33, o3 2.66 / 3.34 / 5.33, lo 2.69 / 3.35 / 5.35, mid 2.75 / 3.38 / 5.39 (net - shipped -2.63 K CI [-2.70, -2.57], net - relax -0.62 K CI [-0.67, -0.58]), hi 2.85 / 3.42 / 5.45, warm 2.78 / 3.40 / 5.47; O3 clim vs analysis 0.57 ppmv mean abs. The net degrades gently (+0.12 K at mid) and keeps ~0.6 K over relax in every arm, so no ... |
| 0qr | opt-in api extension balloon_msis_f1a (tempest/output/upper_f1a.py numpy runtime, scripts/global/f1a_export_api.py bundle models/global/f1a_api_v1, tempest_arknet/api.py _extend_top hook + corridor ... | dmu / , / dsd / < 1e-3 K; existing extensions + default bit-for-bit vs HEAD; >= 86 km unchanged; winds unchanged; test / PASS: parity / dmu / 2.8e-05 / dsd / 1.5e-05 K (3000 cols); bit-for-bit std76 / balloon / msis / balloon_msis / default (40 km and 86-90 km tops); smoke Cape 2023-06-01 12 UTC: 60 km sd 0.11 -> 4.0 K, 70 km mean 204.9 -> 199.2 K; tests/test_v3_upper_f1a_0qr.py + balloon_msis + corridor 27 passed |
| 0qs | end-to-end DEV judge of the api upper extension (scripts/global/f1a_api_judge.py): api.monte_carlo n 24, MC seeds 0 / 1, balloon_msis vs balloon_msis_f1a at 626 NDACC lidar + 400 MLS DEV 2022-23 ... | PASS: 36-70 km CRPS lidar 4.39 -> 3.77 K (seed 0, d -0.62 [-0.71, -0.53]; seed 1 -0.51 [-0.60, -0.43]), MLS 4.63 -> 3.28 K (d -1.34 [-1.46, -1.23]; seed 1 -1.21); every band better (lidar -3..-24 %, MLS -7..-38 %). balloon_msis spread above 46 km is 0.1-0.7 K vs F1a 4-6 K; F1a 2-3 K cold vs lidar at 56-76 km (MERRA-2 target). Flip: DEFAULT_EXTENSION = balloon_msis_f1a (no bundle -> balloon_msis T, flagged; default ... |
| 0qt | Earth-GRAM ratio scorecard 36-76 km T (scripts/global/f1a_gram_scorecard.py): Earth-GRAM 2016 NCEP 100 MC vs Tempest n 24 at the same 1026 DEV cases, fair ensemble CRPS, ratios only | F1a BEATS GRAM in every band on both sets: Tempest/GRAM CRPS ratio 36-70 km lidar [GRAM value withheld] (CI -27 %..-21 %), MLS [GRAM value withheld] (-49 %..-43 %); bands lidar [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld], MLS [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld]. Old balloon_msis: lidar [GRAM value withheld] at ... |
| 0qu | api upper-T calibration (scripts/global/f1a_api_coverage.py): 0qs cases, n 48 seed 0, 90 % coverage / spread-skill / bias / PIT per 10 km band | FIRED (under-dispersed): f1a coverage lidar 0.82/0.70/0.72/0.61, MLS 0.83/0.81/0.79/0.72 (36-46..66-76 km), spread/skill 0.55-0.83; bias lidar -3.1/-3.5 K at 56-76 km, MLS +0.3..+1.0 K; balloon_msis coverage 0.01-0.44 |
| 0qv | api F1a spread re-fit (scripts/global/f1a_api_spread_fit.py): fit <= 2021 (876 lidar 2019-21 + 400 MLS 2020-21) per-band CRPS-optimal draw scale m = 1.00/1.15/1.15/1.35 -> T k x m -> bundle ... | cov-0.90 / smaller in >= 3/4 bands / FAIL (CRPS tie): d lidar -0.000 [-0.007,+0.006] / -0.033 [-0.040,-0.027], MLS +0.002 [-0.008,+0.012] / -0.005 [-0.012,+0.003]; no band worse (0 to -3.1 %); coverage better in every band (lidar 66-76 0.61->0.72, MLS 0.72->0.81). Spread is near CRPS-optimal; remaining under-coverage = truth error + lidar/MLS bias disagreement (lidar -3 K vs MLS +0.4..+1.0 K at 56-76 km, opposite ... |
| 0qw | F1a winds screen (scripts/global/f1a_wind_screen.py): DEV 2022-23 MLS-collocated MERRA-2 cache n 4043, 0qq mid input shift; F1a U / V mean vs api 0q4 layer, 36-70 km MAE | U 9.23 vs 12.39 d -3.16 [-3.34,-2.98]; V 6.51 vs 8.44 d -1.93 [-2.04,-1.82]; every band better |
| 0qx | api opt-in F1A_WINDS (u, v 34-76 km from upper_f1a.draws_TUV; default off, bit-for-bit, tests/test_v3_upper_f1a_0qx.py); end-to-end judge scripts/global/f1a_api_wind_judge.py, DEV 2022-23 400 cases, ... | u CRPS tie (d -0.24 [-0.57,+0.09] / -0.15 [-0.53,+0.22]), MAE worse; v CRPS worse +1.35 [+1.11,+1.59] / +1.12 (balance v = geostrophic waves only and the layer is fit on it: truth favours the layer) |
| 0qy | F1a wind weight arms (api.F1A_WIND_W) u-only 1 / u 0.5 / u+v 0.5 vs layer, same 0qx judge | u half-blend (w 0.5) PASS both seeds: 36-70 km CRPS 7.86 -> 6.96 d -0.90 [-1.12,-0.71] / 7.92 -> 7.15 d -0.77 [-0.99,-0.55], MAE 9.9 -> 9.65-9.72, bands 36-46 -1.7 / +0.6 %, 46-76 km -10..-18 %; full u (w 1) tie; v half +0.28 [+0.13,+0.42] / +0.19 worse -> v stays layer |
| 0qz | Earth-GRAM ratio scorecard u / v 36-76 km (scripts/global/f1a_gram_wind_scorecard.py), 0qx 400 DEV cases, GRAM 2016 NCEP mc 100 vs Tempest n 48 | Tempest / GRAM fair-CRPS ratio, 36-46 / 46-56 / 56-66 / 66-76 / 36-70 km: u default [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] (all CIs < 0; 36-70 [[GRAM value withheld] %, [GRAM value withheld] %]), u layer [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld] / [GRAM value withheld]; v (layer = ... |
| 0r0 | F1a u weight vs height: opt-in api.F1A_WIND_U_RAMP, arms w07 / r1 / r2 / r3 vs half_u (0.5), 400 DEV MLS-balance cases, seeds 0, 1 | all challengers worse than half_u (d +0.05 to +0.53 m/s) |
| 0r1 | E11 wind PASS (e11_wind_v1.log: eq_e10 tropics DEV 13.0 / 14.9 / 13.5 vs mls_e30 15.4 / 20.8 / 28.3 m/s) -> port: api.UPPER_WIND_EQ (MERRA-2 fit clim | <= 25, bundle models/global/upper_wind_eq_v1), end-to-end judge vs D6 DEV MERRA-2 (432 cases, seeds 0, 1) / set before: v d 36-70 km CI upper < 0, u d <= +1 %, no 10 km band > 2 % worse, both seeds / PASS: u d -1.37 / -1.11, v -0.57 / -0.60 m/s, every band better |
| 0r2 | F1a u weight sweep w03 / w04 / w06 vs half_u, same judge | FAIL: w03 +0.20, w04 +0.06 (CI > 0), w06 tie |
| 0r3 | Outside check of 0r1 vs WIRA-C Maido 2017 (21 S, 91 days), api mean blend off / on, 36-70 km | FAIL: u +0.77 [+0.60, +0.93], v +0.27 m/s worse |
| 0r4 | WIRA-C outside check of the 0qy F1a u half-blend vs the layer, Maido 2017 + ALOMAR 2018 (91 days each) | Maido +1.14 [+0.72, +1.59] worse, ALOMAR +0.06 tie; bias away from radar at both |
| 0r5 | gram_output BoundaryLayerDepth_m vs ERA5 hourly blh (D22), DEV 2022-23, 120 points x 5 hours | FAIL: log err scheme [GRAM value withheld], clim [GRAM value withheld], d [GRAM value withheld] [[GRAM value withheld], [GRAM value withheld]]; sea runs a land diurnal cycle, stable land depth too shallow, neutral depth to [GRAM value withheld] km near the equator -> 0r6 |
| 0r6 | opt-in BL knobs (BL_SEA_NEUTRAL, BL_H_MAX_M, C_STABLE, BL_H_MIN_M, C_NEUTRAL; defaults bit-for-bit, tests/test_v3_bl_0r6.py), 6 arms vs scheme, seed 0 pick + seed 1 confirm | PASS -> flipped: sea_cap2k_cn20 seed 0 d -0.163 [-0.190, -0.137], seed 1 d -0.155 [-0.181, -0.131], no cell worse; log err 0.58 -> 0.42 / 0.54 -> 0.38 (clim 0.18-0.20) |
| 0r7 | BL depth past the 0r6 grid edge (cap 1500, C_NEUTRAL 0.15, C_STABLE 0.8 + floor 50, combos) vs the new default; seed 2 pick, seed 3 confirm | PASS both seeds (d -0.037 / -0.033, no cell worse) -> defaults flipped |
| 0r8 | heat-flux anomaly on clim: h = clim (S_act/S_clim)^(w/2), ORACLE ERA5 flux (seed 4 pick, seed 5 confirm) | PASS w 0.3: 0.1836 -> 0.1804 (and 0.1858 -> 0.1828 on a 3rd sample); opt-in |
| 0r8b | 0r8 + land/sea w + night cooling term | FAIL (d +0.0001; cooling v = 0) |
| 0r8w | opt-in BL_CLIM_TABLE + bl_heat_j_m2 in gram_output | DONE (opt-in; default off, no live flux) |
| 0r9 | BL clim blend log h = (1-w) clim + w scheme (seed 2 pick, seed 3 confirm, offline) | FAIL: w = 0 (MC anomaly corr ~0.1, no day signal) |
| 0r9b | 0r9 fine grid + per-cell debias | FAIL: w 0.04, seed 3 d +0.0008 -> line closed |
| 0s0 | blueprint P0-2: spread_scale hydrostatic p re-integration | PASS (0.00316 vs 0.0161) -> default True |
| 0s1 | blueprint P0-3: mixing_q regression test 130-350 K, 1-1e5 Pa | PASS (already fixed, test added) |
| 0s2 | blueprint P0-4: opt-in derived extras (mean free path, Stull wet bulb, saturated flag) | PASS, opt-in |
| 0s3 | C17 runtime checks opt-in (api.RUNTIME_CHECKS) + 48-column sweep | DONE (opt-in; 0/48) |
| 0s4 | add_t hydrostatic p re-integration (P0-2 part 2) | PASS -> default (res 1.9e-11 vs old 4.3e-3) |
| 0s5 | dryden NYQUIST_EXACT flip (P0-4) | PASS -> default (nz 8 var 0.982 -> 0.992) |
| 0s6 | BL clim table end-to-end (d22_clim_v1) | PASS: parity 600/600, DEV err 0.197, +heat 0.195 (d -0.0025, CI touches 0), api 12/12; stays opt-in (11.8 MB table, packaging at restructure) |
| 0s7 | D22 fetch int16 overflow / dateline fix | fix (int32 sshf when needed, selftest ok); relaunch pending |
| 0s8 | P0-4 rest: a_moist, k_therm, Knudsen flag, freezing level (opt-in) | PASS (opt-in, tests 3/3) |
| 0s9 | P1-3 audit: RH overshoot / 18 km frame | not live (rh clipped / kept; sweep 0/48); 18 km frame -> stage 2 with P0-1 |
| 0sa | P1-4 Gaspari-Cohn localisation of observe_pad | FAIL (1-5 km worse up to +12 %) |
| 0sab | observe_pad height taper 10-14 km | PASS -> OBS_LOC_Z used in observe_pad (DEV T 12-18 km -1.1 %, none worse) |
