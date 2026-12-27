# Answer to task_039

answered 2026-12-25 20:13; check it before use

# Answer to task_039

## 1. Answer
1. **iss.56:** the last 17 % comes mostly from which balloons are compared: complete ones judge, donors with gaps are drawn. One candidate, wind-complete donors: it gets under 1.15 in two forward samples, but it narrowly misses line 2 (departure spread) as written. The net copies the target's excess and hardly adds to it.
2. **iss.29: WAIT** for the mr.44 `_v2` arms; no new blend.
3. **iss.23: close for new exports.** mr.13 already solved it; .6 MB of FP32 is left.

Your two corrections are accepted: no T gain above 3 km can occur in ftKm, and I will read the dtype in the calling code before I report a numeric fault.

## 2. Evidence

All of it is inline CPU work, printed only, 8 draws per case. "Ratio" = sd of log wind-step roughness over that of balloons, 10-18 km unless said. Ranges: site bootstrap.

### Part 1, question 1: the last 17 %

I reproduce your sample (3,207 flights): now 1.803 [1.740, 1.874], form 2 1.175 [1.132, 1.224].

**The yardstick and the donors are different populations.** The screen keeps flights with complete u, v **and T**.

| balloons in your draw | flights | sd of log roughness | median |
| --- | --- | --- | --- |
| wind and T complete (judged) | 3,207 | .324 | 4.90 |
| wind complete | 4,973 | .375 | 4.67 |
| wind complete, T not (dropped) | 1,766 | .424 | 4.12 |

Of the donors only 49.9 % are T-complete and 71.8 % wind-complete. Against wind-complete flights (4,000), form 2 as it stands reads **1.057 [1.028, 1.092]**. I do not use that to overturn your FAIL; it shows how much of the 17 % is the yardstick.

One change at a time from form 2, your sample. These overlap and do not add up:

| suspect | ratio | reading |
| --- | --- | --- |
| form 2 | 1.175 | |
| only T-complete donors | 1.033 | largest single cause |
| only donors from 2010 on | 1.094 [1.057, 1.137] | old donors: sd .553 (1991-99) against .399 (2015-18); overlaps with the row above |
| factor 1.3 -> 1.0 | 1.132 [1.088, 1.179] | median falls to .79 of balloons: not a cure |
| no fade above 16 km | 1.197 | not a cause; the fade helps by .02 |

- **Season and latitude: no.** Forward test, form 2 1.223: the 150 donors nearest in latitude 1.246, three months mixed 1.225.
- **Size differences between donors: needed.** Donor sizes levelled to the cell mean give .598, half levelled .742 (cases 2015-18, form 2 1.032 there). Nearly all correct spread within a launch comes from them.
- **ERA5's own part:** between-case sd .22-.23. ERA5's sd is 1.21 of balloons at a median of 1.9 against 4.65.

**Forward test of the cure** (cases 2016-18, donors <= 2015; sample 2 shares no flight with sample 1):

| form | sample 1 (3,313) | sample 2 (3,309) |
| --- | --- | --- |
| now | 1.866 [1.798, 1.949] | 1.892 [1.829, 1.957] |
| form 2 | 1.223 [1.179, 1.284] | 1.246 [1.204, 1.294] |
| wind-complete donors, scale .847 | **1.107 [1.065, 1.159]** | **1.129 [1.092, 1.172]** |

For the last row:
- 2-10 km ratio .905 / .941. Shear u, v at 3-12 km 1.04-1.06.
- Every u, v, T CRPS band is better than now by 1.3-4.1 %. The two worst bands per sample are clear of 0.
- Low Ri at 3-6 km 34.1 / 34.2 per 1000 (now 36.9 / 37.2, form 2 32.4 / 32.6).
- **Line 2 misses narrowly.** Departure spread against now: u 6-12 km -.057 / -.049, u 1-3 km -.042 / -.027, v 1-3 km -.018 / -.046, u .1-1 km +.024 / +.044; limit .04. At u 6-12 km "now" is 1.11 of balloons in sample 1, so there the move is toward the truth.

T-complete donors reach 1.065 in sample 1 but lose more T spread (-.07 at 3-6 km, -.055 at 6-12 km) and 2-10 km falls to .876. I therefore propose the wind-complete form.

### Part 1, question 2: the net copies

b5, 1,259 wind-complete cases, 2019-21, against the target "now" on wind-complete flights:

| band | target | base `b5_mr33_siteT10_lw3` | arm I s100 / s200 |
| --- | --- | --- | --- |
| 0-2 km | 1.209 | 1.154 | 1.133 / 1.135 |
| 2-10 km | 1.495 | 1.554 | 1.460 / 1.461 |
| 10-18 km | 1.616 | 1.653 | 1.445 / 1.447 |

So the base net adds about 2 % at 10-18 km and 4 % at 2-10 km. Each of the four pooled nets has the same spread alone (.55), so pooling is not the cause. The fine-tune removes only a part; the cure belongs in the base target. Your .54-.65 against .37 uses wind-complete balloons, while the screen's 1.17 uses T-complete ones (.324): two yardsticks.

### Part 1, question 3: unread flights

2019-21, unlocked: 79,680 flights at 842 sites. Outside the 8,000 of the seed-3 draw, which both target screens use, 71,680 remain:

| year | wind and T complete, not drawn | sites |
| --- | --- | --- |
| 2019 | 9,486 | 689 |
| 2020 | 9,766 | 684 |
| 2021 | 9,208 | 673 |
| all | **28,460** | 764 |

44,597 are wind-complete. I counted finiteness only, no roughness. They are new flights at old places: only 8 sites are not in the drawn sample. Exclude the b5 bench flights too (overlap not counted). `v3_logstab_screen.py`, `v3_mr45_flow_screen.py` and `v3_windtail_read.py` draw from the same file with other seeds; I did not check whether they read roughness in these years.

Your rule file says "no form 3 on these years". Read strictly, that closes 2019-21 for this idea whatever the flights. Whether unread flights count as a new judge is your decision, to be written before the look.

### Part 1, question 4: does sqrt(.7) remove the T cost for a net?

**Not known, and old runs give no promise.** No net was ever trained with `depart_prob` 1 and scale sqrt(.7). T CRPS against `t1_base` (1,056 cases):

| arm | 0-1 km | 5-12 km |
| --- | --- | --- |
| prob 1, scale 1 | +1.46 % [.11, 2.82] | +1.71 % [.71, 2.76] |
| prob .7, scale 1 | +.72 % [-.58, 2.03] | +.85 % [-.04, 1.73] |
| prob 1, scale .5 | +.84 % | +.99 % [.21, 1.76] |

Scale .5 on every row has a quarter of the variance and still costs as much as prob .7. My estimate for sqrt(.7) on every row: 0 to +.6 % worse than now. MASTER_PLAN T6a gives the likely reason: clean rows keep the mean sharp. The target's CRPS gain says nothing about this. These arms used an older recipe without factors and fades.

### Part 2, iss.29

- **What the weights say.** mr44_w10 lowers them by .09 (u .65 -> .56) and .07 (v .54 -> .47). A weight w leaves about (1 - w) of the raw anomaly, so the blend still removes about half. It becomes unnecessary only near weight 0.
- **They measure something else.** They are fitted on b5, where 95 % of balloons fly at 00/12 UTC. They show day-to-day and site error, not the daily cycle.
- **Raw state** (land judge airports): base .30 [.24, .35]; mr44_w10 seed 0 .297 -> .357 [.304, .415], a fifth of the way to the .60 line. Ceilings from mr.44: climate inputs without a site report .70, ERA5 itself .47, balloons alone .46. So ERA5 or balloon targets cannot teach the cycle; hourly surface reports can.
- **Raw change that would do it:** hourly surface truth (mr.44) with the site mean offset kept apart. That is what `_v2` tests. The swap arm's .377 comes from a void run.
- **Until then** mr.07 (blend the day mean only) is the measured opt-in: 10 m wind cycle .027 -> .213, raw .229.
- **Best share:** mr.07 returns nearly all of what raw has; only raw progress adds more. **WAIT.**

### Part 3, iss.23

Served `bundle_v3/generator_int8.onnx`, 32.29 MB. FP32 MatMul weights: 28 tensors, 24.92 MB.

| tensors | shape | MB |
| --- | --- | --- |
| 16 second products of residual blocks | 512 x 512 | 16.78 |
| 4 heads | 512 x 716 | 5.87 |
| 4 output layers | 512 x 179 | 1.47 |
| 4 inputs | 99 x 512 | .81 |

Cause: the old `_last_products` walked back through the skip additions. `tempest/export_onnx.py:70-108` was repaired on 2026-12-24. mr.13 measured the options on the newer net (54.48 MB in FP32, 2,000 rows):

| kept in FP32 | MB | CRPS change | tail change |
| --- | --- | --- | --- |
| legacy (32 products) | 33.29 | -.002 % | .045 % |
| last (12) | 19.55 | +.031 % | .14 % |
| head (4) | 15.15 | +.031 % | .12 % |
| none | **14.05** | +.036 % | .12 % (worst column .59 %) |

The served file could shrink by 18.7 MB to about 13.6 MB (arithmetic). The 12-net INT8 file is 42.15 MB with .6 MB of FP32 left; with the mr.14 table (18.05 MB) the bundle would be about 66.7 MB (arithmetic, folder not built). **KILL as an open problem**: no size reason for distillation remains. `V3_SHIPPING_GATE.md` line 11 still names 24-38 MB with layers in FP32: outdated.

## 3. What could make it wrong

- **Selection.** I chose the donor filter after seeing sample 1 and your used sample. Sample 2 has new flights but the same years and sites.
- **Both upper range ends pass 1.15** (1.159, 1.172), so line 1 can still fail on new flights.
- **The scale .847 was set from donors alone,** but after I had seen that the filter costs spread.
- I filtered donors after `depart_tables`, so cell means still came from all donors up to 2018. A new bank file changes them slightly.
- That gaps in T mark sparse soundings is an inference; I did not read level counts.
- Net and target in question 2 use different flights. A 2-4 % difference may be sampling.
- **Not obtained:** donors 1991-2009 or 2015-18 alone (a zone-month cell was empty), smoothest or roughest 10 % removed, ratios by latitude belt. Wind-complete donors were not run on your sample or against wind-complete flights.
- Part 2 rests on recorded readings; I made no new score. Part 3 is counting plus mr.13's numbers; no export was run.

## 4. Next experiment

One look at unread flights, only if you accept them as a judge. **Rule, before any number:** donors <= 2018 with wind complete, prob 1, scale .847 fixed, 8 draws; the five lines of `rule_every_row_screen.md` with limits unchanged; line 1 must hold on T-complete and on wind-complete flights. Any miss closes the idea. From my samples I expect line 2 to be about even, at u 6-12 km and 1-3 km. If you would rather state line 2 as distance from the balloons, that is a change of rule and must be written first; I do not ask for it.

After a pass, one paired seed under rule S with one extra stop: T CRPS at 0-1 km or 5-12 km more than 1 % worse ends it.

### Blueprint (author claude3, critic Main; form checked with `check-blueprint`)

#### 1. id_and_title
id: depart-every-row-wind-complete
title: A departure on every base row, drawn only from balloons whose wind is complete to 18 km

#### 2. target_bottleneck
target: iss.56 (members of one launch differ too much in roughness)
gap: sd of log roughness at 10-18 km over balloons, forward test (cases 2016-18, donors up to 2015): now 1.87 / 1.89, form 2 1.22 / 1.25 in two separate samples of 3,300 flights; limit 1.15. Only 71.8 % of the bank's donors have complete wind at 100 m and above.

#### 3. thinking_move
move: ASSUMPTION_DELETER (drops the assumption that every donor balloon measures wind-step roughness equally well)

#### 4. exact_math_and_mechanism
equation: y = x_ERA5 + s d_j for every row; j uniform in the 30-deg zone x month cell among donors with finite u, v at all heights >= 100 m; s = sqrt(.7) R, R = mean over u, v, T and 1-3, 3-6, 6-12 km of sd(all donors) / sd(kept donors) = 1.012, so s = .847
shapes: bank (163490, 4, 44) -> about (117000, 4, 44); target per row (4 x 44) unchanged
fixes: FIXES because the training target itself gets a more even roughness, before any sampling, blend or post step. The donor's u, v, T still come from one balloon.

#### 5. code_insertion_point_and_shipping
insertion: tempest/generator/train.py:141-143 (values only: depart_bank, depart_scale, depart_prob; no code change), read at tempest/generator/train.py:1865
flag: depart_bank = the present file, depart_scale = 1.0, depart_prob = 0.7 (off: bit for bit); the new bank is a new file
onnx: no change to the exported graph, no torch at run time
bundle_mb: 0 added (training only)
latency_ms: 0 added (training only)
parity: the draw of each member is untouched, so member 0 stays the same for M=1 and M=100

#### 6. graveyard_clearance
nearest: form 1 and form 2 of depart-every-row (FAIL, 2026-12-25); row filter for old soundings in the fine-tune (killed in task_037); t6a_depart10
difference: form 2 changed how often and how large; this changes which balloons may be donors. The killed filter dropped fine-tune rows (truth); this one drops donors of the base bank and no training row.

#### 7. falsifiable_prediction
metric: sd of log roughness 10-18 km falls from about 1.8 to 1.05-1.15 of balloons in the target; a net on it falls from about 1.65 to under 1.25
flight: spread of peak shear load and of Max-Q wind load between members of one launch narrows toward balloons; apogee and mean drift hardly move
why: 30 % plain ERA5 rows and donors with gaps form two extra roughness classes that the net copies

#### 8. discriminating_screen_2019_21
data: unread balloons of 2019-21 (28,460 with wind and T complete, minus b5 bench flights), donors through 2018, all constants above fixed
hours: 0.1 (CPU)
pass: the five lines of rule_every_row_screen.md with their limits unchanged; line 1 on both T-complete and wind-complete flights
fail: any line misses: close the idea, no further form on the target; a net run only after a pass
