# Answer to task_007

answered 2026-12-24 22:22; check it before use

## 1. Answer in 3 lines
1. Part 1: the net loses the ties, at every noise size, because today's loss does not see them. Next arm: a CRPS on sums and differences of wind and temperature layers (blueprint at the end; not trained).
2. Part 2: the log-stability rule needs three repairs: "steep" two-sided is wrong, "drift" fails even another balloon, and nothing looks at too-stable layers, where `logm` is 2-3 times too frequent.
3. Part 3: PASS for u and v; T at 15 km is .01 worse, so keep dr.14 to winds above 12 km, and expect about 0 on CRPS. Part 4: the cell does not reward widening, it punishes it; replacement given.

**Correction of my own error.** In task_006 I wrote "one denoise step per noise level", and task_007 repeats it. That was wrong: the model is a one-shot CRPS generator, not a diffusion model, and has no denoise steps. I tested smaller noise (x1, x.5, x.2) instead.

## 2. Evidence

### Part 1. Where the ties go
8,192 training rows through 2018, 16 members, nets 0 and 1 of each model, block bootstrap 15 x 20 deg. Measure: correlation of each member's deviation from its own row mean, against the same for the target. A perfect net passes: with one member used as the truth the gap is -.02 to +.03, ranges including or touching 0.

| tie | target | mr16 net0, net1 | lw3 net0, net1 |
|---|---|---|---|
| v-T 0-1 km, north of 25 deg | +.29 [.25, .32] | +.17, +.08 | +.20, +.04 |
| v-T 0-1 km, south of 25 deg | +.34 [.29, .39] | -.03, +.06 | -.13, -.00 |
| T 12.5-16 with 16.5-18 km, under 30 deg | +.25 [.20, .31] | +.51, +.56 | +.41, +.33 |
| u link 12-18 km, over 60 deg | .61 | .62, .52 | .62, .55 |

- Answer key: lost everywhere. Noise x1 / x.5 / x.2, mr16: north .17/.17/.15, south -.03/.03/.14, T link .51/.44/.44. So it is the net or the loss, not the noise size and not the sampler.
- Spread for v-T is right (sd ratio .95-1.02) while the tie is not, and two seeds give different ties at equal spread: the loss leaves the tie free.
- The u link is kept, so a u gap against balloons comes from the target.
- Loss test (10,049 rows poleward of 25 deg; T profiles permuted among members, single-variable scores unchanged): numbers under "Toy check" below. Today's energy score moves by .00 % when the tie is removed.

### Part 2. Attack on the log-stability rule
Balloons 2019-21. The finished run says FAIL for every arm; `logm` misses only "steep" at 30-60, and "steep" and "lapse" over 60.

**(1) Balloons with gaps.** The gap itself is not the cause; it is which stations have gaps.
- Same station, same layer: gappy 3.4 against that station's complete rate 3.1 (<30), 7.9 / 8.4 (30-60), 4.7 / 5.6 (>60) per 1000.
- Layers between -5 and 0 K/km come back in the next sounding (about a day later) more often than in a random sounding of the same station and month: gappy x2.3 [1.3, 6.6], x1.7 [1.4, 2.1], x1.9 [1.4, 2.5]; complete x1.8, x1.4, x.9 [.5, 1.8]. ERA5 is also less stable there. That speaks for real weather.
- Not settled: ERA5's own state explains only part of the gappy rate (30-60: 8.5 seen, 5.5 expected; >60: 8.4, 4.1). Station rates agree with the nearest station under 500 km (correlation .5), and the worst stations sit mostly in Central Asia and Russia. That can be regional weather or a sonde type. I did not check sonde types.
- Layers under -5 K/km look like errors in part, but they are few (100 complete, 328 gappy).
- Benchmark: neither alone. Use complete columns as the lower edge and all balloons as the upper edge.

**(2) Fewer steep layers than balloons.** Mostly the form. `logm` has 1.5 / 3.0 / 2.0 per 1000; complete balloons have 2.6 / 4.7 / 3.2. The ratio form with a floor cannot cross into unstable by itself. The shortfall is 1-2 per 1000, against 20-30 too many in x1.

**(3) Too-stable layers: yes, a real fault.** Layers per 1000 above the balloons' own 99.9 % point (balloons = 1.0):

| belt | height | x1 | logm | ratio only downward |
|---|---|---|---|---|
| <30 | 3-10 km | .27 | .75 | .27 |
| <30 | 10-18 km | .58 | 1.16 | .58 |
| 30-60 | 3-10 km | .32 | **2.29** | .32 |
| 30-60 | 10-18 km | .53 | **2.22** | .53 |
| >60 | 3-10 km | .76 | **3.14** | .76 |
| >60 | 10-18 km | .65 | 1.47 | .65 |

The tropical 12-18 km tail is fine. Tropopause sharpness is close: largest kink 7-17.5 km, q95, logm 16.4 / 15.3 / 14.8 against balloons 15.4 / 14.6 / 14.8.

**(4) Lines that fail a good target or pass a bad one.** I ran another balloon of the same zone and month through the lines (tie line not run):
- drift: it FAILS in all three belts (.59 / .77 / .29 K). Drift against x1 measures likeness to x1, not quality. Part of this comes from different gaps in the two balloons.
- 2019-21 balloons pass every other line. Balloons through 2018 also fail "steep" under 30 and over 60 (5.8 against 2.9; 3.4 against 6.6), and under 30 "sd" and "links": station mix alone moves "steep" by more than the allowed 2.
- `logm` under 30 passes every line, and at 30-60 would pass a one-sided steep line with twice too many very stable layers.

Repaired lines: steep between half the complete-column share and the all-balloon share + 2; drift = mean error against balloons no more than .2 K worse than x1's; new: at most 1.5 per 1000 above the balloons' 99.9 % point in each belt and band. I wrote these after seeing the 2019-21 numbers, so they need fresh years.

### Part 3. dr.14 with the factors on
My own regression (20 ERA5 patterns per zone x month, 70,152 tropical bank rows through 2018), scored on 26,800 tropical balloons, 323 stations, 2019-21. Sd ratio, rows with a departure:

| | today | dr.14 |
|---|---|---|
| u 18 km | 1.20 [1.18, 1.22] | .99 [.97, 1.00] |
| v 18 km | 1.29 [1.27, 1.31] | 1.01 [.98, 1.03] |
| T 15 km | 1.11 [1.06, 1.16] | 1.12 [1.08, 1.17] |
| T 16 km | 1.13 [1.10, 1.16] | 1.13 [1.11, 1.16] |
| v 10 m | .86 | **.77** |

- u and v PASS. T at 15 km misses by .01, well inside the ranges; the plan row already leaves T out there, and then T equals today.
- The T excess at 15-16 km comes from the x1.4 factor: at x1 it is .98 / 1.02 today.
- New cost: v at 10 m gets worse. Use the regression for u and v above 12 km only.
- Ceiling: small. On b5 (552 tropical cases, 16 stations) the best single spread factor for the nets at 18 km gains .04-.26 % CRPS, every range includes 0. Do it for likeness, not for score.

### Part 4. Strong wind, 12-18 km
b5, 44 stations, spread of u and v multiplied by 1.1 about the member mean:

| cell | mr16_base | lw3 | s100 | s200 |
|---|---|---|---|---|
| today's cell (wind above q90) | +2.15 % worse | +2.09 % | +1.30 % | +1.12 % |
| plain wind-speed CRPS | -.03 % | -.04 % | -.43 % | -.46 % |
| share above members' 95 % point | -2.1 points | -2.2 | -2.3 | -2.3 |
| **proposed** | .00 % | .00 % | .00 % | .00 % |

- The packet's premise does not hold on these files: today's cell punishes widening, and x.9 gains .1-.8 %. It is the share above the 95 % point (now 7.2-9.1 %) that rewards widening.
- Proposed cell: the same threshold-weighted score, taken after each net is put at its own best spread. That spread is fitted on plain wind-speed CRPS at the other 43 stations.
- Noise at 44 stations, seed against seed: half-width .8-1.1 %. A 1 % line on this cell is therefore at the edge of what it can see.
- The cell is blind to a wrong spread by design. Report the 95 % share beside it (half-width about .4 points), not as a gate.

## 3. What could make it wrong
- Part 1: two of four nets per model; a signal in the loss does not prove training will use it (dr.37 had one and stalled at a third).
- Part 2: the regional cluster may be a sonde type; then the upper edge is too high.
- Part 3: my regression is not `fit_depart_cond.py`; the T difference of .01 has no paired range.
- Part 4: thresholds come from the scored truth, as in today's cell.

## 4. Next experiment, pass rules first
1. **The base arm below** (main).
2. **dr.25, next form: ratio only where the departure lowers stability, plain difference where it raises it.** One look here: steep 1.1 / 2.6 / 1.5, lapse -31 / -23 / -12 % against x1, tail as x1. It is not ready: the mean moves by .58 K under 30, so it needs the cell mean correction `logm` has, and steep is under half the complete share under 30. PASS: the repaired lines plus the old lapse, sd, link and tie lines, bank through 2015, scored on 2016-18, which I have not looked at for this.
3. **dr.14, u and v above 12 km only.** PASS: base u and v sd ratio at 18 km .90-1.10, no other cell more than 1 % worse with its range clear of 0.

# Blueprint for the Part 1 arm

## 1. id_and_title
- id: layer-cross-score
- title: Score sums and differences of wind and temperature layers in the base loss

## 2. target_bottleneck
- target: iss.07 (wind-temperature tie), poleward v 0-1 km with T 0-1 km, and two neighbour pairs
- gap: tie among members of one row, 8,192 training rows through 2018: target +.29 north, +.34 south; mr16 nets +.08 to +.17 north, -.03 to +.06 south; lw3 nets +.04 to +.20 north, -.13 to -.00 south

## 3. thinking_move
- move: ASSUMPTION_DELETER

The assumption deleted: "the joint energy score already teaches the ties". Measured: it does not see them.

## 4. exact_math_and_mechanism
- equation: L_new = L_lw3 + w * mean_k [ fairCRPS((a_k + b_k)/sd_plus_k) + fairCRPS((a_k - b_k)/sd_minus_k) ], with a_k = g(lat) * wind layer mean / its sd, b_k = T layer mean / its sd, g(lat) = sign(lat) * clip(|lat|/25, 0, 1), w = .3
- shapes: samples (B, 4, 179) and target (B, 179) -> 6 rows per member (3 pairs: v 0-1 with T 0-1, v 1-5 with T 0-1, u 5-12 with T 1-5; sum and difference each) -> one number
- fixes: FIXES. var(a+b) - var(a-b) = 4 cov(a,b), so the two scores together reward the right covariance for that row

g is 0 at the equator; there both rows only score T, which is harmless. For the u pair use |g|, for the two v pairs the signed g. All sd are fixed numbers from the training targets.

## 5. code_insertion_point_and_shipping
- insertion: tempest/generator/train.py:1342 (beside the layer_weight term; set-up beside l.1177, form copied from layer_matrix l.482 and layer_score l.493)
- flag: layer_cross_weight = 0.0 (off = bit for bit today's loss)
- onnx: no change to the graph
- bundle_mb: 0 added (training only)
- latency_ms: 0 added (training only)
- parity: member 0 the same for M = 1 and M = 100, untouched

## 6. graveyard_clearance
- nearest: dr.37 wind-temp-tie-loss; also dr.23 layer_weight, mr.41 cn_es and vt-cross-variogram
- difference: dr.37 is one squared gap of a correlation pooled over the whole batch and all latitudes, tried only in a short fine-tune. This is a proper score of each row, in the base from step 0. layer_weight has no row that mixes two variables. cn_es spreads the signal over 88 numbers

## 7. falsifiable_prediction
- metric: members' poleward v-T tie 0-1 km on b5, 2019-21, raw net
- flight: near-ground wind and density errors stop being drawn as if independent; expect about 0 on single-variable CRPS
- why: two scores that see the covariance join a loss whose value does not move when the tie is removed

## 8. discriminating_screen_2019_21
- data: b5 cases 2019-21, 44 stations, paired with the same-seed control (mr33_lw3); fit through 2018
- hours: 0.6
- pass: tie up by at least .10 with the 95 % range above 0, each hemisphere up (south at least +.05), T link 5-10 / 12.5-17 km not weaker by more than .05, no other cell more than 1 % worse with its range clear of 0; then the same on the second base seed
- fail: any line missed on either seed; after a FAIL do not raise w, go to sl.02 (tie by construction)

## Cause
The loss is nearly blind to the tie. T profiles were permuted among the 16 members of a row, so every single-variable score is unchanged and only the tie moves (+.31, 0, -.31).

## Test after the cheap screen
Fine-tune on the passing base, 3 seeds, rule S.

## Ceiling, cost, risks
Ceiling: the target's own tie (+.29 / +.34). Cost: one base run per seed. The hours above are a guess for sampling and scoring only, not for training. Risk: dr.37 stalled at a third of the gap. Risk: layer_weight moved v-T in the south the wrong way (-.13 in one net); the new term has to beat that too.

## Toy check
Change of each score when the right tie is replaced by none / by the reversed tie:
- energy score in today's loss: -.00 % (z -1.4) / +.01 %
- joint v,T energy score (cn_es): +.02 % (z .8) / +.12 % (z 5.5)
- sum and difference CRPS: +.63 % (z 4.3) / +2.76 % (z 14.4)

z is for 4,096 rows. The v,T variogram showed no signal (z -.9 / .6), so `vt-cross-variogram` (mr.41) looks weak.

## Not checked
No training was run. The pairs v 1-5 with T 0-1 km and u 5-12 with T 1-5 km had no sensitivity test of their own. The 2 of 4 nets not listed in Part 1 were not run. No 2022-23 data was scored.
