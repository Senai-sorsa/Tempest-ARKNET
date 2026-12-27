# Answer to task_034

answered 2026-12-25 18:54; check it before use

# task_034: shift + direction for the ground wind (iss.47), and the wide pick (dr.25)

## 1. Answer
- **Part A: SURVIVES, with four changes.** The gain holds over the whole profile, but the form at x.75 fails your own strong-wind line. One small change repairs it: let the left-over grow with the row's ERA5 10 m wind.
- **Part B: build it, and re-centre T.** Most of the T loss at 1-3 km looks like a cold shift from the pick. Subtracting one mean profile per zone takes it from +1.6 % to +0.2 % and leaves the layers as they are.

## 2. Evidence
Set-up: land places, no locked station. Shift and donors are fitted on half of the places, 1995-2018, and judged on the other half, then swapped. 8 draws, departure on 70 % of rows, 1000 station resamples. This is my own rebuild of the target, not `depart_tables`; its "today" gives night calm .200 on 2019-21, as yours does.

### A1. Whole profile (your question 1)
Change in fair speed CRPS against today, %, 2019-21, 61,759 flights, 655 places:

| form | 10 m | 50 m | 100 m | 200 m | 500 m | 1000 m |
|---|---|---|---|---|---|---|
| shift alone x.75 | -8.3 | -21.9 | -14.9 | -5.0 | -3.5 | 0.0 |
| direction alone (today's fade) | -3.9 | -10.4 | -6.8 | -1.1 | -0.2 | +0.4 |
| **both x.75** | **-10.7** [-11.9,-9.6] | **-23.8** | **-16.4** | **-5.9** | **-3.7** | +0.3 [-0.1,+0.7] |

| 10 m, 2019-21 | night calm | day calm | sd u,v | speed bias | share >10 m/s | 10-100 m step / balloons |
|---|---|---|---|---|---|---|
| balloons | .375 | .304 | 1 | 0 | 1 | 1 |
| today | .200 | .191 | .98,.99 | +.28 | .43 | 1.029 |
| shift alone x.75 | .227 | .208 | .94,.94 | +.13 | .35 | .967 |
| direction alone | .264 | .242 | .94,.94 | +.07 | .38 | .960 |
| both x.75 | .271 | .244 | .93,.93 | +.03 | **.37** | .956 |

- The same forms on the other places for 1995-2018 (209,242 flights): night calm .195 -> .263 (+.068 [.065,.071]), speed CRPS -8.8 / -20.7 / -15.6 % at 10 / 50 / 100 m, share >10 m/s .39 -> .36, sd .90,.90.
- No tested level up to 1000 m gets worse in wind. At 2000 and 3000 m (smaller run) speed is flat; u at 3000 m is +0.9 % [+0.2,+1.5], so watch it.
- Turning from 10 to 500 m: balloons 32.0 degrees, today 24.4, both x.75 27.2 (smaller run, 19,467 flights).
- T uses the same donor. Direction donors cost T +0.7 % [.3,1.0] at 500 m and +0.5 % [.2,.9] at 1000 m; nothing clear at 10-200 m.

### A2. Is anything counted twice? (question 2)
No. Mean departure along the row's own 10 m wind, m/s, at 10 m (smaller run):

| ERA5 speed | balloon | shift | left-over | sum |
|---|---|---|---|---|
| 0-2 | -.46 | -.15 | -.05 | -.20 |
| 2-4 | -.47 | -.32 | -.04 | -.37 |
| 4-7 | -.53 | -.50 | -.02 | -.51 |
| >7 | -.41 | -.64 | +.01 | -.63 |

The left-over carries at most .05 of the slowing at 10 m (at most .11 at 500 m). The fault is a different one: **a straight-line shift slows strong winds too much and weak winds too little.** That is where the strong-wind share goes.

### A3. The repair for spread and strong winds (question 3)
Left-over factor at 10 m by the row's ERA5 10 m speed: .75 up to 4 m/s, rising in a line to the top value at 8 m/s; 1 from 500 m up as before.

| 2019-21 / <=2018 | night calm | share >10 m/s | share >7 m/s | sd u,v (2019-21) | speed CRPS 10 m, % |
|---|---|---|---|---|---|
| today | .201 / .193 | .42 / .39 | .72 / .67 | .98,.99 | 0 |
| x.75 everywhere | .268 / .259 | .36 / .36 | .60 / .55 | .93,.93 | -10.8 / -8.7 |
| top 1.0 | .268 / .259 | .44 / .42 | .63 / .58 | .93,.93 | -11.2 / -9.2 |
| **top 1.25** | **.269 / .259** | **.52 / .50** | .66 / .61 | .94,.94 | **-11.5 / -9.5** |
| top 1.5 | .269 / .260 | .61 / .57 | .69 / .64 | .95,.95 | -11.7 / -9.8 |

Calm is untouched and every other column improves. The share >7 m/s stays below today's in all of them. I recommend 1.25, the middle value, because all three were seen on these flights.

### A4. Simpler form (question 6)
None gives both gains. Shift alone brings most of the score but only +.027 of calm. Direction alone brings +.064 of calm but about a third of the score. I also tried setting a(h) so that the variance matches the balloons: it asks for about 1.05 at 10 m and loses the calm again (.203 at night). So .75 is a trade between calm and spread, not a number the data fixes.

### A5. Would the net keep it? (question 5)
- Calm share: likely. It is part of the plain wind distribution, and the net already copies the calm share it is given (.283 against .296).
- Score: expect much less than the table. The net never sees the row's ERA5 profile. I scored the target the way the net can use it: draws from other years at the same place, month and night/day. For both x.75 on 2019-21 that gives **-4.0 % [-4.8,-3.3] at 10 m, -10.0 % at 50 m, -5.3 % at 100 m, -1.1 % at 200 m**; on <=2018 -2.7 / -8.4 / -5.3 / -1.2 %. Treat these as an upper limit for a base arm.
- The balloon fine-tune learns these levels from balloons directly, so part of the gain may vanish after it. Read the base and the fine-tuned net separately.

### A6. Four changes needed in the build
1. **Two keys.** `depart_cond_shift` uses the same key for the cell mean (`tab["cmean"][key]`) and the zone (`key // 12`, train.py:656-657). With a 576-cell key both are wrong. Keep the 72-cell key for the shift and use the new key only to draw (train.py:1935-1937, not 1904).
2. **Switch off the old ground fade.** `depart_var_zmin` u,v = 1000 already multiplies the ground departure by about .5. With .75 on top you would get about .38.
3. **One table, one residual bank.** stack_base already has a u,v tie above 12 km. Fit ground and upper part together and take the left-over once.
4. **Factor by speed** as in A3. It acts on the row, so it cannot sit in the bank; apply it to the drawn left-over before the shift is added. `dep["flow"]` (T47) is taken; use another name.

If dr.25 is on in the same arm, its 8 candidates must come from the same direction cell (train.py:1943-1949), otherwise the pick undoes the direction draw.

### B. The wide pick
4,000 flights of 2019-21, 16 draws, T CRPS at 1-3 km against today:

| form | T CRPS 1-3 km, % | T bias, K | low Ri 3-6 km |
|---|---|---|---|
| today, other random numbers | -0.35 [-1.22,+0.43] | -.11 | 51 |
| narrow pick | +1.08 [+.12,+1.91] | -.21 | 20 |
| wide pick | +1.62 [+.60,+2.48] | -.22 | 29 |
| **wide pick, re-centred** | **+0.19 [-.62,+.94]** | -.12 | 30 |

- Why both forms lose: the pick prefers departures that are cold low down, because these make the column more stable. Mean of the picked departures at 1000 m: -.42 K at 30-60 degrees, -.37 K polar, -.03 K in the tropics.
- Fix: subtract the mean picked anomaly, one profile per zone, measured on rows <=2018. No new random numbers.
- u and v at 1-3 km lose +0.5 % and +0.9 % [.2,1.4] in the wide form, and re-centring does not help them.
- My low-Ri counts are higher than yours (51 against 39.7 for today) because I left out the height limits of the real bank. Read the differences, not the levels.
- No reason against building it. Add the re-centring before the trained arm; the rule in 0x93 can stay.

## 3. What could make it wrong
- **The size depends on the donors.** In a first run with few donors (even years only) and only flights complete to 18 km, the night rise was +.031, not +.07. I did not separate the two causes. Report the direction-cell fallback share (1-2 % in the main run).
- The factor by speed was found on flights both of us have now seen. It needs the clean judge below.
- I fitted the 1995-2018 places on the same years, so weather shared between nearby stations may help a little there.
- Six of your seven calm stations have a balloon place nearby. Leaving them out did not change the result in the small run (.198 -> .230 against .198 -> .229 with them). Yakutat has no balloon place in this set.
- I used my own ridge fit and no factor 1.3 above 1 km in the main run. The real tables may differ by a few tenths of a percent.

## 4. Next experiment, pass rule first
**Clean judge, not scored by me and not by your two screens (I only counted the rows):**
- J1: land places, 1991-94 (72,314 pair rows). Donors and shift from the other half of the places, 1995-2018.
- J2: unlocked places that are not land in the mask (151,069 rows <=2018, 208 places). Both screens left them out. Fit on land places only.

**Form, fixed now:** whole-profile shift + left-over from zone x month x direction; .75 at 10 m up to 4 m/s, 1.25 from 8 m/s; 1 from 500 m; real `depart_tables`; 8 draws.

**PASS on J1 needs all of:**
1. Night calm at least +.05 over today, range above 0.
2. Fair speed CRPS at 10 m at least 5 % lower, range below 0; at 50 and 100 m range below 0.
3. The same score with draws from other years (A5): 10 m range below 0.
4. Share >10 m/s at least .40 of balloons and not below today's.
5. sd of u and v at 10 m at least .89 of balloons.
6. u, v and T at 50-3000 m: no level more than 1 % worse with a clear range.
7. 10-100 m step within 5 % of balloons, or closer than today's.

**J2** only has to show no harm: speed CRPS at 10 m not worse with a clear range. If J2 fails, use the new form on land rows only.
**KILL** if line 1, 2 or 3 fails. If only line 4 or 5 fails, stop and report; do not tune the factors on J1.
Then one seed-0 base arm: night calm at judge airports first, with and without the seven stations, before any fine-tune.

**Not checked:** the real `depart_tables`, a trained net, places at sea or on coasts, RH, the shift together with dr.25, and T re-centring inside the training code.
