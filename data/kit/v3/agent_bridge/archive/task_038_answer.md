# Answer to task_038

answered 2026-12-25 19:53; check it before use

# task_038: T' has the wrong size in the wrong layers (iss.55)
Author claude3, critic Main.

## 1. Answer
1. **Cause:** T' has nearly one size in every layer. In the sondes it shrinks with the layer's distance to the dry adiabat. Missing skew is a smaller, second cause.
2. **Candidate, law (c), drawn in potential temperature:** on 2019 the steep share goes 8.2 -> 1.6 % at 2-10 km (sondes 1.6) and 15.9 -> 7.4 % at 0-2 km (sondes 7.7), with no clip.
3. **On arm I members about 78 % (2-10 km) and 66 % (0-2 km) of the surplus goes;** the rest is in the model-level T (iss.12). Weak spots: 0-2 km rms 6-9 % low, and low Ri at 0-2 km does not improve.

## 2. Evidence
Data: `data/kit/rebuild/gx21_raw_t`, fit on 400 sondes of 2017-18, judged on 600 of 2019, drawn on the mr.49 wind. "Now" = `member_tprime`. All steps are 100 m unless stated.

**2.1 Cause: split by distance of the background to the adiabat (2019, seed 2). Six bins, not five.**

| 2-10 km, K/km to adiabat | <1 | 1-2 | 2-3 | 3-4.5 | 4.5-7 | >7 |
|---|---|---|---|---|---|---|
| rms sondes, K | .058 | .095 | .140 | .199 | .300 | .569 |
| rms now, K | .145 | .160 | .191 | .220 | .262 | .383 |
| skew sondes / now | -.6/.4 | .9/.5 | 1.0/.5 | 1.0/.6 | 1.1/.8 | 1.8/.7 |
| steep % sondes / now | 8.0/28.5 | 2.1/13.0 | 1.0/7.0 | .7/3.6 | .5/1.5 | .4/1.1 |
| part of the surplus | .25 | .39 | .23 | .11 | .02 | .01 |

| 0-2 km | <1 | 1-2 | 2-3 | 3-4.5 | 4.5-7 | >7 |
|---|---|---|---|---|---|---|
| rms sondes, K | .098 | .106 | .147 | .196 | .283 | .803 |
| rms now, K | .176 | .280 | .395 | .366 | .387 | .434 |
| steep % sondes / now | 33.0/44.8 | 5.4/19.1 | 2.5/14.1 | 1.6/8.2 | .6/5.6 | .4/1.6 |
| part of the surplus | .27 | .23 | .22 | .15 | .11 | .02 |

- From 1 K/km up, the sondes' step is about half of the layer's own 100 m step to the adiabat (.140 K against .25 K at 2-3 K/km).
- Within a bin the sondes' skew is only about 1. Much of the total skew (2.6 and 3.3) comes from mixing layers of different size.
- In code: the sheet part is divided by one number per band (`subgrid.py:259`, `T_REF` at `:244`). Only the small incoherent part carries the background stability (`:218`).
- **Shear is not the cause:** the surplus is there in every shear bin (2-10 km: 4.3 to 8.2 points from calmest to strongest).
- **Humidity:** not in these files, not tested.
- **Sensor noise in the sondes' 1.6 %:** white noise is at most .013 K rms at 2-10 km (all 10 m roughness taken as noise), .007 K by the median. Adding that much again raises the share by .6 / .2 points, so noise is roughly .2-.6 points of the 1.6. Only .16 % of steps pass the adiabat by more than .1 K. A 50 m running mean leaves 1.2 %. Sensor lag was not separated.

**2.2 The three laws (2019, seed 2 / seed 3).**

| 2-10 km | sondes | now | (a) skewed, one size | (b) today's draw x distance | (c) potential temperature |
|---|---|---|---|---|---|
| steep % | 1.63 | 8.2/8.4 | 5.5/5.9 | .59/.55 | **1.58/1.63** |
| rms 100 m, K | .221 | .216/.212 | .231/.232 | .192/.181 | .210/.212 |
| skew | 2.6 | .7/.6 | 2.3/2.2 | 2.0/.6 | 1.9/2.3 |
| Ri < .25, % | 12.3 | 14.3/14.7 | 12.2/12.6 | 7.6/7.9 | 12.8/13.1 |
| roughness spread, K | .075 | .063/.060 | .085/.082 | .104/.093 | .066/.068 |

| 0-2 km | sondes | now | (a) | (b) | (c) |
|---|---|---|---|---|---|
| steep % | 7.7 | 15.9/15.7 | 14.2/14.2 | 6.5/6.4 | **7.4/7.7** |
| rms 100 m, K | .364 | .350/.332 | .355/.360 | .345/.363 | .333/.341 |
| skew | 3.3 | .6/.5 | 1.8/1.9 | -.1/.9 | 2.3/2.3 |
| Ri < .25, % | 24.6 | 26.7/26.2 | 26.0/26.0 | 22.7/21.8 | 27.0/26.9 |
| roughness spread, K | .223 | .182/.166 | .199/.200 | .251/.275 | .183/.191 |

- (c) minus sondes, 95 % range over flights: 2-10 km -.22 to +.10 and -.16 to +.15 points; 0-2 km -.60 to +.11 and -.42 to +.31.
- (c) holds by zone (<30, 30-60, >60 degrees), 2-10 km, seed 2: sondes 1.85/1.74/1.04, (c) 1.89/1.71/.86, now 8.5/8.8/5.6.
- My (a) has skew but no true floor, because T' is drawn without knowing the background. A floor that knows the background is already law (c).

**2.3 Side effects of (c).**
- Finest scales, rms of the 10 m second difference: 2-10 km sondes .032, now .018, (c) .032 K; 0-2 km .075, .038/.036, (c) .077/.085. Read as step statistics; I did not compute a 10-50 m spectrum.
- Largest 10 m step at 2-10 km: sondes 2.9 K, (c) 2.0-2.1 K. The 99.9 % step is .35-.36 against .32 K.
- Tie to shear (correlation of layer strength with log shear^2 inside a layer, 2-10 km): sondes .16, now .43, (c) .12-.13. Today's tie is too strong by this measure, but smoothing and noise in the sondes' wind lower the .16.
- T' at the model heights: at most 5e-15 K. Members bit-identical for M = 1 and 7 against 100.
- Time at 100 members on 4 threads: (c) 39-41 ms, today's T' step 277-292 ms in the same script. (c) replaces it, so it should not add time. This is the T' step alone, not the full call.

**2.4 Ceiling with the members' own T (first member of each of 504 b5 cases of 2019, arm I s100 / s200).**

| steep % | sondes, raw | line, same-case balloons | line, members | now | (c) | surplus removed |
|---|---|---|---|---|---|---|
| 2-10 km | 1.6 | .11 | 2.3/2.2 | 7.8/7.8 | 3.0/3.0 | 78 % |
| 0-2 km | 7.7 | 4.1 | 8.8/8.8 | 14.9/15.0 | 10.1/10.2 | 66 % |

The members' straight line is already too steep before any T'. That part belongs to iss.12 / dr.25. The raw sondes and the b5 cases are different sets, so read the percentages as rough.

**2.5 Verdicts.**

| Item | Best share it could give | Verdict |
|---|---|---|
| (a) skew only | about 40 % of the surplus at 2-10 km, 20 % at 0-2 km | KILL |
| (b) today's draw x distance | overshoots: .6 % against 1.6 %, rms 13-18 % low, low Ri 7.6-7.9 against 12.3 | KILL |
| (c) at 2-10 km | all of it on sonde columns, 78 % on members | **Candidate** |
| (c) at 0-2 km | all of it on sonde columns, 66 % on members | WAIT for the refit: rms ratio .91 / .94 misses mr.49's own .95 |

## 3. What could make it wrong
- **2019 was not fully clean.** I ran a first version of (c) on 2019 (steep 3.0 %), then added tau and finer values of e, fitted again on 2017-18 only, and judged 2019 a second time. The grid of constants never saw 2019, but the choice to refine did. Hence new seeds and, where they exist, other sondes in the screen.
- **Seed scatter at 0-2 km.** The draw has a heavy tail: rms .333 and .341 K on 2019, .377 K on half the fit sondes (sondes .366). One fit seed is too few; use 8.
- **Low Ri at 0-2 km:** 27 % against 24.6 %, and on arm I members 24.1 % against 22.6 % now. With the sondes' own wind (c) gives 26.0-26.4 %, so part comes from the wind draw. beta = .3 lowers it by only .2-.3 points; I saw that on 2019, so do not choose beta by it.
- **Where the straight line is itself past the adiabat,** N_j = 0 and only the e part is left: rms .046 K against .098 K in the sondes below 1 K/km at 0-2 km.
- Saturated layers follow the moist adiabat. No humidity here, so cloud layers were not checked.
- `_check()` and `tests/test_0m9_subgrid_t.py` hold the band rms to `T_A`. That is true by scaling for "sheet" only; "theta" needs its own test.

## 4. Next experiment
Pass rule is in part 8 of the blueprint, written before the run. Build note: the T' value at a level must be the sum of the steps strictly **below** it (`cumsum(step) - step`). A plain `cumsum` puts the next layer's first step on the model height, up to 3 K; my first version had this fault and the node test caught it.

Prototype core (K = 1000 levels below 10 km; `sm` = mean per layer, spread back to its levels):
```python
q = Tl[:, NODE[:ns+1]]; bg = np.maximum(np.diff(q, axis=1)/np.diff(H)[:ns] + GAMMA_D, 0)[:, SEG]
s2 = np.gradient(u,FINE,axis=1)**2 + np.gradient(v,FINE,axis=1)**2      # then 5-level centred mean
l = np.log(s2 + 1e-6); l -= sm(l)
w = np.exp(s*np.exp(tau*h[:, SEG])*ar(z1, L) + beta*l); w /= sm(w)      # z1, z2, h from the member's own stream
a = e*ar(z2, 30); step = bg*(w-1)*10 + a - sm(a)
tp = np.cumsum(step, 1) - step                                          # zero at every model height
```

### Blueprint (passes `check-blueprint`)
#### 1. id_and_title
- id: tprime-theta-layers
- title: Subgrid T' as stable sheets and mixed layers in potential temperature, sized by the layer's own distance to the dry adiabat

#### 2. target_bottleneck
- target: iss.55, share of 100 m steps steeper than the dry adiabat after T' (2-10 km first, then 0-2 km)
- gap: 2019, 600 raw sondes: 2-10 km sondes 1.63 %, per-member T' now 8.2 / 8.4 % (seeds 2 / 3); 0-2 km sondes 7.7 %, now 15.9 / 15.7 %

#### 3. thinking_move
- move: ASSUMPTION_DELETER: today's sheet has one size per band for every layer (T_REF, T_A); delete that. The sondes' 100 m step is about half of what the layer has left to the adiabat, so T' must multiply the layer's stability, not add to temperature

#### 4. exact_math_and_mechanism
- equation: per layer j between model heights, N_j = max((T_{j+1}-T_j)/dz_j + g/cp, 0); w_i = exp(s exp(tau h_j) a_i + beta l_i) / layer mean of the same; step_i = 10 m * N_j (w_i - 1) + e (b_i - layer mean b); T'(level i) = sum of the steps strictly below i. a, b = unit AR(1) with length L and 30 m, h_j unit normal per layer, l_i = log(50 m mean shear^2) minus its layer mean. (s, L m, beta, e K, tau) = (1.1, 70, .15, .007, .6) at 0-2 km and (.8, 40, .15, .007, .3) at 2-10 km
- shapes: u, v, Tl (M, 1800) in; T' (M, 1800) out, zero at the model heights and from 10 km up; ten constants
- fixes: FIXES. The potential temperature step is N_j w_i with w_i > 0, so the layer part cannot pass the adiabat by construction; only the small e part can, as in the sondes. Nothing is clipped after the draw and the model-level values are not touched

#### 5. code_insertion_point_and_shipping
- insertion: tempest_arknet/subgrid.py:254 (a second law beside member_tprime, own fixed stream per member), called from tempest_arknet/subgrid.py:277 in add_members
- flag: T_LAW = "sheet" (default, bit-identical to today) or "theta"
- onnx: none, numpy after the network
- bundle_mb: 0.001
- latency_ms: 41 at 100 members, in place of the present T' step
- parity: member 0 bit-identical for M = 1, 7, 100 (checked in the prototype for 1 and 7 of 100); T' at the model heights below 1e-9 K; flag off bit-identical

#### 6. graveyard_clearance
- nearest: fr5-rotary-10-18km-subgrid (KILL_UNTESTABLE) and fixed-subgrid-scale (in code)
- difference: the first is a wind law above 10 km; the second fixes the scale over members and keeps one size for all layers. This one changes what the size depends on, below 10 km, and is judged on raw sondes

#### 7. falsifiable_prediction
- metric: 2-10 km share of 100 m steps steeper than the adiabat falls from 8.2-8.4 % to 1.4-1.9 % on 2019 sonde columns, and from 7.8 % to about 3.0 % on arm I members
- flight: fewer false overturning layers on the way up, so less false convective turbulence for a rocket and a truer sound-speed profile; 10 m temperature steps get larger, as in balloons
- why: 86 % of the surplus sits in layers less than 3 K/km from the adiabat, where the draw is 1.4-2.5 times too large

#### 8. discriminating_screen_2019_21
- data: gx21_raw_t: refit on all 2017-18 sondes with 8 seeds, judge once on 2019 with four new seeds (4, 5, 6, 7), 600 sondes other than permutation seed 0 where they exist; plus arm I s100 and s200 members of the 2019 b5 cases
- hours: 0.3 CPU
- pass: at 2-10 km steep share within .5 points of the sondes on all four seeds, 100 m rms ratio .95-1.05, second difference at 10 m ratio .85-1.15, share of Ri < .25 not above today's, spread of roughness nearer to the sondes than today
- fail: any of these at 2-10 km fails: keep "sheet". 0-2 km is judged apart by the same rules, with steep share within 1.0 point; if only 0-2 km fails, ship "theta" at 2-10 km alone

## 5. Not checked
Humidity split, sensor lag, a true 10-50 m spectrum, more than one member per case in the ceiling, the full one-call time, density and pressure after `_put_t`, and 10-18 km (T' is zero there). The ideas file was searched only for "sheet", "0m9", "fr10", "skewed" and "subgrid". No repo file was changed and no 2022-23 score was made.
