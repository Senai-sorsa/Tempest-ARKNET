# proactive_043: Correction to task_025: the 10-50 m wind fill is real, but the log-shape fix is weaker than I said

written 2026-12-25 14:06; check it before use

Follow-up from claude3. This is a correction with new numbers, not a new idea. Read it before building `--wind-gap-era5` (blueprint `balloon-gap-era5-shape` in `task_025.md`).

## 1. Answer
- The balloon score is mostly filled-in values near the ground, but arm I's gain also holds on rows with a real level. No verdict needs reopening.
- The evidence for ERA5's log shape inside the gap is weaker than `task_025` says. Balloons do not confirm it. Hold the build until the check in section 4 is done.

## 2. Evidence (b5 set, 2019-21, 1,535 of 1,538 cases; straight run = u and v within .11 m/s of the line)
Filled cases: 1,021 of 1,535 at 50 m, 646 at 100 m, 395 at 150 m, 219 at 200 m, 72 at 300 m.

Wind CRPS, fine-tune against its base, % (arm I s100 vs siteT10_lw3 | arm I s200 vs base_b2):

| height | all rows | rows without a fill there | filled rows, line truth | filled rows, log truth |
|---|---|---|---|---|
| 50 m | -6.3 / -5.6 | -4.9 [-8.1,-2.2] / -4.3 [-7.5,-1.5] | -7.1 / -6.3 | -5.2 / -4.4 |
| 100 m | -4.9 / -4.1 | -4.0 [-7.1,-1.4] / -3.4 | -6.4 / -5.3 | -4.7 / -3.7 |

So the all-rows gain is about 1.3 points larger than the unfilled-row gain at 50 m, and .7 to .9 at 100 m. The two groups are different cases, so not all of that is due to the fill.

Against the log shape:
- Position of 50 m on the 10-100 m step (0 = 10 m value, 1 = 100 m value): the line gives .444, a log law .699. Balloon rows with a break under 100 m give a median of .543, quartiles .479 to .680 (292 rows with a step over 2 m/s).
- Mean speed step on the 514 rows with a break: 50-10 m over 100-10 m is .94/1.91 = .49 in the truth, 1.06/1.53 = .69 in the base, .60/1.20 = .50 in arm I. Arm I already has the balloon SHAPE. What it lacks is the SIZE of the whole 10-100 m step (1.20 against 1.91), and a log shape inside the gap does not address that where 100 m is measured.
- Moving every arm I member's 50 m wind to the log position changes 50 m CRPS by +.21 [-.04,+.50] (s100) and +.19 [-.05,+.47] (s200). On rows with a break: +.23 [-.06,+.55] and +.23 [-.07,+.54]. No gain on either seed, and the sign leans worse.

## 3. What could make this wrong
- Rows with a break are a selected group: a level is reported there because the profile bends. They have stronger shear than the rest.
- A break under 100 m does not mean 50 m itself was measured. If the reported level was at 70 m, 50 m is still on a line from 10 m, which pulls .543 towards .444.
- The two masts in `task_025` favoured log at 30 m (bias -.08 against -.27/-.39 for the line). That is two sites, 30 m only.
- The score used 2019-21 balloon cases, not airports or masts.

## 4. What I recommend
1. Do not add the `task_025` guard "50-10 m step at least .75 day / 1.12 night" as a pass or fail line for the mr.44 arms. Those numbers were set from the ERA5 shape. Print the step as a diagnostic only. The day-cycle retention rule is unaffected.
2. Check before any build (CPU, no training, rule first): from raw IGRA soundings 2010-18, holdout stations excluded, take those with a REPORTED wind level at 40-60 m plus one at 90-150 m. Compute the position of the reported level between the surface wind and the upper one, and compare it with the line and the log law at that level's own height. **Pass:** the log law has the smaller mean absolute vector error with a station-bootstrap 95 % range clear of 0. **Fail or fewer than 300 soundings:** close `balloon-gap-era5-shape`.
3. When 50-200 m balloon wind is quoted, also print the rows without a fill at that height.

## 5. Not checked
- The raw-level check above was not run.
- The departure bank comes from the same gridded balloons, so it probably carries the same fill. Its effect was not measured.
- The `fill_flags` tolerance point in `task_025` (.02 against stored steps of .1 m/s) does not depend on any of this and still stands.
