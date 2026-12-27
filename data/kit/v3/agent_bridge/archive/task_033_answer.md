# Answer to task_033

answered 2026-12-25 18:45; check it before use

# task_033: thin temperature spread (iss.49, iss.50) and the wind-stability loss

## 1. Answer
1. **iss.49 and iss.50 do not share one cause.** iss.49 is mostly the fine-tune, plus a small loss of false spread from the clean bank. iss.50 is a target 2-3 % too narrow at 6-12 km, and the net itself at 12-18 km in later years.
2. **One cure is worth a CPU count:** tie the T departure at 6-12 km to the row's own state (`depart-temp-tie-6-12km`, below). It can give about 2 % spread poleward of 60 deg and .6 % at 30-60 deg. That is too small for a GPU run of its own: carry it in the next base run if the count passes.
3. **A loss that sees the 10 m wind-stability link exists (design in D), but do not train it yet.** The target holds so little of the link that a perfect loss would stop at about -.08 on training rows. Repair the target first (task_034).

## 2. Evidence

### A. iss.49 and iss.50 split by cause
"New" = computed today. The rest is from tasks 014 and 016.

| Cause | iss.49, T 6-12 km | iss.50, poleward of 60 deg |
|---|---|---|
| Target: missing link between departure and row (new) | +.6 % spread at 30-60 deg (.999 -> 1.005); not a shortage within 30 deg | **+2.0 % at 6-12 km** (.974 -> .994); nothing missing at 1-6 km (1.009 [.998, 1.019]) or 12-18 km (1.019 [1.011, 1.030]) |
| Target: clean site bank | outside share +.009 to +.028 over both seeds; error/spread 1.056 -> 1.086 | not split |
| Target: factor 1.4 and its fade | keeps 30-60 deg level: without it, all rows drawn, .983 [.978, .988] | same: .963 [.954, .972]; the fade starts at 16 km, outside the gap |
| Loss (layer terms) | none: 1.056 -> 1.063, outside share .132 -> .133 | not separated: the seven-layer range goes 1.03-1.10 -> 1.06-1.16 between nets that also differ in bank |
| Net against its own target | 1.020 [1.008, 1.030] on training rows, 1.039 [1.028, 1.051] on 2019-21 | 6-12 km 1.022 / 1.037; **12-18 km 1.030 on held-out rows, 1.097 [1.036, 1.153] on 2019-21** |
| Inputs | no sign of recall in the base net (training 1.020, held out 1.023) | the later-year rise at 12-18 km is not explained |
| Fine-tune | **largest: 1.086 (siteT10 base) -> 1.138 / 1.148 (arms C / E), 1.104 (G)** | arm I at 12-18 km 1.110 -> 1.069, paired -.040 [-.062, -.015]; second seed 1.063 |

**Is the spread that the clean bank costs real?** No, it is mostly station bias. Station offset against station-minus-terrain height has a slope of -6.8 / -4.5 / -2.9 K/km. The honest offset for an unseen pad is about .3 K, which moves a 3.44 K spread by .4 %. Do not put it back.

### B. Does drawing T without the row's state narrow the target?
Yes at 6-12 km, no elsewhere as a rule. Slope of the departure on the row's own ERA5 T, same level, within station and month, launches through 2018:

| | 0-1 km | 3-6 km | 6-12 km | 12-18 km |
|---|---|---|---|---|
| within 30 deg | -.072 [-.095, -.050] | +.016 [.010, .021] | +.022 [.017, .026] | -.044 [-.061, -.032] |
| 30-60 deg | -.015 [-.022, -.009] | +.005 [.004, .007] | **+.026 [.024, .028]** | +.017 [.014, .020] |
| above 60 deg | +.004 [-.004, .013] | +.008 [.005, .010] | **+.030 [.027, .033]** | -.002 [-.006, .002] |

- A positive slope means an independent draw is too narrow. At 6-12 km it costs 1.6 / 2.4 / 2.8 % of spread before the factor 1.4 pays part of it back.
- A negative slope (tropical 0-1 km and 12-18 km) means the draw is too wide.
- Target spread over balloon spread, today -> tied, fitted on half the places and read at the other half:

| 6-12 km | through 2018 | 2019-21 |
|---|---|---|
| 30-60 deg | .999 [.993, 1.006] -> 1.005 [1.000, 1.012] | 1.006 [.996, 1.018] -> 1.009 [1.000, 1.018] |
| above 60 deg | .974 [.966, .983] -> .994 [.986, 1.003] | .979 [.967, .997] -> .999 [.989, 1.015] |

### C. The two cures
1. **Tie T at 6-12 km to the row (blueprint below).** Largest gain about +2 % spread poleward of 60 deg, +.6 % at 30-60 deg.
2. **Less recall in the fine-tune.** Largest possible gain is the 2-6 % between base and fine-tuned nets. Arm I already reaches it for iss.50 on two seeds and mr.84 tests the noise numbers, so I propose no new arm.

#### 1. id_and_title
- id: depart-temp-tie-6-12km
- title: Tie the temperature departure at 6-12 km, poleward of 30 deg, to the row's own ERA5 profile

#### 2. target_bottleneck
- target: spread of T at 6-12 km poleward of 60 deg (iss.50), smaller part at 30-60 deg (iss.49)
- gap: the training target holds .974 [.966, .983] of the balloons' T spread there on launches through 2018 and .979 [.967, .997] on 2019-21, although its random part is already enlarged 1.4 times

#### 3. thinking_move
- move: ASSUMPTION_DELETER. Deleted assumption: the departure does not depend on the row. A random-day departure can add variance but never covariance; balloon T anomalies are 2-3 % larger than ERA5's, so part of the departure must be computed from the row

#### 4. exact_math_and_mechanism
- equation: T* = T_era + cell mean + r(z) W_zone P x(row) + F(z) e, with x = the row's standardised u, v, T anomaly, P = 20 leading patterns, e = residual departure of a random launch of the same zone and month, r(z) = 0 below 5 km, 1 from 6 to 12 km, 0 above 13 km and 0 within 30 deg
- shapes: x (B, 132), P (20, 132), W (6, 20, 132), output (B, 44) for T; the same table as dr.14
- fixes: FIXES. var(T*) gains 2 cov(d, T_era), the term now missing; the target itself is corrected, nothing is inflated at serving time

#### 5. code_insertion_point_and_shipping
- insertion: docs/ideas/deep_research_2026-12-21/scripts_pregrace_spec/fit_depart_cond.py:115-117, the ramp that now multiplies T by 0, plus the matching residual bank; tempest/generator/train.py:643-658 (depart_cond_shift) needs no change
- flag: existing depart_cond and depart_bank keys pointing at the new pair of files, default off
- onnx: unchanged
- bundle_mb: 0 added (training only)
- latency_ms: 0 added (training only)
- parity: with r = 0 the table and bank must equal the current w12f files bit for bit

#### 6. graveyard_clearance
- nearest: depart-cond (dr.14), used for wind above 12 km only; its T part was never trained
- difference: T only, 6-12 km only, poleward of 30 deg only; no change of the 1.4 factor and no width arm

#### 7. falsifiable_prediction
- metric: error/spread of T at 6-12 km poleward of 60 deg falls by .015 to .02, at 30-60 deg by about .005; CRPS moves less than its seed noise (.3 %)
- flight: a polar winter launch with a cold upper troposphere: the served column's 5-95 % band widens at 6-12 km and nowhere else
- why: the target spread goes from .974 to .994 of the balloons' there and from .999 to 1.005 at 30-60 deg

#### 8. discriminating_screen_2019_21
- data: real departure tables on the site-cleaned bank, fit through 2018 on half the places, read on 2019-21 at the other half; CPU count, no training
- hours: 0.2
- pass: target/balloon T spread poleward of 60 deg at 6-12 km rises by at least .012 with a range clear of 0 and stays at or below 1.01; 30-60 deg stays at or below 1.015; T step between levels within 2 % of today's; every other cell unchanged
- fail: any line missed closes the idea; no other height range or factor is tried

### D. Loss term for 10 m wind and stability
**Form.** a = 10 m speed / 3.62 m/s, b = (T at 1 km - T at 10 m) / 4.49 K, both sds fixed from training rows. Term = mean of the fair CRPS of a + b and of a - b. This is the `layer_cross` form, which did teach the v-T link. Speed is not linear, so it needs its own function beside `layer_cross_matrix`. Score it against the same target as `layer_cross` (departures in, before the splice). **Weight .6**, as `layer_cross`.

**Does the loss see the link?** 2,500 land rows at night, `mr33_lx6_lw3`, 16 members. Each row's 10 m speeds are re-paired with stability, so both margins stay the same:

| Member link | -.003 | -.087 | -.171 | -.255 | -.418 | +.165 |
|---|---|---|---|---|---|---|
| Change of the term, % | 0 | -.020 +- .055 | +.064 +- .100 | +.244 +- .145 | +.891 +- .239 | +.277 +- .102 |
| Placebo target, link broken | 0 | +.026 | +.110 | +.299 | +.984 | +.231 |

- **Yes.** At weight .6 the largest move changes the loss by .34 %. Today's loss changes by less than .005 % (task_027).
- **But the best point is only about -.06 to -.09,** because that is what the target holds: -.081 with departures, -.131 for ERA5 alone. The net has -.035. The gain from getting there is not separable from 0 on 2,500 rows.
- **A clean ERA5 target does not help:** its best point is no stronger, and it would pull spread down.

**Does it feed on station means or the daily cycle?** No sign of it. Each row is scored given its own inputs, so means cancel. The placebo keeps every row's mean and breaks only the link, and there the best point is 0. A pooled correlation of raw values would be misled: it reads -.001 on the same rows. By day the target link is -.058 and the term is as flat (-.005 +- .084 % at link -.091).

**What the target must reach first.** Night link within station and month at balloon places, through 2018: balloons -.204 [-.265, -.144], ERA5 -.166 [-.247, -.094], today's target -.128 [-.175, -.085], full dr.14 tie -.140 [-.188, -.090].

## 3. What could make it wrong
- My target counts use the **uncleaned** pairs, 1991-2021, not the shipped bank file. In the tropics they give a target far too wide (1.195 at 6-12 km), which old sondes and site offsets inflate. Do not read the tropical target width from this table. The blueprint's screen repeats the count on the real bank.
- Only launches complete to 18 km count (30 % of those read). Polar ones are the calmer days.
- The table in A mixes three measures (target/balloon spread, error/spread, outside share), so its rows do not add up.
- The ranges for the balloon night links overlap: "today's target is weaker than balloons" is likely, not proven. My 2019-21 link ranges failed to compute, so I give none.
- Re-pairing speeds shows what the loss rewards, not what training will find.
- Not checked: gradient size of the new term in a real training step, arm I's effect on iss.49, and why polar 12-18 km worsens in later years.

## 4. Next experiment, pass rule first
1. **CPU count of the blueprint** (section 8 of it). If it passes, put the files in the next base run; no run of its own.
2. **Loss term, on hold.** Gate to open it: a target whose night link at balloon places is -.17 or stronger with 10 m speed CRPS no worse. Then one seed on the `stack_base` recipe, weight .6, raw, 2019-21:
   - night link minus the base's is -.05 or stronger with a range clear of 0, on Main's reader with station means out;
   - night link itself is at least half of the balloons' on the same reader (-.07);
   - day link moves by less than .05;
   - 10 m speed CRPS and night calm share no worse with a clear range, and no other cell more than 1 % worse.
   - **Any line missed closes the loss route to this link.** No second weight is tried.
