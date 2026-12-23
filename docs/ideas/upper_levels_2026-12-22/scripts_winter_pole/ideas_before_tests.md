# Ideas for the winter-pole mean, 36-76 km (written before any test; draw in p0_draw.log)

Faults first: (F1) the 18-34 km column of one site does not fix the wave phase and the vortex strength above 36 km; (F2) the served v is a fixed climatology;
(F3) after a warming the stratopause breaks and re-forms at 70-80 km and comes down for weeks: the season's mean is wrong for a month; (F4) the mean of two states (inside / outside the vortex) is a state that never happens.
Mode: C = any date, no live data. N = now-cast with recent observations or analyses. F = forecast (needs forecast fields).

| # | From | Idea | Mode |
|---|---|---|---|
| 1 | river flood routing | A warming's trace travels down from 80 to 30 km at a known speed: the satellite T of 10-30 days ago at a level ABOVE predicts today's level below (shifted-height predictor instead of the same level). | N |
| 2 | muscle fatigue and recovery | Days since the last wind reversal at 60 deg, 10 hPa, with a build-up and a recovery curve per level (raised stratopause). One number per hemisphere and day, taken from the record of past warmings: for past dates this is a fixed table. | N; C for past dates only |
| 3 | dam release rules | Threshold, not slope: waves reach the upper levels only while the wind below is westerly and not too strong. Product terms (wave x wind window). | N |
| 4 | tornado outbreak analogs | Ten past dates whose polar state (waves 0-2 at 10 and 1 hPa) looks most like today's; their upper-level departures, turned to today's wave phase. | N |
| 5 | epidemic waves between cities | Sites upstream catch it first: with a wave moving round the pole, the state 5-10 days ago at another longitude is today's state here (shift the old field by the fitted phase speed before use). | N |
| 6 | double-entry bookkeeping | Debit and credit: polar warmth at 40 km is paid by cold at 65-75 km. Force the T correction to keep the column's known total (opposite sign above), one amplitude per day. | N |
| 7 | pulsar timing arrays | Many noisy clocks see one common wave: fit the hemisphere's waves 0-3 at 36-76 km from the 18-34 km columns of ALL stations of the day (inverse problem), then read it at the site. | N |
| 8 | credit default contagion | Warmings cluster: chance of being in the disturbed state from the calendar, QBO phase and solar cycle; draw the state first, then the column, so members are inside OR outside. | C |
| 9 | glacier surge cycles | Slow build-up, sudden release: accumulated heat flux of the past 40 days as predictor of the top. | N |
| 10 | traffic jam propagation | The jam runs backwards: the critical level moves down while waves move up. Predict the height of the T maximum (stratopause) as one number and shift the profile, instead of 21 separate corrections. | N |
| 11 | forest fire spotting | Jumps ahead of the front: the other hemisphere and the tropics (cooling opposite the pole) as remote predictors. | N |
| 12 | bus bunching | Waves 1 and 2 catch up with each other and make a burst: phase difference of waves 1 and 2 as predictor. | N |
| 13 | reversed: height is the coordinate | Work in distance from the vortex edge: temperature and wind as function of (level, wind-speed contour) and not of latitude. | N |
| 14 | reversed: each launch is alone | The net's own misses at the same latitude and wave phase 10-30 days ago, carried forward with a fitted fade. | N |
| 15 | own | Late analysis: the free late ERA5 (about 5 days behind) already holds 36-76 km. Use its T, u, v AT the site and height 5, 10, 15 days ago; weight by height fitted against satellites, so that its model drift above 60 km gets weight zero. | N |
| 16 | own | The day's analysis or a 1-10 day forecast field at the site as a second estimate next to the net, weights by height fitted against satellites, never against the analysis itself. | N (lag 0) / F |
| 17 | own | Wave-only v: the zonal mean of v is about zero, so v at the pole is all waves 1-2: turn the served fixed climatology of v by the day's wave phase at 10 hPa. | N |
| 18 | own | Balance wind of last satellite pass: u and v from MLS heights 10 days old, faded, in place of the climatology layer in u and v. | N |
| 19 | crossed 8 x F4 | Two climatologies (strong / weak vortex) and a mixture, weight from the member's own 18-34 km column. | C |

Ranking side by side (new information? / fault size / minutes?)
 A: 15, 16, 14, 1, 2 (new, large, cheap; the ceiling study measures all five at once by lag)
 B: 18, 17, 7 (new, v only or needs lag 0)  ·  8 and 19 (no new information, spread only, but the only ones open to mode C)
 C: 3, 9, 12, 13 (functions of the same 10 hPa state: judged by whether a small tree/net beats the linear fit)  ·  4 (same information as the ridge)  ·  5 (covered by lagged waves with free phase)  ·  6, 10 (constraint, no information)  ·  11 (weak, known r about .3)
Tests chosen before seeing any score: T1 = ceiling with 2, 14, 15, 16 and lagged satellite as separate sets; T2 = best live set as a real corrector on independent references; T3 = idea 1 (shifted height); T4 = 18 + 17 for v; T5 = 19 for mode C.
