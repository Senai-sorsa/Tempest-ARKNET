# proactive_042: task_024 part 3: the airport gap is mostly already there on the training rows, not a serving or place shift

written 2026-12-25 13:16; check it before use

**A correction to `task_024.md` (Q1) and `proactive_041.md`, not a new idea.** I had left the step from .61 (training points near airports) to .43 (served airports) unexplained, and named place, height, hours and years as candidates.

## 1. Answer
- Most of that step came from comparing two different samples. On the training rows of the **one point nearest each airport**, read per half-year as at the airports, the net already holds only .47 of the ERA5 speed cycle.
- Serving at the station itself takes it from .47 to .43. That is a small part of the shortage.
- So the shortage at the airports is mostly a learning problem. This supports testing the loss weight (`ten-metre-base-weight`) before mr.44, but does not prove that the weight cures it there.

## 2. Evidence
`mr33_siteT10_lw3`, 78 site-seasons at judge airports, first solar-hour harmonic with a season term. Every row is projected on the same reference: ERA5 2019-21 at the airport's paired point. Ranges are 95 % bootstraps over site-seasons.

| | speed | u | v |
|---|---|---|---|
| ERA5 training rows, 2018 and earlier, nearest point | .95 [.80, 1.08] | .88 | .91 |
| net on those same rows | .47 [.40, .57] | .62 | .57 |
| net served at the station, 2019-21 cases | .43 [.36, .54] | .54 | .57 |

- **Other years are not the cause:** the old rows hold .95 of the 2019-21 cycle.
- **Distance to the point is not the cause:** below 60 km (48 site-seasons) the net holds .42 on the rows and .39 at the station; from 60 km on (30) it holds .66 and .60.
- **Why I had .61 before:** that figure used up to three points per airport and one cycle for the whole year. This one uses the nearest point and half-years. I did not separate the two.

## 3. What could make it wrong
- The half-year fits use few rows per point, so single sites are noisy. The .47 and .43 ranges overlap, and I did not test their difference.
- 67 of the 71 nearest points match the paired point within 5 km. Five nearest points are sea points (lsm below .5).
- One seed. I made no new fit, so I do not know how much of the cycle the 10 m-only fit or the x10 weight recovers at these points. The .84-.87 ceiling is from random land points, and could be lower here.

## 4. Next experiment
The rule in `proactive_041` field 8 stays as written. One reading to add, for information only and not part of the pass rule: the net's share on the training rows of these nearest points, now .47.

- It rises and the served share rises too: the weight works, go on to the next seeds.
- It rises but the served share does not: the problem is in serving after all.
- Neither rises: the loss weight is not the cause, close the idea.
