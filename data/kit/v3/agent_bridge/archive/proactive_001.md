# proactive_001: modern-true-site-departure-bank

written 2026-12-24 15:06; check it before use

## 1. id_and_title
id: modern-true-site-departure-bank
title: Train on temperature errors of modern sondes, with each balloon site's fixed offset removed by its real site id

## 2. target_bottleneck
target: iss.07 (no troposphere / stratosphere see-saw) and iss.19 (upper part hardly depends on the lower part); side effect on iss.16
gap: tropics, raw nets, b5 2019-21, correlation of the T error at 5-10 km with 12.5-17 km: members of the i5e base +.01, fine-tunes s100/s200/s300 +.18/+.20/+.21, balloons -.37 with station-bootstrap 95 % range [-.61, -.15] (288 cases, 8 stations)

## 3. thinking_move
move: CONFOUNDED_RESCUER. dr.22a tested "remove the station offset" but removed the offset of a latitude (930 bank points share 380 latitudes) from a bank that still held 1990s sonde errors, so the idea itself was not tested.

## 4. exact_math_and_mechanism
equation: for T and |lat| < 30 only: B' = {i in bank : year_i >= 2010}; d'_i(z) = d_i(z) - mean_{j in B', site_j = site_i} d_j(z) + mean_{j in B', zone_j = zone_i} d_j(z); training target y = ERA5 + a(z) d'_i with the recipe's own a(z), prob and draw rule. Sites with under 30 soundings keep the zone mean only.
shapes: depart (N, 4, 44) unchanged; new key point (N,) int32; site means (S, 44); network inputs, outputs and weights unchanged
fixes: FIXES because the raw net learns a corrected joint law of T over height. A mixture of sites with different fixed offsets has covariance C_within + C_between; C_between is a mostly same-sign column, so it widens every layer and pushes the link up. Old sondes add more of it. Taking both out changes what the fair CRPS and energy terms aim at; no output is rescaled, blended or reweighted.

## 5. code_insertion_point_and_shipping
insertion: tempest/calibrate/balloon_cov.py:113-138 (first year of the bank, store pr["point"][idx] as point) and tempest/generator/train.py:533-540 and 605-607 (group by point instead of np.unique(lat) when the bank has it)
flag: bank --bank-first-year, off value 1991 (today's bank bit for bit); depart_station_key = "lat" is the off value, "point" the new one; layer_weight off value 0
onnx: graph, inputs and operators unchanged
bundle_mb: 0 added (training only)
latency_ms: 0 added (training only)
parity: the draw of each member is untouched, so member 0 stays the same for M=1 and M=100; the site id only cleans training targets offline and is never an input

## 6. graveyard_clearance
nearest: idea depart-clean-t = dr.22a/b (station demean and trim, FAIL), dr.23 (layer loss, FAIL/TIE), dr.22a23 (split: seed 0 pass, s100 fail), depart-smooth (closed), mr.33 retire-departure-bank (open), q7_stkC_dr22a (queued)
difference: dr.22a/b grouped by latitude and kept 1991-2009. On the target that leaves the tropical link at -.03, this recipe reaches -.32 (balloons -.51). dr.23 asked for a layer law that its own target did not contain. mr.33 replaces the bank by paired anomalies; this keeps the bank and needs far less code. stkC_dr22a uses the latitude grouping and touches only the fine-tune, not the base where the link is born.

## 7. falsifiable_prediction
metric: member link T 5-10 / 12.5-17 km, tropics, raw base net, falls from about 0 to -.15 or lower (estimate); T spread / error at 5-12 km there moves toward 1; no change at 55+ latitude
flight: a tropical ascent sees a warm troposphere under a cold stratosphere instead of a column that is warm or cold throughout, so the spread of pressure and density aloft, hence of dynamic pressure and apogee, stops being too wide
why: errors that cancel over height cancel in the hydrostatic sum; same-sign errors add up

## 8. discriminating_screen_2019_21
data: fit through 2018, raw base net seed 0, b5 bench 2019-21, paired with mr16_base seed 0 (same seed, steps and cases); arm = new bank + layer_weight .3 on T, the most favourable honest form
hours: 0.6
pass: the tropical member link falls by at least .15 against the reference with a station-bootstrap 95 % range clear of 0, and no other cell is over 1 % worse with a range clear of 0. Then run rule S on a second base seed and the ablations below.
fail: the link falls by less than .05. Then close the idea. Between .05 and .15: one more base seed, then decide on the mean of both.

## Cause (evidence against guess)
- Read in code: `clean_departures` says "station = unique latitude" (train.py:533-540). The bank stores no point id (balloon_cov.py:136-138).
- Measured: 799 of 930 points share a latitude with another point, and 86 % of soundings are at such latitudes. The latitude demean leaves 52-61 % of the true T site-offset variance, depending on height.
- Measured: the tropical T departure sd at 12-18 km fell from 2.54 K (1991-94) to 1.84 K (2015-18); 2019-21 has 1.86 K. The old years are not the climate we score.
- Guess: that old sonde types cause the fall. A denser observing input to ERA5 could cause it too. The fix is the same for both.

## Target check already run (no training, CPU, 2019-21)
ERA5 + bank draws with the recipe factors, |lat| < 30, within site x month. sd ratio is target / balloon at 1-5, 5-12, 12-18 km.

| bank through 2018 | sd ratio | link (balloons -.51) |
|---|---|---|
| today | 1.13 / 1.34 / 1.35 | +.11 |
| latitude demean (dr.22a) | 1.08 / 1.21 / 1.27 | -.03 |
| true site demean | 1.05 / 1.15 / 1.24 | -.08 |
| 2010+, latitude demean | 1.04 / 1.12 / 1.17 | -.23 |
| 2010+, true site demean (proposed) | 1.01 / 1.06 / 1.15 | -.32 |
| 2013+, true site demean | 1.00 / 1.02 / 1.09 | -.41 |

New minus today: -.42 [-.46, -.39], sites resampled. Same sign in each year: 2019 +.20 to -.23, 2020 +.18 to -.30, 2021 +.10 to -.36. The proposed bank keeps 34,019 rows at 282 sites. At 25-55 the target moves little (-.55 to -.59, balloons -.64); at 55+ there is nothing to gain; winds are not changed.

## Toy check (12 levels, 2 factors, minutes on CPU)
Level CRPS gives no gradient on the link. The energy score does, and it follows the target: gradient on the correlation -.0181 +- .0015 with target +.24 (pushes the link up) against +.0157 +- .0022 with target -.19 (pushes it down). So today's target trains the wrong sign. Fits started at sd .3 and 3.0 both end at r -.18 / -.24 and sd about 1.0 (target -.19, sd 1).

## Test after the cheap screen (rule S)
(a) new bank, no layer loss; (b) new bank + layer_weight .3; (c) today's bank + layer_weight .3; second base seed; then a fine-tune with dr.24 (paired anchor), since the splice sets the upper part again in the fine-tune.

## Ceiling, cost, risks
- Ceiling: the target itself ends at -.32, not -.51. This cannot close the gap fully.
- Cost: about .45 GPU h per base (dr.22a23 bases took 26-27 min) plus a bench; about 30 lines of code (estimate).
- Members follow targets only in part (dr.22a), so the net may move much less than the target.
- Without the site offset nothing carries the site-to-site spread, and new places could be under-spread. Watch spread/error at the held-back sites (mr.31 rows) and iss.42.
- The 2010 cut was chosen with 2019-21 targets in view. The trend over cuts is monotone, so it is not a lucky pick, but it is not independent evidence.
- Made unnecessary by mr.33 if that is built first and passes.

## Not checked
No training was run. RH was not looked at. The effect on the 0-1 km layer of a trained net is unknown.
