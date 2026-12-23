# Testing and results summary, 2026-12-07 to 2026-12-10

This summary is for reviewers. It covers the trials, tests and checks run since the last branch sync on 2026-12-07. Each line points to its row in [MASTER_PLAN.md](MASTER_PLAN.md) §7, for example "0kr". The full write-up of every row is in [REBUILD_LOCAL_EXPERIMENTS.md](REBUILD_LOCAL_EXPERIMENTS.md).

Rules that held for every row:
- The pass rule was written down before the run.
- Scores use DEV 2022-23 only. Fitting uses data from 2021 or earlier.
- No 2024, 2025 or 2026 data was scored. No 2026 data was read.
- No holdout stations were used. Nothing is frozen.
- Earth-GRAM is compared by ratio only (Tempest CRPS / GRAM CRPS; below 1 means Tempest is better).
- "CI" is a 95 % block bootstrap: station blocks on the sonde bench, day blocks on ARM lidar, site blocks on Cloudnet.
- "Worse" means worse with the CI wholly above 0.

## 1. Where things ended up

The final combination is the draft for the freeze; nothing is frozen yet. Its sheet is [FINAL_COMBINATION.md](FINAL_COMBINATION.md). It stacks three layers:

| Layer | What it does |
|---|---|
| GX22k, seed 100 | The generator. |
| RV1 V3 | Mean shrink of the u 0-1 km wind. |
| CM1c | Mixes in whole-profile station-climate members (weight 0.85 on the model). |

Every layer is opt-in. The shipped defaults are unchanged.

### Path to GX22k

| Model | What it adds over the one before |
|---|---|
| S2 | The previous generator; the starting point. |
| GX22d | Cross-height coupling target. Corr-match loss on the pre-splice data, weight 0.3. |
| GX22g | Spread-skill counterweight: `ssr_weight` 0.1. |
| GX22h | Cross pairs limited to u/v. |
| GX22k | Fixes weakness A3: the fine-tune no longer splices a frozen-base T draw above 11 km. `ft_anchor_fade` T = 3 km. |

Ideas tried on this path that failed and were dropped:
- GX17: deep supervision.
- GX22 v1: cross-band variogram.
- GX22b: cross_corr on model output.
- GX22i: cross weight 0.1.
- GX22j: low-level cross term.

Their rows are 0iz-0k8.

## 2. Model trials and stack gates (DEV 2022-23, 1056 cases)

| Row | Trial | Rule (set before) | Result |
|---|---|---|---|
| 0kb/0kc | GX22k seed 0, raw vs GX22h | no cell worse; T coupling moves toward obs by ≥ 0.05 | FAIL on 2 tail cells (+0.7 %), coupling PASS |
| 0kd/0kh | GX22k seed 100 twin | same | PASS (seed-0 cost did not repeat: seed noise) |
| 0ki/0kk | GX22k seed 200 | same | PASS. T member corr 1-5/12-18 km -0.16 → -0.23 (obs -0.41) |
| 0kl | GX22k in the final stack, seeds 0/100/200 | ≥ 2 of 3 seeds with no cell > 0.3 pt worse | PASS 2 of 3 (seed 0 low-level T tail +0.6 %) |
| 0kv | Seed pick: s100 vs s200 in the stack | equivalent if no cell separates by > 0.3 pt | equivalent (33/35 cells tie); s100 chosen by convention |
| 0kr | C2 best combination plus leave-one-out, seeds 100/200 | every layer must earn its place | all kept: dropping CM1c +1.4 % (T 0-1), V3 +0.7 % (u shear 0-1), GX22k +0.9 % (vario v). Full vs base: u 0-1 -2.0 %, T 0-1 -1.4 %, v 0-1 -0.9 % |
| 0k5/0kr | Strict 0h2 stack gate (each 0-1 km cell ≥ 1 pt better) | — | v 0-1 km is short (-0.9 %, needs -1.0). Open decision D2, documented limit A4 |

## 3. Independent-truth and other-year checks

| Row | Check | Result |
|---|---|---|
| 0k9, 0kn | Lidar truth the sonde bench never saw: ARM Lamont (300 cases) and Cloudnet (1320 cases), 0-2 km | PASS on 3 of 3 GX22k seeds. No u/v cell worse than GX22h. Every cell ties with lidar climatology. |
| 0kq | Other years: the B5 2019-21 sonde bench (1446 cases), all of it ≤ 2021 | PASS on 2 of 3 seeds. The 12-18 km T gain GX22k was built for shows on all seeds (crps T 12-18 km -0.7 %, tail cells -1.0 to -2.0 %). |
| 0kf, 0km | A2: Tempest CRPS / station-climate CRPS, u 0-1 and u 1-2 km | Ties reached (1.000 and 1.004). No cell is worse than climate. 9 of 15 cells are better than climate. |
| 0kp | Final stack vs Earth-GRAM 2026, as ratios | Better (CI below 1) in 12 of 15 cells, for example u 0-1 km 0.917 and T 0-1 km 0.876. The other 3 tie. v 12-18 km is 1.006 [0.997, 1.015], a tie. No cell flagged. |
| 0ke | A8: is Durban's 2025 warm low-level bias present on DEV? | No: on DEV Durban is cold. A8 is closed as year-specific; no fix was made. |
| 0kg, 0ko | A5: speed tail at 12-18 km in the final stack | Seed 0 is +0.6 % worse; seeds 100 and 200 tie. GX22k is no worse than GX22h here. Small; it stays a documented limit. |

## 4. Software tests and engineering checks

| Row | Check | Result |
|---|---|---|
| 0ks | Full regression sweep: `pytest tests/ tempest_arknet/tests` | 653 passed, 4 skipped, 0 failed. The 4 skips are tests that need local data or models not on this branch. |
| 0ky | Ship integration: the new opt-in runtime `tempest.output.stack_atmosphere.StackAtmosphere` against the bench | Max difference 0.0 for both raw and final output on 20 DEV cases. The NaN pattern is equal. Off-station output equals the raw generator. Default output is bit-identical (4 of 4). |
| 0ky | Test-order leak found during that sweep | `test_live_outside_region_global_climate` left the module-global `features.FEATURES` set to the global list, and 14 later tests failed because of it. The leak was there before 0ky: it reproduces with the 0ky line reverted. The test now restores the list. |
| 0kw | Default path bit-for-bit (regional API Monte Carlo, n 32) | All 4 outputs are bit-identical to the reference. The only differences are two documented additions: a default top of 30 km MSL, and a `w_sd` column. |
| 0kj | ONNX export of the generator (FP32, INT8) | pass_all: FP32 vs torch within the gate; INT8 vs FP32 CRPS -0.002 %; speed and size gates pass. |
| 0ku | Speed on a 10-node flight path, 100 members | 2.85 ms per profile. 7.2x faster than GRAM per profile. |
| 0kz | Mode F compute time | 0.009 ms per profile after the fetch, against 1.63 ms for the climate path. In a live call the network fetch dominates. |
| 0kx | Pre-commit secret scan of 3116 files | PASS. One private, untracked note is kept out of the repo. |
| 0l0 | C8: latitude-aware (WGS84) IGRA heights, new opt-in `--lat-aware` | Coverage 986 of 986 stations. Temperature shift at 5/10/15 km: tropics +0.07/+0.20/+0.21 K, polar -0.06/-0.01/-0.01 K. Signs are right and every shift is under 0.5 K. The schema is unchanged: it is a drop-in. Use it at the freeze retrain; nothing is retrained now. |

## 5. Still open (decisions, not bugs)

These are listed in [FINISHING_PLAN.md](FINISHING_PLAN.md) and [FREEZE_CHECKLIST_DRAFT.md](FREEZE_CHECKLIST_DRAFT.md):

| Item | What is open |
|---|---|
| D1 | Make GX22k the default at the freeze. |
| D2 | Accept that v 0-1 km falls short of the 1-pt bar. |
| D5/D6 | The Mode F mix, and how the REV rule is read. |
| C4 | The holdout split. |
| Packaging | Move `stack_atmosphere`'s imports from `scripts/global` into the package. |
| IGRA retrain | Retrain the base on the current IGRA store. |
| D12 | The freeze itself, then the single final test. |
