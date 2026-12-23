# Experiment index, 2026-12-04 to 2026-12-06 (Period G)

`ALL_EXPERIMENTS.md` covers every experiment up to 2026-12-04. This index lists each later experiment, diagnostic and verdict, one row per section of `REBUILD_LOCAL_EXPERIMENTS.md`. The line number points to the full write-up: the recipe, the logs, every scored cell and the reasoning behind the decision. The headings carry the verdict words (PASS, FAIL, NULL, tie, near-pass, candidate, adopted). Scores are on DEV 2022-23 (1,056 IGRA cases; GRUAN 1,277 cases), as % change against `t43_am_daily` unless the section says otherwise. Earth-GRAM numbers appear only as relative differences.

| log line | experiment and verdict |
|---|---|
| 3328 | Forensic audit verification (2026-12-04), run 2: second external audit, claims checked against the code |
| 3373 | Run 1 follow-up: the "see below" opt-ins (2026-12-04) |
| 3389 | H1c result (2026-12-04 23:0x): H1b retry with a learning head, NULL again; true-Δz head closed |
| 3434 | T14 + API1 (23:3x) |
| 3439 | AUD-E3 station-cluster bootstrap (23:4x): closed, no code |
| 3449 | B5f result (2026-12-05 00:01): PASS, the balloon fine-tune gain is real out of sample |
| 3511 | H5d result (2026-12-05 01:3x): PASS, adopted |
| 3530 | AUD-E5 result (2026-12-05 01:41): tie, not adopted |
| 3538 | H7 result (2026-12-05 02:0x): FAIL, closed |
| 3553 | AUD-E2 result (2026-12-05 02:14): FAIL, not adopted |
| 3559 | AUD-E4 result (2026-12-05 02:45): FAIL, not adopted; the D1-001 bug was real |
| 3627 | H5f result (2026-12-05 02:5x): bench PASS, not adoptable yet |
| 3639 | H5g diagnosis (2026-12-05 02:5x): closed |
| 3655 | Adopted recipe vs Earth-GRAM 2026 (2026-12-05 02:5x) |
| 3671 | S5-006 result: bank fade above the top valid level (2026-12-05 03:10) |
| 3761 | AUD-E1 result: vf50 gap 5 (2026-12-05 05:01) |
| 3792 | AUD-E1b result: gap 5 with the linear term restored (2026-12-05 06:34) |
| 3866 | AUD-E1c result: gap 5 seed check (2026-12-05 08:23) |
| 3875 | Innovation programme I1 / I2 (2026-12-05, MASTER_PLAN [GRAM value withheld]) |
| 3887 | Innovation programme I3 / I5 / I6 / I9 / I12 (2026-12-05 08:3x-09:1x) |
| 3950 | I7 premise check + build (2026-12-05 ~09:00) |
| 3970 | I8 few-sounding conjugate adaptation (2026-12-05 ~09:00, exp_I8.log) |
| 3987 | I4 censored-RH arm (i4_rh_censor, scored 09:00; exp_I4.log, exp_RH_I4.log, innov_I4_sat.log) |
| 3993 | I6 chi-chain lag-12 pairs (09:02; exp_I6_lag12.log, results/H9/h9a_lag12_chichain.csv vs h9a_lag12.csv) |
| 3996 | I8 variant ladder v3-v4 (2026-12-05 ~09:40; exp_I8v3_pool3.log, exp_I8v4_climN.log, exp_I8v4b_climN_nogood.log) |
| 4013 | I8 v5: is the E3 gap still there on H5d, and what is it? (~09:50; scratch e3_on.py / t01_diag.py, numbers here) |
| 4045 | I6 ladder v2 result: chi chain in 12 h lag pairs (2026-12-05 09:42) |
| 4056 | I6 ladder v3 result: chi chain in 24 h lag pairs (2026-12-05 10:11) |
| 4121 | I5b fix before training: terrain at the station, not the store point (2026-12-05 10:5x) |
| 4128 | I6 ladder v4 result: chi-rho 0.25 and lag 6 h (2026-12-05 10:54) |
| 4135 | I6 ladder v5 result: lag 6 h at chi-rho 0.5 / 0.25 (2026-12-05 11:15) |
| 4143 | I9 v1 result: EESC input (2026-12-05 11:16, exp_I9.log) |
| 4153 | Cold-T tail check 12-18 km, answered from exp_I9.log (2026-12-05 11:2x, no new run) |
| 4158 | SB1 result: stratosphere splice, no training (2026-12-05 11:30, exp_SB1.log) |
| 4166 | I7 v1 result: observation-operator fine-tune (2026-12-05 11:53, exp_I7.log) |
| 4177 | SB2 result: T bank capped at 10 km, in-model (2026-12-05 11:57, exp_SB2.log) |
| 4192 | I9c result: I9 seed replicate (2026-12-05 12:32, exp_I9c.log) |
| 4255 | I7b result: obs operator with a wider start width, sigma0 800 m (2026-12-05 13:00, exp_I7b.log) |
| 4273 | SB3 result: balloon u/v targets capped at 12 km (2026-12-05 13:28, exp_SB3.log) |
| 4303 | I8 ladder v6 = I8c result: low-level T climatology at local solar time as inputs (2026-12-05 13:31, exp_I8c.log) |
| 4312 | SB4 result: SB2 (T bank x1.7 capped at 10 km) + EESC input (i9 base) (2026-12-05 14:10, exp_SB4.log) |
| 4325 | I4 ladder v2 = I4b (rh_censor + saturated rows up-weighted) result (2026-12-05 14:29, exp_I4b.log, exp_RH_I4b.log, innov_I4b_sat.log) |
| 4388 | I9 ladder v2 = I9b (EESC x polar spring weight) result (2026-12-05 15:05, exp_I9b.log) |
| 4404 | I8 ladder v7 = I8d (departure bank min_valid 36 -> 12) result (2026-12-05 15:07, exp_I8d.log) |
| 4419 | I7 ladder v3 = I7c (obs operator, steps 4800) result (2026-12-05 15:17, exp_I7c.log) |
| 4439 | SB5: no T-bank draws above 12 km (2026-12-05, scored 15:41, `exp_SB5.log`) |
| 4465 | SB4b: seed check of SB4 (2026-12-05, scored 16:13, `exp_SB4b.log`) |
| 4486 | I9d: seed check of I9b (polar ozone weighting) (2026-12-05, scored 16:38, `exp_I9d.log`) |
| 4505 | I9d zone split (16:5x, `exp_zone_I9d.log`; scratchpad scorer = rebuild_t46_score per /lat/ zone) |
| 4575 | I4c (cloud / BLH / CAPE climatology inputs): FAIL (17:0x) |
| 4581 | SB zone split (`exp_zone_SB.log`, 16:59): SB9 dropped before it ran |
| 4588 | I7d (I7c recipe on a 100k-ERA5 mix, 87 % balloon, 3450 steps): middle ground (17:1x) |
| 4596 | SB7 (SB2 + T bank de-meaned above 12 km, spread kept): FAIL (17:2x) |
| 4601 | 2026-12-05 17:5x — Tropical 12-18 km wind tail by QBO phase (new weakness) |
| 4616 | 2026-12-05 17:5x — SB4 vs Earth-GRAM 2026 (DEV 2022-23, n = 1056) |
| 4628 | 2026-12-05 18:0x — I7e (SB4 recipe on the I7d 100k-ERA5 mix): stacks, small win |
| 4636 | 2026-12-05 18:2x — I5b (ETOPO station-scale terrain) FAIL on the gate, weak rough-terrain hint |
| 4679 | 2026-12-05 18:5x — WT1 step 1: where the strong-wind tail loses to GRAM 2026 |
| 4703 | 2026-12-05 19:0x - I7f, I7eb seed check, WT2 shrink scored |
| 4720 | 2026-12-05 19:2x - QBO1 design (why the QBO phase cannot fix spread) |
| 4724 | 20:0x - WT2b shrink variants scored (exp_WT2b.log, exp_zone_WT2b.log; DEV n = 1056) |
| 4738 | 20:1x - I7g (I7f + obs_op_zmin 8 km) scored (exp_I7g.log, exp_qbo_I7g.log, exp_zone_I7g.log) |
| 4749 | 20:1x - I7h (I7f + obs_op_zmin 5 km) scored (exp_I7h.log, exp_qbo_I7h.log, exp_zone_I7h.log) |
| 4758 | 20:4x - I7i (SB4 recipe, 1000 steps) scored: drift test |
| 4799 | SB10 — strat splice of the drift test (2026-12-05 20:5x) |
| 4818 | QBO1 — QBO phase as a main-network input (2026-12-05 21:1x) |
| 4856 | WT3 result (main score, 2026-12-05 22:3x; `exp_WT3.log`, % vs t43, DEV n = 1056) |
| 4941 | WT2c: shrink dose response (scored 22:46; `exp_WT2c.log`, `exp_zone_WT2c.log`, DEV n = 1056) |
| 4955 | WT4 — is the WT2 wind shrink real out of time? (2026-12-05 22:5x) |
| 4967 | SB11b / QBO1c (anchor >= 12 km to i9_base, splice fixed) - scored 2026-12-05 23:19 |
| 4988 | PR1 scored 23:30: gate FAIL (polar cold tail did not move) |
| 5000 | T8b: GRUAN balloon-error-aware scoring (23:47) |
| 5006 | SB11c scored 00:04: tail gate PASS, variogram FAIL (not adopted; SB11e queued) |
| 5020 | SB11d verdict (00:4x): RH fixed, variogram not |
| 5082 | I4d probe: is a saturation point mass worth a model head? (01:0x, CPU, no training; `exp_RH_snap.log`, `exp_RH_infl.log`) |
| 5174 | 2026-12-06 02:1x SB11g verdict (anchor 12 km + taper, half the rows anchored): NEAR-PASS, fails polar T only |
| 5191 | 2026-12-06 02:2x SB11h verdict (anchor 12 km, 3 km -> 6 km taper, all rows anchored): PASS, adoption candidate |
| 5258 | 2026-12-06 02:5x PR2 verdict (polar balloon rows x4, sb4_ee recipe): FAIL, inert |
| 5285 | 2026-12-06 02:5x — SB11i (anchor frac 0.7) verdict: near-pass; the polar cell fails by 0.2 pt |
| 5295 | 2026-12-06 03:1x — SB11hs (SB11h seed 100) verdict: PASS, SB11h confirmed as the anchor reference |
| 5314 | 2026-12-06 03:3x — SB11k (4.5 km taper) verdict: PASS, with better tails than SB11h; seed check queued |
| 5334 | 2026-12-06 03:5x — PR3 re-think: polar oversampling cannot reach the anchored levels |
| 5346 | 2026-12-06 04:1x — Polar cold-tail origin: the anchor's base model carries it |
| 5382 | 2026-12-06 04:2x — SB11ks (SB11k seed 100) verdict: PASS; SB11k is the anchor reference |
| 5402 | 2026-12-06 04:4x — I5c (terrain on SB11h) verdict: FAIL on the gate; terrain trades u for v at every rung |
| 5470 | 2026-12-06 05:0x SB11l verdict (SB11k recipe from i9b_base, the polar-EESC base): FAIL on its own target; mixed elsewhere |
| 5493 | 2026-12-06 05:4x SB11m verdict (anchor from 13 km, 4.5 km taper): FAIL (QBO-E +6.5); zmin 12 km stays |
| 5506 | 2026-12-06 06:3x I5d verdict (directional slope tfd_gx8/gy8/sx8/sy8 on top of I5c terrain, SB11k recipe): PASS on the target (rough terrain), all-domain neutral; seed check running |
| 5567 | 2026-12-06 06:5x SB11n verdict (anchor from 11 km, 4.5 km taper): PASS (best QBO-E yet, polar slightly worse); seed check running |
| 5593 | I5ds verdict (07:1x, 2026-12-06): seed check of I5d (i5d_ft_s100) - HOLDS |
| 5606 | 2026-12-06 07:3x SB11ns verdict (seed 100 of SB11n): HOLDS, SB11n adopted as the anchor reference |
| 5612 | 2026-12-06 07:3x GRUAN (GR1): bias study, training A/B and a GRUAN test set (user request 2026-12-06) |
| 5639 | 2026-12-06 08:3x I5e verdict (I5d + directional slope at +-25 km, SB11k recipe): PASS; seed check + I5f queued on it |
| 5694 | GR1 verdict (scored 09:29): GRUAN-substituted fine-tune = tie with the IGRA control (dose too small) |
| 5699 | SB11o verdict (scored 09:38): FAIL, not adopted (RH anchor above 11 km breaks stratospheric RH) |
| 5704 | GRU DEV truth table (scored 10:30; GRUAN GDP as truth, DEV 2022-23, 1,277 cases) — reverses the SB11o RH 12-18 verdict |
| 5711 | I5es + I5f verdicts (scored 10:34): I5e confirmed on 2 seeds; **I5f PASS → adopted terrain reference (i5f_ft)** |
| 5745 | I5g verdict (scored 11:28): upslope wind input FAIL on the terrain gate, not adopted (1 variant; the ladder continues in I5i) |
| 5750 | Model-vs-reality audit (2026-12-06 11:3x, user question: why did I5f work, and where else does the pipeline assume the wrong physics?) |
| 5757 | Reality-alignment round 1: the RA-series (2026-12-06 11:4x, user request: varied areas, short to medium tests) |
| 5805 | RA1 result and reality-alignment round 2: physical consistency inside each member (2026-12-06 12:0x, scratch diagnostics, DEV 2022-23, no training) |
| 5875 | I5h verdict (2026-12-06 12:1x): FAIL vs i5f_ft (slope-tensor diagonal + 25 km TPI) |
| 5880 | RA28 (2026-12-06 12:2x, training-free): rotate only each member's departure below 1.5 km (ensemble mean kept) |
| 5886 | Reality-alignment round 3: the station network itself, and transfer to places and hours without balloons (2026-12-06 12:3x, scratch ra_net.py, read-only) |
| 5929 | RA41 and RA42 (2026-12-06 12:3x, CPU diagnostics, scratch ra41.py / ra42.py); RA38 training |
| 6013 | RA8a (2026-12-06 12:5x, CPU, scratch ra8a.py): the polar cold tail is not a sonde-type artifact |
| 6018 | I5i verdict (2026-12-06 12:52): marginal PASS, seed check needed before adoption |
| 6025 | Reality-alignment round 4: time structure (2026-12-06 12:5x) |
| 6119 | RA38 verdict (2026-12-06 12:58): the fine-tune gain does not transfer to unseen stations |
| 6139 | I5fs verdict (2026-12-06 13:08): i5f_ft reproduces on seed 100 |
| 6149 | Reality-alignment round 5 (2026-12-06 13:3x): user-facing derived quantities |
| 6222 | I5is verdict (2026-12-06 13:54): I5i holds on the second seed, but it is not adopted yet |
| 6235 | RA59 / RA60 (2026-12-06 14:3x): user-quantity scorer built; what survives off-network |
| 6259 | RA38c verdict (2026-12-06 14:27): the I5i terrain gain partly transfers off-network, and so does its upper-T cost |
| 6276 | SB11p verdict (2026-12-06 14:29): RH anchor fade 11 -> 14 km is neutral |
| 6290 | I5m verdict (2026-12-06 14:5x): the height switch keeps the terrain gain and drops the upper-T cost, but breaks vertical coherence |
| 6364 | I5n verdict (2026-12-06 15:1x): PASS, adoption candidate (seam pairing fixes I5m's coherence break) |
| 6394 | SB11q verdict (2026-12-06 15:2x): FAIL, narrowly (RH 12-18 km fade over 2 km) |
| 6409 | RA44 verdict (2026-12-06 15:3x): FAIL, location-only bias head closed (training-free form) |
| 6429 | RA24 verdict (2026-12-06 16:0x): NULL at 0.1 / 0.3, dose-up queued (RA24c) |
| 6450 | D7 Metop RO, first use (2026-12-06 16:4x): polar cold tail vs an independent truth (test use, 2023 only) |
| 6504 | RA40 verdict (2026-12-06 16:5x): NULL (area-balanced fine-tune adds nothing in the tropics) |
| 6519 | RA67b verdict (2026-12-06 17:0x): polar freezing level is a threshold-flip effect near 0 °C, not a warm bias; closed as low priority |
| 6543 | SB11r verdict (2026-12-06 17:4x): PASS on GRUAN upper RH, but IGRA disagrees; candidate, not adopted yet |
| 6558 | 1-5 km strong-wind tail and the rocketry focus (2026-12-06 18:0x, review, no new runs) |
