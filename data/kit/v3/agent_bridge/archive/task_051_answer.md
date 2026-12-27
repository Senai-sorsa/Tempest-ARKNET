# Answer to task_051

answered 2026-12-26 02:21; check it before use

**1. Answer.** A: the joint arm will miss: the gap fill itself LOWERS 100-500 m shear (-3.6 %), so with the .4 draw I forecast -10.1 % against a -3 % line. Cancel `gapwd4_ftI_s100` and train `ft_wd4z3_s100` instead (draw .4, but only above 300 m; config and rows below).
B: the extra peak shear sits only at 50-100 m, on rows with no 100 m report; no fill that keeps the 10-100 m step removes it, and the ".032" target is itself mostly a gap artefact. C: no error found. D: the premise does not hold: both arms use the level loss; the only difference is the x10 weight on 10 m wind.
E: the mean speed, not the spread. A draw left at its old size below 300 m should avoid the mast losses, but also gives up the land and forest gains.

**2. Evidence** (raw, 2019-21, seed 100, my own inline CPU reads; brackets = 95 % station bootstrap)

*A. Mean wind difference over 100-500 m* (`data/kit/rebuild/b5_*.npz`)

| | balloons | arm I | gap fill | draw .4 | joint, additive forecast |
|---|---|---|---|---|---|
| m/s | 3.967 | 3.739 | 3.604 | 3.496 | |
| change | | | -3.61 % [-4.25, -2.94] | -6.50 % [-7.18, -5.87] | **-10.1 % [-10.9, -9.3]** |

- Seed 200 against seed 100 of arm I: -.12 %, so this is not seed noise.
- Why: the fill raises the 100 m wind and leaves 500 m alone. That is partly right. On the 406 cases with a reported 100 m wind, the speed gain from 100 to 500 m is 1.53 in balloons, 2.06 in arm I, 1.78 with the fill. The full vector difference still moves away there (-10.2 % of balloons in arm I, -13.3 % with the fill).
- A smaller draw everywhere cannot pass: shear is -5.8 % at .5, -4.9 % at .6, -2.7 % at .8, and at .8 the u step variance is still 1.24.

Forecast per draw. Each 500 m step is interpolated between the two trained nets on the variance that the departure bank gives to that step. Lines: step variance .90-1.10, shear at least -3 %.

| draw | u 1-5 km | v 1-5 | u 5-11 | v 5-11 | shear 100-500 m |
|---|---|---|---|---|---|
| arm I (measured) | 1.247 | 1.171 | 1.113 | 1.127 | 0 |
| .4 everywhere (measured) | 1.046 | .957 | 1.016 | .991 | -6.5 % |
| **.4, full from 2.3 km, old size below 300 m** | **1.088** | .995 | 1.016 | .991 | **-.7 %** |
| .5, same heights | 1.122 | 1.034 | 1.042 | 1.028 | -.6 % |
| .4, old size below 500 m | 1.102 | 1.009 | 1.016 | .991 | 0 |
| .4, old size below 1000 m | 1.149 | 1.055 | 1.016 | .991 | 0 |

Only the bold row meets both lines, and u 1-5 km has just .012 to spare.

*B. Peak shear, 0-3 km* (1511 complete cases, 1/s)
- Peak: balloons .0315, arm I .0358, gap fill .0383. From 100 m up: .0221 / .0231 / .0228, so nothing is added there.
- Mean shear 50-100 m .0222 -> .0281 (balloons .0218); 10-50 m .0308 -> .0309. Share of peaks at 50-100 m .20 -> .38 (balloons .15).
- Cause: `scripts/global/wind_gap_fill.py:7` never touches 50 m, so 100 m rises and 50 m stays on the straight line.
- The target: only 26 % of the cases report a wind near 50 m and 33 % near 100 m. Where both are reported (42 cases) the balloon peak is .0536, and the fill is nearer to it (.0393) than arm I (.0375). Where 100 m is not reported, the balloon profile is a straight line, so its peak is too low.
- Moving 50 m as well: I moved the net's 50 m wind by .44 / .55 / .70 of the 100 m change, member by member. The bend shrinks (50-100 m .0257 / .0252 / .0246), but the peak rises to .0391 / .0396 / .0405, because the same step now also steepens 10-50 m. So this is no fix for the peak line.
- Forest 30 m: the mean goes further from the masts (observed 2.57, arm I 4.32, fill 4.37 m/s) and spread rises 2.64 -> 2.66. Arm I is already 1.75 m/s too windy there; the fill adds .05. That is a missing canopy effect, not a fault of the fill.

*C. Read:* the `airport_low_boost` parts of `tempest/generator/train.py`, `tests/test_ground_swap.py`, the config and the queue rows.
- Columns: 10 m u and v only. Rows: kind 2 (airports) only, on the main and the auxiliary loss, after the swap. Scale: 9 / 179 per column on top of 1 / 179 = x10, the same dose as `low_weight = 1.2, low_top_m = 10`.
- Validation loss cannot pick a different epoch: `configs/rebuild/i5e_base.toml:52` has `keep_last = true`, so the last step is always kept. Validation does include the boost, so do not compare its value across arms.
- Small gap: no test checks the two columns or the x10. One assert would do.
- By hand: if the fit share is below .68, cancel the judge and bench rows. The queue does not do it.

*D.* `mr44_swap_v2` uses `configs/rebuild/mr44_swap.toml`, `mr44_swap_w10_v2` uses `configs/rebuild/mr44_swap_w10.toml`: same data and loss code, only `low_weight` / `low_top_m` differ. Day swing at the airports it was fitted on .420 against .588, at inland judge stations .360 against .482. So v2 already misses on its own training stations: under-fitting of 2 columns out of 179, not poor transfer. `mr44_swap_aw10` is the right test of this.

*E. Low-level judge files, `ft_wd4_s100` against arm I.* Mean-only = arm I moved to the new mean speed; spread-only = arm I shrunk to the new spread.

| group, height | sites | CRPS | mean-only | spread-only | mean speed: observed / arm I / draw .4 |
|---|---|---|---|---|---|
| open masts 10 m | 16 | +1.47 % | +1.32 | +.23 | 4.02 / 3.69 / 3.54 |
| open masts 30 m | 18 | +2.69 % | +2.40 | +.28 | 5.30 / 4.05 / 3.90 |
| open masts 100 m | 15 | +1.87 % | +1.70 | +.14 | 5.64 / 4.63 / 4.48 |
| coast masts 100 m | 2 | +3.02 % | +2.45 | +.62 | 7.89 / 4.37 / 4.23 |
| forest masts 30 m | 8 | -4.26 % | -4.35 | +.41 | 2.57 / 4.32 / 4.18 |
| land 10 m | 64 | -1.84 % | -2.58 | +.93 | 2.78 / 3.40 / 3.25 |

The smaller draw takes about .15 m/s off the mean speed everywhere (less spread in u and v means a lower mean speed). It helps where arm I is too windy and hurts where it is too calm. So its land and forest gains are a side effect, not skill.

*Verdicts for the queue*
- `ft_wd4_s100`: FAIL as registered (shear line), but it fixes step variance at 1-11 km with error/spread at most 1.016. Keep the idea, limit the height.
- `gapf_ftI_s100`: a real gain at open masts (100 m -1.79 %; the 10-100 m step moves toward the masts), but it would also fail a -3 % shear line on its own. Settle that line before spending seeds 200 and 300.
- `mr44_swap_v2`: superseded; no more seeds. Wait for `mr44_swap_aw10`.

**3. What could make it wrong**
- The draw forecast rests on two trained nets and an interpolation; nothing checked it on a third. A miss of .012 on u 1-5 km is quite possible.
- "Additive" for the joint arm is an assumption. It would need an interaction of 7 points to pass.
- The cases with both 50 and 100 m reported are few (42, from 21 stations), and coast masts at 100 m are 2 sites.
- The 50 m test moved finished draws; it is not a trained net.
- Not checked: 10 m error on training rows by kind (D), mast shear from the judge files, seeds other than 100 for the two arms.

**4. Next experiment: `ft_wd4z3_s100`**

`configs/rebuild/ft_wd4z3_s100.toml`:
```toml
# V3 s1.145 ft_wd4z3_s100: ft_wd4_s100 with the wind draw left at its old size below 300 m, .4 from 2.3 km up
base = "configs/rebuild/gxs_lr4nf4k_s100.toml"
seed = 100
init = "models/rebuild/mr33_siteT10_lw3.pt"
depart_bank = "data/train/depart_bank_le2018_siteT10.npz"
ft_anchor_vars = ["u", "v"]
layer_weight = 0.3
ignore_inputs = ["lat", "lon", "ixnao", "ixpna", "ixrmm1", "ixrmm2"]
lr = 1e-4
depart_var_scale = { u = 0.4, v = 0.4, T = 1.7 }
depart_scale_zmin = { T = [4000.0, 1000.0, 1000.0], u = [300.0, 300.0, 300.0], v = [300.0, 300.0, 300.0] }
```

Pass rule, written before the run (against arm I, same seed 100):
1. Step variance of u and v at 1-5 and 5-11 km all within .90-1.10.
2. It falls with a clear range for u and v at 1-5 km.
3. Error/spread at most 1.04 in every band.
4. Shear 100-500 m at least .97 of arm I.
5. No mast, land or airport wind cell more than 1 % worse with a clear range; no other Rule S cell either.

All five: run seed 200. Line 1 missed by u 1-5 km alone, at 1.10-1.13: one retry with 150 m in place of 300 m. Anything else: stop.

Queue: cancel the eight `gapwd4_ftI_s100_*` jobs before the train job starts. For the new arm, copy those rows except `_read`, with these changes:
- `gapwd4_ftI_s100` -> `ft_wd4z3_s100`
- data file without `_gapf`
- `idea_id` -> `ft-wind-draw-at-need`
- orders 2.720-2.726, in the order train, bench, low, score, low_score, stab, wdread

I ran `validate_queue.check` on these seven rows together with the present queue. The only complaint is that the config file does not exist yet. Disk use is the same as for `ft_wd4_s100`, and the cancelled arm frees that amount.

Do the gap fill and the height-limited draw together only after each passes alone. Proposed for the gap fill, before its next seed: read the shear and peak lines only on balloons that report a wind near 100 m (406 of the cases), since elsewhere the reference is a straight line. This changes a rule after seeing results, so log it as such. It does not rescue the fill by itself: on those cases its shear is .966 of arm I, still just under .97.
