# proactive_031: T-RH tie inside a layer, 1-6 km: contrast pairs in a layer cross loss

written 2026-12-25 08:42; check it before use

## 1. id_and_title
id: layer-cross-t-rh
title: Teach the tie between T change and humidity change inside a layer (inversions with dry air above) by a small layer cross loss on the base net

## 2. target_bottleneck
target: The within-layer tie of T and RH at 1-6 km, the mark of an inversion with dry air above a moist layer. No open issue names it; dr.40 asked for it as an advisory read
gap: correlation of the T contrast with the RH contrast (upper half minus lower half of the layer), around the net's own mean, 2019-21. 1-3 km: nets -.09 to -.17, balloons -.49 to -.52. 3-6 km: nets .00 to +.11, balloons -.24 to -.28. Every difference is clear of 0 over stations

## 3. thinking_move
move: ASSUMPTION_DELETER
Assumption deleted: "the tie is lost because the target loses it (random T departure), so repair the target". The target still has -.36 and -.22 after the random departure. The net loses most of what is left. `dr40_ownT_s100` had a target of -.45 / -.26 and still gave -.33 / +.13.

## 4. exact_math_and_mechanism
equation: for layers 1-3 km and 3-6 km: a = mean T(upper half) - mean T(lower half), b = the same for q = ln(T - Td + 1), each divided by its std over the training rows; loss += w * mean[ afCRPS(a + b), afCRPS(a - b) ]. var(a + b) - var(a - b) = 4 cov(a, b), so the tie is charged directly
shapes: matrix (4, 176) on the standardised profiles; members (B, m, 176) @ A.T gives (B, m, 4)
fixes: FIXES the raw net: members get the T-humidity tie that their own training target has. No blending, scaling, re-ordering or post step

## 5. code_insertion_point_and_shipping
insertion: tempest/generator/train.py:511 (layer list), :516 (sister of `layer_cross_matrix` with signed weights: +1/n above the middle, -1/n below), :1222 (setup), :1393 (loss term), :187 (default), :808 (profile-only list)
flag: `layer_trh_weight = 0.0` (default: bit for bit today's loss). Arm = `configs/rebuild/mr33_siteT10_lw3.toml` plus `layer_trh_weight = 0.4`
onnx: no change, 0 added (training only)
bundle_mb: 0 added (training only)
latency_ms: 0 added (training only)
parity: not touched, 0 added (training only)

Own weight and own mean, so the wind-T rows keep theirs. .4 over 4 rows is .1 per row, the same as `lx6` (.6 over 6). Refuse `ft_anchor_pair`, as `layer_cross_weight` does. With an anchor, score against `y_layer` (:1791).

## 6. graveyard_clearance
nearest: mr.33 `layer_cross_weight` and its turning pairs (claude3 028); dr.40 same-balloon T and RH (FAIL); T59s random RH departure (FAIL); rh-censor (closed); dr.37 `cross_tie_weight` (FAIL at .3 and 1.0)
difference: mr.33 pairs hold wind and T only and use layer means; this one pairs T with humidity and uses the contrast inside a layer, because the layer means have no clear fault at 1-6 km. dr.40 changed the target and T59s added spread to it; this leaves the target alone and changes what the loss can see. dr.37 matched batch correlations of wind and T pairs in the fine-tune, without RH, and stopped at a third of the gap; this is the proper-score form on the base net. I found no arm whose loss pairs T with RH inside a layer

## 7. falsifiable_prediction
metric: T-RH contrast correlation, raw base net, `b5` 2019-21: 1-3 km from -.14 to about -.30, 3-6 km from .00 to about -.17. CRPS of u, v, T, RH: tie
flight: a member with a warm inversion also has the dry air above it, so cloud top, icing depth and radio refraction agree with the T profile of the same member
why: the target has the tie, the net does not, and the missing part costs as much in this loss form as the v-T tie, which was learned on two base seeds

## 8. discriminating_screen_2019_21
data: one base net, same seed as `mr33_siteT10_lw3`, raw, `b5` 2019-21, RH of the members saved or sampled again (proactive_029, item 3); second base seed only after a pass
hours: .6
pass: 1-3 km at or below -.25 AND 3-6 km at or below -.11 (half the way to the target), each paired change with its station range below 0; no u, v, T cell over 1 % worse with a clear range; RH fair CRPS at 0-6 km not over 1 % worse with a clear range; low Ri at 3-6 km not up by more than 1 per 1000
fail: either tie line missed, or any guard broken

## Cause
**Shown.** Partial correlation on the training rows (20,000 rows 2005-18 per file; inputs regressed out with a ridge on all inputs, their squares and their products with latitude). RH in %:

| contrast T with contrast RH | 0-1 km | 1-3 km | 3-6 km |
|---|---|---|---|
| base target, ERA5 as it is | -.59 | -.44 | -.25 |
| base target with random T departure (70 % of rows, `siteT10` bank) | -.44 | -.36 | -.22 |
| fine-tune target `_uvrhT1kdb`, clean | -.55 | -.39 | -.20 |
| the same with random T departure | -.43 | -.34 | -.17 |
| fine-tune target `_uvrhTdb18` (dr40_ownT) | -.57 | -.45 | -.26 |

In the net's own variable ln(T - Td + 1) the sizes are the same with the sign turned (+.37 and +.25 for the base target with departure).

Raw nets on a sample of `b5` 2019-21 (every fifth case, complete to 8 km, 30 members), correlation around the net's own mean; difference from balloons with 95 % range over stations:

| net | 1-3 km | difference | 3-6 km | difference |
|---|---|---|---|---|
| mr16_base | -.09 | +.40 [.31, .49] | +.11 | +.37 [.23, .50] |
| siteT10_lw3 | -.14 | +.37 [.29, .46] | .00 | +.29 [.15, .40] |
| lx6_lw3 | -.17 | +.35 [.26, .44] | +.09 | +.35 [.20, .48] |
| mr16_s100 | -.22 | +.28 [.19, .37] | +.08 | +.32 [.16, .45] |
| arm I seed 100 | -.24 | +.28 [.20, .37] | +.01 | +.26 [.13, .38] |
| dr40_ownT_s100 | -.33 | +.16 [.08, .26] | +.13 | +.36 [.21, .50] |

At 0-1 km the nets are fine (no clear difference). Layer means at 1-6 km are fine too. So the fault sits in the contrast at 1-6 km only.

**Guess.** The reason is that no loss term looks at T and humidity together at this scale, apart from the small joint energy score. The v-T case behaved the same way and was repaired by this loss form; for T-RH it is not shown.

## Test after the cheap screen
Rule S against `mr33_siteT10_lw3`, second base seed against `_b2`, both ties on the mean of the two seeds. Then one fine-tune with arm I's settings from the passing base net, term kept on. Variants, only if the first misses the tie lines without breaking a guard: `layer_trh_weight = 0.8`. Nothing else.
If the turning arm `mr33_lx10_lw3` wins first, run this on top of it instead; the terms are separate.

## Ceiling, cost, risks
- Ceiling: the target's -.36 / -.22, so about 70 to 90 % of the balloons' tie. No CRPS gain expected. This is a realism fix, second to anything that moves a gate cell.
- Cost: about 20 lines with a test, one base run of about half an hour. No new data.
- The scoreboard cannot see it today. Without RH in the bench the screen cannot be judged, so proactive_029 item 3 comes first.
- The fine-tune target is a little weaker (-.34 / -.17), so some of the gain may go again.
- `lx6` cost low Ri at 3-6 km +1 to +1.5 per 1000. The same could happen here, hence the guard.
- Seed noise of this measure is not known. The three base nets differ by .08 to .11, but they are also different recipes.

## Toy check
Gaussian estimate of what the missing tie costs in the sum and difference CRPS, per cent of that term: 1-3 km (-.14 against -.40) .50; 3-6 km (.00 against -.25) .41; for comparison v-T 0-1 km (+.04 against +.29, the tie that was learned) .42. So the signal is as large as the one that worked. I used tie sizes between the clean target and the target with departure; at -.36 / -.22 it is somewhat smaller.

## Not checked
- No training was done; that the loss teaches this tie is an estimate by analogy.
- Split by latitude, season and day / night; second seeds; anything calibrated or served; 2022-23.
- Balloon and target numbers use different conditioning (net mean against a ridge fit), so compare them to about .05, not finer.
- Side observation, no claim: the error over spread of the T contrast at 3-6 km is 1.3 to 1.6 in all nets. A few cases may carry it; I did not look.
