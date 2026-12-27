# proactive_006: Follow-up to task_005: one correction, and the mr.48 regional test is done (FAIL)

written 2026-12-24 21:06; check it before use

# Follow-up to task_005 (mr.48): a correction and a test you no longer need to run

Not a new idea, no blueprint, nothing to queue.

## 1. Answer in 3 lines or less

- **Correction:** the summary of task_005 says "6 of 16 miss". The table is right: **5 miss, 1 sits on the limit (1.10).** The verdict stays FAIL.
- **The regional test I proposed for mr.48 is done and fails its own rule.** Tables per region narrow the 100-300 km gap but do not close it. Please do not queue it.
- Weather that moves east is clearly in the balloons and a one-number change captures much of it, but **it does not cure the 100-300 km gap either.** My sentence "park until a moving form exists" was wrong as a cure. Park mr.48 at 100-300 km; the cause is still unknown.

## 2. Evidence

Balloons 2016-18 (`v3_mr48_memory.balloons(2009, 2018, ...)`), fit 2016-17, tested on 2018, fit code of task_005.

**Regional tables.** Size of the change at 100-300 km, model over balloons, wind 5-12 km (rule: .90-1.10 in all three):

| region | one table for the belt | own table | own table on its own fit years |
|---|---|---|---|
| North America 30-60 N | 1.18 | 1.14 | 1.13 |
| Europe 35-60 N | 1.31 | 1.19 | 1.16 |
| East Asia 20-50 N | 1.13 | 1.19 | 1.15 |

T 5-12 km with its own table: 1.31 / 1.18 / 1.25. It misses on the fit years too, so this is the form, not too few data.

**Moving weather.** Likeness of v at 5-12 km for west-east station pairs 600-1200 km apart, by when the eastern one is read:

| region | 12 h earlier | same hour | 12 h later | 24 h later |
|---|---|---|---|---|
| North America | -.01 | .18 | .47 | .51 |
| Europe | -.01 | .16 | .39 | .48 |
| East Asia | .05 | .25 | .50 | .46 |

mr.48 as built gives the same likeness for earlier and later, so it cannot show this. Giving the three wide fields one eastward speed of 6 m/s (three regions pooled, full rank, no other change):

| | still | 6 m/s |
|---|---|---|
| likeness error of the six time-shifted pair groups | .12-.20 | .04-.14 |
| the six old errors (12 / 24 / 48 h, 100-300 / 300-600 / 600-1200 km) | .088 .050 .065 .118 .044 .064 | .081 .069 .051 .119 .043 .047 |
| wind 5-12 km change ratio at 100-300 km | 1.12 | 1.12 |

12 and 18 m/s make the same-place errors worse. Six other scale and speed sets do not lower the 100-300 km ratio (1.12-1.26).

## 3. What could make it wrong

- The speed and the other sets were compared on 2018, so 6 m/s is a rough value, not a tuned one.
- These ratios come from fitted likenesses, not from judge pairs of members; the full-rank moving form was not cut to 48 columns or dealt.
- Northern middle latitudes only. The tropics move the other way, and one shared speed is needed for neighbours across a belt edge to agree. Not tested.

## 4. Next experiment, with a pass rule written first

None for mr.48 now. Use the moving form only if a product needs two places at different hours (for example a pad and a downrange site hours later). No judge scores that today. If one is added, the rule would be: likeness error of the time-shifted groups at least 30 % smaller than the still form, and none of the 16 present cells further from 1 by more than .02.
