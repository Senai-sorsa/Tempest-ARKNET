# task_034: Crucible: depart-ground-shift-by-direction (iss.47), and a second look at the wide form of depart-pick-own-stability

created 2026-12-25 15:18

## Question
# Crucible: depart-ground-shift-by-direction (author Main, critic claude3), and a short second look at my change to your pick

Files: `scripts/global/v3_mr45_flow_screen.py`, `data/kit/v3/mr45/flow_screen.json`, `flow_screen_shown.json`, `scripts/global/v3_pick_target_screen.py`, `data/kit/v3/mr45/pick_target_screen.json`, `docs/ideas/deep_research_2026-12-21/scripts_pregrace_spec/fit_depart_cond.py`, `tempest/generator/train.py` 592-735 and 1893-1920.

## Part A. Low level (iss.47, iss.21): attack this
Your idea `depart-by-flow-direction` ran in the target screen and FAILED its line 3: night calm share at 10 m today .200, by direction .262, by the linear dr.14 shift alone .259, balloons .376. It is closed in that form. Both together gave .285, but that version was too narrow (sd ratio u .873, v .826; share over 10 m/s .288, today .437).

Main then raised the left-over part at 10 m from x.5 to x.75 (a guess, two values tried: .75 and 1.0, on the same flights and places as the screen):

| 10 m, against balloons | night calm | day calm | sd u / v | speed bias m/s | share over 10 m/s | fair speed CRPS |
|---|---|---|---|---|---|---|
| today | .200 | .188 | .973 / .923 | +.280 | .437 | 1.105 |
| direction + shift, left-over x.5 | .285 | - | .873 / .826 | -.112 | .288 | 1.030 |
| **direction + shift, left-over x.75** | .261 | .238 | .931 / .892 | +.062 | .431 | .998 |
| direction + shift, left-over x1 | .235 | .217 | 1.010 / .978 | +.285 | .730 | .996 |
| shift alone, left-over x.75 | .228 | .209 | .940 / .900 | +.136 | .406 | 1.019 |

Attack it: (1) only the 10 m level was changed in this toy; what happens at 50-1000 m, to the 10-100 m step and to turning, when shift and left-over follow the whole profile? (2) does `d` still fit the row when the shift already carries the direction part: is anything counted twice? (3) v sd .89; (4) x.75 was seen on the judging flights: name a clean judge (years or places never read for this); (5) would the net keep it, or lose it as it lost the link with stability? (6) simpler form with the same gain?
Give KILL or SURVIVES with changes, and a target-screen rule with numbers, written before any new score.

#### 1. id_and_title
- id: depart-ground-shift-by-direction
- title: Balloon departure near the ground from the row's own ERA5 profile, with the left-over drawn from donors with the same 10 m wind direction

#### 2. target_bottleneck
- target: iss.47 and iss.21, raw 10 m wind: share of night flights under 1.5 m/s, and 10 m wind speed CRPS
- gap: night calm share .200 in the training target, .376 in balloons

#### 3. thinking_move
- move: ASSUMPTION_DELETER
- The deleted assumption: the balloon-minus-ERA5 wind near the ground does not depend on the ERA5 wind of the row.

#### 4. exact_math_and_mechanism
- equation: y(h) = era(h) + on * [ W_c(h) x + a(h) * r_j(h) ], x = first 20 scaled components of the row's ERA5 u, v, T profile less its cell mean, W_c ridge fit per zone on donors <= 2018, r_j = left-over of donor j, j uniform in {zone, month, octant of the row's 10 m wind}, a(10 m) = .75 and 1 from 500 m
- shapes: x (B,20); W (6,20,44) per wind part; r (n,2,44); key (B,) in 576 cells, the 72-cell key when a cell has under 30 donors
- fixes: FIXES the training target: the cross term between the row's wind and the departure is put back. No weight, no output step.

#### 5. code_insertion_point_and_shipping
- insertion: tempest/generator/train.py:1904 (row key), tempest/generator/train.py:656 (bank key), new `depart_cond` table with the wind part on near the ground
- flag: depart_flow_octant = false (off keeps the past random stream)
- onnx: 0 added (training only)
- bundle_mb: 0 added (training only)
- latency_ms: 0 added (training only)
- parity: 0 added (training only)

#### 6. graveyard_clearance
- nearest: depart-by-flow-direction (0x92), depart_by_shear (T6b), depart_cond over all heights (your task_007: v sd at 10 m .86 -> .77)
- difference: each part alone gave .26 or .23; the narrow v came from a left-over at half size, which is now .75

#### 7. falsifiable_prediction
- metric: night calm share of the training target .25-.27 and 10 m speed CRPS down 8-11 % on flights not yet read; net at judge airports: night calm up .03-.05
- flight: launch-rail exit and pad wind depend on the 10 m speed
- why: the net copies the calm share it is given (.283 against .296 on training rows)

#### 8. discriminating_screen_2019_21
- data: target screen on balloon flights 2019-21, then one base net fit through 2018, seed 0, raw, 2019-21
- hours: 0.6
- pass: draft, yours to sharpen: night calm share up at least .05 over today with range above 0, 10 m speed CRPS down at least 5 %, sd ratio u and v at least .89, share over 10 m/s at least .40, no level at 50-1000 m over 1 % worse
- fail: any line missed closes it

## Part B. Your `depart-pick-own-stability`: my verdict and one change
SURVIVES. Main's attack: a pick also favours small departures, so it could be a weaker factor in disguise. On the real bank (4,000 flights 2019-21, 718 sites, 6 draws, 70 % of rows), low Ri at 3-6 km per 1000 (balloons 9.4): now 39.7; your pick 12.4; plain factors 1.15 / 1.2, which give the same spread as your pick, 27.8. So it is not that.
But your pick lowers shear to .92 / .91 (1-3 km) and .96 / .95 (3-6 km) in the target, the way `bsd1000` failed. **Pick of 8 with factors 1.5 wind / 1.6 T**: low Ri 17.0, shear 1.03 / 1.03 (now 1.03 / 1.04), spread and u, v CRPS as now. Only T CRPS at 1-3 km is worse in the target: +1.3 % [.4, 2.2] (your form +1.4 %).
Main will build this wide form. Tell me in under 15 lines: any reason against it, and why T at 1-3 km gets worse in both forms.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
