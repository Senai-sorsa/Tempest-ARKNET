# proactive_028: Turning of the wind with height: two more pairs in the layer cross loss (iss.17), no hemisphere input

written 2026-12-25 07:32; check it before use

## 1. id_and_title
id: layer-cross-turning
title: Teach the wind's turning with height by two more pairs in the layer cross loss (iss.17), no hemisphere input

## 2. target_bottleneck
target: iss.17 / SH-3: members do not turn with height the way the balloons do, in either hemisphere
gap: turning number 0-1 against 1-3 km, `b5` 2019-21, 20 deg and poleward: balloons north -.133, south +.160; `mr33_siteT10_lw3` -.049 / +.038; `mr33_lx6_lw3` -.016 / +.050; `mr33_lx6_lw3_b2` -.059 / -.023. A third of the size or less, and the southern sign depends on the seed

## 3. thinking_move
move: ASSUMPTION_DELETER
Assumption deleted: "the net cannot tell the hemispheres apart, so it needs the input tanh(lat / 10) (dr.27, waits for D-02)". `mr33_lx6_lw3` already learned the v-T tie with opposite signs north and south from the loss alone, on two seeds (0x71, 0x73). The input was enough; the loss never asked.

## 4. exact_math_and_mechanism
equation: for each pair (a, b) of layer means, each divided by its std: loss += w * mean[ afCRPS(a + b), afCRPS(a - b) ]. New pairs: (u 0-300 m, v 500-1500 m) and (v 0-300 m, u 500-1500 m). Turning = corr(u_low, v_high) - corr(v_low, u_high), and var(a + b) - var(a - b) = 4 cov(a, b), so both terms of the turning are now charged
shapes: `lc_A` (6, 176) becomes (10, 176); members (B, m, 176) @ lc_A.T gives (B, m, 10)
fixes: FIXES the raw net: its members get the wind turning that its own training target already has. No blending, no scaling, no re-ordering, no post step

## 5. code_insertion_point_and_shipping
insertion: tempest/generator/train.py:511 (two rows in a second tuple, `LAYER_CROSS_TURN`), :514 (`layer_cross_matrix` takes the pair list), :1218-1221 (setup), :187 (default), :806 (profile-only list)
flag: `layer_cross_turn = false` (default: bit for bit today's loss). Arm = `configs/rebuild/mr33_lx6_lw3.toml` plus `layer_cross_turn = true` and `layer_cross_weight = 1.0`
onnx: no change, 0 added (training only)
bundle_mb: 0 added (training only)
latency_ms: 0 added (training only)
parity: not touched, 0 added (training only)

Weight: `afcrps` averages over the rows, so 10 rows at 1.0 give each old row the same weight as 6 rows at .6. Leaving .6 would quietly weaken the v-T tie by 40 %.

## 6. graveyard_clearance
nearest: dr.37 `cross_tie_weight` (failed on CRPS cells in a fine-tune); dr.27 hemisphere input (parked, D-02); mr.43 three-number wind law (failed on towers, 0x47); mr.34 re-ordering of finished members for turning (failed, low Ri excess +81 %, 0x53)
difference: dr.37 used the hemisphere sign inside the loss, on a fine-tune. This is the sum and difference form that passed on two base seeds, on the base, and on pairs of u and v at different heights, which no trained arm has had. dr.27 changes the input, this does not. mr.43 replaced the wind by a formula. mr.34 moved finished members around; here the net draws the profile itself

## 7. falsifiable_prediction
metric: turning number 0-1 against 1-3 km, `b5` 2019-21: from -.016 / +.050 to about -.10 / +.12 (north / south). CRPS of single levels: tie
flight: a member used as one flight gets a crosswind that turns the right way in the first 3 km, so side load and drift add up as in a real profile
why: the target has the turning and the net does not, and the missing part costs about as much in this loss as the northern v-T tie, which was learned

## 8. discriminating_screen_2019_21
data: one base net, seed as `mr33_lx6_lw3`, bench `b5` raw 2019-21, paired against `mr33_lx6_lw3`; second base seed against `_b2` only after a pass
hours: .5
pass: turning at or below -.075 north AND at or above +.105 south (half the gap closed), paired station range of each change clear of 0; v-T tie 0-1 km poleward of 25 deg stays at +.24 or more; low Ri share 3-6 km not above the reference by more than 1 per 1000; no cell more than 1 % worse with its range clear of 0
fail: either hemisphere misses its line, or low Ri rises by more than 1 per 1000 (then turning was bought with false shear, as in mr.34), or a cell breaks

## Cause
The training target is right and the net is not. 5,705 balloon rows of 2019-21, 20 deg and poleward, anomalies from the nets' mean, station mean out:

| turning 0-1 / 1-3 km | north | south |
|---|---|---|
| balloons | -.170 [-.198, -.147] | +.086 [+.048, +.122] |
| ERA5 | -.184 | +.095 |
| base target (ERA5 + random-day departure) | -.176 [-.200, -.154] | +.092 [+.059, +.121] |
| net `siteT10_lw3` / `_b2` | -.052 / -.045 | +.007 / -.011 |
| net `lx6_lw3` / `_b2` | -.010 / -.056 | +.048 / -.015 |

So neither the departure bank nor ERA5 is the cause. The net loses it. The CRPS works level by level, and the layer loss ties u with u and v with v only.

Both parts are missing, by zone (N50+, N20-50, S20-50, S50+):
- u 0-.3 with v .5-1.5 km: target -.26, -.12, +.11, +.44; net `siteT10_lw3` -.09, -.09, -.08, +.05.
- v 0-.3 with u .5-1.5 km: target +.22, +.26, -.19, +.09; net +.06, +.04, -.06, .00.

## Is the signal large enough
Gaussian estimate of what the missing tie costs in this loss, per cent, same four zones, net `siteT10_lw3`:
- v-T 0-1 km (the pair that worked): .31, .32, 1.78, .39.
- u 0-.3 with v .5-1.5 km: .19, .01, .24, 1.26. v 0-.3 with u .5-1.5 km: .17, .34, .10, .06.
- The same pairs at 0-1 / 1-3 km give less in the south at 20-50 deg (.07 and .01), hence the lower layers here.

Weakest zone: 20-50 deg south, .10 to .24. If one zone fails, it is this one.

## Does the fine-tune keep it
On `b5` it does so far: `siteT10_lw3` -.049 / +.038, its fine-tune arm I -.055 / +.040; `lx6_lw3` -.016 / +.050, its arm J -.031 / +.056. Fine-tuning hardly moves turning, in contrast to the T link. It also does not repair it, so the base is the place.

## Ceiling, cost, risks
- Ceiling: the target's own turning, equal to the balloons' within the ranges. No CRPS gain expected; this is a realism fix.
- Cost: about 10 lines and one base run of about half an hour. No new data.
- Seed noise is large: two seeds of one recipe differ by .04 to .07. A single-seed pass is weak, so the second seed decides.
- `lx6` itself seems to weaken northern turning on seed 1 (-.049 to -.016) but not on seed 2. Watch the v-T tie and turning together.
- `lx6` as start of the fine-tune failed on seed 200 (arm J, 0x77). If Main stays with `siteT10_lw3`, the option needs a run with the turning pairs alone; that is a different arm from this one.

## Not checked
- No net was trained. That these pairs are learned like v-T is an inference from the size of the signal.
- The low Ri effect cannot be seen from finished members.
- SH-3's published numbers (-.08 / +.28) scale by the ensemble spread per case; mine pool over cases. Signs and ratios compare, absolute values do not. The lines above are for my definition: u_low * v_high - v_low * u_high, divided by the root mean square lengths of the two layer vectors. Members minus the ensemble mean, balloons minus ensemble mean and station mean.
- Tropics left out: 5 stations in `b5`.
