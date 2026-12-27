# Answer to task_064

answered 2026-12-26 09:05; check it before use

# task_064 answer: why weight does not fix the 10 m day swing

## 1. Answer in 3 lines or less
The inputs and rows carry the swing, but the loss hardly pays for it: getting the hour of day right is worth .11 % of the 10 m u, v CRPS (about .004 % of the total loss), so the net stays .3 m/s too windy at night. About .06 of the missing share is not a net fault: many airports report wind under 3 kt as 0.
**My task_045 claim (sea and leftover land rows cost .28 of the share) is wrong**; aw10 refutes it.
Variant: a group-mean term by solar hour. Honest ceiling on judge land airports: **about .59 raw, just under .60**.

## 2. Evidence
All CPU. Fits use airport rows (`ground_swap == 2`) through 2018 of `rebuild_g4v3_1M_airport_tle2018.npz`; judge numbers are 2019-21.

**(1) Inputs: not the limit.** `hour_sin/hour_cos` is solar hour (median difference 0.0 h). There is no explicit sun-angle input; day length enters only through climate and date.

| swing share, inland rows through 2018 (split half) | seen airports | unseen airports |
|---|---|---|
| net aw10 | .628 | - |
| probe, same inputs, no lat/lon | .876 | .772 |
| net plus probe on the net's residual | .926 | .858 |

So what the probe has is not information; it is a target that asks for the mean directly. Its site-to-site part stays weak at unseen airports (.23 alone, .53 on the residual). The residual probe also makes unseen-site CRPS worse (u, v .7-1.2 %, speed 2.8-4.6 %): only its hour part carries over, its level part does not.

**(2) Loss: the cause.** CRPS is proper, so it does not reward a flat mean. It just barely pays for the right one.

| correction fitted on aw10, rows through 2018 | swing share | u, v CRPS | speed CRPS |
|---|---|---|---|
| 8 numbers by hour | .610 to .773 | -.11 % | -.42 % (-.29 % with speeds floored at 1.5 m/s) |
| own offset per site | .608 | -1.38 % | -5.3 % |

Speed by 3-hour solar bin (01:30 to 22:30), m/s:
- observed 2.54 2.41 2.84 3.64 3.89 3.55 2.79 2.59
- net 2.86 2.75 2.98 3.52 3.88 3.53 3.08 2.90

The error is at night. A speed CRPS (`wind_vec_weight`) is a weak lever too, and most of its gain comes from the coded zeros.

**(3) Rows: clean.** 137,015 rows, 197 airports. Counts are flat over 24 h (4,779-6,398 per hour), median 90 rows per 3-hour bin per airport, 2 % empty bins, 92 % of airports have all 8 bins. The swap does not touch the 10 m wind of these rows. Airport rows are 14 % of a batch.

**Reporting habit.** Exact zeros: 21.5 % at night, 5 % by day. Reading the net through the same rule lifts trained inland .606 to .670.

**(4) Training length: not readable.** Logs hold validation per variable only, no 10 m wind, and there are no mid-run checkpoints. About 4.6 M airport rows were drawn (some 33 passes), and validation is flat from step 7000 to 8000, so row count is not the limit.

**What 8 hourly factors do on 2019-21** (fitted through 2018 on aw10, multiplied into the speed; a benchmark only, using them at run time would be HIDES):

| sites | net, raw swing | with 8 factors | plus calm reading rule | 10 m CRPS, 8 factors |
|---|---|---|---|---|
| trained land, aw10 (137) | .610 | .737 [.700, .776] | .818 | -.36 % [-.58, -.17] |
| judge land, w10_v2 (64) | .482 | **.588 [.517, .669]** | **.669 [.594, .757]** | -.46 % [-.83, -.13] |
| judge coast, w10_v2 (53) | .254 | .374 | .411 | -1.18 % [-1.74, -.64] |
| judge towers, w10_v2 (16) | .733 | .855 | hurts (+3.2 % CRPS) | +.71 % [-.07, +1.32] |

**Ceiling.** This fix alone is just under .60 on judge land airports. Passing .60 needs one of:
- the calm reading rule, registered before the run, the same for base and arm, and only at airports that code zeros (75 % of judge land sites). Towers must never get it;
- site information (a site past, as in mr.31), because the site-to-site part is only about half right.

## 3. What could make it wrong
- **Noise.** On real batches of about 573 airport rows the term, with 40 bins (hour x climate group), averaged .0022 with sd .0215. I propose 8 hour bins, which should cut that sd by about half; the 8-bin form itself was not run on real rows.
- Weight 1 is a judgement, not tuned. The payoff becomes about .001-.002 of the loss against .00004 now.
- Eight bins fix the mean over all airports. If the net moves only the average level by hour, sites with a small real swing get too much. Watch coast and towers.
- 0x32: an hour table helped airports and failed at mast heights (60-98 m, June-August). Read those cells in the judge output.
- The factors were fitted on aw10 but tested on w10_v2 at judge sites, because aw10 has no judge draw.
- The southern half (31 % of airport rows) was not checked separately for the missing sun angle.
- The diff below was not run in the trainer.

## 4. Next experiment, pass rule first
**Pass rule, in order:**
1. *Stop line, after `_fit_score`:* trained land swing .68 or more, and 10 m wind CRPS not worse than aw10 with a clear range. Otherwise cancel the last four rows by hand (a finished job satisfies `depends_on` whatever its score).
2. *Judge:* land airport swing .56 or more and paired gain over w10_v2 clear of 0; tower 10 m CRPS not more than 1 % worse with a clear range.
3. *Guard:* no Rule S cell on b5 more than 1 % worse with a clear range.
4. .60 raw is reported, not required. If the calm reading rule is wanted, register it before the train job starts.

**Diff (opt-in, off by default; for Main to apply):**
```python
# defaults, next to airport_low_boost (train.py, 163)
airport_hour_mean=0.0,   # V3 mr.44, opt-in: squared error of the mean 10 m speed per 3-hour solar bin, airport rows only; 0 = off
# PROFILE_ONLY (912): add "airport_hour_mean"; next to the airport_low_boost check (1758): also needs ground_swap_array
# score(...): new last argument hbin=None (long, 0-7 on airport rows, -1 elsewhere); after the airport_low_boost term (1614):
if hbin is not None:
    k = hbin >= 0
    p, q = (samples[k][..., ap_cols] * ts_d[ap_cols] + tm_d[ap_cols]), (t[k][:, ap_cols] * ts_d[ap_cols] + tm_d[ap_cols])
    d = ((p.square().sum(-1) + 1e-6).sqrt().clamp_min(1.5).mean(1) - q.square().sum(-1).sqrt().clamp_min(1.5)) / 3.0
    n, a, b = (d.new_zeros(8).index_add(0, hbin[k], x) for x in (torch.ones_like(d), d, d * d))
    loss = loss + cfg["airport_hour_mean"] * ((a * a - b) / (n - 1).clamp_min(1)).sum() / n.sum().clamp_min(1)   # pairs of different rows only: no pull on the spread
# bins, built once beside Xg / vg from the RAW (not normalised) hour_sin, hour_cos columns:
hb = np.where(gs_ == 2, np.floor(np.mod(np.arctan2(hs, hc), 2 * np.pi) * 4 / np.pi).astype(np.int64) % 8, -1)
# pass hbin in the training call (2204) and the validation call (2272)
```
It uses columns 0 and 44 of the raw target, which hold the 10 m value itself, not a step. Check before the run: with the flag at 0 the loss is identical, and with members equal to the truth the term is 0.

**Config** `configs/rebuild/mr44_swap_hm.toml`: a copy of `mr44_swap_aw10.toml` plus `airport_hour_mean = 1.0`.

**Cost:** aw10 trained in 29 min. New files about .39 GB if all rows run, .19 GB if stopped early.

**Rows** (orders 3.46-3.466 are free; `validate_queue.check` gives one error, the config file that does not exist yet):
```json
{"id": "mr44_swap_hm_train", "idea_id": "airport-hour-mean-term", "plan_row": "mr.44", "priority": "0_NOW", "order": 3.46, "lane": "gpu", "threads": 6, "ram_gb": 10, "max_hours": 2, "depends_on": [], "out": "data/kit/v3/q7/mr44_swap_hm_train", "cmd": ".venv/Scripts/python -W ignore -u -m tempest.generator.train --data data/train/rebuild_g4v3_1M_airport_tle2018.npz --out models/rebuild/mr44_swap_hm.pt --min-year 1991 --max-year 2018 --config configs/rebuild/mr44_swap_hm.toml", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "models/rebuild/mr44_swap_hm.pt"}
{"id": "mr44_swap_hm_fit", "idea_id": "airport-hour-mean-term", "plan_row": "mr.44", "priority": "0_NOW", "order": 3.461, "lane": "gpu", "threads": 6, "ram_gb": 6, "max_hours": 2, "depends_on": ["mr44_swap_hm_train"], "out": "data/kit/v3/q7/mr44_swap_hm_fit", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_mr18_lowlevel_judge.py draw --truth data/kit/v3/mr18/truth_fit_v2.npz --pt models/rebuild/mr44_swap_hm.pt --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --out data/kit/rebuild/llfit_mr44_swap_hm.npz", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "data/kit/rebuild/llfit_mr44_swap_hm.npz"}
{"id": "mr44_swap_hm_fit_score", "idea_id": "airport-hour-mean-term", "plan_row": "mr.44", "priority": "0_NOW", "order": 3.462, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 1, "depends_on": ["mr44_swap_hm_fit", "mr44_swap_aw10_fit"], "out": "data/kit/v3/q7/mr44_swap_hm_fit_score", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_mr18_lowlevel_judge.py score --truth data/kit/v3/mr18/truth_fit_v2.npz --base data/kit/rebuild/llfit_mr44_swap_aw10.npz --arm data/kit/rebuild/llfit_mr44_swap_hm.npz --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "mr44_swap_hm_low", "idea_id": "airport-hour-mean-term", "plan_row": "mr.44", "priority": "0_NOW", "order": 3.463, "lane": "gpu", "threads": 6, "ram_gb": 6, "max_hours": 2, "depends_on": ["mr44_swap_hm_train", "mr44_swap_hm_fit_score"], "out": "data/kit/v3/q7/mr44_swap_hm_low", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_mr18_lowlevel_judge.py draw --truth data/kit/v3/mr18/truth_v3.npz --pt models/rebuild/mr44_swap_hm.pt --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --out data/kit/rebuild/ll_mr44_swap_hm.npz", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "data/kit/rebuild/ll_mr44_swap_hm.npz"}
{"id": "mr44_swap_hm_low_score", "idea_id": "airport-hour-mean-term", "plan_row": "mr.44", "priority": "0_NOW", "order": 3.464, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 1, "depends_on": ["mr44_swap_hm_low"], "out": "data/kit/v3/q7/mr44_swap_hm_low_score", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_mr18_lowlevel_judge.py score --truth data/kit/v3/mr18/truth_v3.npz --base data/kit/rebuild/ll_mr44_swap_w10_v2.npz --arm data/kit/rebuild/ll_mr44_swap_hm.npz --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "mr44_swap_hm_bench", "idea_id": "airport-hour-mean-term", "plan_row": "mr.44", "priority": "0_NOW", "order": 3.465, "lane": "gpu", "threads": 6, "ram_gb": 8, "max_hours": 0.5, "depends_on": ["mr44_swap_hm_train", "mr44_swap_hm_fit_score"], "out": "data/kit/v3/q7/mr44_swap_hm_bench", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/rebuild_bench.py model --tag b5 --pt models/rebuild/mr44_swap_hm.pt --raw --ix-fill0 --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --model-out b5_mr44_swap_hm", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "data/kit/rebuild/b5_mr44_swap_hm.npz"}
{"id": "mr44_swap_hm_score", "idea_id": "airport-hour-mean-term", "plan_row": "mr.44", "priority": "0_NOW", "order": 3.466, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["mr44_swap_hm_bench"], "out": "data/kit/v3/q7/mr44_swap_hm_score", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_screen_score.py --row mr.44 --base b5_mr33_siteT10_lw3 --arm b5_mr44_swap_hm --target 'crps all, shear tail and roughness shown' --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
```

# Blueprint (check-blueprint: 8 of 8)

## 1. id_and_title
- id: airport-hour-mean-term
- title: Score the hourly mean speed of the airport rows as a group
## 2. target_bottleneck
- target: 10 m wind day swing at airports (goal-2 measure 7, mr.44)
- gap: trained land airports keep .610 of the day swing, judge land airports .482; eight hourly factors alone would give .737 and .588
## 3. thinking_move
- move: ASSUMPTION_DELETER: "a row-by-row CRPS teaches every pattern the inputs carry". The hour pattern is worth .11 % of the 10 m u, v CRPS, so row scores hardly pay for it
## 4. exact_math_and_mechanism
- equation: L = w sum_b [((sum_i d_i)^2 - sum_i d_i^2) / max(n_b - 1, 1)] / sum_b n_b, d_i = (mean_m max(|V|_im, 1.5) - max(|V_i|, 1.5)) / 3 m/s, b = 3-hour solar bin, airport rows only, w = 1
- shapes: samples (B, 4, D) to 10 m speed (B, 4), d (B,), 8 bins
- fixes: FIXES: the raw net learns the right hourly mean; nothing is changed after sampling
## 5. code_insertion_point_and_shipping
- insertion: tempest/generator/train.py:1614
- flag: airport_hour_mean (0.0 = off, as before)
- onnx: none, training loss only
- bundle_mb: 0 added, 72.4 served
- latency_ms: 0 added, 131 (estimate)
- parity: graph unchanged, same operators
## 6. graveyard_clearance
- nearest: hide-site-spread-inflation (graveyard), airport-only-ten-metre-boost (0xc6), s1.217 hour table after sampling (0x32)
- difference: those raise the weight of row scores or move finished members; this scores a group mean in training, on pairs of different rows only, so it does not reward a narrow ensemble
## 7. falsifiable_prediction
- metric: 10 m swing share, trained land airports .610 to .72 (.68 to .76); judge land airports .482 to .58 (.54 to .63); coast judge .254 to .36
- flight: airport reports 2019-21, 137 trained land and 64 judge land sites
- why: eight hourly factors fitted on rows through 2018 already give .737 and .588 on those reports
## 8. discriminating_screen_2019_21
- data: truth_fit_v2, 2019-21, one training run
- hours: 0.9
- pass: trained land swing .68 or more, and 10 m wind CRPS not worse than mr44_swap_aw10 by a clear range
- fail: under .68, or CRPS clearly worse: stop before the judge draw and the bench

**Strongest objection:** the best case is a .10 gain that still misses .60 raw, on one measure. It is worth about one GPU hour because it tests the cause directly and stops after the fit score. If it fails, stop loss-side work on the swing and go to site information (task_065).
