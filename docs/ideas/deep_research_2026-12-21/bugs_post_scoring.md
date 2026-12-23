# Bugs after training: post steps, scoring, runtime, Grace kit

Method: code reading and derivation, plus three CPU diagnostics (each under a minute, nothing fitted or written on DEV) in
`scripts_bugs_post_scoring/`: `uv_break.py`, `loso_check.py`, `superadiabatic.py`. DEV 2022-23, 1056 cases, 44 stations.
"Confirmed" = shown by code or measured. "Suspected" = derived, not measured. No literature was used.

## 1. Bottom line

1. The post-step wind gain rests partly on **own-station templates** (18.6 % of them). With the scored station left out, vario u goes
   -0.49 % -> -0.34 % and vario v -0.67 % -> -0.51 %, and both intervals then touch 0. It is not yet shown for unseen places.
2. SimSchaake pairs u and v to **different** templates (same template 1.0 % of the time = chance). This removes the u-v coupling at
   10-18 km. One joint pairing fixes it at no cost in vario; the measured gain is small (energy score -0.11 %).
3. The frozen Grace kit trains the old recipe, and its job script would **silently train seed 2 twice** if the array is raised to 3 seeds.
4. The CRPS, threshold-weighted CRPS, bootstrap and mean-swap formulas are correct. No DEV-year leakage was found in the fitted tables.

## 2. Findings

### Post steps

**P1. Templates and tables include the scored station. Confirmed, measured. Severity: high for claims about new places, none for DEV-year leakage.**
`scripts/global/v3_simschaake.py:97-117`, `scripts/global/v3_lapse_map.py` `main`. The b5 fit set (2019-21) holds all 44 DEV stations.
Relative change vs the mean-swapped file, 95 % station interval:

| Metric | As shipped | Scored station left out |
|---|---|---|
| vario u | -0.49 % [-0.87, -0.15] | -0.34 % [-0.75, +0.02] |
| vario v | -0.67 % [-1.08, -0.23] | -0.51 % [-1.02, +0.07] |
| crps dT 10-200 m (lapse map) | -6.24 % [-9.06, -3.49] | -5.68 % [-8.35, -2.97] |
| crps T 0-1 km (lapse map) | -0.13 % [-0.23, -0.03] | -0.12 % [-0.22, -0.03] |

The lapse map survives. SimSchaake keeps about 70-75 % of its point gain but loses significance. The shipped-minus-left-out difference
itself was not tested, and leaving a station out also shrinks the bank slightly. Baseline here is the mean-swapped file, so these are
not the recorded GX25b numbers. Smallest fix: a `--loso` flag for scoring, and report that row as the claim for unseen places.

**P2. u and v get different templates. Confirmed, measured. Severity: medium (physics), small (score).**
`v3_simschaake.py:39-48, 114-118`; same in `tempest/output/v3_post.py:76-80`. `shuffle` pairs templates to members by the rank of the *same
variable* at 9.5 km, once for u and once for v. My rebuild matches the shipped file exactly (max difference 0.0).

| Within-ensemble correlation, RMS over cases | u-v, same level | u-T, same level |
|---|---|---|
| before the step | 0.139 | 0.175 |
| shipped | 0.117 | 0.141 |
| joint pairing of u and v (T untouched) | 0.137 | 0.137 |
| joint pairing of u, v and T | 0.137 | 0.186 |
| real templates | 0.146 | 0.198 |

With 100 members the chance level is about 0.10, so the shipped u-v value is close to "no coupling". Joint pairing vs shipped: energy score
of (u, v) 10-18 km -0.11 % [-0.20, -0.03], speed CRPS -0.12 % [-0.26, +0.02], vario u and v unchanged. Smallest fix: one assignment per
case (`scipy.optimize.linear_sum_assignment` on the u and v anchor ranks), used for both. Reordering T as well restores u-T, but
its score effect was not measured here, and a T reorder was left out of the recipe on purpose.

**P3. SimSchaake may worsen the shear size at 10-14 km. Measured, but suspected (1 of 7 metrics).** CRPS of |wind(14 km) - wind(10 km)|: +1.23 %
[+0.12, +2.38] vs before the step; joint pairing does not repair it (+1.14 % [-0.03, +2.36]). 10-16 km: -0.68 % [-1.68, +0.33]. The
gate has no upper-shear cell, so it cannot see this.

**P4. The lapse map adds unstable layers near the ground. Confirmed, measured. Severity: low to medium.** Share of member layers steeper
than 10.5 K/km (`superadiabatic.py`):

| Layer | Sonde | Before | After the map |
|---|---|---|---|
| 100-150 m | 0.111 | 0.219 | 0.247 |
| 150-200 m | 0.077 | 0.224 | 0.251 |
| 500-750 m | 0.006 | 0.096 | 0.102 |

Most of the excess is the network's own and is already known (flight realism card, "adjust" work). The map corrects only the
200 m minus 10 m difference and spreads it linearly. Fix: run the existing adjustment after the map, or map two or three layers.

**P5. T moves, but its partners do not. Confirmed by code; a wiring hazard, no effect on today's scores.** `v3_post.py` handles only u, v and T. When
it is wired to the runtime, t2m, RH, rh2m and sp will still be one seed's raw values: T(10 m) can cross t2m, fixed RH at changed T changes the
vapour, and pressure must be integrated after the map. Fix: move t2m with T(10 m), keep the dew point, then re-integrate pressure.

**P6. Mean swap is sound. Confirmed.** `v3_pool_recal.py` `meanswap` adds one constant per case, variable and level. Member pairing
and all deviation correlations are kept exactly. Spread is seed 1's alone, so the choice of the first seed matters.

**P7. The seed mixture used half of each model. Confirmed by code. Severity: medium for the s1.51 verdict.** `v3_seed_mix.py:12-16` takes even members from A
and odd from B. `tempest/generator/sample.py:168` sends row i to network i % K. With K = 4, A gives only networks 0 and 2, B only 1
and 3. The docstring says the opposite. Fix: alternate blocks of K members, and rescore s1.51 if pooling is reopened.

**P8. The fit set is in-sample for the network. Confirmed; effect suspected.** b5 is 2019-21 and the networks train through 2021
(`rebuild_bench.py:18` meant b5 for a fine-tune ending in 2018). Member lapse quantiles and bank means are therefore in-sample.

**P9. Smaller items.** (a) Lapse table: a refit that differs only prints a WARNING, and its file name omits w, split and keep-mean. (b) `fill_h`
gives burst-truncated templates constant tops; the script has `--complete-zone`, `v3_post.fit_bank` does not. (c) The bank uses raw seed 1 means
while queries are mean-swapped; a `_fbmsw` file already exists for this, so I did not repeat it.

### Scoring

**S1. `EG.crps` is the standard CRPS, training is fair. Confirmed. Severity: low.** `earthgram_global.py:149-160`. The excess over the fair score is
E|X-X'|/(2M): about 1 % of CRPS at M = 100 for a calibrated ensemble, about 10 % at M = 10. It nearly cancels between arms with equal M. It does
not cancel in small-n comparisons. Fix: use the fair form whenever M differs.

**S2. Truncated truth against full members. Confirmed, measured. Severity: low.** `rebuild_exp.py:29-36`. `minT_5_18` and `jetmax_5_16` take the truth's
extreme over observed levels only, and the members' over all levels. 9.8 % of cases miss a level in 5-16 km (12.9 % in 5-18 km). In those cases the
member-mean jet maximum is raised by 0.47 m/s relative to a like-for-like mask. Fix: apply the truth's mask to members.

**S3. The variogram is not in metres. Confirmed. Severity: low to medium.** `rebuild_exp.py:19-23` weights by 1/|i-j| in level index, on
uneven heights, so a near-ground pair 50 m apart counts like an upper pair 500 m apart. For truncated truths `nanmean * n_pairs` changes the pair mix.
It is per variable, so it cannot see P2. The gate's only cross-component checks are speed tails and jet maximum, both same-level.
Fix: report a (u, v) energy score at 10-18 km next to it. Do not redefine the existing metric.

**S4. Tail thresholds come from the scored truth. Confirmed. Severity: low (documented as relative only).** `rebuild_exp.py:74-88`. The chaining form is
right. About 24 cases per station leave 2-3 events above q90 per station and height. Fix: thresholds from station data through 2021.

**S5. The bootstrap is right but narrow in scope. Confirmed.** `earthgram_global.py:181-190` is a correct ratio-of-sums station-block bootstrap. It covers
station and case sampling, not training-seed noise, which fits the recorded null test (7 of 11 seed pairs not TIE). It also drops non-finite cases
silently, so an arm with NaN is scored on fewer cases. Fix: stop if arms differ in finite cases.

**S6. The gate has no multiplicity control. Confirmed.** `v3_e_score.py:23-41`: any of many crps/tw cells can fail an arm, either of two targets can pass it, and a PASS has
no minimum size. The printed table and the RESULT line use different resamples, so a borderline cell can disagree. Fix: one shared index matrix for all cells,
and a minimum gain. (N14, `E_RNG_PER_ARM`, is already in the ledger.)

**S7. Common random numbers. Confirmed.** `rebuild_bench.py:326` uses `seed=i` for every model. This is good for paired tests.
`recal` in `v3_pool_recal.py` pools seeds with the same noise per row, but the networks differ, so I expect little effect (suspected).

### Grace kit (reported only, nothing changed)

**G1. It trains the old recipe. Confirmed; a known user gate (s1.86).** Full config difference, gx22le -> lr4nf4k: lr 1e-4 -> 4e-4, steps 3000 -> 4000, `ft_anchor_fade`
{T = 3000} -> {}. The base file is the same. It also has 2 seeds, not 3.

**G2. A third seed would never run. Confirmed by code. Severity: high at the re-freeze.** `scripts/global/v3_grace_gx22le.slurm:9,19-26`: `[ "$T" = 0 ] && CFG=$CFG0 || CFG=$CFG1`. With
`--array=0-2`, tasks 1 and 2 both take CFG1 and write the same `$OUT` and `.resume` file at the same time. Fix: add CFG2, use a `case`, and exit on an unknown task.

**G3. A missing init file is not refused. Confirmed by code. Severity: medium.** `scripts/global/v3_check_payload.py`, `walk`: a `data/` or `models/` path in the config
is listed only if it exists. A missing `i5e_base.pt` is skipped without a message and the job fails on the cluster. Fix: raise.

**G4. Uploaded code is not hash-checked. Confirmed by code. Severity: medium.** `docs/plans/V3_GRACE_HANDOFF.md:147` says `v3_check_payload check` verifies it. The payload list
covers data, configs and models, not `code.tar.gz`. Fix: store and check the tarball's sha256.

**G5. Parity numbers belong to the old config. Confirmed.** The smoke script defaults to `gx22le_s100.toml`. A new recipe needs a new local parity reference, and `CFG=` set in the smoke job.

## 3. Ideas ranked

1. **Before Grace:** G2, G3 and G4 in the same re-freeze as s1.86. Minutes of work; they protect the paid run. Needs the user.
2. **Before Grace:** P1, a station-left-out row for every fitted post step.
3. **Joint template pairing (P2).** About five lines in two files. Small measured gain, better physics.
4. **Upper-wind (u, v) energy score and a 10-14 km shear cell** as watch metrics (S3, P3).
5. **Consistency wrapper for the runtime (P5)** before `v3_post` is wired in.

### Tests to run later, with pass rules

| Test | Pass rule (fixed now) |
|---|---|
| T1. SimSchaake with the station left out, all 3 seed orders | vario u or v interval below 0 in at least 2 of 3; otherwise claim it for known stations only |
| T2. Joint vs shipped pairing, 3 seed orders | (u, v) energy score interval below 0 in at least 2 of 3, no gate cell worse by over 0.5 % |
| T3. Shear CRPS 10-14 km, before vs after SimSchaake, 3 seed orders | P3 is real if the interval is above 0 in at least 2 of 3; then try a smoother zone edge |
| T4. Lapse map followed by the existing adjustment | unstable share at 100-1000 m at least halved, no T 0-1 km cell worse by over 0.5 % |
| T5. Seed mixture in blocks of K | the original s1.51 rule, unchanged |

## 4. Killed

- "Mean swap breaks u-v-T coherence": no, it adds constants (P6).
- "DEV years leak into the post tables": no, the scripts assert year <= 2021. Only the stations are shared (P1).
- "Standard CRPS distorts the gate": negligible at equal M.
- "The gate's own SimSchaake gain is an artefact of pairing": no, u-only and v-only variograms are identical under both pairings.
- "The base file in the config is wrong": the lr4nf4k configs use `i5e_base.pt`; the 12k and 16k variants are named separately.

## 5. Open questions and what was not checked

- I did not run `tests/test_v3_post.py`, a payload check or the live runtime API. API parity is from reading only.
- Bundle runtime vs bench tropopause table: the bench passes the through-2021 table (`--ztrop`), `StackAtmosphere` can take it from `stack.json`,
  and the plain global bundle uses its own. Whether each shipped bundle sets it was not checked.
- All measurements use one seed order (seed 1 deviations). P1-P4 effect sizes need T1-T4 before any decision.
