# Answer to task_036

answered 2026-12-25 19:26; check it before use

# Answer 036: closing rule for the station pull, and the frame of the balloon-pair readers

## 1. Answer
1. **Part 2: all seven readers are right as they stand.** The bench already moves each file to the station's height, so no reader needs a change and no recorded verdict flips. ftK can be judged with today's readers.
2. **Part 1: PASS on both nets.** iss.01, .02, .04 and .05 close as targets and stay guards.
3. **Correction:** section B of my answer 030 said the balloon-pair readers, `v3_tlink_read.py` among them, compare in the wrong frame. That was wrong: I read the reader, but not the bench that writes its input.

## 2. Evidence

### Part 2, by code
- `scripts/global/rebuild_bench.py:426` calls `ga.sample(..., elevation=float(r.elev), site_shift=a.site_shift)` for every bench, `--pt --raw` included. `--raw` turns off calibration and blend only. In `global_atmosphere.py`, `sample()` reads `site_shift=None` as the default "reindex" with dz = station elevation − grid orography.
- `scripts/global/rebuild_rh.py:64-69` goes through the same `cmd_model`, so the `rh_*` files are shifted too.

| Reader | Input | Frame |
|---|---|---|
| `v3_tlink_read`, `v3_tmatrix_read`, `v3_layerstab_read`, `v3_windtie_read`, `v3_p18_pair` | b5 files through `v3_screen_score.load` (`:266-269`) | right |
| `v3_turning_read` | same, u and v only | right, and immune: "reindex" leaves winds alone |
| `v3_trh_read` | `rh_*` files | right |

- Also right: `v3_beltguard_read.py:47` and `v3_splice_link_toy.py:30` (same loader).
- `v3_windtail_read.py` samples a net without the shift, but reads winds only, so it is immune. `v3_dircount_read.py` compares a net with its own target in one frame.
- Not in the right frame: scripts that use `obs − era` from the pair file (`v3_pick_target_screen.py:47`, `v3_every_row_target_screen.py:51`, `v3_logstab_screen.py:115`). That is iss.45, a training-target matter.

### Part 2, by numbers
2019-21 b5 cases: 1,538 launches, 44 stations, |dz| median 56 m, largest 691 m. "Undone" = the shift taken back out, which is what a wrong reader would see.

| Arm I (`mr33_ftI_noix_lr1_s100`) | as filed | undone |
|---|---|---|
| slope of station-mean T error, K/km, 1-3 / 3-5 / 5-8 / 8-12 km | −1.18 / −.38 / −.36 / −.13 | −5.85 / −6.34 / −7.14 / −5.79 |
| tropical T link 5-10 / 12.5-17 km (balloons −.592) | −.634 | −.639 |
| T matrix gap, <30 / 30-60 / >60 | .112 / .074 / .076 | .121 / .072 / .083 |
| low Ri per 1000 at 3-6 km (balloons 7.8) | 31.4 | 26.5 |
| p18, <30 | .910 [.82, .98] | **1.690 [1.00, 2.32]** |
| p18, 30-60 | .872 [.80, .98] | .903 [.83, 1.02] |
| p18, >60 | 1.069 [.92, 1.23] | 1.083 [.93, 1.24] |

The slope near zero as filed, and near −6 when undone, confirms the code reading. `mr16_s100` and `mr33_siteT10_lw3` behave the same way (3-12 km slopes: −.18 to −.19, and −.28 to +.29).

### Could a recorded verdict flip?
- **s1.145:** no. I's as-filed values are the recorded ones (p18 >60 1.0691; link at 30-60 −.683). H's near miss (p18 1.1034 against 1.10) is a true FAIL, not a frame effect.
- **dr.14:** no. Winds only.
- **dr.25:** no for the low-Ri count on nets. Its target screen uses `obs − era` (iss.45); I expect a tiny effect there but did not measure it.
- **Does it cancel between arm and base?** Mostly for polar p18: I minus `siteT10_lw3` is −.040 as filed and −.047 undone. It would not cancel against a fixed limit: tropical p18 ≤ 1.10 would have failed wrongly at 1.69.

### Part 1: the closing rule of answer 030, unchanged
Both `mr33_siteT10` nets, T moved with "reindex", 7,902 launches at 660 unlocked stations, 2019-21. Climatology and weights as in 030. Ranges are 95 % over stations.

| | km | `lw3` | `lw3_b2` | limit |
|---|---|---|---|---|
| T slope, K/km | 1-3 | +.16 [−.50, 1.00] | +.12 [−.54, .94] | within 1 |
| | 3-5 | +.66 [.00, 1.40] | +.77 [.12, 1.56] | within 1 |
| | 5-8 | +.79 [.17, 1.55] | +.82 [.24, 1.64] | within 1 |
| | 8-12 | +.57 [.10, 1.18] | +.62 [.12, 1.23] | within 1 |
| u pull, % CRPS | 3-5 | −.09 [−.27, .08] | −.12 [−.26, −.01] | not beyond −.5 |
| | 5-8 | +.01 [−.14, .14] | −.09 [−.21, .04] | |
| | 8-12 | −.01 [−.13, .09] | −.06 [−.19, .07] | |
| v pull | 3-5 | −.18 [−.33, .02] | +.02 [−.09, .13] | |
| | 5-8 | −.12 [−.32, .04] | −.01 [−.12, .11] | |
| | 8-12 | −.06 [−.16, .03] | −.02 [−.11, .05] | |
| T pull | 3-5 | −.22 [−.51, .03] | −.16 [−.45, .15] | |
| | 5-8 | −.19 [−.51, .10] | +.03 [−.21, .28] | |
| | 8-12 | −.29 [−.50, −.12] | −.21 [−.38, −.03] | |

`mr16_s100` in answer 030 also meets both limits with "reindex_all" (slopes +.09 to +.92; largest u, v, T pull at 3-12 km −.37).

### Outside the rule, worth knowing
- **1-3 km still has some station pull:** u −.50 / −.39, v −.64 / −.37, T −.81 / −.68, RH −1.70 / −1.61 (`lw3` / `lw3_b2`). The rule never covered this band. PASS does not say it is clean.
- **Humidity at 8-12 km has a large pull in both base nets: −8.1 % and −8.0 %,** against −.63 on `mr16_s100`. It is a belt error, not a station one. At 10-12 km `lw3` is +4.5 points too moist below 30 degrees and −5.0 too dry above 60; one global offset gives only −.2 %.
- **Arm I has mostly lost it:** RH CRPS at 10-12 km is 10.03 against 11.16 for `lw3`, with tropical bias −.5 and polar −1.4. It is −3.9 at 30-60, where `lw3` had +.9. So read RH on fine-tuned nets, not on the base. Balloon RH above 10 km is itself unreliable (`rebuild_rh.py` header).

## 3. What could make it wrong
- **The slope PASS rests on central values.** The upper ends reach 1.40-1.64 K/km at 3-8 km. The rule was written on the central value and I kept it so. All 3-12 km slopes are positive, so a small over-correction is likely.
- **T pull on `lw3` touches the limit** at one end of its range (−.51 at 3-5 and 5-8 km). The second net does not.
- **The two nets are base nets.** The PASS is not yet shown for ftI or ftK.
- **"Undone" interpolates a second time, which smooths T.** The fall in low Ri from 31.4 to 26.5 may be that smoothing. Do not read it as a frame effect.
- The b5 slope rests on 44 stations, only 7 with |dz| above 150 m.

## 4. Next experiment
**Repeat part 1 on the fine-tuned net that wins (ftI or ftK), before it is kept.** CPU, under two minutes for one net, same code.
- PASS: T slope within 1 K/km in all four bands, and u, v, T pull at 3-12 km not beyond −.5 %.
- FAIL: any cell beyond its limit, with the 95 % range also wholly beyond it. The fine-tune then brought a place error back and that cell reopens.
- Neither: a central value over the limit with a range that crosses it. Repeat on seed 200 before deciding.

**No change to any reader.** Do not add a shift flag to them: it would shift T twice.

## Not checked
- The ftK files themselves; I assume they come from the same `cmd_model` bench.
- p18 and links for arms C to H and J with the shift undone.
- The size of the iss.45 offset in the three target screens.
- No score on 2022-23, no locked station, nothing from 2024 on.
