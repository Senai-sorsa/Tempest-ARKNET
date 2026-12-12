# Testing and results summary, 2026-12-10 to 2026-12-12

This summary is for reviewers. It covers the trials, tests and checks run since the last branch sync on 2026-12-10: [MASTER_PLAN.md](MASTER_PLAN.md) §7 rows 0l1 to 0o0. Each line points to its row id. The full write-up is in [REBUILD_LOCAL_EXPERIMENTS.md](REBUILD_LOCAL_EXPERIMENTS.md); the earlier summary is [TESTING_AND_RESULTS_2026-12-10.md](TESTING_AND_RESULTS_2026-12-10.md).

Rules that held for every row:
- The pass rule was written down before the run.
- Scores use DEV 2022-23 only. Fitting uses data from 2021 or earlier.
- No 2024, 2025 or 2026 data was scored. No 2026 data was read.
- No holdout stations were used. Nothing is frozen.
- Earth-GRAM is compared by ratio only; absolute GRAM numbers are withheld.
- "CI" is a 95 % block bootstrap. "Worse" means worse with the CI wholly above 0.
- Every new piece is opt-in. The shipped defaults are unchanged and bit-for-bit.

## 1. Where things ended up

The final combination (draft for the freeze, [FINAL_COMBINATION.md](FINAL_COMBINATION.md)) now has a tested Mode F part as well as the climate part:

| Part | Pick | Evidence |
|---|---|---|
| Climate generator | GX22k seed 100 + RV1 V3 + CM1c (unchanged since 12-10) | blocks A/B (0n2) |
| Mode F net | `mf2r_rec_ens2`: two seeds of the retrain recipe, averaged as one Gaussian | block C (0nt) |
| Mode F mix | D5 mix with lead-banded weights, clim arm off at 0-2 days ("v3") | 0ny, 0nz, 0o0 |
| Flight path | realism and sub-grid pieces stay opt-in single cards | blocks F/G (0n0), H (0n4-0n8), I (0n1) |

Building the actual bundles is a freeze step (on hold until the owner says go).

## 2. Mode F retrain (block C)

Retrain recipe, found in a ladder of up to 10 rungs, each judged against the same-seed plain net (rule: at least 8 of 16 cells better at 8-10 days, nothing more than 0.5 % worse, RH 12-18 km 0-2 days no more than +0.3 %, and a seed-1 twin):

| Rung | Change | Result |
|---|---|---|
| 0n9 | conv 64 vs plain | FAIL (stratosphere, short lead) |
| 0nc | + init from plain, lr 3e-4 | FAIL, 12-18 km only, seed-dependent |
| 0nd | + T, RH 12-18 km loss weight x2 | FAIL, one cell per seed |
| 0ne | T x2 + bounded RH head | FAIL by one margin per seed |
| 0ng | T x3 + bounded RH | seed 0 PASS, seed 1 FAIL |
| 0ni | + weight averaging (SWA) | FAIL, no change; SWA closed |
| 0nj | lr 1.5e-4 | mirror of 0ng (one margin on seed 0) |
| **0nl** | **lr 2e-4** | **CONFIRMED on both seeds** |
| 0nn | lr 1.5e-4 + RH x1.5 | CONFIRMED; kept as fallback |

The recipe is `--conv 64 --init <plain> --lr 2e-4 --col-weight T:12000-18000:3 --rh-bounded`. The CPU and GPU copies of the same run agree (0nf).

In ship form (full-size net, 0no-0ns) a single net splits across seeds: seed 0 passes the swap against the shipped net but fails the gate against the plain retrain, and seed 1 the other way round. No single net meets the rule on two seeds. Training from scratch (0nq) loses the short leads, so the init matters. A plain retrain is no swap candidate (0nk; this corrects the 0nh reading).

**0nt PASS:** averaging two seeds fixes the split. Every recipe ensemble passes (5 of 5); the plain-net ensemble does not, so the gain comes from the recipe, made stable by averaging. Four members add nothing over two. Pick: `mf2r_rec_ens2`.

Follow-ups:
- 0nu PASS: the clim arm retrained on the new rows; the D5 mix stays in the stack.
- 0nv: leave-one-out keeps both representativeness layers (rep_sd and rep_bias).
- 0nw, 0nx: the bundle export refused conv nets, seed ensembles and the D5 mix. Fixed as opt-in export and runtime paths, with tests.
- 0ny: the mix in the full stack. Lead-shared weights fail one 24 h cell aloft (v1, v2). **v3 PASS**: lead-resolved weights with the clim arm off at 0-2 days; 4 of 36 cells better, 0 worse. v3 was picked on DEV, so it carries some overfit risk.
- 0nz: retraining the clim arm with the recipe does not let it back in at 0-2 days (v4 FAIL; v4b 3 of 36 better, fewer than v3). v3 stays. Known limit: on GFS inputs the clim arm costs at 24 h aloft.
- 0o0 PASS: a seed-1 clim arm gives 0 worse cells and 2 of 36 better, so v3 stands.

Information rows (no gate) on the D5 mix and the plain arm, 0l7-0lm: calibration by latitude, season and predicted spread; coverage at 90 and 99 %; whether the weights need fitting; learning curves; training-window recency; heavier tails; vertical coherence. 0na and 0nb record that the new fix_rh rows cost 1-2 % T CRPS below 5 km for the same recipe (a watch item, not a gate).

Other Mode F ideas:
- 0lp C1 (start the GEFS arm from the HRES net): PASS, closed (lr 2e-4 to 3e-4 all pass).
- 0mr MS1 (conv 64 + HRES init): confirmed on two seeds; this fed the retrain.
- 0lo A1 lead-basis inputs: FAIL x3, the net already has the lead.
- 0lr F2 column weight 1-5 km and B5 SWA: FAIL, neutral.
- 0ms C2 RH drop above a height, 0mu B4 bounded RH head alone, 0mw CON-24 explicit shear and lapse inputs: FAIL, closed in the cut list (0mx).
- 0mv, 0n6 Student-t mix: worst cell RH 12-18 km +0.24 % CRPS, so Student-t is used only for the 99 % envelope, not the CRPS path.

## 3. Final combination blocks

| Block | What | Result |
|---|---|---|
| A/B (0n2) | profile path, GX22k s100 / s200 + V3 + CM1c | A: fails the strict rule on v 0-1 km only (known 0kr cost, decision D2). B: PASS |
| C (0nt) | Mode F net | PASS (two-seed ensemble) |
| D (0n3, 0nv, 0ny) | Mode F stack | PASS, keep all layers |
| F/G (0n0) | flight path joint stack | PASS |
| H (0n4, 0n5, 0n7, 0n8) | card pair: convective adjustment x Gaussian reorder | CLOSED after 4 arms: every arm that keeps the reorder's gain brings back too many low-Ri layers. Both cards stay opt-in alone |
| I (0n1, 0nm) | end-to-end flight API, full pytest | PASS. Must be rerun on the final bundle at the freeze |

## 4. Flight realism (FR series)

| Row | Test | Result |
|---|---|---|
| 0m0 | balloon flights scored as flights (400 IGRA ascents) | PASS (per-flight seeds) |
| 0m2 | fine-scale wind decorrelation in time vs SGP lidar | PASS on variant 5 (max error 0.057) |
| 0m3 | horizontal correlation length | PASS (synoptic lengths; ERA5 is smooth below 50-100 km) |
| 0m4 | importance sampling for a load-proxy tail | PASS, about 2.5x fewer draws |
| 0m5 | design-envelope shear buildup | PASS on RS41 sondes only (RS92 years carry more 0.5 km shear) |
| 0m6, 0m7 | sensible-heat proxy; thermals sigma_w vs Cloudnet lidar | PASS |
| 0lz | linear mountain-wave w | PASS (v3), few mountain stations qualify |
| 0lu, 0lv | flight-realism switch; length-scale blend | built, opt-in |
| 0lt | scale ledger, raw GX21 + Dryden high-pass | dev PASS, 2019 judge open |
| 0ls | Gaussian-copula reorder toward IGRA | borderline PASS on the light set |
| 0m9 | sub-grid T' (2019 judge) | FAIL by one band (10-18 km); 0-10 km built as opt-in `subgrid_t` (0mk) |
| 0m8 | convective adjustment of member T | PARTIAL; opt-in |
| 0m1 | 18 km seam | FAIL, dead end after 11 variants |
| 0ly | nocturnal low-level jet at SGP | FAIL (members 25 % slow at 300-750 m) |
| 0lx, 0lw, 0lq | T' coupling, patchy turbulence, balloon-rank reorder | FAIL |

## 5. Coherence

- 0me, 0mf: a fine-scale time law in `coherence.py` (opt-in `coherence_fine_law`). FAIL: the sequence is already too correlated and the law makes it more so.
- 0mn: variant 2 (re-tie) ported as opt-in `coherence_fine_retie`; parity with the kit 0.0.
- 0mi: a Mode F lag table, closed (the leads are too far apart).
- 0ml: raw generator members vs the stacked ones. FAIL: the stack is better on variogram and 0-1 km shear, so V3 and CM1c help coherence too.

## 6. Audits and engineering checks

- 0mm: triage of all 140 findings of the external audit file. 0 open code items (117 fixed with an `audit AUD-###` tag, the rest fixed earlier, doc-only or by design).
- 0mb AUD-112 (year guard in the obs-operator mixer), 0mc and 0mj AUD-060 (index calendar gaps), 0md AUD-105 (tropopause next-level rule, opt-in): done. The tropo v2 retrain showed no win (0mt K6).
- 0mo: winner's-curse check (split-half replication of the GX22k gains). PASS on all 3 seeds.
- 0mq, 0mt pre-freeze kink checks K1-K7: K2-K5 PASS. K1: the golden hashes depend on the BLAS thread count; in the default environment everything passes.
- 0mh: doc fixes from the audit on this branch.
- Tests on this branch: the 9 touched suites give 36 passed, 3 skipped, 2 failed. The 2 failures (`test_coherence_fine::test_fine_retie_api_off_by_default_and_exclusive`, `test_0m9_subgrid_t::test_subgrid_t_needs_raw_wind`) need model assets that are not published here; both pass in the full tree.

## 7. Global vs local: what the bench shows and what it does not

The climate generator and Mode F are global models: both are trained on worldwide ERA5, and the bench scores 44 stations from 77.8° S to 80° N at all longitudes. What has not been checked is **transfer by region**. Every result above is pooled over all stations, so a gain in one region can hide a loss in another. Three pieces are a particular risk:
- RV1 V3 and CM1c use station climatology, so they exist only where there is a balloon station.
- Their fitted values (V3 k, CM1c weight 0.85, the RH spread factor) were fit on the pooled set.
- The D5 mix weights were fit pooled, and 0l8 already showed they differ by latitude.

Planned transfer tests (new rows from 0o1, DEV 2022-23, CPU, read-only):

| Id | Test | Question |
|---|---|---|
| TR1 | per-region on/off of every piece (tropics, mid-latitudes, polar; coast / inland / mountain) | does each piece help in every region, or only in some? |
| TR2 | leave-one-region-out refits of V3 k, CM1c weight, RH spread and the D5 weights | do fitted values transfer to a region they never saw? |
| TR3 | the unknown-site path (generator alone, no station) by region | how good is the tool where there is no station? |
| TR4 | Mode F by region | does the Mode F stack hold up outside the regions with most data? |

A piece that helps only locally stays, but only where it helps (for example, on at stations, off elsewhere), and the sheet will say so.

## 8. What is still open

- The freeze (on hold until the owner says go): build the bundles, export, the dry run, then the single final test.
- Decisions for the owner: D2 (v 0-1 km just short of the bar) and the default flips (coherence options, tropo v2, the sub-grid and adjustment cards), all opt-in today.
- Transfer tests TR1-TR4 above.
