# Answer to task_060

answered 2026-12-26 06:15; check it before use

# Answer 060: where the peak-load and rare-extreme losses sit

## 1. Answer
- **Peak loads:** the loss is all peak shear at 3-12 km (1.13 against the station climatology; q-alpha 1.00, wind pressure .97). It is in every belt, season and year, and it is a noise-structure fault: 4 random numbers shared by the whole column (`noise_t_head = 4`) make a member rough everywhere or quiet everywhere. Each single layer already ties (.96-1.01).
- **Rare extremes:** the loss is T above q90 **below 1 km** only (1.33); above 1 km it is a tie (1.00). It is place (warm centre at a few sites), not tail shape.
- None of the four queued runs should move either one. One new arm, `dr41_head32_s101`: config only, no code.

## 2. Evidence
Setup: `scripts/global/v3_goal2_table.py` functions, raw members, b5 2019-21, reference `b5_clim_le2018.npz`. "559 cases" = the table's own filter (at least 30 complete climatology members; 189 of them in 2021). "875" = all complete balloons. Brackets are 95 % station ranges.

**A. Peak shear 3-12 km (559 cases)**

| Net | mean of the peak, 1e-3/s | link between layers 4 apart | ratio, all | 2019-20 | 2021 |
|---|---|---|---|---|---|
| Balloons | 14.74 | .11 (875) | | | |
| Climatology | 14.53 | .21 | 1 | 1 | 1 |
| siteT10_lw3 | 11.70 | .50 | 1.264 [1.203, 1.326] | 1.261 | 1.269 |
| siteT10_lw3_b2 | 11.75 | .50 | 1.263 [1.205, 1.324] | 1.264 | 1.260 |
| ft_wd4z3_s100 | 12.23 | .45 | 1.176 [1.123, 1.232] | 1.180 | 1.168 |
| Arm I s100 | 12.62 | .45 | 1.129 [1.083, 1.179] | 1.132 | 1.123 |
| Arm I s200 | 12.65 | .45 | 1.124 [1.077, 1.174] | 1.127 | 1.118 |
| gapf s100 | 12.63 | .45 | 1.128 [1.083, 1.180] | 1.132 | 1.122 |

"Link" = correlation of layer shear size between layers four apart, over all columns.

- By belt, arm I s100: 0-25° 1.156, 25-40° 1.095, 60+° 1.184, all clear of 1. 40-60° is one station here, so no reading. By season (875, both seeds): 1.10 to 1.17, summer worst, all clear.
- By layer: ratio .96-1.01 in all 18 layers. Mean layer shear 6.24 against 6.06. Not one height is at fault.
- The peak sits too high: 60 % of member peaks are at 9-12 km, balloons 45 %.
- With independent layers arm I would give a peak of 17.3 and the balloons 16.4. So size is not missing; it is bunched in a few loud columns (spread of the column mean 3.12, balloons 1.84).
- **"Undecided" hid a clear loss.** Measure 3 averages three parts, and two of them do well.

**B. Cause: the shared head noise** (`tempest/generator/model.py:345-347`; 5,000 training rows of 2015-18, one draw each)

| Case | siteT10_lw3 link at 4 / 8 layers | arm I s100 |
|---|---|---|
| Training target, same rows | .19 / .14 | .19 / .14 |
| Net, raw | .52 / .49 | .46 / .43 |
| Student-t inputs made normal | .42 / .40 | .36 / .34 |
| Head noise off | mean shear falls 5.99 -> 2.23 | 6.08 -> 2.42 |

- The head noise makes about 60 % of all wind shear, from only 4 numbers.
- For one fixed place and time (150 rows, 64 draws) the sizes of those 4 numbers explain .59 (siteT10) and .67 (arm I) of the column-mean shear.
- So it is not in the balloon rows (link .19-.24 in every era since 1991) and not a mix of quiet and rough places.
- The Student-t tail is a smaller part of it (.52 -> .42). The count is the larger part.

Toy: K shared numbers on the balloons' own step covariance at 3-12 km, layer variance kept.

| K, Student-t | peak | link at 4 layers |
|---|---|---|
| 4 | 9.9 | .66 |
| 8 | 11.6 | .43 |
| 16 | 12.7 | .25 |
| 36 | 13.4 | .16 |
| balloons | 14.8 | .11 |

**C. T above q90 (559 cases, arm I s100)**

| Height | ratio | share of the net loss | bias, net / climatology, K |
|---|---|---|---|
| 0-100 m | 1.431 [1.192, 1.833] | 32 % | +.33 / -.39 |
| 100-300 m | 1.452 [1.191, 1.904] | 46 % | +.14 / -.34 |
| 300-1000 m | 1.183 [1.053, 1.362] | 23 % | +.18 / -.30 |
| 1-6 km | .99-1.02 | 2 % | |
| 6-9 km | 1.054 [.957, 1.172] | 14 % | -.03 / -.69 |
| 9-12 km | 1.006 [.943, 1.071] | 1 % | |
| 12-18 km | .97 | -19 % | |

- Below 1 km: 1.334 [1.150, 1.623]; 2019-20 1.246 [1.095, 1.475]; 2021 1.639 [1.244, 2.248]. At 1 km and above: .999 [.960, 1.040].
- Place, spread or tail (diagnostic swaps below 1 km, **not** a fix): climatology's centre 1.334 -> 1.051; its spread only -> 1.322; both -> 1.019. So about 85 % is the centre and almost nothing is tail shape.
- Few sites: 24 of 28 stations lose, but six carry 74 % of it (SPM00060018 27 %, SFM00068592 14 %, CIM00085586 10 %, BRM00083566 9 %, ASM00094610 8 %, KSM00047155 7 %). Warm bias there up to 3.1 K. SFM00068592 has only 6 cases.
- By belt below 300 m: 0-25° 1.33-1.42, 25-40° 1.54-1.60, 60+° 1.27-1.35. Day and night both lose.
- The climatology knows the station; the net sees only map inputs. This is the question of task_061, so I propose nothing for it here.

**D. Predictions, written before the results** (reference `clim_le2018`, 559 cases)

| Run | Peak shear (range I expect) | T>q90 below 1 km | Why |
|---|---|---|---|
| ft_wd4z3_s200 | 1.175 (1.155-1.195), **worse** than arm I | 1.33 (1.30-1.37) | seed 100 paired against arm I: 1.040 [1.034, 1.046] |
| gapf_ftI_s300 | 1.127 (1.11-1.145), no change | 1.33 (1.30-1.37) | paired 1.000 [.999, 1.001] |
| v4_ftK_s100 | 1.12 (1.09-1.15) | 1.33 (1.29-1.38) | its change is above 11 km; 2 of the 18 layers |
| dr25_stlaw_s101 | 1.26 (1.23-1.29) | 1.45 (1.40-1.50) | base net, law acts on T above 1 km only |

All four keep `noise_t_head = 4`. If one lands outside its range on the good side, my cause is incomplete.

ft_wd4z3 has a cost here that Main should weigh: a smaller wind draw makes peak shear 4.0 % worse, clear of 0. Same direction in ft_wd4_s100.

## 3. What could make it wrong
- The toy uses fixed patterns. The net's patterns change with its state, so real gains may be smaller.
- The arm also makes all 32 noise inputs Student-t, because the code requires head <= dims (`model.py:176`). That adds a second change, and part B says the t shape itself pushes the link up. A tie would not fully clear K.
- It nearly doubles each net (3.17 -> 5.74 M numbers), so a gain could be size.
- More even shear could raise low Ri at 3-6 km. Not tested; it is a guard below.
- Near ideas: `t3_lowrank8_invts` tied (REBUILD_LOCAL_EXPERIMENTS.md:3571), but it used 8 smooth patterns of 12 cosines over 18 km and peak shear was not judged. `local-t-scale` failed at sampling time; its ledger note says "Trained version only". No config ever used a head other than 4 (432 of 432).
- The reference has a median of 43 complete members; 316 of 875 cases drop out. 2019-20 and 2021 agree, so I do not think this drives it.
- Balloon shear includes measuring noise. That would raise the balloon peak a little; I did not size it.

## 4. Next experiment
**Rule, set before the run.** `dr41_head32_s101` against `mr33_siteT10_lw3`, b5 2019-21, raw. It passes if all hold:
1. Fair CRPS of peak shear 3-12 km: paired ratio at most .95 with the range below 1. Seed noise is 1.001 [.994, 1.008].
2. Mean peak at least 12.7 (now 11.7), and link at 4 layers at most .35 (now .50).
3. No Rule S cell more than 1 % worse with a clear range, also against `_b2`.
4. Low Ri 3-6 km not above the reference with a clear range.

Prediction: peak 13.0 (12.4-13.5), link .28, ratio to the climatology 1.26 -> 1.12.

- **Stop:** line 1 or 2 fails -> close the idea, no second seed.
- **Pass:** this arm is a test, not the shipping form. At 32 bits it would add about 41 MB to a 72.4 MB bundle (limit 75). I then write the Blueprint for a small form: many fixed patterns with a learned size per state, about .05 M numbers per net.
- **Line 2's link** is not printed by any script. I will read it from the bench file, read only.

`configs/rebuild/dr41_head32_s101.toml` (for Main to create):
```toml
# V3 dr.41 more-shared-head-noise: mr33_siteT10_lw3 with 32 head noise numbers instead of 4; seed 101.
# Train with --min-year 1991 --max-year 2018; scored raw on 2019-21 (rule S).
base = "configs/rebuild/i5e_base.toml"
depart_bank = "data/train/depart_bank_le2018_siteT10.npz"
layer_weight = 0.3
noise_t_dims = 32
noise_t_head = 32
seed = 101
```

Job rows (checked with `validate_queue.check`: the only complaint is that the toml does not exist yet). Under .3 GB of disk. Place it after `dr25_stlaw_s101`:
```json
{"id": "dr41_head32_s101_train", "idea_id": "more-shared-head-noise", "plan_row": "dr.41", "priority": "0_NOW", "order": 3.43, "lane": "gpu", "threads": 6, "ram_gb": 10, "max_hours": 2, "depends_on": [], "out": "data/kit/v3/q7/dr41_head32_s101_train", "cmd": ".venv/Scripts/python -W ignore -u -m tempest.generator.train --data data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25_tle2018.npz --out models/rebuild/dr41_head32_s101.pt --min-year 1991 --max-year 2018 --config configs/rebuild/dr41_head32_s101.toml", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "models/rebuild/dr41_head32_s101.pt"}
{"id": "dr41_head32_s101_bench", "idea_id": "more-shared-head-noise", "plan_row": "dr.41", "priority": "0_NOW", "order": 3.431, "lane": "gpu", "threads": 6, "ram_gb": 8, "max_hours": 0.5, "depends_on": ["dr41_head32_s101_train"], "out": "data/kit/v3/q7/dr41_head32_s101_bench", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/rebuild_bench.py model --tag b5 --pt models/rebuild/dr41_head32_s101.pt --raw --ix-fill0 --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --model-out b5_dr41_head32_s101", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "data/kit/rebuild/b5_dr41_head32_s101.npz"}
{"id": "dr41_head32_s101_score", "idea_id": "more-shared-head-noise", "plan_row": "dr.41", "priority": "0_NOW", "order": 3.432, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["dr41_head32_s101_bench"], "out": "data/kit/v3/q7/dr41_head32_s101_score", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_screen_score.py --row dr.41 --base b5_mr33_siteT10_lw3 --arm b5_dr41_head32_s101 --target 'crps all, shear tail and roughness shown' --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "dr41_head32_s101_stab", "idea_id": "more-shared-head-noise", "plan_row": "dr.41", "priority": "0_NOW", "order": 3.433, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["dr41_head32_s101_bench"], "out": "data/kit/v3/q7/dr41_head32_s101_stab", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_layerstab_read.py --base b5_mr33_siteT10_lw3 --arm b5_dr41_head32_s101 --guards --swap --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "dr41_head32_s101_tlinks", "idea_id": "more-shared-head-noise", "plan_row": "dr.41", "priority": "0_NOW", "order": 3.434, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["dr41_head32_s101_bench"], "out": "data/kit/v3/q7/dr41_head32_s101_tlinks", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_tlink_read.py --names b5_mr33_siteT10_lw3 b5_dr41_head32_s101 --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "dr41_head32_s101_score_b2", "idea_id": "more-shared-head-noise", "plan_row": "dr.41", "priority": "0_NOW", "order": 3.435, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["dr41_head32_s101_bench"], "out": "data/kit/v3/q7/dr41_head32_s101_score_b2", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_screen_score.py --row dr.41 --base b5_mr33_siteT10_lw3_b2 --arm b5_dr41_head32_s101 --target 'crps all, shear tail and roughness shown' --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "dr41_head32_s101_goal2", "idea_id": "more-shared-head-noise", "plan_row": "dr.41", "priority": "0_NOW", "order": 3.436, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["dr41_head32_s101_bench"], "out": "data/kit/v3/q7/dr41_head32_s101_goal2", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_goal2_table.py --arm mr33_siteT10_lw3 dr41_head32_s101 --ref clim_le2018 --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
```

**Dropped:** `gapf_ap_s100` from answer 059. Its gate was `mr44_swap_aw10`, which failed its stop rule. Do not add those rows.

**Link to task_062:** the same 4 numbers drive wind and T together, so they are also the first suspect there.

Not checked: other years than 2019-21, RH, gusts, the pooled four-seed net, training time with 32 head numbers, and whether the 6-9 km T line (1.054, undecided) is real.
