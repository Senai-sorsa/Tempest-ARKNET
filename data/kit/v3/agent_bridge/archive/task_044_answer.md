# Answer to task_044

answered 2026-12-26 02:02; check it before use

## 1. Answer
Q1: the old spread line cannot separate the two laws (a coin flip); a stricter pooled line can. Q2: 0-2 km WAIT (two faults of opposite sign; refit with constants by height, `sheet` stays there). Q3: the wind draw holds the rest of low Ri; a one-term stability gate cures it across station halves (one blueprint below).
Q4: 18 km join KILL: the served 19-34 km link already takes u, v, T at 16, 17, 18 km, and adding them again returns 0 points.

## 2. Evidence
Data for Q1-Q3: 800 fit-station balloons of 2017-18, 53 stations, new seeds from 20 on, CPU, printed only. **The judge half was not opened.** Ranges are over stations.

**Q1. Spread at 2-10 km (balloons .0703, station sd .0033)**

| law | 8 seeds, mean log ratio | seed sd | station sd |
|---|---|---|---|
| sheet | -.029 | .058 | .039 |
| T' law | -.019 | .035 | .069 |
| T' law, tau = 0 | -.165 | .027 | .070 |

- The law is nearer than the sheet in 4 of 8 seeds, so a right law passes "every one of 4 seeds" about 6 % of the time. 800 balloons cannot tell the two by width.
- The law's seed noise is smaller than the sheet's. It comes from tau * h (random patchiness per layer), and that part is needed: without it the spread is about 15 % too small.
- What does separate them is whether the right flight is rough. Correlation with the balloon's own roughness, one seed / mean of 8: law .455 / .563, sheet .247 / .433. CRPS of the flight's own roughness, law against sheet: **-7.5 % [-14.2, -1.3]**, in logs -9.6 % [-15.2, -4.0].
- **Proposed line, 8 seeds pooled:** (a) |mean log spread ratio| <= .10, and (b) CRPS of each flight's own roughness better than the sheet, range clear of 0. Approximate power from the station sd above: (a) passes the law about 83 %, and falsely passes the tau = 0 law about 18 %; (b) z about 2.3 raw, 3.3 in logs, so use logs. The sheet cannot pass (b).
- Attack on my own line: it was written after a miss, on the stations that missed. Pooling seeds is a loosening. Part (b) is an added demand and the old rule had nothing like it. It is only fair if it is fixed in the rule file before the judge half is opened. The other old lines stay.

**Q2. 0-2 km, law / balloon ratio by height and surface inversion (22 % of flights)**

| cell | 100 m rms | 10 m roughness | steep | low Ri |
|---|---|---|---|---|
| 10-300 m, inversion | .89 | .89 | .92 | .83 |
| 10-300 m, none | **.63** | **.42** | 1.04 | .99 |
| 300-1000 m, inversion | 1.01 | 1.27 | 1.12 | .92 |
| 300-1000 m, none | .91 | 1.20 | .94 | .97 |
| 1-2 km, inversion | 1.11 | **1.68** | 1.36 | 1.29 |
| 1-2 km, none | .98 | **1.45** | .97 | 1.31 |

- Below 300 m without an inversion the layer sits near the dry adiabat, so a law that multiplies the layer's own step has nothing to multiply. Above 1 km the sheets are too thin.
- One constant more is not enough. Three sub-bands (split 300 m and 1 km) with e .014/.005/.002, L 70/100/160 m, s 1.1 give 10 m roughness 1.08/1.13/.99/.90 and low Ri -.07/-.21/-.47/+.02 against the sheet, steep still within 1 point. The 100 m rms still reads .87 on one of four seeds, from seed noise. These numbers are in-sample.
- The sheet is worse in nearly every cell (steep 5-7 times the balloons at 300-2000 m), so "keep the sheet" is a rule outcome, not a better law.
- Not checked: sun up or down (the file has no hour; I used the inversion instead) and sensor lag.

**Q3. Low Ri at 2-10 km, parts swapped (balloons 12.14 %)**
- Law wind + law T 13.28 (+1.14 [.06, 2.17]). Balloon wind + law T 11.72 (-.42 [-.83, -.02]). Balloon wind + law T drawn from the law wind 12.76 (+.62 [.27, .99]). Law wind + balloon T 15.23 (+3.09 [2.20, 4.01]).
- Detail wind, law / balloon, by the layer's distance to the dry adiabat (<1, 1-2, 2-3, 3-4, 4-6, >6 K/km): 1.09, 1.14, 1.09, 1.06, .96, .95. The present state term does contain log N2, but is too weak at the unstable end.
- **Gate tested across halves** (fit on one half of these stations, read on the other, 4 seeds): low Ri 13.40 -> **11.87**, change -1.53 [-1.79, -1.29]; against the balloons +1.26 [.20, 2.26] -> -.27 [-1.39, .84]. Shear rms ratio 1.013 -> .982, peak per flight 1.001 -> .987, steep 2.04 in both. Slopes .110 and .077 in the two halves.
- A stronger beta is not the cure: beta 0/.15/.3/.45 gives low Ri 14.25/13.60/13.18/12.99 but steep 1.99/2.05/2.18/2.37.

**Q4. 18 km join (iss.19, iss.22)**
- `tempest/output/strat_ext.py` `TOP_M` = 16, 17, 18 km, and `features()` takes u, v and T at all three. `_balloon_inputs` in `tempest_arknet/api.py` passes each member's own values.
- 230 stations, 106,032 columns 2005-21, locked stations left out. Linear fits through 2018 on half the stations, read on the other half in 2019-21. Share of the variance left after place, season and QBO, mean over 19-24 km:

| belt | 18 km only, T / wind | 16-18 km, T / wind | served link, T / wind | served + 16-18 km again | served + 16-18 km + 4 lower layers |
|---|---|---|---|---|---|
| < 25 | 6.3 / 9.5 | 7.2 / 10.0 | 31.5 / 50.3 | 30.4 / 49.9 | 29.5 / 49.7 |
| 25-55 | 39.7 / 46.6 | 40.4 / 48.6 | 60.7 / 61.9 | 60.6 / 61.9 | 61.3 / 62.5 |
| > 55 | 81.1 / 74.3 | 81.9 / 75.6 | 89.6 / 84.6 | 89.0 / 83.8 | 89.0 / 84.9 |

- The state at 16-18 km matters a great deal, but it is already used. The best extra is +.6 points, far below your 5 %.

**Verdicts**

| part | verdict | best case |
|---|---|---|
| spread line | rule change, before the judge half | none in score, a readable test |
| 0-2 km | WAIT, refit in three sub-bands | 10 m roughness from 1.05-1.24 to .90-1.13 |
| low Ri | CANDIDATE, blueprint below | the whole +1.26 points |
| 18 km join | KILL | .6 points of variance |

#### 1. id_and_title
- id: subgrid-wind-stability-gate
- title: Sub-grid wind size follows the layer's own distance to the dry adiabat, 2-10 km
#### 2. target_bottleneck
- target: Share of 100 m layers with Ri < .25 at 2-10 km (iss.55, mr.49)
- gap: 13.40 % with the T' law and the mr.49 wind against 12.14 % in 800 fit-station balloons, +1.26 points [.20, 2.26]
#### 3. thinking_move
- move: ASSUMPTION_DELETER: drop the assumption that the state size of the sub-grid wind is already right in weakly stable layers
#### 4. exact_math_and_mechanism
- equation: g_k = exp(c1 * ln(clip(1000 * (dT_k/dz + g/cp), 1, 10) / 3) + c0) at 2-10 km, 1 elsewhere; u'_k = g_k * u'_k(old), v' the same; c1 = .089, c0 = -.047 (800 fit-station balloons 2017-18)
- shapes: T (n, 44) -> g (n, 43) -> detail (n, 2, len(FINE)); zero at every model height as before
- fixes: FIXES the law of the raw sub-grid draw; the old detail is 1.09-1.14 times too large below 3 K/km and .95 above 4 K/km
#### 5. code_insertion_point_and_shipping
- insertion: `tempest_arknet/subgrid.py:201`
- flag: key "stab" in the law dict, absent in MR49_LAW, so the default draw stays byte-equal
- onnx: none, the change is outside the net
- bundle_mb: 0
- latency_ms: 1
- parity: numpy only; one test that no "stab" key gives the same bytes and that detail is 0 at the model heights
#### 6. graveyard_clearance
- nearest: film-ri-shear (V4 B6-01), m5-hard-ri-cone
- difference: Those change the wind at the model heights or cut thin low-Ri layers; this one scales only the detail between model heights by at most about 10 %, leaves every CRPS at the model heights unchanged and cuts no layer
#### 7. falsifiable_prediction
- metric: Low Ri at 2-10 km falls by 1.5 points (1.29-1.79) and lands within 1 point of the balloons; total 100 m shear rms moves by less than 4 %
- flight: Fewer false turbulent layers in the 2-10 km ascent, peak shear per flight unchanged within 2 %
- why: The wind side holds the excess: law wind with balloon T gives +3.09 points, balloon wind with law T -.42
#### 8. discriminating_screen_2019_21
- data: Judge stations (the other half), 2019 only, inside 2019-21, opened once together with the T' law; constants frozen from 2017-18
- hours: 0.1
- pass: 8 seeds pooled: |low Ri - balloons| smaller than without the gate with the station range of the paired change clear of 0, 100 m shear rms ratio .95-1.05, mean peak shear per flight ratio .95-1.05, steep within .5 point
- fail: Any one line missed; the gate is dropped and the T' law is judged without it

## 3. What could make it wrong
- The gate was tested across halves of the *fit* stations, on the same 800 balloons that showed me the fault. The form was chosen on all of them; only its two constants were held out.
- All T' tests use the balloon's own values at the model heights. With the net's values the layer stability has its own error; not checked.
- Power figures for the spread line are a normal approximation, not a simulation of the full rule.
- Q4: the served link was trained on 1991-2022, so it saw these stations and years and its own column is flattering. That could also hide some of the extra. The linear fit alone gives 16-18 km over 18 km only +.7 to +2.0 points, which points the same way. I tested the mean only, not the size of the noise.

## 4. Next experiment
Write into `rule_theta.md` **before** opening the judge half: the 2-10 km law alone, 8 seeds pooled, lines steep / rms / 10 m roughness / Ri as now, spread replaced by (a) and (b) in logs. Judge two arms in that one opening, the law and the law + gate, with the blueprint's pass line for the gate. If the law fails, the gate is not read. CPU, about 6 minutes, no disk. 0-2 km keeps the sheet until its own refit.
