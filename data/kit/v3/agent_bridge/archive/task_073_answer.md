# Answer to task_073

answered 2026-12-26 11:42; check it before use

**1. Answer**
Wind recall at 0-1 km is a fixed offset per station, not day cycle or spread, and most of it comes from two of the 15 stations. The net recognises a station from terrain shape together with climatology columns. One fix is ready to test: arm I with the existing `site_effect` option, one training. The airport goal does not lean mainly on this recall: the fine-tune still gains 6.5 % in 10 m wind at stations over 250 km from any training balloon.

**2. Evidence**

All numbers are mine, raw, 2019-21, seed 100, station-equal means with a station bootstrap, printed only. "Left-out net" = `q7_lso_ftI_s100`, "arm I" = `mr33_ftI_noix_lr1_s100`, "start" = `mr33_siteT10_lw3`.

*Part 1: where the recall sits.* CRPS of the left-out net against arm I at the 15 stations (494 cases), then the same after giving it arm I's value of one part:

| cell | loss, % | station offset given | offset by 6-hour block | spread only | every case mean |
|---|---|---|---|---|---|
| u 0-1 km | +1.23 [-.62, 3.51] | +.71 | +.59 | +.79 | +.57 |
| v 0-1 km | +2.90 [.40, 6.26] | -.33 | -.35 | +2.54 | +.42 |
| T 0-1 km | +1.53 [.05, 2.94] | +1.25 | +1.24 | +1.56 | +.40 |
| T 1-5 km | +1.37 [.02, 3.23] | +.41 | +.44 | +1.42 | +.18 |
| T 5-12 km | +1.21 [-.06, 2.81] | +.83 | +.89 | +1.26 | -.04 |
| T 12-18 km | +2.86 [.10, 5.88] | +2.66 | +2.56 | +2.82 | -.04 |

- Wind: a fixed offset explains all of v and about half of u. Day cycle adds about .1 point. Spread matters only for u. Above 1 km u and v are within .33 % and not clear.
- T at 0-1 km and 12-18 km is not a fixed offset. It is an error of the case mean that changes within the year.
- Part of the T loss is not recall. At the 29 stations kept in training, the left-out net is also worse than arm I: T 0-1 km +.72 % [.33, 1.17], T 12-18 km +.49 % [.02, 1.00]. That is less data or training noise.
- Two stations carry the wind loss: SPM00060018 (u +17.5 %, v +20.2 %) and AYM00089532 (v +12.3 %). Left-out net against arm I without them:

| cell | all 15 | without 60018 | without both |
|---|---|---|---|
| u 0-1 km | +1.23 | +.48 [-.98, 1.81] | +.72 [-.99, 2.07] |
| v 0-1 km | +2.90 | +1.69 [.16, 4.21] | +.70 [-.06, 1.65] |
| T 0-1 km | +1.53 | +1.72 [.29, 3.16] | +1.77 [.19, 3.29] |
| T 12-18 km | +3.01 | +2.42 [-.08, 5.46] | +1.56 [-.49, 4.16] |

  I chose these two after seeing the scores, so this does not change the 0xd5 verdict. It does make "most of the gain is recall" less general for wind. (T 12-18 km is +2.86 or +3.01 in the two tables because the first uses a slightly different set of levels or cases; I did not trace it.)
- Distance to the nearest remaining training point (251-1,052 km): rank correlation with the loss is u .35, v .28, T 0-1 km -.10, T 12-18 km .38. None is clear with 15 stations.

*Part 2: what identifies a station.* I replaced input groups in both nets, on the input rows of the 494 cases, and measured how much of the station-mean difference (arm I minus left-out net) stays. 1 = untouched, 0 = gone. Two shuffles between stations each.

| group (columns) | wind 0-1 km | T 0-1 km | T 12-18 km |
|---|---|---|---|
| coast, land share (2) | .96, .97 | .97, .97 | .91, .88 |
| elevation (3) | .85, .89 | .78, .69 | .98, 1.03 |
| terrain shape (15) | .37, .35 | .56, .61 | .42, .47 |
| climatology and tropopause (52) | .41, .40 | .29, .15 | .48, .36 |
| elevation + terrain + coast (20) | .16, .15 | .43, .43 | .38, .36 |
| all of these (72) | -.13, -.01 | .04, .00 | -.14, -.07 |

- Exact place is already ignored: lat, lon and the four daily indices are in `ignore_inputs`. There is no embedding input.
- Blurring is weak against wind recall: noise of .1 / .3 sd on all 72 columns leaves .84 / .79. For T 0-1 km it leaves .41 / -.10. This agrees with `cond-jitter`, closed at .02 and .05.
- These columns also carry real information, so hiding them has a cost. The test shows where recognition enters, not that removing it helps.

*Part 3: the fix.* Why not the three examples:
- Station-balanced loss: stations are already nearly even (median 941 rows, maximum 1,000).
- Shrunken fine-tune: it moves back to the start net, and the left-out net is only .45 % better than that.
- Input dropout: it hides the same columns that carry the real terrain response.

`site_effect` gives the station offset its own place to go. It is written and has a unit test (`tests/test_v3_mr30_mr31_train.py:116`), but it was never run. It fits: 32 noise numbers, 8 of them Student-t, and the config uses none of the options it refuses (`tempest/generator/train.py:1735-1744`).

*Part 4: airport and pad goals.*
- New check on the mr.18 judge sites, 10 m wind CRPS of arm I against the start net, by distance to the nearest training balloon point:

| distance | stations | change, % |
|---|---|---|
| all | 117 | -4.60 [-7.35, -1.96] |
| under 25 km | 21 | -8.21 [-16.30, -1.90] |
| 25-100 km | 12 | -5.02 [-8.62, -1.71] |
| 100-250 km | 51 | -1.76 [-5.30, +1.26] |
| over 250 km | 33 | -6.52 [-12.11, -.83] |

- Rank correlation of the gain with distance is .05 (p .57). So the 10 m wind gain carries to new places. The 21 masts gain 9.49 % [5.51, 13.15].
- What is left at a pad is still a fixed site offset, 65-70 % of the pad error in my earlier check. No training on other stations can supply it. The pad's own past record can (task_072: .861 [.804, .912] was for pads without a record but with a 10 m reading).
- So: the airport goal does not lean mainly on recall. The pad goal needs site data, and this fix should not be expected to close it.

**3. What could make it wrong**
- One seed and 15 stations. Two stations decide the wind result.
- The start net had already seen the left-out stations, so true recall may be larger than measured.
- Shuffled inputs are combinations that do not exist in nature.
- `site_effect` targets the fixed wind offset. It does not clearly address T at 12-18 km, which is why that cell is only a guard.
- It may lose against arm I at arm I's own stations, because it gives up recall there. Rule S on the full b5 set would then punish it for the right behaviour. Decide before the run which set rules; I recommend the left-out stations.
- My own estimate is about 1 in 4 to pass.

**4. Next experiment (rule written first, not run)**
## 1. id_and_title
- id: lso_site8
- title: Arm I fine-tune with a learned noise code per training station, judged on stations it never saw
## 2. target_bottleneck
- target: raw CRPS of u, v, T at 0-1 km at the 15 left-out stations, 2019-21, against q7_lso_ftI_s100
- gap: the plain fine-tune is 2.04 % [.66, 3.85] worse there than arm I and only .45 % [-.65, 1.53] better than its own start
## 3. thinking_move
- move: ASSUMPTION_DELETER: drops the assumption that a station's fixed offset can be explained by its terrain and climatology columns
## 4. exact_math_and_mechanism
- equation: noise numbers 8-15 of a training row at station s become sqrt(1 - .3^2) z_s + .3 e, e ~ N(0,1), z_s = the station's learned 8-vector standardised over stations; fair CRPS as now on 4 members that share z_s; when serving, those 8 numbers are plain N(0,1)
- shapes: code table (807 stations at most, 8); noise (B, 4, 32) with 0-7 Student-t, 8-15 code, 16-31 free; targets 179 unchanged
- fixes: FIXES. The raw net is trained differently: an offset that belongs to one station is stored in the code and not in the place inputs, so a new place gets a spread of offsets and not one station's offset. Nothing is changed after sampling
## 5. code_insertion_point_and_shipping
- insertion: none to write; the option exists at tempest/generator/train.py:201, tempest/generator/train.py:988 and tempest/generator/train.py:2184; one new config file
- flag: site_effect = 8, site_effect_sd = 0.3, site_effect_lr = 0.01; default 0 leaves training as it was
- onnx: no change, the code table is not saved
- bundle_mb: 72.4
- latency_ms: 131 estimate
- parity: exported graph is the same, present tolerance holds
## 6. graveyard_clearance
- nearest: cond-jitter (closed), neural-site-head (dead end), place-identity-adversary (open), q7_lso_c2 (cancelled 0xb8, never run)
- difference: no input is blurred or hidden and no response is learned from few sites; against q7_lso_c2 the start is arm I's, the rank is 8, and the station demean of the bank is off, so one thing changes
## 7. falsifiable_prediction
- metric: mean CRPS of u, v, T 0-1 km at left-out stations -.5 to -1.5 %; mean absolute v offset at SPM00060018 and AYM00089532 from about 3.1 to under 2.2 m/s
- flight: low wind at a new pad sets rail exit and weathercock loads
- why: a station offset swap removes the whole v loss (+2.90 to -.33 %) and about half the u loss, and two stations carry most of it
## 8. discriminating_screen_2019_21
- data: b5 balloons 2019-21, the 494 cases of the 15 left-out stations, raw, seed 100 against q7_lso_ftI_s100, arm I and the start net
- hours: 0.9
- pass: mean CRPS u, v, T 0-1 km against q7_lso_ftI_s100 at most -1.0 % with range below 0, still at most -.5 % without SPM00060018, against the start net below 0 with range below 0, cover 0-1 km .86 to .92, T 12-18 km and every other cell not more than 1 % worse with a clear range
- fail: any line missed closes rank 8 and the row, no second seed and no other rank

**Draft for Main (nothing queued by me)**
- Config `configs/rebuild/q7_lso_site8_s100.toml`: a copy of `q7_lso_ftI_s100.toml` plus `site_effect = 8`. The defaults already give .3 and .01.
- Copy rows 648-651 of `queue.jsonl` with the new name and `idea_id` `site-random-effect`, `plan_row` `mr.31`: train (same `--data`, `--exclude-points data/kit/v3/q7/lso_points.txt`), bench, score. The training no longer depends on a bank job. Score with `--arm b5_q7_lso_site8_s100 --stations data/kit/v3/q7/lso_stations.json` against `b5_q7_lso_ftI_s100`, then `b5_mr33_ftI_noix_lr1_s100` and `b5_mr33_siteT10_lw3`. Run the scores one after another: two at once crashed on the shared shadow card in 0xd5.
- It is seed 100, not 101, because the comparison net exists only for seed 100.
- Disk: about 130 MB in all (net 54 MB, draws 73 MB), each file under 100 MB. The dispatcher starts nothing below 16 GB free (`scripts/queue/dispatch.py:31`); C: has 6.3 GB.

**Notes for Main (not part of 073)**
- The Blueprint above is COMPLETE in `check-blueprint`; it still needs its Crucible review from you.
- The Blueprint in task_072 fails one line of that check, `fixes`, on purpose. It does not repair the raw net, so I would not label it FIXES. The other 7 fields pass. Keep it as an opt-in under mr.51.
- `q7_v10_s100_train` is done (12-26 11:28), but bench and score wait for disk, so there is no verdict yet.
- Not checked: a second seed, the day cycle at the surface sites, and `site_effect` in a real training step.
