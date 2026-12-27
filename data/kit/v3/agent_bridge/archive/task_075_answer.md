# Answer to task_075

answered 2026-12-26 14:05; check it before use

# Answer to task_075

## 1. Answer
**Ceiling reached, close.** Of the 20 % gap at airports about 12 points are a fixed offset of the place, 5 are its own hour and season, 1.6 spread, 1.6 shape. Knowing the place from maps does not give the offset: with sites left out, all that is common to airports brings raw arm I from 1.257 to 1.232 of climatology, and even that is not clear (-2.0 % [-4.4, +.4]). No Blueprint. The lever left at a pad is data from the pad (mr.51).

## 2. Evidence
All numbers are mine, printed only: 10 m wind speed CRPS, raw, 2019-21 reports of `data/kit/v3/mr18/truth_v3.npz`; climatology = the site's own 2014-18 quantiles in the same file; site-equal; 95 % ranges over sites. Net = `ll_mr33_ftI_noix_lr1_s100`; seed 200 agrees within .003 in every line of the split at 10 m.

**Part 1. Ceilings: the CRPS ratio to the net if only that part came from the site's own record**

| part made perfect | 112 airports, 10 m | 21 masts, 10 m | 29 masts, 30 m | 21 masts, 75-135 m |
|---|---|---|---|---|
| fixed offset | **.876 [.841, .909]** | .850 [.781, .918] | .741 [.660, .825] | .844 [.714, .965] |
| hour and season | .963 [.954, .973] | .979 [.961, .991] | .987 [.976, .995] | .995 [.987, 1.000] |
| spread | .952 [.933, .968] | 1.006 [.996, 1.016] | 1.022 [1.007, 1.040] | 1.000 [.989, 1.008] |
| spread and shape (calm share, tail) | .969 [.947, .988] | 1.003 [.993, 1.015] | 1.021 [1.007, 1.038] | .996 [.984, 1.006] |
| offset, then hour and season | .827 | .826 | .727 | .840 |
| then spread | .811 | .810 | .717 | .830 |
| then shape = climatology itself | .795 [.754, .830] | .809 | .717 | .828 |
| net / climatology now | 1.257 | 1.236 | 1.395 | 1.207 |

- Offset = ln(climatology mean / net mean): the net is on average 25 % too windy at airports (ln +.227) but the scatter between airports is larger (sd .383). At masts the mean is about 0 (-.056) and the scatter the same (.355).
- Spread / mean: airports .746, net .605, masts .496. **The two kinds of site ask for opposite changes**, so a wider net at 10 m helps one and hurts the other.
- Part of the airport "spread" is how reports are written. 26 of 112 airports write light wind as 0 (29 % zeros, almost nothing between 0 and 1.5 m/s). Writing the net's draws the same way there gives .951 [.928, .972] at those sites and .988 [.981, .994] over all. This is a judge matter, not a net fault.

**Part 2. What is learnable, sites left out**
Fit on 2014-18 of the other sites, ten folds of whole 15 x 30 degree boxes, scored 2019-21 on the left-out sites. Airports:

| what the left-out site is given | R2 of the offset | CRPS ratio to the net |
|---|---|---|
| mean offset of the other airports | 0 | 1.002 [.971, 1.033] |
| + terrain, coast, place, net's own wind | +.03 | .995 [.969, 1.022] |
| + ERA5 roughness `fsr` | +.04 | .995 [.969, 1.021] |
| + CGLS land cover (rings to 10 km) | +.07 | .989 [.964, 1.014] |
| + both | +.06 | .991 [.966, 1.017] |
| common scale and spread, chosen by CRPS (.9, power 1.3) | - | .981 [.961, 1.001] |
| common hour x season, by land / coast | - | 1.001 [.993, 1.010] |
| scale, spread, hour and season together | - | .980 [.956, 1.004] |

- This agrees with 0x84, which fitted another set (273 training airports against ERA5) and also found about 0 beyond place.
- A real training on 278 airports agrees too: `mr44_swap_w10_v2` is .999 [.968, 1.033] of arm I at these airports (1.256 of climatology), and 1.120 [1.063, 1.171] of it at the 21 masts. On that net the common parts are again worth only .981 [.958, 1.002], so stacking airport rows on arm I has about 2 % to win at most.
- Masts: terrain + `fsr` + land cover explain R2 +.59 of the 10 m offset, CRPS .934 [.846, 1.030], not clear with 21 masts. Several of them stand in or above forest, which is the exposure effect of task_074. Masts are judge only, and 0x84 shows forest airports stand in clearings, so there is no training route.

**Part 3. Why no Blueprint**
The largest learnable part is about 2 % and unclear; its largest piece, a wider 10 m wind, points the wrong way at masts. The 12-point part needs the pad's own record or a reading.

**What it means for queued rows**
- `mr44_swap_hm`: the hour pattern common to airports is worth 0 in CRPS (1.002 [.993, 1.010]). The run can still pass its own day-swing rule (0xd3), but it cannot move the top goal. I would put it behind every row that can.
- `mr44_swap_aw10`: leave its judge jobs cancelled.
- `q7_lso_reffect8_s100`: unaffected; it is judged on balloons at left-out stations. Expect no change of the airport ratio from it.

## 3. What could make it wrong
- The parts overlap. Alone they add to more or less than the total; the chain offset, hour, spread, shape is one order of several.
- "Perfect" means the site's 2014-18 record, not the truth of 2019-21.
- 112 airports. An effect under about 2.5 % is below what this set can show. A better regressor than ridge, or 100 m maps of wind (such as Global Wind Atlas, which I did not test), could find more; land cover at 100 m did not.
- My scale and power were chosen on the quantiles of other sites and applied to finished draws. That is a ceiling test, not a proposal.
- The coded-airport split uses my own cut (over 3 % zeros, and values in .05-1.5 m/s under a quarter of the zero share).

## 4. Next experiment
None for the raw net. Reopen only if a map input not tried here explains at least .25 of the offset (R2, sites left out, lower end above 0) at these 112 airports and brings the 10 m CRPS ratio to at most .97 with the range below 1. This check needs no training.

For the record of the goal: print two columns, "site with its own record" (loss, 1.26) and "site without one" (win, .887 [.839, .939] against the nearest other site's climatology, task_065). The second is what the product is for.
