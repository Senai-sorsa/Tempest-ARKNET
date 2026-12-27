# Answer to task_042

answered 2026-12-25 21:00; check it before use

# task_042: roughness of the wind after the balloon fine-tune; what is left of the calm nights

## 1. Answer
1. **Cause: (b).** The balloon targets are right as they are; the random-day wind departure, added to 70 % of them, brings the whole surplus, and the net copies 92-96 % of it. It is a spread error up to 2 km layers, not single-step noise.
2. **Cure: in the draw, config only.** One candidate, `ft-wind-draw-at-need`: wind factor .4 at all heights in the fine-tune. Low Ri will not move with it: that comes from the T draw.
3. **Calm nights: WAIT.** 034 would leave about .10 of the .16 missing. The wind draw costs .04 of calm in the target. The larger part is that the net does not reach its own target even on its training rows; I found no named mechanism for that.

## 2. Evidence
Unless said otherwise: b5 bench flights 2019-21 (44 stations, 100 members), ratios are variance over balloons.

### Q1. Why too rough
**Where the draw enters.** `configs/rebuild/gxs_lr4nf4k_s100.toml:63,66,69,73` (inherited by E, I, J): probability .7, wind factor .7 above 3 km but 1 below 1 km. `tempest/generator/train.py:1977` adds it to every chosen row, balloon rows included. The comment in line 66 itself says "the u/v targets are already balloon".

**Targets, made with the project's own `depart_tables`.** Rows 2005-18 at 43 of the b5 places (22,530), 500 m steps:

| over balloons | u 1-5 km | u 5-11 | v 1-5 | v 5-11 |
|---|---|---|---|---|
| bare balloon rows | 1.00 | 1.01 | .94 | .93 |
| with today's draw | 1.33 | 1.23 | 1.22 | 1.19 |
| arm I s100, members | 1.27 | 1.13 | 1.17 | 1.13 |
| base (start net) | 1.01 | 1.03 | .94 | 1.08 |

**The candidates of the packet**
- (a) Rough targets: **refuted.** By period the bare rows are .77 / .92 / .96 / .97 of b5 for u at 1-5 km (1991-2000, 2001-10, 2011-18, 2019-21) and .85 / .91 / .93 / .93 at 5-11 km. No period is rougher than balloons. The draw adds 23-28 % (u, 1-5 km) in every belt.
- (b) Draw on top of the balloon's own departure: **confirmed**, table above.
- (c) Anchor: not needed. It starts at 11 km; the surplus is largest at 1-5 km.
- (d) Losses: not needed. E, I, J give u 1-5 km 1.271 / 1.271 / 1.248 with different loss settings. I did not test each loss alone.
- (e) Split of u 500 m, 1-5 km (within one condition + between conditions): base .942 + .068, arm I 1.195 + .076. v: within .917 -> 1.141, between .023 -> .030. **Nearly all of the surplus is spread for a given condition**, as a random draw would give.

### Q2. Fine structure or noise
Step variance over balloons by layer thickness, u / v (250 m stands for 1-1.5 km only, the one place with that spacing; 150 m has no grid spacing at 1-11 km):

| layer | base 1-5 km | arm I 1-5 km | arm I 5-11 km |
|---|---|---|---|
| 250 m | .79 / .84 | 1.39 [1.25, 1.56] / 1.47 [1.32, 1.65] | - |
| 500 m | 1.01 / .94 | 1.27 [1.19, 1.35] / 1.17 | 1.13 / 1.13 |
| 1 km | 1.02 / .93 | 1.26 [1.18, 1.34] / 1.18 | 1.15 / 1.01 |
| 2 km | .99 / 1.04 | 1.21 [1.12, 1.30] / 1.31 [1.20, 1.41] | 1.17 / .99 |

Seed 200 is within .02 of these. Correlation of neighbouring 500 m steps, 1-5 / 5-11 km: balloons u .23 / .37, v .14 / .30; arm I u .23 / .39, v .17 / .09; base u .21 / .34, v .04 / -.04. White noise would pull it toward -.5; it does not fall. **It is a spread error with balloon-like structure**, strongest in the thinnest layer. The v link at 5-11 km is too weak in both nets (.09 and -.04 against .30): a base fault, not made by the fine-tune.

### Q3. Cost and cure
**Cost, wind difference over the layer in m/s, mean / p95 / p99**

| layer | balloons | base | arm I |
|---|---|---|---|
| 100-500 m | 3.97 / 9.24 / 14.38 | 2.55 / 5.94 / 8.27 | 3.51 / 8.34 / 12.13 |
| 250 m at 1-1.5 km | 1.91 / 4.59 / 6.73 | 1.72 / 4.10 / 6.20 | 2.26 / 5.39 / 8.18 |
| 500 m at 1-5 km | 2.81 / 6.51 / 9.62 | 2.78 / 6.62 / 9.93 | 3.02 / 7.07 / 10.52 |
| 500 m at 5-11 km | 2.96 / 7.11 / 10.60 | 2.99 / 7.28 / 11.08 | 3.12 / 7.46 / 11.18 |

So +7 % mean and +9 % p95/p99 at 1-5 km, +18 % mean and +22 % p99 at 1-1.5 km. Below 500 m the fine-tune **helps**, and is still too weak.

**Ri < .25, per 1,000 layers, 1-3 / 3-6 / 6-11 km.** Balloons 21 / 8 / 9, base 61 / 34 / 63, arm I 71 / 33 / 60. In the target at the b5 places: bare 19 / 3 / 6, wind draw only 30 / 5 / 10, **T draw only 61 / 27 / 53**, both 72 / 31 / 59. A wind cure gives about a tenth at best, at 1-3 km. The low-Ri surplus belongs to the T draw.

**Cure.** In the draw. Targets with other draws, step variance over the bare rows, u / v:

| draw | 250 m | 500 m, 1-5 km | 1 km | 2 km | 500 m, 5-11 km |
|---|---|---|---|---|---|
| today | 1.70 / 1.60 | 1.36 / 1.32 | 1.25 / 1.22 | 1.11 / 1.13 | 1.19 / 1.23 |
| factor .4 at all heights | 1.11 / 1.09 | 1.09 / 1.07 | 1.06 / 1.06 | 1.03 / 1.04 | 1.08 / 1.08 |

- **Share at best:** about 3/4 of the target's surplus at 500 m, 1-5 km; with the net's usual take-up of .95 that lands near 1.0-1.05.
- **Price in level spread is small.** The whole draw holds 1.8 / 2.4 / 2.4 m2/s2 per component at 0-.5 / 1-5 / 5-11 km against a member variance of 23 / 49 / 133. Error over spread now .98-1.00.
- **Why not 0:** T59h (no wind draw) came out too smooth at 1-3 km (power .69 / .79) with slightly narrow v (`REBUILD_LOCAL_EXPERIMENTS.md:2374-2720`). T59j (.7) repaired that, for a start net that was itself too smooth.
- **Kill:** smoothing or scaling members after sampling (HIDES). Smoothing the draw needs new code and gives nothing more than the factor.

### Q4. Calm nights
Share of nights with 10 m wind below 1.5 m/s at b5 (676 nights): balloons .294, base .128, arm I .139. **Missing: .155.**

**What 034 leaves.** 034 lifted the night calm of the target from .200 to about .27 where reports say .375, about 39 % of the shortfall. If the net followed in full, about .06 of the .155 is cured and **about .10 (61 %) is left**. That is an upper limit for the cure.

**Two parts of the rest, counted**
1. *The wind draw on balloon rows.* Night rows at the b5 places, 2005-18: bare .238, with today's draw .201, with factor .4 **.232**. The candidate above gives back .03 in the target, no more. It overlaps 034 (same draw), so do not add the two.
2. *The net does not reach its own target, even on training rows.* Same rows, all fine-tune places, 600 places drawn evenly:

| net | rows 2005-18 (trained on) | rows 2019-21 (not seen) |
|---|---|---|
| balloon rows, bare | .340 | .327 |
| base | .184 | .179 |
| arm I (rate 1e-4) | .196 | .194 |
| H (1e-4, with daily indices) | .194 | .193 |
| E (rate 4e-4) | .207 | .206 |
| G (4e-4, no daily indices) | .210 | .213 |

In a like sample today's draw takes the rows from .319 to .273 and arm I gives .197. Mean 10 m speed at night: rows 2.92, arm I 3.52, base 3.69 m/s. What this says:
- Trained and unseen rows agree, so this is **not** a failure to generalise.
- The fine-tune moves calm by .01-.03 where its target asks for about .09.
- A four times higher rate gets about .01 more. So the learning rate is a small part, and G already shows its price (polar p18).

**Correction to my earlier reading.** In 027 I found that the net copies the share it is given (.283 against .296). That was the base on its own ERA5-type rows. It does not hold for the fine-tune.

**Is the rest visible to the loss?** Yes. A speed map fitted on half of the places and read on the other half cuts night speed CRPS of arm I by 6.2 % [1.5, 12.4]. That is a diagnostic only; as a product it is HIDES. Half of the missing calm (.53) sits in 5 of the 44 places, and members say about half of the calm seen in every probability bin.

**Verdict: WAIT.** No single mechanism outside the graveyard and outside the architecture is shown. Closed and not proposed again: `depart-by-flow-direction`, `hide-night-after-sampling`. Live: 034, the gap-fill arm, mr.45 (user's brief).

### Verdicts
| item | verdict | best share |
|---|---|---|
| wind roughness 1-11 km | **candidate** `ft-wind-draw-at-need` | about 3/4 of the surplus |
| low Ri through a wind cure | KILL | about a tenth, 1-3 km only |
| rougher-target, anchor or loss explanations | KILL | - |
| calm nights after 034 | WAIT | .03 of .155 from the draw; rest unnamed |

## 3. What could make it wrong
- **Undershoot.** T59h and T59k both went too smooth. The start net is better now, but at 250 m it stands at .79 / .84, and whether it climbs to 1.0 with a small draw is not known.
- **100-500 m shear may drop.** Rows with the draw give 4.29 m/s, bare 3.86, balloons 3.97; arm I is at 3.51. This is why the pass rule has a guard there.
- **The factor .4 was picked by looking at b5 truth and rows of the same places.** The rows end in 2018, but the yardstick is 2019-21, so the screen is not fully blind on the roughness cell. The rule-S cells are.
- **The cell mean of the departure stays at x1.** It is a mean balloon-minus-ERA5 shift added to rows that are balloons already, so a small bias may be counted twice. I did not measure it.
- **Arm I and ftK share the draw.** If ftK wins, the same two lines apply there; the numbers here are for the anchored arm only.
- **Not checked:** each loss alone; per-belt net roughness; why the net stays windy on its training rows (weights by group, the T-wind tie and the 10 m loss share are open); 034 and the factor .4 together.

## 4. Next experiment
One full blueprint. Critic: Main. The pass rule was written before any run.

#### 1. id_and_title
id: ft-wind-draw-at-need
title: Shrink the random-day wind departure in the balloon fine-tune to what the balloon rows still need

#### 2. target_bottleneck
target: wind roughness after the fine-tune, 1-11 km (task_042; next to iss.12 and iss.56)
gap: arm I s100, 500 m step variance over balloons 1.271 / 1.171 (u / v, 1-5 km) and 1.134 / 1.129 (5-11 km); its start net 1.011 / .940 and 1.034 / 1.075

#### 3. thinking_move
move: CONFOUNDED_RESCUER (the factor .7 was chosen in T59i/j/k for a start net that was too smooth; today's start net is already at 1.0, so that choice no longer holds)

#### 4. exact_math_and_mechanism
equation: y = x_balloon + b * (mean_cell + f(z) * (d_j - mean_cell)), b ~ Bernoulli(.7); u, v: f = .4 at 10 m to 16 km, back to 1 at 18 km (today 1 below 1 km, .7 above 3 km); T: unchanged
shapes: target per row (4 x 44) unchanged; bank unchanged; start net mr33_siteT10_lw3 unchanged
fixes: FIXES because the net is given a target with the balloons' own step variance; nothing is scaled, blended or smoothed after sampling

#### 5. code_insertion_point_and_shipping
insertion: configs/rebuild/gxs_lr4nf4k_s100.toml:66 and :69, values overridden in a new arm config; read at tempest/generator/train.py:1977; no code change
flag: depart_var_scale = { u = 0.4, v = 0.4, T = 1.7 } and depart_scale_zmin = { T = [4000.0, 1000.0, 1000.0], u = [0.0, 0.0, 0.0], v = [0.0, 0.0, 0.0] }; without them bit for bit as arm I
onnx: no change to the exported graph
bundle_mb: 0 added (training only)
latency_ms: 0 added (training only)
parity: the draw of each member is untouched, so member 0 stays the same for M=1 and M=100

#### 6. graveyard_clearance
nearest: T59h (no wind draw), T59j (x.7, adopted), T59k (u x.5, tie); base-smooth-departure-factor (closed 0x82)
difference: the T59 arms started from a net that was too smooth and read 2022-23; here the start net is at 1.0 and the factor is set from target step variance on rows up to 2018. 0x82 changed the base stage and lost shear that was not in excess; here the base stays and the shear is in excess

#### 7. falsifiable_prediction
metric: b5 500 m step variance 1-5 km falls to 1.00-1.10 (u) and .95-1.08 (v); 5-11 km to 1.00-1.08; low Ri moves by less than a tenth
flight: 500 m shear at 1-5 km and 250 m shear at 1-1.5 km come back to balloon size; apogee and drift hardly move
why: 92-96 % of the target's roughness is found again in the net, and the wind draw is the whole surplus of the target

#### 8. discriminating_screen_2019_21
data: one fine-tune on rows 1991-2018, seed 100, against mr33_ftI_noix_lr1_s100, raw, b5 2019-21; seed 200 only after a pass
hours: 0.4 (GPU; arm I trained in 1,138 s, plus bench)
pass: 500 m step variance over balloons within .90-1.10 for u and v at 1-5 and 5-11 km; paired change against arm I below 0 with a clear range in u and v at 1-5 km; no rule-S cell more than 1 % worse with a clear range; error over spread of u and v at most 1.04 in 0-.5, 1-5 and 5-11 km; mean 100-500 m shear at most 3 % below arm I
fail: any line misses. Below .90 means the undershoot of T59h is back: close it, no second factor
