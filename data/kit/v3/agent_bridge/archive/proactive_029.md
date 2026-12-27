# proactive_029: Finding, not a new idea: five own-T arms (dr.40 ownTraw x4, arm D) trained on ERA5 humidity, and no 2019-21 judge sees RH

written 2026-12-25 08:29; check it before use

# Finding, not a new idea: five own-T arms trained on ERA5 humidity, and no 2019-21 judge sees RH

**In short.** `rebuild_balloon_ft.npz` and `rebuild_balloon_ft_Tgrid.npz` hold balloon u, v, T but **ERA5 RH**. The arms built on them did not get "T and RH of the same balloon", as row dr.40 says. The nets that came out make too little cloud. The bench does not save RH, so no verdict could show it. **The main line is not affected**: arm I and all queued q7 arms on `_uvrhT1kdb` have balloon RH.

## Affected and not affected
- ERA5 RH in the target: `dr40_ownTraw_s100`, `dr40_ownTraw_nw_s100` (arm B), `dr40_ownTraw_nw_ss05_s100`, `dr40_ownTraw_nw_ss15_s100`, `mr33_ftD_uvanc_s100` (arm D).
- Balloon RH: `mr16_s100/200/300`, `dr40_ownT_s100`, `mr33_ft`, C, E to J (arm I on both seeds), `q7_pair`, `q7_dr20`, queued arms on `_uvrhT1kdb`.

## Cause
The docstring of `scripts/global/build_balloon_ft.py` says it: "RH and t2m / sp / rh2m stay ERA5". Balloon RH comes in only with the `_uvrh` files. Check on the RH columns (132-175) of the raw file: median |difference in ln(T - Td + 1)| is .005 against ERA5 and .25 against the balloon.

## Targets, 20,000 rows, 2005-18, before the random departure
Share of levels with RH > 90 % (T > 253 K) / correlation of T step with step of the RH target:

| target | 0-1 km | 1-3 km | 3-6 km |
|---|---|---|---|
| raw file (arm B, ss05, ss15) | .126 / -.36 | .071 / -.33 | .034 / -.22 |
| `_uvrhT1kdb` (mr16) | .151 / -.45 | .126 / -.29 | .066 / -.17 |
| `_uvrhTdb18` (dr40_ownT) | .151 / -.45 | .126 / -.54 | .066 / -.40 |
| raw T with RH from `_uvrh` (the repair) | .151 / -.46 | .127 / -.54 | .066 / -.40 |
| balloons | .152 / -.45 | .130 / -.57 | .064 / -.42 |

## Raw nets, 2019-21
Calibration off. 225 cases; ratio to balloons (1 = right). Runs 1 and 2 use different member counts and filters, so compare inside a run only.

Run 1, 49 members, 95 % range over stations:

| | mr16_base | mr16_s100 | arm B |
|---|---|---|---|
| RH > 90 %, 1-3 km | .75 [.62, .96] | 1.08 [.87, 1.35] | .69 [.57, .87] |
| wet layer (RH > 85 %, T > 253 K) >= 500 m | .73 [.65, .84] | .91 [.81, 1.05] | .73 [.65, .85] |
| same, 0 to -20 C | .62 [.51, .76] | .82 [.68, 1.01] | .60 [.50, .74] |

Run 2, 38 members; in brackets the paired change against mr16_s100 with its 95 % range:

| | mr16_s100 | arm I | dr40_ownT | arm D |
|---|---|---|---|---|
| RH > 90 %, 1-3 km | 1.05 | 1.13 (+.08 [+.04, +.13]) | 1.05 (-.00 [-.03, +.02]) | .70 (-.35 [-.46, -.26]) |
| wet layer >= 500 m | .91 | .93 (+.02 [-.01, +.04]) | .92 (+.02 [+.00, +.03]) | .73 (-.18 [-.23, -.14]) |
| same, 0 to -20 C | .82 | .84 (+.02 [-.02, +.05]) | .85 (+.03 [+.01, +.05]) | .60 (-.22 [-.31, -.17]) |

RH fair CRPS of arm D against mr16_s100: +5.5 % [+0.5, +12.4] at 0-1 km, no clear change at 1-3 and 3-6 km. Arm I: no clear change in any of the three layers.

Reading: the two arms sampled with ERA5 RH fall back to the level of the base net; the three fine-tunes sampled with balloon RH do not. Arms B and D differ from mr16_s100 in more than RH, so this is a strong match with the cause, not a one-factor test.

## What it means for the record
1. The u, v, T and low-Ri verdicts of the five arms stand for the files they used. They are not a test of "same-balloon T and RH" with raw or grid T. Whether the RH target also moved u, v or T through the shared layers is not known.
2. ss05 and ss15 against arm B stay fair: same file.
3. `dr40_ownT_s100` is the only one of the dr.40 arms I checked with both variables from the balloon. **Its target has the T-RH tie, but the net hardly learned it**: correlation of T and RH steps (RH in %, all members and cases) at 0-1 / 1-3 / 3-6 km is -.37 / -.22 / -.12, against -.33 / -.17 / -.13 for mr16_s100 and -.70 / -.60 / -.39 for balloons. So correcting the RH columns alone should not be expected to bring the tie back.

## What I recommend
1. Note the ERA5 RH beside the five arms in row dr.40 and in the arm D record. No rerun: own T alone is closed for low Ri, and point 3 gives no reason to expect a gain.
2. Any future arm with raw or grid T: take target columns 132-175 from `rebuild_balloon_ft_uvrh.npz` (same 667,358 rows, same order) into one new base file, about 688 MB, and point the overlay's `base_npz` at it. Check the fill and mask columns before use.
3. Let the bench save RH as an extra key. It already samples RH and drops it at `scripts/global/rebuild_bench.py:366-373`, where only `EG.VARS` is kept. Truth is there: `data/kit/rebuild/b5_truth_rh.npz`. Leave the present keys as they are, so old readers keep working.
4. Then add an advisory reader on 2019-21: RH fair CRPS, share of RH > 90 %, wet layer >= 500 m. Suggested flag: a paired drop of more than .10 in a cloud ratio with a range clear of 0. Arm D would have been flagged. This threshold was set after seeing these numbers, so use it as a guard, not as a gate for past arms.

## Quick check for Main
Take 2,000 rows, columns 132-175 of the target, from `rebuild_balloon_ft.npz`, `rebuild_balloon_ft_uvrh.npz` and the ERA5 source rows. The raw file should match ERA5, not `_uvrh`. The files are about 688 MB each, stored without compression: load one at a time.

## Not checked
- Arms `dr40_ownTraw_s100`, ss05, ss15: the target file was checked, the nets were not sampled.
- Arm I on seed 200; anything after calibration or in the served tool; 2022-23.
- The remaining gap of the good nets, cold wet layers >= 500 m at about .82 to .85: seen, no cause found yet.
- Balloon RH sensors read poorly in cold air; I kept T > 253 K for the cloud counts for that reason.
