# Answer to task_052

answered 2026-12-26 03:22; check it before use

## 1. Answer
**Neither run now.** The tropical wind gain is real (paired -.058 m/s [-.087, -.029]) and already repeated, so a second base seed decides nothing. A fine-tune would keep about 60 % of it, but should miss the same strong-wind line that arm J missed, because the stack does not move that line.
Mast gains: seed noise. The stack's targets are identical to the old ones below 10.5 km.
A fine-tune (`ftJ_stack_s100`, ready below) is worth one run only if both `v4_ftK_s100` and `dr25_pick8` fail.

## 2. Evidence
All raw, 2019-21, station bootstrap (1,000 draws), same launches and same random numbers for both nets, functions of `scripts/global/v3_windtail_read.py`. Nothing was saved.

**2a. The missing range.** Mean excess above the station's q90, m/s, first net minus second. Complete launches: 2,500 at 163 stations within 30 deg, 1,250 at 56 stations poleward of 60 deg.

| Pair | <30 deg, 12-15 km | <30 deg, 15-18 km | >60 deg, 15-18 km |
|---|---|---|---|
| `stack_base` - `mr33_lx6_lw3` | +.039 [.004, .075] | **-.058 [-.087, -.029]** | +.030 [-.039, .100] |
| `stack_base` - `mr33_lx6_lw3_b2` | +.040 [.007, .075] | **-.085 [-.117, -.054]** | -.032 [-.095, .027] |
| `_b2` - `mr33_lx6_lw3` (seed noise) | -.001 [-.041, .039] | +.027 [-.009, .063] | +.063 [-.009, .135] |
| `rtf12_base` - `mr16_base` (same part, other base) | -.049 [-.086, -.009] | **-.124 [-.162, -.091]** | not read |

- The part has now cut the tropical excess in two separately trained nets. That is the repeat a second seed would buy.
- It is a partial cure: `stack_base` still has +.155 [.093, .211] over the balloons at 15-18 km.
- Small cost at 12-15 km within 30 deg: +.04, clear against both seeds. The level there stays level with the balloons (+.057 [-.030, .143]).
- Wind step ratio 13.5-18 km, `stack_base` - `mr33_lx6_lw3`: +.054 [.046, .064] within 30 deg, +.035 [.022, .048] at 30-60 deg. Balloons are 1; the net goes .893 -> .947 and .765 -> .801.

**2b. What a fine-tune would keep.** In arms I and J the u, v targets from 11 km up are samples of the frozen start net (`train.py:229`, `ft_anchor_zmin` = 11000, `ft_anchor_vars` = u, v). So the start net's upper wind should come through. Checked on finished nets: station by station, the difference between the two start nets (`lx6` - `siteT10`) reappears in the fine-tunes (J - I) with slope .64 (r .70) at 15-18 km and .51 (r .72) at 12-15 km.

**2c. Why it would still miss.** Arm J failed on one line: strong-wind CRPS at 12-18 km, +1.55 % [.08, 3.05] on seed 100 and +1.45 % on seed 200 (0x75, 0x77), limit 1 %. On that line `stack_base` against `mr33_lx6_lw3` is **-.00 % [-1.22, +1.06]** on b5 (`stack_base_score.log`) and -.67 % [-1.58, +.24] on the pair stations (`stack_base_windtail.log`). At 64 % carry-over that is 0 to -.4 points, so about +1.1 to +1.5 % is expected. The stack shifts the mean excess but does not clearly improve the score.

**2d. Expected change per goal measure**

| Measure | Second base seed | Fine-tune on the stack, against arm J |
|---|---|---|
| Tropical excess 15-18 km | repeats -.06 to -.12 | -.04 m/s |
| Wind step ratio 13.5-18 km, <30 deg | repeats +.05 | about +.03 |
| Strong-wind CRPS 12-18 km (the failed line) | 0 | 0 to -.4 points |
| CRPS cells | within +-1 % (seed noise) | within +-.5 %; the fine-tune's own gain (u 0-1 km -4.1 %, T 0-1 km -2.2 % over its start net) is already held by arms I and J |
| v-T tie 0-1 km | 0 | 0 (arm J already has +.28) |
| Turbulent layers 3-6 km | 0 | 0 (`stack_base` left them unchanged) |
| Landing distance | 0 | about +10 m at 10 km, the wrong way |

The last four entries of the right column are inferences from `stack_base` and arm J, not measurements.

**2e. Mast gains.**
- `depart_bank_le2018_siteT10_rw12f.npz` and the old bank are the same at every height below 10.5 km (3,000 rows, largest difference over all four variables). They differ only from 10.5 to 18 km; which variables differ there was not split out.
- The other two changed lines of the config act on wind too: the conditional table is fitted from 11-13 km up, and the wind factor now stops at 10 km instead of 16 km.
- So no part of the stack changes a mast-level target. The second seed of the unchanged recipe shows larger mast gains than the stack does: open mast wind 10 m -2.86 % against -1.72 %, and the stack is +1.17 % *worse* than that seed (`proactive_052`).
- Coast mast T: at 30 m -2.00 % against seed 1 and -.68 % against seed 2; at 100 m -2.26 % and -1.28 %. Clear against both, but with no cause in the targets. Read it as noise until a net with the same recipe repeats it.

## 3. What could make it wrong
- The carry-over slope comes from one pair of start nets whose own difference is small (-.034 [-.068, -.000]), and shared launches and noise can lift or damp it.
- The strong-wind line is wide (+-1.1 points). A fine-tune could land under 1 % by luck; I put that at about one in three.
- An indirect route from upper wind targets to mast level through shared weights cannot be ruled out. It would have to be larger than the seed noise to matter, and it is not.
- Not checked: DEV, fine-tunes of `rtf12_base`, the 30-60 deg excess for `rtf12_base`.
- This agrees with `proactive_052`, but the reason for not fine-tuning is now a measured one.

## 4. Next experiment, held back
**Trigger:** `v4_ftK_s100` FAIL and `dr25_pick8` FAIL.
- If ftK passes, every height learns from the balloon rows, the start net's upper wind is no longer a target, and this arm loses its purpose.
- If `dr25_pick8` passes, first train one base with both changes and fine-tune that one.

**Config** `configs/rebuild/ftJ_stack_s100.toml` (arm J with one change, `init`). The old bank stays on purpose: it is the same below 10.5 km, and from 11 km up the wind targets come from the start net.
```toml
# V3 ftJ_stack_s100 (sprint plan row dr.14, idea depart-cond): mr33_ftJ_lx6_s100 started from stack_base. One change: init.
# Why: arm J missed only the strong-wind line at 12-18 km; its wind targets there are samples of the start net.
# Train with --min-year 1991 --max-year 2018; scored raw on 2019-21 (rule S).
base = "configs/rebuild/gxs_lr4nf4k_s100.toml"
seed = 100
init = "models/rebuild/stack_base.pt"
depart_bank = "data/train/depart_bank_le2018_siteT10.npz"
ft_anchor_vars = ["u", "v"]
layer_weight = 0.3
layer_cross_weight = 0.6
ignore_inputs = ["lat", "lon", "ixnao", "ixpna", "ixrmm1", "ixrmm2"]
lr = 1e-4
```

**Job rows.** `validate_queue.check` on the live queue plus these nine gives one issue only: the config file does not exist yet. `stack_base.pt` and `mr33_lx6_lw3.pt` have the same inputs and weight shapes.
```json
{"id": "ftJ_stack_s100_train", "idea_id": "depart-cond", "plan_row": "dr.14", "priority": "0_NOW", "order": 3.3, "lane": "gpu", "threads": 6, "ram_gb": 10.0, "max_hours": 2.0, "depends_on": [], "out": "data/kit/v3/q7/ftJ_stack_s100_train", "cmd": ".venv/Scripts/python -W ignore -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle2018.npz --out models/rebuild/ftJ_stack_s100.pt --min-year 1991 --max-year 2018 --config configs/rebuild/ftJ_stack_s100.toml", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "models/rebuild/ftJ_stack_s100.pt"}
{"id": "ftJ_stack_s100_bench", "idea_id": "depart-cond", "plan_row": "dr.14", "priority": "0_NOW", "order": 3.31, "lane": "gpu", "threads": 6, "ram_gb": 8.0, "max_hours": 0.5, "depends_on": ["ftJ_stack_s100_train"], "out": "data/kit/v3/q7/ftJ_stack_s100_bench", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/rebuild_bench.py model --tag b5 --pt models/rebuild/ftJ_stack_s100.pt --raw --ix-fill0 --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --model-out b5_ftJ_stack_s100", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "data/kit/rebuild/b5_ftJ_stack_s100.npz"}
{"id": "ftJ_stack_s100_score", "idea_id": "depart-cond", "plan_row": "dr.14", "priority": "0_NOW", "order": 3.32, "lane": "cpu_light", "threads": 4, "ram_gb": 4.0, "max_hours": 0.5, "depends_on": ["ftJ_stack_s100_bench"], "out": "data/kit/v3/q7/ftJ_stack_s100_score", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_screen_score.py --row dr.14 --base b5_mr16_s100 --arm b5_ftJ_stack_s100 --target 'tropical T link -.15' --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "ftJ_stack_s100_tie", "idea_id": "depart-cond", "plan_row": "dr.14", "priority": "0_NOW", "order": 3.33, "lane": "cpu_light", "threads": 4, "ram_gb": 6.0, "max_hours": 0.5, "depends_on": ["ftJ_stack_s100_bench"], "out": "data/kit/v3/q7/ftJ_stack_s100_tie", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_windtie_read.py --names b5_mr33_ftJ_lx6_s100 b5_stack_base b5_ftJ_stack_s100 --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "ftJ_stack_s100_tlinks", "idea_id": "depart-cond", "plan_row": "dr.14", "priority": "0_NOW", "order": 3.34, "lane": "cpu_light", "threads": 4, "ram_gb": 6.0, "max_hours": 0.5, "depends_on": ["ftJ_stack_s100_bench"], "out": "data/kit/v3/q7/ftJ_stack_s100_tlinks", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_tlink_read.py --names b5_stack_base b5_mr16_s100 b5_mr33_ftJ_lx6_s100 b5_ftJ_stack_s100 --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "ftJ_stack_s100_tmatrix", "idea_id": "depart-cond", "plan_row": "dr.14", "priority": "0_NOW", "order": 3.35, "lane": "cpu_light", "threads": 4, "ram_gb": 6.0, "max_hours": 0.5, "depends_on": ["ftJ_stack_s100_bench"], "out": "data/kit/v3/q7/ftJ_stack_s100_tmatrix", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_tmatrix_read.py --names b5_stack_base b5_mr16_s100 b5_mr33_ftJ_lx6_s100 b5_ftJ_stack_s100 --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "ftJ_stack_s100_p18", "idea_id": "depart-cond", "plan_row": "dr.14", "priority": "0_NOW", "order": 3.36, "lane": "cpu_light", "threads": 4, "ram_gb": 6.0, "max_hours": 0.5, "depends_on": ["ftJ_stack_s100_bench"], "out": "data/kit/v3/q7/ftJ_stack_s100_p18", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_p18_pair.py --names b5_stack_base b5_mr33_ftJ_lx6_s100 b5_ftJ_stack_s100 --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1", "PYTHONPATH": "."}}
{"id": "ftJ_stack_s100_stab", "idea_id": "depart-cond", "plan_row": "dr.14", "priority": "0_NOW", "order": 3.37, "lane": "cpu_light", "threads": 4, "ram_gb": 4.0, "max_hours": 0.5, "depends_on": ["ftJ_stack_s100_bench"], "out": "data/kit/v3/q7/ftJ_stack_s100_stab", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_layerstab_read.py --base b5_mr16_s100 --arm b5_ftJ_stack_s100 --guards --swap --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "ftJ_stack_s100_windtail", "idea_id": "depart-cond", "plan_row": "dr.14", "priority": "0_NOW", "order": 3.39, "lane": "cpu_light", "threads": 4, "ram_gb": 6, "max_hours": 1, "depends_on": ["ftJ_stack_s100_train"], "out": "data/kit/v3/q7/ftJ_stack_s100_windtail", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_windtail_read.py --nets models/rebuild/mr33_ftJ_lx6_s100.pt models/rebuild/ftJ_stack_s100.pt --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
```

**Rule, written now (seed 100, raw, 2019-21). PASS needs all five:**
1. Strong wind (above q90) CRPS at 12-18 km against `mr16_s100` at most +1.0 %. Arm J: +1.55 %.
2. No other cell over 1 % worse with a clear range.
3. Tropical excess 15-18 km at least .03 m/s below `mr33_ftJ_lx6_s100`, paired range clear of 0. The windtail reader prints each net alone, so claude3 reads the paired range as in 2a when the net is there.
4. v-T tie at 0-1 km at least +.25 in both hemispheres.
5. The arm J structure limits: tropical T link moved by -.15 or more with a clear range, worst single link at most +.10, polar p18 at most 1.10, stability guards met.

PASS: seed 200 under the same rule. Line 1 missed: close fine-tunes on `stack_base`, with no second seed. Forecast: line 1 missed at +1.3 % (+1.0 to +1.6), line 3 met at -.04, lines 4 and 5 met.
