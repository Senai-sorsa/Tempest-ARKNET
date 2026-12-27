# Answer to task_093

answered 2026-12-26 21:43; check it before use

## 1. Answer

Close the tie as a route of its own: even a perfect tie leaves low Ri at 22-24 per 1,000 at 3-6 km (balloons 8.2), because over half of the rest are layers past the dry adiabat, which no wind step can repair.
One new arm is worth 40 GPU minutes: the tie together with the stable output law of dr.25 (`dr46_lawtie_s101`, config only), expected 23-24; a miss closes law, tie and both together in the base net.
The T step growth sits in the net, not in the target. It goes towards the balloons on average, but partly on the wrong tail, and that same growth causes the poleward worsening at 1-3 km.

## 2. Evidence

All mine unless a row is named: b5, 1,538 cases, 2019-21, raw, every 2nd member. My low-Ri counts differ by up to .5 from the judge's (34.5 / 28.5 here, 34.0 / 28.3 there).

**Q1. Which key.** `retie` (`tempest/generator/train.py` ~850, applied at 2263) changes only u and v steps. The T of the target rows is therefore the same bit for bit, with the key on or off. So the growth is not in the target. That leaves the net, most likely through `tie_pair_weight` (loss at 1584-1591, 1792), which puts extra weight directly on T steps. The target's own T steps are wider than the net's (table under Q4), so more weight on them pulls the net up. This split is an inference: there is one net with both keys, none with one key.

T step sd over the balloons', by layer:

| Height | lw3 | b2 | dr.44 |
|---|---|---|---|
| 1000-1250 m | .896 | .922 | .934 |
| 1250-1500 m | .846 | .829 | .912 |
| 1500-2000 m | .886 | .900 | .935 |
| 2000-2500 m | .934 | .895 | .940 |
| 2500-3000 m | .984 | 1.007 | 1.013 |
| 3-4 km (two layers) | .845, .873 | .834, .866 | .861, .882 |
| 4-6 km (four layers) | .887-.916 | .878-.938 | .908-.953 |
| 6-6.5 km | .957 | .978 | .977 |
| 6.5-7.5 km (two layers) | 1.046, 1.124 | 1.074, 1.121 | 1.103, 1.149 |
| 7.5-9.5 km | .970-1.005 | .970-.999 | .976-1.023 |

The growth is largest at 1-2 km.

**Q2. References against balloons.** They are too smooth, so the extra 2 % goes towards the balloons. The exception is 6.5-7.5 km, where all nets are already too wide.

| T step sd / balloon | 1-3 km | 3-6 km | 6-12 km | 1-12 km |
|---|---|---|---|---|
| lw3, reported heights only | .833 | .820 | .945 | .888 |
| b2, reported heights only | .820 | .823 | .948 | .888 |
| dr.44, reported heights only | .872 | .835 | .963 | .910 |
| lw3, all heights | .916 | .896 | .990 | .949 |
| dr.44, all heights | .959 | .912 | 1.008 | .972 |

"Reported" is 18,770 of 34,779 layers (D-32 mask). This does not rescue dr.44: its line was "within 2 %", and part of the growth is layers past the dry adiabat (1-3 km: 40.4 to 46.4 per 1,000; balloons 7.2).

**Q3. Poleward 1-3 km: same cause.** Beyond 60 degrees latitude, low Ri per 1,000 (in brackets: past the adiabat):

| | Low Ri |
|---|---|
| balloon | 15.2 (3.2) |
| lw3 | 50.5 (35.0) |
| dr.44 | 58.5 (45.7) |
| lw3 with only dr.44's T step distribution | 62.3 |
| lw3 with only dr.44's wind step distribution | 50.6 |
| lw3's distributions with dr.44's link of T and wind | **46.3** |

The link itself helps there; the T steps more than undo it. dr.44 minus lw3 is +8.1 [4.3, 11.8]. The goal-2 guard (within 20 % of the balloons) is already missed here by about 3 times by every net, so dr.44 blocks nothing new, but it moves the wrong way.

**Q4. What holds the rest, and the ceiling.** Low Ri per 1,000, all belts:

| | 1-3 km | 3-6 km | 6-12 km |
|---|---|---|---|
| balloon | 21.4 (7.2) | 8.2 (3.5) | 8.6 (2.9) |
| lw3 | 59.2 (40.4) | 34.5 (18.1) | 59.0 (34.4) |
| dr.44 | 61.2 (46.4) | 28.5 (16.6) | 54.3 (35.7) |
| dr.44 steps, the balloons' own link = **ceiling of the tie** | 57.9 | **22.3** | 46.0 |
| lw3 steps, the balloons' own link | 49.8 | 23.6 | 45.2 |
| dr.44 with the balloons' T step distribution | 30.3 | 18.1 | 25.1 |
| dr.44 with the balloons' wind step distribution | 63.7 | 26.7 | 53.1 |
| dr.25 law net as trained | 60.6 (29.9) | 31.3 (7.0) | 55.2 (18.7) |
| law net steps, dr.44's link | 50.8 | **23.0** | 45.5 |
| law net steps, the balloons' own link = ceiling of law + tie | 44.5 | **15.2** | 34.0 |

- The rest is the cold tail of the T steps. Wind step size carries almost nothing.
- That tail comes from the target. Target rows (9,421 flights 2019-21, donors up to 2018), layers past the adiabat at 1-3 / 3-6 / 6-12 km: ERA5 alone 6.6 / .2 / 0; with the departure, T factor 1.4: 63.8 / 25.3 / 44.7; with factor 1: 43.3 / 11.6 / 24.9; balloon 13.2 / 4.4 / 5.4. Poleward at 1-3 km the target has 65.1 against 10.6, which is where Q3 went wrong.
- Lowering the factor is not free: T step sd in the target drops from 1.05 to .90 of the balloons at 1-6 km. So I do not propose it.

**Q5. Why law and tie together.** 0xcf closed the law with the words "the tie of weak stability to weak shear is missing", and dr.44 now supplies that tie. The errors are complementary: the law cuts the layers past the adiabat (18.1 to 7.0) but leaves the weak ratio at 1.415; the tie brings the ratio to 1.06 but leaves the adiabat count at 16.6. Two estimates for the pair at 3-6 km:

- law net's steps with dr.44's link: 23.0;
- the law function on dr.44's finished members gives 18.1. That is too kind: on lw3 the same trick gives 27.5, while the trained law net gave 31.3, so training delivers 46 % of it. Scaled, about 23.7.

Expected T step sd against lw3: about .98-1.00 (dr.44 1.025, law .974), so the two side effects should cancel. 0xcf said "no follow-ups" for the law; Main must decide that this new cause outweighs that sentence. The pair as such has not been tried in any row I found.

## Config `configs/rebuild/dr46_lawtie_s101.toml`

```toml
# V3 dr.46 dr46_lawtie_s101: dr44_tiepair_s101 line for line, plus the stable output law of dr.25
# Train with --min-year 1991 --max-year 2018; scored raw on 2019-21 (rule S).
base = "configs/rebuild/i5e_base.toml"
depart_bank = "data/train/depart_bank_le2018_siteT10.npz"
layer_weight = 0.3
stable_law = true
depart_retie = 0.25
tie_pair_weight = 0.3
seed = 101
```

## Rows for `scripts/queue/queue.jsonl`

```jsonl
{"id": "dr46_lawtie_s101_train", "idea_id": "dr46-law-and-tie", "plan_row": "dr.46", "priority": "0_NOW", "order": 3.505, "lane": "gpu", "threads": 6, "ram_gb": 10, "max_hours": 2, "depends_on": [], "out": "data/kit/v3/q7/dr46_lawtie_s101_train", "cmd": ".venv/Scripts/python -W ignore -u -m tempest.generator.train --data data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25_tle2018.npz --out models/rebuild/dr46_lawtie_s101.pt --min-year 1991 --max-year 2018 --config configs/rebuild/dr46_lawtie_s101.toml", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "models/rebuild/dr46_lawtie_s101.pt"}
{"id": "dr46_lawtie_s101_bench", "idea_id": "dr46-law-and-tie", "plan_row": "dr.46", "priority": "0_NOW", "order": 3.5051, "lane": "gpu", "threads": 6, "ram_gb": 8, "max_hours": 0.5, "depends_on": ["dr46_lawtie_s101_train"], "out": "data/kit/v3/q7/dr46_lawtie_s101_bench", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/rebuild_bench.py model --tag b5 --pt models/rebuild/dr46_lawtie_s101.pt --raw --ix-fill0 --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --model-out b5_dr46_lawtie_s101", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "data/kit/rebuild/b5_dr46_lawtie_s101.npz"}
{"id": "dr46_lawtie_s101_stab", "idea_id": "dr46-law-and-tie", "plan_row": "dr.46", "priority": "0_NOW", "order": 3.5052, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["dr46_lawtie_s101_bench"], "out": "data/kit/v3/q7/dr46_lawtie_s101_stab", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_layerstab_read.py --base b5_mr33_siteT10_lw3 --arm b5_dr46_lawtie_s101 --need-ri36 .28 --guards --swap --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "dr46_lawtie_s101_stab_b2", "idea_id": "dr46-law-and-tie", "plan_row": "dr.46", "priority": "0_NOW", "order": 3.50521, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["dr46_lawtie_s101_stab"], "out": "data/kit/v3/q7/dr46_lawtie_s101_stab_b2", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_layerstab_read.py --base b5_mr33_siteT10_lw3_b2 --arm b5_dr46_lawtie_s101 --need-ri36 .28 --guards --swap --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "dr46_lawtie_s101_tlinks", "idea_id": "dr46-law-and-tie", "plan_row": "dr.46", "priority": "0_NOW", "order": 3.50522, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["dr46_lawtie_s101_bench"], "out": "data/kit/v3/q7/dr46_lawtie_s101_tlinks", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_tlink_read.py --names b5_mr33_siteT10_lw3 b5_dr25_stlaw_s101 b5_dr46_lawtie_s101 --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "dr46_lawtie_s101_tie", "idea_id": "dr46-law-and-tie", "plan_row": "dr.46", "priority": "0_NOW", "order": 3.5053, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["dr46_lawtie_s101_bench"], "out": "data/kit/v3/q7/dr46_lawtie_s101_tie", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_tie_pair_judge.py --base b5_mr33_siteT10_lw3 b5_mr33_siteT10_lw3_b2 --arm b5_dr46_lawtie_s101 --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "dr46_lawtie_s101_score_lw3", "idea_id": "dr46-law-and-tie", "plan_row": "dr.46", "priority": "0_NOW", "order": 3.5055, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["dr46_lawtie_s101_bench"], "out": "data/kit/v3/q7/dr46_lawtie_s101_score_lw3", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_screen_score.py --row dr.46 --base b5_mr33_siteT10_lw3 --arm b5_dr46_lawtie_s101 --target 'crps all, shear tail and roughness shown' --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "dr46_lawtie_s101_score_b2", "idea_id": "dr46-law-and-tie", "plan_row": "dr.46", "priority": "0_NOW", "order": 3.5056, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["dr46_lawtie_s101_score_lw3"], "out": "data/kit/v3/q7/dr46_lawtie_s101_score_b2", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_screen_score.py --row dr.46 --base b5_mr33_siteT10_lw3_b2 --arm b5_dr46_lawtie_s101 --target 'crps all, shear tail and roughness shown' --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
```

I ran `validate_queue.py` on these rows from a scratch file; its one complaint is that the config above does not exist yet. Disk: about 126 MB for the weights and the draw file, going by the dr.44 files. If futile after the `stab` row, the remaining rows cost only CPU.

## 3. What could make it wrong

- One net per arm. The seed spread of low Ri is known only from lw3 against b2 (34.5 / 34.5), which is a small sample.
- The swaps of distributions work layer by layer, so they break the vertical order of a profile. They are good for "which part matters", less so for the last unit.
- The pair was not trained. The law could weaken the tie loss, since both act on the same T steps, and then 23-24 is too low a guess. The pass line below leaves only about one unit of room.
- I found no guard in `train.py` that forbids the three keys together (1312-1323, 1584-1587, 2120-2122), but I did not run the combination. Run a short start before the full job.
- Low Ri counts use all 44 heights, also those interpolated between reported levels. This lowers the balloons' own count, so the true gap is somewhat smaller than the table shows.

## 4. Next experiment, with a pass rule written first

`dr46_lawtie_s101`, seed 101, raw, 2019-21, against lw3 and b2. All must hold:

1. Low Ri at 3-6 km at least 28 % down against both, range below 0. Origin: both parts were registered with 15 % each before either was seen, and .85 x .85 = .72. That is about 24.5, below both single parts (28.3 and 30.1).
2. Low Ri at 1-3 km not clearly higher in any belt, above all poleward of 60. At 6-12 km clearly lower.
3. Layers past the adiabat at 3-6 km at most 8.5 per 1,000 (line of 0xc0). Weak ratio at 3-6 km at most 1.10 (line of 0xda).
4. T step sd at 1-12 km between .98 and 1.05 of each reference. The lower side is the old line. The upper side is new and is where the balloons are (1 / .949). The tie judge prints the number but its own verdict still uses 2 % both ways, so read the number.
5. Shear rms within 2 %, column mean T within .05 K, peak shear CRPS and every Rule S cell not more than 1 % worse with a clear range.

Futility: if 1 or 2 fails on seed 101, stop. **A miss closes the law, the tie and both together in the base net.** If all hold: seed 202, then the three-seed rule of D-01.

Even a pass does not meet the goal-2 guard: 23-24 is still nearly 3 times the balloons, and the pair's ceiling is 15.2. What would reopen a larger step: a base trained from step 0 on a T target whose departure cannot pass the adiabat (`depart-log-stability`, screen 0x63 failed in its present form). I propose nothing there now.
