# Pre-Grace training changes: code spec for dr.14, dr.20, dr.22, dr.23, dr.24, dr.25

Status: **proposal, not applied.** No training was run except tiny CPU runs inside the tests. The code is `scripts_pregrace_spec/pregrace.patch` (one file, `tempest/generator/train.py`, 216 lines added, 5 removed). `git apply --check` passes on the current HEAD. Line numbers below are HEAD lines, before the patch. No model score exists for any row.

(M) = measured here, (N) = taken from the research notes, (I) = inferred.

## 0. Summary

| row | new keys (default = off) | stage | what the CPU checks say | wording |
|---|---|---|---|---|
| dr.22 | `depart_station_demean = []`, `depart_col_trim = 0.0`, `depart_lowmode_gain = {}` | base, and the fine-tune too | target see-saw 0-25 deg: +.22 now, -.11 (a), -.28 (b) | change: stage, zones, variance |
| dr.23 | `layer_weight = 0.0`, `layer_vars = ["T"]` | base | score has its minimum at the true correlation and spread; fair in the member count | change: "two sums" is not enough |
| dr.20 | `ft_anchor_gain = ""`, `ft_anchor_gain_draws = 8` | fine-tune | target T correlation 5-11 with 12-18 km: +.12 now, -.51 with the table (data -.47) | small additions |
| dr.25 | none needed; optional `depart_stab_on_only = false` | fine-tune first | share above 10.5 K/km at 500-750 m: 11.1 % now, 1.0 % with the setting | "config only" is right; side effect to add |
| dr.24 | `ft_anchor_pair = 0.0` | fine-tune | keeps the base's marginals above the taper top | change: "in the splice" is wrong |
| dr.14 | `depart_cond = ""` | base | tropical v at 18 km sd ratio 1.32 -> 1.03, u 1.27 -> 1.04 | change: impossible with the bank alone |

### Defaults leave today's behaviour bit-identical: how it was tested (M)

HEAD and patched module side by side, same seed, exact equality (no tolerance):

- every old entry of `DEFAULTS` is unchanged;
- `depart_tables` on the real bank with the real arguments of `i5e_base` and `gxs_lr4nf4k_s100`: all four outputs equal;
- `train()` on 8000 real rows (<= 2021), tiny nets, 12 steps, 2 members: base recipe, fine-tune recipe, and fine-tune + `depart_stab_n2`: all 68 tensors and the loss history equal in each. The comparer was shown to fail on a run that differs.

Limits: CPU and float32, tiny nets. A GPU run with autocast was not compared. Before use, run one short GPU smoke of the control config with old and new code (`--steps`, new `--out`).

### Traps that hold for every row

1. **Resume does not see the new keys.** The check at l.1340 compares steps, seed, member count, rows and widths only. A run resumed with `layer_weight` changed from 0 to 0.3 was accepted (M). Use a new `--out` for every arm. Widening the check is a separate change: old resume files would then be refused.
2. **A misspelt key runs as the control.** Unknown keys only give a WARNING (l.636). Look for that line and for the log line of the row in every training log.
3. **Hashes.** `config_sha256` is made from the toml file, so old configs keep their hash. Checkpoints store the merged config, so new ones list the new keys at their defaults.
4. **Grace.** The frozen kit must not change. Every row except dr.25 needs new code, and dr.25 needs at least a new config. Using any of them on Grace means a new kit. New tables (dr.14, dr.20) must be in its payload list.
5. **Validation loss.** dr.23 and dr.24 add terms, so their validation numbers cannot be compared with the control's. Both recipes have `keep_last = true`, so no checkpoint is chosen by it.

## 1. dr.22: clean the T departure

**Where.** Defaults l.174. `cell_mean` and `clean_departures` before `depart_tables` (l.438). Station offset and trim inside `depart_tables` after l.461, before every fade and factor. Low-mode gain after l.506, after every factor and before the existing demean. Call at l.1321.

**What it does.**
- `depart_station_demean = ["T"]`: each station's own mean profile is replaced by the mean of its zone.
- `depart_col_trim = 0.99`: rows whose column-mean anomaly is above their zone's 99 % quantile take the mean profile of their zone and month.
- `depart_lowmode_gain = { T = [0.5, 1.0, 1.0] }`: factor on the height mean of the anomaly in tropics, mid and polar zones. The cell mean stays.

**Measured on the bank (M).** Largest station offset 7.26 K -> 0. After the trim it is 1.91 K again, only because stations with few rows lose rows. 1.0 % of rows trimmed per zone; the trim moves no cell mean by more than 0.10 K. u, v, RH and surface columns are bit-identical.

**Measured on the base target (M)**, T residual from the base net's member mean, 8000 rows <= 2021:

| | see-saw 0-25 deg | see-saw 25-55 deg | variance 5-12 km, 0-25 deg (K2) |
|---|---|---|---|
| ERA5 only | -.37 | -.67 | 1.92 |
| now | +.22 | -.59 | 4.44 |
| (a) station + trim | -.11 | -.62 | 3.00 |
| (b) = (a) + gain | -.28 | -.62 | 2.75 |

The 25-55 deg see-saw is kept. The numbers agree with the note (+.11, -.15, -.32) within the noise of a different, smaller sample.

**Wording to change.**
- "Base stage" is incomplete. The fine-tune also adds a random T departure (`depart_vars` has T, factor up to 1.7) below the splice. Without the keys there, it teaches the station offset again. Set the keys in both stages.
- "(a) is the safer arm" needs a limit. The note gives 3.52 K2 for real soundings in 5-12 km. Against that (a) is about 15 % low and (b) about 22 % (I: two samples). Neither arm is free of the variance problem.
- Zones are the bank's signed 30-degree zones, not 25 / 55 deg. The bank has no station id, so station = unique latitude; stations that share a latitude are pooled.
- The bank file does not store years. That it ends in 2021 was checked against its source: the same selection rule on the pairs file (<= 2021) gives the same 200,000 rows exactly.

**Cost.** Seconds at start, none per step.
**Failure modes.** Tropical T too narrow (watch T spread and miss share). Wrong arguments stop the run.

## 2. dr.23: layer score

**Where.** `layer_matrix` and `layer_score` at l.410. Set-up in `train()` after l.929. Loss term in `score()` after l.1081. With a splice, the target before the splice is kept at l.1400 and cleared at l.1457.

**What it does.** Fair CRPS (same `crps_alpha` as the levels) on eight functionals of standardised T: means of 1-5, 5-10, 12.5-17 km and the column, then sum **and difference** of 5-10 with 12.5-17 km and of 1-5 with 12.5-17 km. Each is divided by its own sd.

**Measured on a synthetic case (M).** True correlation -.6, true spread 1:
- lowest score at correlation -.6 and at spread 1.0 (.5641), also on the 2-D grid;
- 2 / 4 / 8 / 16 members at the truth: .5640 / .5656 / .5640 / .5643, so no reward for the member count. The unfair form gives .844 against .599.

**Wording to change.**
- "And their two sums" cannot do the job. A sum fixes var A + var B + 2 cov, so a wrong correlation can hide behind a wrong spread. In the test the sum changed by -.0008 and missed the error; the difference changed by +.046. Correct wording: "and the sum and difference of the upper layer with each of the two lower ones".
- "Before the splice" has no meaning in the base stage, which has no splice. It matters only if the key is used in a fine-tune.

**Cost.** One small matrix product per step. **Failure modes.** The weight 0.3 is a guess; too high costs level CRPS. The toy test in the note did not show a gain over a plain base (N). Refused together with `ft_anchor_pair`.

## 3. dr.20: regression splice

**Where.** `anchor_splice_gain`, `file_sha256`, `load_splice_gain` at l.410. Table load after l.1274. Splice branch at l.1400, ahead of the present one.

**Table.** `fit_splice_gain.py` (written, run once on CPU, about a minute): 16,000 rows <= 2021, 96 base draws each, zones |lat| 0-30 / 30-50 / 50-90, seam 11 km. The output went to a temporary folder; it must be made again as `data/train/splice_gain_i5e_base.npz`.

**Checks (M).**
- Taper weights written as a table give the present splice within 2.4e-5 sd.
- Levels below the seam, RH and surface columns are bit-identical.
- Real table on another draw of 8000 training rows <= 2021, all latitudes, correlation of 5-11 with 12-18 km:

| | u | v | T | sd at 12.5-18 km against the base, u / v / T |
|---|---|---|---|---|
| data, no departure | .70 | .74 | -.47 | 1.01 / .98 / .96 |
| now | .42 | .46 | +.12 | .97 / .95 / 1.01 |
| table | .63 | .72 | -.51 | 1.02 / 1.01 / 1.02 |

The note has .62 / .71 / -.46. T by zone: -.65 / -.67 / -.31 (data -.57 / -.65 / -.29). These rows come from the table's own training years, so this is not an independent-year test; the note did that (fit <= 2010).

**Refused at start:** a table for another init file (sha256), seam, height grid or variable list, one fitted after 2021, or use together with `ft_anchor_taper`, `_fade`, `_mix` or `_pair`.

**Wording to add.** "One table per init checkpoint": a new base from the 2x2 needs a new table. `ft_anchor_taper` must be set to 0 in the arm. If the fine-tune uses the dr.22 keys, the table must be fitted with them; the script reads them from the config, but then needs the patched `train.py`.

**Cost.** 8 frozen base draws per row in place of one; no visible change on CPU, GPU time and memory not measured. **Failure modes.** Hard steps at 30 and 50 deg; T slightly stronger than the data in the tropics; the net follows its target only in part (N).

## 4. dr.25: stable target from 500 m

**Where.** No code needed: `depart_stab_n2 = 2e-5`, `depart_stab_zmin = 500.0` reach `stab_adjust` at l.1397 today.

**Measured on fine-tune targets (M)**, 8000 rows, share above 10.5 K/km inside 500-750 m:

| | share |
|---|---|
| data | 3.0 % |
| + departure (now) | 11.1 % |
| + setting, zmin 1500 (old arms) | 9.5 % |
| + setting, zmin 500 | **1.0 %** |
| + zmin 500, `depart_stab_on_only` | 1.8 % |

sd at 500-750 m x 0.999; mean at 10 m -0.19 K. The levels differ a little from the plan row (9.0 -> 0.6 %) because the rows are another sample.

**Wording to add.**
- 2e-5 is stricter than the pass rule: it caps the lapse rate near 9.2 K/km, not 10.5.
- `depart_stab_zmin = 500` still acts below 500 m, through its fade to the ground. That is the -0.19 K.
- It also changes real rows that took no departure: 61 % of them by more than 0.01 K (17 % at zmin 1500). `depart_stab_on_only = true` leaves those bit-identical. Keep it off in the first run, so the row stays config only; use it if T at 10-100 m gets worse.

**Failure mode.** The base may hold the unstable layers itself; then the share stays above 7 % and the row moves to the base stage, as the plan says.

## 5. dr.24: paired anchor

**Where.** `pair_anchor_loss` at l.410; split of the cross terms at l.844-848; unmasked members kept at l.1022; checks after l.1274; mask at l.1400; shared noise after l.1422; loss after l.1440.

**What it does.** No splice. From the seam up, u, v and T have no data score. Each member is pulled to the frozen base member **made with the same noise**: |member - base member - w x offset|, offset = their difference at the level below the seam, w = the `ft_anchor_taper` weights. RH keeps its data score.

**Checks (M).** Loss exactly 0 at step 1 for both members (right base member, right noise), positive afterwards. Fitted alone, the largest member and quantile difference above the taper top is .0001 sd. Below the seam and in RH the gradient is zero.

**Wording to change.** "Share the noise in the splice" cannot work: the splice makes one target per row, and a CRPS target carries no noise to pair with. Correct wording: "replace the splice by a member-by-member pull to the frozen base on the same noise, from the seam up".

Limits: marginals equal the base's only above the taper top (15.5 km); between 11 and 15.5 km the offset moves them on purpose. The pull weight 1.0 is a guess. The toy result in the note is not a test of this code on real data.

**Refused with:** `layer_weight`, fade, mix, `obs_op`, deep supervision, distillation, low-rank, `ddm_p`, antithetic noise, `obs_cond`, `m_final`, `ft_anchor_frac` < 1, any arch but mlp.
**Cost.** One extra frozen forward pass with 4 members, and a second cross-term pass; GPU cost not measured.

## 6. dr.14: conditional departure

**Where.** `load_depart_cond`, `depart_cond_shift` before l.438; table load after l.1321; shift added at l.1394 to rows that take a departure.

**Wording to change.** With the present bank the row is impossible: the bank holds departures, latitude and month, but no ERA5 profile. It needs a fit on `data/train/balloon_pairs.npz` and **two** new files, a regression table and a bank of what is left over. `fit_depart_cond.py` makes both (written, run once, under a minute, output in a temporary folder). It stops unless it reproduces the present bank row by row (it did: largest difference 0.0).

**Measured (M).** Share of departure variance explained, fit <= 2014, tested on 2015-2021: tropics 18 km u .19, v .23, T .08; 30-60 deg T at 1-5 km .12-.13; tropical wind at 1-10 km .01 or less.

Spread of ERA5 + departure against the real sounding, inside zone and month, fit and test on the same rows, departure factors off:

| | random departure | conditional |
|---|---|---|
| tropics u, 18 km | 1.27 | 1.04 |
| tropics v, 18 km | 1.32 | 1.03 |
| tropics u / v, 100 m | 1.16 / 1.19 | .97 / 1.02 |
| tropics T, 16 km (switched off) | 1.00 | 1.00 |

The plan row has 1.42 -> 1.01 and 1.21 -> .99; direction and end point agree, the starting point depends on the sample.

**Open point.** The recipe scales departures (wind x1.3 aloft, x0.5 at the ground, T x1.4). In the patch only the random rest gets these factors; the explained part keeps x1. The factors were tuned for the random departure and may be wrong for this one. The spread with the factors on was not measured. Do that on CPU before any run.

Base stage only (refused with `init`, `depart_by_shear`, `obs_op`). A wrong pair of table and bank is refused by hash. With a zero table the training equals the plain residual bank exactly (M). dr.22 and dr.14 change the same bank; do not combine them before each is read alone.

## 7. Arms and order

Configs are in `scripts_pregrace_spec/arms/` (18 small files with `base = ...`; all load, and only the named keys differ from their parent). Copy them to `configs/rebuild/` on adoption. Pass rules are those of the plan rows. Run the control again in the same code version if the GPU smoke above shows any difference.

| step | arms | compared with | runs |
|---|---|---|---|
| 1 | `gxs_dr25_s100`, `_s200` | `gxs_lr4nf4k_s100`, `_s200` (exist) | 2 fine-tunes, no code change |
| 2 | 2x2 on the base: `i5e_dr00`, `i5e_dr22a`, `i5e_dr23`, `i5e_dr22a23`, seeds 0 and 100, 8000 steps | `i5e_dr00` of the same seed | 8 bases; 7 if `i5e_base` serves as `i5e_dr00_s0` (same recipe) |
| 3 | `i5e_dr22b`, seeds 0 and 100, only if (a) passes on variance but leaves the see-saw too weak | `i5e_dr22a` | 2 bases |
| 4 | fine-tunes on the winning base, seeds 100 and 200, with the dr.22 keys if dr.22 won and the dr.25 keys if step 1 passed | `gxs_lr4nf4k` same seed | 2 fine-tunes, then the gate |
| 5 | dr.20 on that base: table, seed 100, seed 200 | step 4, same seed | 2 fine-tunes |
| 6 | dr.24, same base and seeds | step 4 and step 5 | 2 fine-tunes |
| 7 | dr.14: `i5e_dr14`, seeds 0 and 100, after the open point is settled | `i5e_dr00` | 2 bases |

- **Smallest set that separates the effects:** steps 1 and 2. The 2x2 shows dr.22, dr.23 and their interaction with the same eight runs. Step 1 stays apart because it acts on another part of the profile.
- Base seeds 0 and 100 do not overlap (member k uses seed + k, 4 members).
- The dr.20 and dr.24 arm files start from the **present** base. If the 2x2 changes the base, set `init` and the table path in them.
- dr.22 against dr.22 (b) must not be read before (a), or the gain hides what the cleaning did.

## 8. Tests and files

`test_pregrace.py` builds the patched module in a temporary folder and never touches the repo file. Result: **16 passed** in 123 s (`test_pregrace.log`). The first run had 13 passed and 3 failed (`test_pregrace_first_run.log`): all three were an error in the test (it looked for the loss history in the wrong place), and one passing test used a wrong see-saw measure that did not reproduce the note. Both were fixed in the test; the patch did not change between the runs.

`check_fitted_tables.py` and its log hold the dr.20 and dr.14 numbers with real tables and the config check. Every arm type was also trained for a few CPU steps with real tables; the fine-tunes with the real base and a full-size net. All weights and losses were finite.

Not verified: anything on GPU (speed, memory, autocast), any trained effect, any DEV score.
