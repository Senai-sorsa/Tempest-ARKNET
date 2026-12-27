# Answer to task_009

answered 2026-12-25 01:00; check it before use

# 1. Answer

- **The double shift is real for T and humidity, not for wind.** `frame_departure.py` is right apart from one small fault. Keep wind targets in the station frame.
- **Arm B fails your rule as written:** low Ri 3-6 km -25.3 %, but the `shear v 3-6 km` guard is missed. C and D cannot prove the splice claim without one more control.
- **The net has no N2-S2 pairing at all.** Swapping shear between matched cases doubles low Ri in balloons and moves the nets by -9 to +4 %. Part 4 has one training term for it.

My forecast in proposal 014 was wrong on T: I said about a tie, the result was +4.7 to +4.8 % worse. I missed the height frame. The low-Ri forecast (-13 to -15 %) held.

# 2. Evidence

All fits use rows through 2018; all net checks use 2019-21, `b5` cases, no holdouts. dz = station elevation minus grid orography. Ranges are 95 %.

## 1a. Code
- `site_shift.py` default `reindex` moves T and dew point to the station and leaves u, v alone. So a station-frame T target is shifted twice.
- `frame_departure.py`: the sign is right (value at grid height g = balloon at g - dz). Levels under the station become missing and `blend` holds the lowest departure, as intended.
- Small fault: the `.001 K` test takes the 2 km fade zone above the balloon top as balloon data. 37.5 % of rows top out below 18 km. Error there: rms .50 to .64 K in the first 2 km above the top, .12 to .15 K in the next 2 km, bias at most .03 K. Not worth a rebuild now. Next time read `obs` from `balloon_pairs.npz` instead.
- The test calls real data "no departure" at only .06 % of levels, which is harmless.

## 1b. The slope of -.8 K/km
I could not reproduce it. Station-mean T departure against (orography - station), K/km:

| Layer | Before repair | After repair |
|---|---|---|
| 0-1 km | +5.86 [5.34, 6.46] | +.95 [.47, 1.58] |
| 1-5 km | +5.76 [5.43, 6.05] | +.01 [-.10, .12] |
| 5-12 km | +5.45 [5.03, 5.86] | -.05 [-.17, .10] |
| 12-18 km | +1.47 [1.02, 1.84] | -.04 [-.26, .17] |

Your three stations are repaired in the fit rows. Mean departure at 1 / 3 / 5 / 9 km, K:

| Point | Station | Rows | Station / grid height, m | Before | After |
|---|---|---|---|---|---|
| 15.00, -92.25 | MXM00076903 | 118 | 114 / 604 | 3.1 / 2.8 / 2.8 / 3.9 | .2 / .2 / .2 / .2 |
| 31.50, 77.00 | INM00042079 | 39 | 874 / 1423 | 3.5 / 3.5 / 3.3 / 3.3 | -.2 / .0 / .1 / .1 |
| 29.75, 91.25 | CHM00055591 | 46 | 3652 / 4233 | 6.3 / 5.9 / 3.3 / 2.4 | 2.0 / .9 / -.1 / .2 |

- For the first two, elevation and grid point look right. The third has two elevations in its file (3520 to 3767 m), and `st_elev` uses one median, so its low levels keep an error.
- An offset of -3 to -4 K is what a second subtraction of the same shift would give at the first two. That is a guess. Check whether your check shifted the repaired file again, or used rows after 2018.

**Wrong station found.** `MLM00048811` (Dien Bien) has longitude .01 in the file; the real one is near 103 E. It is paired with ERA5 over the Sahara.
- It has 272 of 589,469 fine-tune rows, in every target including the reference. T departures: -6.3 / -1.9 / +4.0 / -3.3 K at .1 / 3 / 8 / 15 km.
- It also has 36 cases in `b5n_cases.csv`, so the new-station bench of mr.36 scores a wrong place. It is not in `b5`.
- `UVM00043243` and `XXM00084629` have the same fault but no fine-tune rows and no `b5n` cases.

## 1c. Wind and humidity
- u does carry the frame, as real vertical shear should: station-mean u departure against (orography - station) is -1.90 [-2.39, -1.38] m/s per km at 1-3 km and -2.01 [-2.51, -1.52] at 3-6 km. v above 1 km: no clear slope.
- Shear: 0-1 km -4.12 [-6.24, -2.27] m/s/km per km (r2 .03), 1-3 km -.18 [-.78, .41], 3-6 km -.68 [-1.13, -.29].
- **Station frame is right for wind**, because serving never moves wind. A grid-frame wind target (AUD-E2) is then read as if it were station-frame, which can explain that FAIL.
- The net shows no such fault: speed bias (`b5_mr16_s100`) against dz is -.69 [-1.88, 1.66] m/s per km at 1-3 km.
- Moving wind at serving too does not help. At |dz| >= 100 m (17 stations) CRPS at 0-1 km changes by +2.36 % [.78, 4.03] for v and +1.69 % [-.02, 4.00] for u.

## 1d. RH dew-point target
It does not matter. With T off by 4.5 K the implied RH moves by .6 to 1.6 points.

## 1e. Random-T bank
Departures are in station heights (`v3_mr16_tables.py`, `bank_rows`). Spread of T departure, K:

| Bank | 1 km | 3 km | 5 km | 9 km |
|---|---|---|---|---|
| Full, station frame | 1.43 | 1.24 | 1.31 | 1.44 |
| Full, grid frame | 1.17 | 1.02 | 1.02 | 1.20 |
| Site-cleaned, station frame | 1.20 | .97 | 1.00 | 1.21 |
| Site-cleaned, grid frame | 1.13 | 1.00 | 1.00 | 1.15 |

- In the full bank 40 % of the 5 km variance is frame error. It reaches flat sites too, because rows are drawn by zone, and it is then scaled by 1.7.
- Site cleaning removes nearly all of it, so arm C's bank is fine. The reference and `mr33_ft` use the full bank, which is probably part of why the clean bank helped.

## 2. The splice claim
Plausible, not isolated.
- C differs from `mr33_ft_s100` in two things (bank, anchor). D differs in three (own T, grid frame, anchor).
- **Missing control:** `mr33_ft_s100` with only `ft_anchor_vars=["u","v"]` changed.
- D can pass for another reason: the reference bank has the false spread above, so T cells can improve from the frame repair alone.
- C or D can fail for another reason: with no T anchor above 11 km, polar T spread at 15-18 km can drift and break the p18 or T<q10 guard while the link is repaired.
- Rule: keep it, but a pass proves "this recipe works", not "the splice was the cause". Only the control proves the cause.
- My forecast: link repaired in both (70 %); at least one 12-18 km T guard missed in one of them (50 %).

## 3. Arm B
| Low Ri per 1000 | Reference | Arm B | Change |
|---|---|---|---|
| 1-3 km | 68.5 | 47.4 | -31 % |
| 3-6 km | 31.6 | 23.6 | -25.3 % |
| 6-12 km | 58.7 | 43.0 | -27 % |

- Shear v 3-6 km ratio went 1.064 to .943, so the guard is missed. Score: TIE overall, but T CRPS worse by 2.9 % (1-5 km), 4.8 % (5-12 km) and 1.0 % (12-18 km).
- The rule is fair on the shear guard: that miss comes from dropping the random wind departure, not from the frame. **Do not relax it after seeing the result.**
- The rule is not fair as a verdict on own T, since most T misses come from the frame fault. So close arm B, not own T. Arm D tests own T on the right frame.
- The frame barely changes low Ri. The grid-frame repair does: its interpolation smooths the target (9.4 to 7.7 per 1000, about -17 %). A low-Ri gain in D of that size may be smoothing.

## 4. The missing pairing
Low Ri after giving each profile the shear of another case from the same station and season:

| Layer | Balloons | mr16_s100 | Arm B |
|---|---|---|---|
| 1-3 km | +82 % | +3 % | +2 % |
| 3-6 km | +100 % | -7 % | -7 % |
| 6-12 km | +175 % | +2 % | +2 % |

Belt-and-season swaps give the same picture. Arm B's gain therefore came from the spread of each variable, not from pairing.

# Blueprint (check-blueprint: 8 of 8 fields)

## 1. id_and_title
- id: s1.217a-low-ri-index
- title: Fair CRPS of a layer-mean low-Ri index, scored on the balloon before random departures

## 2. target_bottleneck
- target: iss.12, iss.20; low Ri 3-6 km, 31.6 per 1000 in mr16_s100, 23.6 in arm B, 8.2 in balloons
- gap: the net has no N2-S2 pairing. Giving each profile the shear of another case (same station and season) doubles low Ri in balloons and changes the net by -7 to +3 %

## 3. thinking_move
- move: CONFOUNDED_RESCUER

## 4. exact_math_and_mechanism
- equation: q_k = relu(1 - atan2(relu(N2_k), S2_k + 1e-6) / (pi/4)); Q_b = mean of q_k over layers k in band b (1-3, 3-6, 6-12 km); L = w * mean_b fairCRPS(Q_b of the 4 members, Q_b of the clean balloon target)
- shapes: samples (m=4, B, 179) and target (B, 179) -> N2, S2 (m, B, 43) -> Q (m, B, 3) -> scalar
- fixes: FIXES the missing training signal for the wind-temperature pairing. N2 and S2 come from the same member, both keep their gradient, and the target is one real balloon. No draw is changed after sampling and no layer is forbidden

## 5. code_insertion_point_and_shipping
- insertion: tempest/generator/train.py:1311 (loss, beside ri_loss at 1233); clean target kept at tempest/generator/train.py:1712 before the departure is added
- flag: low_ri_weight = 0.0 (default off, bit for bit)
- onnx: no change
- bundle_mb: 0 added (training only)
- latency_ms: 0 added (training only)
- parity: default path has no new random draw; member 0 is unchanged

`cross_on_data` does not give the clean target: `x_data["y"]` is taken after the departure.

## 6. graveyard_clearance
- nearest: m5-hard-ri-cone (graveyard), ri-loss / 0u0 (closed, no change), rescue-ri-pairing (post-hoc), dr.37 cross tie
- difference: nothing is clipped. ri-loss scored asinh of Ri one layer at a time, up to 3 km, on a target whose pairing the random departure had weakened. In the toy asinh of Ri does not see the pairing at all. dr.37 ties linear u-T and v-T, not N2 to S2

## 7. falsifiable_prediction
- metric: low Ri 3-6 km per 1000, raw model, 2019-21, against the same config at low_ri_weight 0: -25 % (guess, range -10 to -45 %); shear and T CRPS tie
- flight: fewer false turbulent layers at 3-6 km; mean wind load unchanged
- why: full balloon-like pairing would about halve low Ri at the same marginals; one weak training term should reach about half of that

## 8. discriminating_screen_2019_21
- data: b5_mr16_s100 and arm B draws with b5 truth, 2019-21, holdouts out. Give each member another member's S2 and recount low Ri; no training
- hours: 0.1
- pass: the net's low Ri rises by less than 5 % while balloons rise by at least 30 %
- fail: the net's low Ri rises by 15 % or more. Then the pairing is already there and this loss is not trained

## Cause
The random-day departure mixes the T and wind of two days, and the losses score one variable at a time. Arm B removed the first cause and pairing did not appear, so the second one is enough to keep it out.

## Ceiling, cost, risks
Ceiling: about half of today's low Ri from pairing alone; the rest is the spread of each variable. Cost: one fine-tune and bench per seed. Main risk: the net lowers shear instead of pairing it.

## Toy check
**The screen above is already run: PASS** (3-6 km: balloons +100 %, both nets -7 %).

Does the loss see the pairing? 40,000 balloon rows, 2005-2018, 3-6 km; the four "members" are other balloons of the same belt and month. Swapping S2 keeps both marginals and takes low Ri from 9.3 to 15.6 per 1000.

| Score | Loss rise when pairing is broken | Batches of 4096 to see it at 2 sd |
|---|---|---|
| Layer-mean low-Ri index | +2.6 % (se .5) | 2 |
| Same index, one layer at a time | +.8 % (se .25) | 4 |
| Sum and difference of N2 and log S2 (my first idea, dropped) | +.2 % | 13 |
| asinh of Ri (the old `ri_weight`) | -.07 % | blind |

A cheat that scales S2 by .61 to match the low-Ri count is still charged +1.8 % by the index and +5.8 % by a shear CRPS.

# 3. What could make it wrong

- 1b compares my rows with yours. I did not see how your -.8 was computed.
- 1c: only 17 `b5` stations have |dz| >= 100 m, so the wind-frame result on the net is weak evidence. I did not rerun AUD-E2.
- 1e: my clean bank used all belts, not the exact `siteT10` file.
- The screen's literal rule was written before the run, for swaps inside a case. The case-to-case swaps were added after, to treat balloons and nets alike; both agree.
- The toy members are other balloons, not net draws. Its se treats repeated swaps of the same rows as independent, so it is too small. The gradient was not checked.
- Low Ri here is on the model's height steps, not a fine-scale turbulence measure.

# 4. Next experiment

In this order:

1. **Data fix, no training:** drop `MLM00048811` from the next fine-tune build and leave its 36 cases out of any `b5n` verdict. Pass: 0 rows left; report the mr.36 numbers with and without it. If a verdict flips, log it.
2. **Control for the splice claim:** `mr33_ft_s100` with only `ft_anchor_vars=["u","v"]` changed. Pass: link 5-10 / 12.5-17 km under 30 degrees at or below -.30. If it stays above -.10, the splice is not the cause.
3. **`low_ri_weight`**, one fine-tune, seed 100, on the C/D winner's config. Set the weight so its gradient size is 10 % of the CRPS gradient at step 0. Reference: the same config at weight 0. PASS needs all of these, then seed 200:
   - low Ri 3-6 km down at least 15 %, 95 % range below 0; 1-3 and 6-12 km not worse
   - shear sd ratio .95 to 1.10 in every band
   - no wind or T cell more than 1 % worse with a clear range
   - the swap test now raises the net's low Ri 3-6 km by at least 15 %, which shows real pairing and not less shear

Add the swap test to the stability reader in any case. It needs no training and tells a pairing gain from a spread gain.
