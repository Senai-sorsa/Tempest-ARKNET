# Answer to task_059

answered 2026-12-26 05:56; check it before use

# Answer to task_059

## 1. Answer
1. All nights carry the miss, not a wrong mix of nights: the step is too small in every stability class and season. The training target loses it; the net copies its target closely.
2. Gap fill is the right fix and brings back about what ERA5 has (night 1.60 -> 1.95 m/s, masts 3.29). Of the rest, 61 % is a 10 m wind that is too strong and 39 % a 100 m wind that is too weak. A better fill cannot win much more.
3. The forest cost is an old canopy bias (+1.7 m/s) made .06 larger. Accept it, no surface-type rule. One variant only, held until `mr44_swap_aw10` is judged.

## 2. Evidence
CPU reads of finished draws, 2019-21, `truth_v3.npz`; nothing trained or saved. Net numbers are seed 200 unless said. Site means count each mast once, except the stability table (pooled by class).

### (1) Which nights
Five open masts with temperature at both ends, night step 10-100 m (m/s) by the temperature difference 100 m minus low sensor. Each row uses its own classes:

| | < -.5 K | -.5 to .5 | .5 to 1.5 | 1.5 to 3 | > 3 K | all |
|---|---|---|---|---|---|---|
| masts | 3.99 | 3.89 | 3.84 | 3.51 | 3.21 | 3.71 |
| base | 2.37 | 2.08 | 1.93 | 1.99 | 2.13 | 2.14 |
| arm I | 1.85 | 1.75 | 1.66 | 1.64 | 1.73 | 1.74 |
| gap fill | 2.24 | 2.18 | 2.01 | 2.01 | 2.11 | 2.12 |

- With the masts' class shares the nets give 2.15 / 1.75 / 2.13: no change. The mix of nights explains nothing.
- Season (13 open masts, low sensor at 10 or 40 m): masts 2.32 / 2.39 / 2.18 / 2.44 (DJF, MAM, JJA, SON), gap fill 1.52 / 1.51 / 1.29 / 1.47. No season stands out.
- Station type, 10 m too strong / 100 m too weak at night, gap fill (m/s):

| mast | 10 m, net - mast | 100 m, mast - net |
|---|---|---|
| brookhaven | +1.88 | +.71 |
| obninsk | +2.00 | +.13 |
| saclay | +1.98 | -.17 |
| hegyhatsal | +.04 | +.94 |
| nwtc_m2 | +.19 | +.19 |
| nwtc_m5 | -.05 | +.26 |
| ope | -.31 | +1.55 |
| mean of 7 | +.82 | +.52 |

  So there are two kinds: three sheltered masts where 10 m is wrong, and exposed ones where 100 m is wrong. The two coast masts with an upper level: 1.54 against .79 m/s at night, the wind itself is far too weak there.
- Calm at 10 m at the seven masts: .35 real, .19-.20 in every net.
- **Cloud: not tested.** `truth_v3.npz` has no cloud field. Stability is only a stand-in.

### (2) Target, interpolation or recall
| night, m/s | 10 m | 100 m | step |
|---|---|---|---|
| masts (7) | 2.50 | 5.79 | 3.29 |
| ERA5 training rows near them | 3.01 | 5.35 | 2.33 |
| base net at the masts | 3.23 | 5.25 | 2.02 |
| balloon rows (line fill) near them | 2.35 | 3.90 | 1.55 |
| arm I at the masts | 3.29 | 4.90 | 1.60 |
| gap fill at the masts | 3.32 | 5.27 | 1.95 |

- **Target: yes.** "Near" is land rows through 2018 within 2-4 degrees and 400 m of elevation, not the mast itself.
- **Recall: small.** Each net's step is close to that of its own rows (2.02 against 2.33, 1.60 against 1.55).
- **Seed noise is small:** gap fill seed 200 minus seed 100 is -.00 [-.01, +.01]; gap fill minus arm I is +.35 [+.23, +.46] and +.35 [+.24, +.45].
- **Fill weight: little left.** Against high-resolution flights, night, `iss54` rows, the 100-10 m step is:

| flights | real | line | gap fill |
|---|---|---|---|
| 2017-18 (fitted) | 2.34 | 1.51 | 2.05 |
| 2019 | 2.31 | 1.57 | 2.25 |
| 2020-21 | 2.39 | 1.80 | 2.34 |

  Wind speed still missing at 100 m at night: +.16 [-.11, +.39], +.02 [-.18, +.23], +.08 [-.01, +.18]. At 150-200 m it is .2 to .4 and clear, but a stronger fill (weight 1.5) has a larger error in all three samples. So no day/night split of the weights.
- **10-50 m interpolation: real but not a lever.** Night step 50-10 m, high-resolution flights 1.10 / 1.00 (2017-18 / 2019), line .72 / .70, full ERA5 shape 1.50 / 1.73. At 14 masts the 10 to 30-40 m step is 1.43 at night; base .86, arm I .49, gap fill .51; moving 50 m to the log position gives only .60. The base has the larger step but the worse wind: arm I improves CRPS on it by 11.0 % at 10 m and 7.2 % at 30 m on open masts. Going back to the base there is no fix. 0x8a and 0x90 closed the curve ideas already.

### (3) The forest mast at 30 m
- 8 masts, 30 m: bias +1.73 m/s already in arm I; gap fill adds +.05 to +.06. CRPS +1.98 % [.72, 3.05] and +2.07 % [.95, 3.07] (seeds 100, 200).
- 30 m there is 5-15 m above the tree tops, while the net means height above open ground. Reading the net 10 / 15 / 20 m lower cuts arm I's CRPS by 7 / 10 / 13 %. The extra cost of the gap fill stays (+1.7 / +1.5 / +1.3 %), so the fill has no fault of its own there.
- At 100 m in forest gap fill ties and takes the night bias from -.37 to +.07.
- A rule "no fill on forest rows" would probably avoid the 2 %, but it gives up that 100 m bias gain and does nothing for open pads. Not worth a second training file. Print the forest line as information.
- Do not book the lower reading height as a gain: it changes the output convention, not the net.

### (4) Variants
**Main choice: no new arm.** Let `gapf_ftI_s300` finish and take the fill if it passes.

**One variant, held:** the same fine-tune started from the airport base. It aims at the 61 % that no balloon or ERA5 row can teach. `mr44_swap_w10_v2` alone has a night step of 2.22 (base 2.02; +.21 [+.11, +.30]) and .30 m/s less wind at 10 m. This is the retention run of task_025, whose rule was "only for an arm that passes"; `w10_v2` did not pass, so it waits for `aw10`.

## 3. What could make it wrong
- Seven masts, five with temperature. Three sheltered ones make almost the whole 10 m part. Shelter has no input that predicts it at a new place (0x84), so for an unknown pad part of this miss may not be learnable.
- The comparison with training rows uses neighbours, not the mast point.
- The airport base's target scales differ from `siteT10_lw3` (up to 2.3 times on one output), so the loss weights shift in the variant. The same fine-tune is then not exactly the same recipe.
- The 2020-21 flights were a one-look judge set. I only described them here; no weight was chosen on them.
- Coast rests on two masts for the step.

## 4. Next experiment
**Gate before adding it:** `mr44_swap_aw10` passes its own day-swing rule (at least .60) and its night step at the seven masts is at least 2.12. If not, drop the variant.

**Pass rule for `gapf_ap_s100` against `gapf_ftI_s100`, written now:**
1. Night step 100-10 m at the seven open masts up by at least .10 m/s, range over masts clear of 0.
2. Wind CRPS at 10 and 100 m, open masts, coast masts, land and coast airports: none worse by over 1 % with a clear range.
3. Rule S on b5: no cell worse by over 1 % with a clear range.
Fail on any line closes it at seed 100. Forest 30 m is information. Seeds 200 and 300 only on a pass.

**Cost:** about 24 min training (gap fill seed 200 took 23.7), then bench and draw; .25 GB on disk (54 + 72 + 117 MB).

### Blueprint (checker: COMPLETE)

## 1. id_and_title
- id: gap-fill-on-airport-base
- title: Start the gap-fill fine-tune from the base that has learned airport 10 m reports

## 2. target_bottleneck
- target: night wind step 10-100 m at the seven open masts, now 1.95 m/s in both gap-fill seeds, masts 3.29
- gap: 61 % of what is left is a 10 m night wind that is too strong (+.82 m/s), 39 % a 100 m wind that is too weak (-.52). No balloon or ERA5 row can teach the first part; airport reports can

## 3. thinking_move
- move: ASSUMPTION_DELETER
- deleted assumption: that the fine-tune must start from a base whose 10 m wind comes from ERA5 alone

## 4. exact_math_and_mechanism
- equation: theta_0 = theta(mr44_swap base) instead of theta(siteT10_lw3); loss, rows, rate and anchor stay those of gapf_ftI_s100, L = fair CRPS(steps) + .3 layer term, u and v from the seam up follow the frozen start net
- shapes: 86 conditions in, 179 targets out, 4 members; both bases have the same input names and the same inputs switched off (lat, lon). No new column
- fixes: FIXES the raw net by its start weights. Nothing is done to members after the net

## 5. code_insertion_point_and_shipping
- insertion: tempest/generator/train.py:1127 (existing `init` option); new config file only, no code
- flag: init = "models/rebuild/mr44_swap_aw10.pt" in configs/rebuild/gapf_ap_s100.toml
- onnx: same graph as the served net, weights only
- bundle_mb: 72.4 (unchanged)
- latency_ms: 131 (estimate: same graph as the measured served bundle)
- parity: existing ONNX parity check, no new operator

## 6. graveyard_clearance
- nearest: balloon-gap-era5-shape (closed, 0x90), hourly-surface-training (0xb2, day swing missed), ten-metre-base-weight
- difference: no new fill, no new weight; it asks whether the airport gain at 10 m survives a balloon fine-tune, the retention test of task_025 that was never run

## 7. falsifiable_prediction
- metric: night step 100-10 m at the seven open masts, arm minus gapf_ftI_s100: +.10 m/s (guess: half of the +.21 the airport base has before any fine-tune)
- flight: open masts 2019-21, night bins 7, 0, 1
- why: the fine-tune moves 10 m towards the balloon surface wind at night, so part of the airport gain is overwritten

## 8. discriminating_screen_2019_21
- data: existing low-level draws and b5 cases, 2019-21
- hours: 0.1
- pass: mr44_swap_aw10 itself passes its own day-swing rule, and its night step at the open masts is at least 2.12 (base 2.02 + .10)
- fail: either line missed; then this run is not added

### Rest of the brief's list
- Cause: section 2. Ceiling: if the whole airport gain survived, +.2 m/s of the 1.34 still missing. Shelter at unknown places stays.
- Risk: the fine-tune overwrites 10 m, and coast 10 m wind gets worse (coast masts were +5.8 % in the sister arm `mr44_swap_v2`, 0xb2).
- Toy check: none, start weights only. Crucible by Main still owed.

### Config to create: `configs/rebuild/gapf_ap_s100.toml`
Copy `configs/rebuild/mr33_ftI_noix_lr1_s100.toml` and change one line: `init = "models/rebuild/mr44_swap_aw10.pt"`.

### Rows (add only after the gate)
`validate_queue.check` on the live queue plus these rows: one complaint, the config file above does not exist yet. No order number is taken.

```json
{"id": "gapf_ap_s100_train", "idea_id": "gap-fill-on-airport-base", "plan_row": "s1.145", "priority": "0_NOW", "order": 3.42, "lane": "gpu", "threads": 6, "ram_gb": 10.0, "max_hours": 2.0, "depends_on": ["mr44_swap_aw10_low_score"], "out": "data/kit/v3/q7/gapf_ap_s100_train", "cmd": ".venv/Scripts/python -W ignore -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle2018_gapf.npz --out models/rebuild/gapf_ap_s100.pt --min-year 1991 --max-year 2018 --config configs/rebuild/gapf_ap_s100.toml", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "models/rebuild/gapf_ap_s100.pt"}
{"id": "gapf_ap_s100_bench", "idea_id": "gap-fill-on-airport-base", "plan_row": "s1.145", "priority": "0_NOW", "order": 3.421, "lane": "gpu", "threads": 6, "ram_gb": 8.0, "max_hours": 0.5, "depends_on": ["gapf_ap_s100_train"], "out": "data/kit/v3/q7/gapf_ap_s100_bench", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/rebuild_bench.py model --tag b5 --pt models/rebuild/gapf_ap_s100.pt --raw --ix-fill0 --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --model-out b5_gapf_ap_s100", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "data/kit/rebuild/b5_gapf_ap_s100.npz"}
{"id": "gapf_ap_s100_low", "idea_id": "gap-fill-on-airport-base", "plan_row": "s1.145", "priority": "0_NOW", "order": 3.422, "lane": "gpu", "threads": 6, "ram_gb": 6, "max_hours": 2, "depends_on": ["gapf_ap_s100_train"], "out": "data/kit/v3/q7/gapf_ap_s100_low", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_mr18_lowlevel_judge.py draw --truth data/kit/v3/mr18/truth_v3.npz --pt models/rebuild/gapf_ap_s100.pt --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --out data/kit/rebuild/ll_gapf_ap_s100.npz", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "data/kit/rebuild/ll_gapf_ap_s100.npz"}
{"id": "gapf_ap_s100_score", "idea_id": "gap-fill-on-airport-base", "plan_row": "s1.145", "priority": "0_NOW", "order": 3.423, "lane": "cpu_light", "threads": 4, "ram_gb": 4.0, "max_hours": 0.5, "depends_on": ["gapf_ap_s100_bench"], "out": "data/kit/v3/q7/gapf_ap_s100_score", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_screen_score.py --row s1.145 --base b5_gapf_ftI_s100 --arm b5_gapf_ap_s100 --target 'crps all' --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "gapf_ap_s100_low_score", "idea_id": "gap-fill-on-airport-base", "plan_row": "s1.145", "priority": "0_NOW", "order": 3.424, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 1, "depends_on": ["gapf_ap_s100_low"], "out": "data/kit/v3/q7/gapf_ap_s100_low_score", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_mr18_lowlevel_judge.py score --truth data/kit/v3/mr18/truth_v3.npz --base data/kit/rebuild/ll_gapf_ftI_s100.npz --arm data/kit/rebuild/ll_gapf_ap_s100.npz --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "gapf_ap_s100_read", "idea_id": "gap-fill-on-airport-base", "plan_row": "s1.145", "priority": "0_NOW", "order": 3.425, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 1, "depends_on": ["gapf_ap_s100_low", "gapf_ap_s100_bench"], "out": "data/kit/v3/q7/gapf_ap_s100_read", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_gapfill_read.py --truth data/kit/v3/mr18/truth_v3.npz --ll data/kit/rebuild/ll_gapf_ftI_s100.npz data/kit/rebuild/ll_gapf_ap_s100.npz --b5 b5_gapf_ftI_s100 b5_gapf_ap_s100 --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "gapf_ap_s100_stab", "idea_id": "gap-fill-on-airport-base", "plan_row": "s1.145", "priority": "0_NOW", "order": 3.426, "lane": "cpu_light", "threads": 4, "ram_gb": 4.0, "max_hours": 0.5, "depends_on": ["gapf_ap_s100_bench"], "out": "data/kit/v3/q7/gapf_ap_s100_stab", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_layerstab_read.py --base b5_gapf_ftI_s100 --arm b5_gapf_ap_s100 --guards --swap --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
```

The score rows print the night shear per net, but not the range of pass line 1. That needs a short paired read over the seven masts: `at_wind(x, hW[i,3]) - at_wind(x, hW[i,1])`, night cases, site means, bootstrap over sites. I can do it once the draw is there.

**Not checked:** cloud; masts outside `truth_v3.npz`; whether the balloon fine-tune really keeps part of the airport gain; Main's own rerun of these numbers.
