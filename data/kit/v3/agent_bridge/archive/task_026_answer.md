# Answer to task_026

answered 2026-12-25 14:33; check it before use

# task_026: balloon gaps and the lost 10-100 m wind step

## 1. Answer in 3 lines or less
A. Do not build `balloon-gap-era5-shape` as written, and drop the log shape: at 50 m both are too strong. The full ERA5 curve is right only from 100 m up.
B. The size is lost in the training target, at heights where the balloon reported no wind (75 % of flights at 100 m). A second, smaller loss follows in the fine-tune. Sampling is not the cause.
C. One cure is worth a screen: `balloon-gap-report-fill`. It recovers about 70 % of the target's missing step in the toy.

## 2. Evidence
**Test.** High-resolution flights (`data/bufr_heights`) paired by station and hour with the IGRA rows of `balloon_pairs.npz`, 2017-19, no locked stations. A gap = no reported wind within max(15 m, 20 % of the height) in the raw IGRA file. Ranges are 95 % over stations.

**Where the file is wrong** (728 flights, 128 stations; vector error / speed bias against high-res, m/s):

| height | flights without a report | at reported heights | at filled heights |
|---|---|---|---|
| 50 m | 84 % | 0.49 / +0.06 | 0.96 / -0.28 |
| 100 m | 75 % | 0.34 / -0.05 | 1.13 / -0.69 |
| 150 m | 68 % | 0.42 / -0.08 | 1.25 / -0.76 |
| 200 m | 76 % | 0.41 / -0.11 | 1.24 / -0.60 |
| 300 m | 72 % | 0.57 / -0.04 | 1.27 / -0.46 |

**A. Shapes in those gaps** (464 flights, 84 stations; error minus the line's error, then speed bias). "Learned" = the blueprint's formula, scored on stations left out of the fit.

| height | line: error, bias | log | ERA5 curve | learned |
|---|---|---|---|---|
| 50 m | 1.03, -0.31 | +.191 [+.103,+.302], +0.30 | +.063 [-.010,+.130], +0.22 | -.015 [-.058,+.032], -0.02 |
| 100 m | 1.20, -0.70 | +.188 [+.064,+.315], +0.03 | -.114 [-.217,-.032], -0.14 | -.129 [-.223,-.056], -0.22 |
| 150 m | 1.30, -0.77 | +.223 [+.106,+.361], -0.10 | -.147 [-.232,-.077], -0.35 | -.140 [-.225,-.067], -0.31 |
| 200 m | 1.29, -0.62 | +.221 [+.126,+.321], -0.07 | -.112 [-.172,-.060], -0.31 | -.107 [-.166,-.053], -0.27 |
| 300 m | 1.32, -0.48 | +.206 [+.120,+.298], -0.07 | -.070 [-.123,-.023], -0.25 | -.067 [-.126,-.015], -0.21 |

- Is your mandatory-level reading right for gaps? Closer than the pooled PASS. I repeated your raw-level check on a new draw of stations (58 used): log minus line was +.17 [-.09,+.40] at standard pressure levels and -.62 [-.82,-.40] at wind-only levels. Levels are reported because the wind bends there, so the pooled result favours log.
- On the straight-run gap flag (718 flights) the ERA5 curve was clearly worse at 50 m: +.106 [+.043,+.169].

**B. Step size, 100-10 m speed (m/s)**

| stage | day | night |
|---|---|---|
| high-res flights, over the file's 10 m wind | 1.41 | 2.41 |
| balloon file, same flights | 1.00 | 1.66 |
| ERA5 rows at the b5 stations, 2005-18 | 1.31 | 1.66 |
| base target (ERA5 + departure), same rows | 1.36 | 1.61 |
| balloon file, same stations and years | 0.94 | 1.48 |
| b5 truth (itself filled), 505 day / 356 night cases | 1.17 | 1.68 |
| base net `siteT10_lw3`, same cases | 1.40 | 1.57 |
| arm I s100 / s200, same cases | 1.00 / 0.98 | 1.26 / 1.24 |

- Target: the file loses 0.41 by day and 0.75 by night. This is the larger loss.
- Fine-tune: arm I keeps 85 % of the filled b5 step by day and 75 % by night.
- Sampling: the net makes each member in one step, and the second seed gives the same numbers, so I see no loss there.
- The base net sits near its target. Its night step is weak because ERA5's is.
- **Correction to my "1.20 against 1.91":** that was partly selection (514 rows with a break). On all 1,535 b5 cases it is 1.16 against 1.44, and the 1.44 is itself filled.

**C. Toy, 100-10 m step after refilling the same flights**

| | all | day | night |
|---|---|---|---|
| line (now) | 1.26 | 1.00 | 1.66 |
| learned fill | 1.62 | 1.28 | 2.20 |
| full ERA5 curve | 1.68 | 1.33 | 2.30 |
| high-res | 1.78 | 1.41 | 2.41 |

The learned fill recovers 69 / 68 / 72 % of the missing step. The full ERA5 curve recovers a little more at 100 m but overshoots at 50 m (0.94 against 0.73).

**The gap flag matters most.** With gaps found by straight runs, a similar learned fill recovered only about 21 %. `fill_flags` marks 33 % of the filled 100 m winds at its present tolerance (.02) and 66 % at .11. So `q7_c1mask` at .02 tests a weak version of its own idea.

### Blueprint (check-blueprint: COMPLETE)
#### 1. id_and_title
- id: balloon-gap-report-fill
- title: Fill balloon wind gaps below 500 m from the reported levels plus a learned share of the ERA5 curve, with gaps taken from the raw report
#### 2. target_bottleneck
- target: iss.54, the 10-100 m wind step that the balloon fine-tune shrinks
- gap: file 1.26 m/s against 1.78 m/s in the same flights at high resolution (464 flights, 84 stations, 2017-19); arm I gives 1.00 by day and 1.26 by night on the b5 cases
#### 3. thinking_move
- move: ASSUMPTION_DELETER
- why: the file assumes that the wind is a straight line in height between two reported levels. At 100 m no wind is reported nearby in 75 % of flights, and there the line is 0.7 m/s too weak
#### 4. exact_math_and_mechanism
- equation: at a gap height h between reported heights a < h < b, for u and v: x(h) = Lo(h) + p_h [Go(h) - Lo(h)] + q_h [E(h) - LE(h)]. Lo = line and Go = log-height curve through the reported values at a and b; E = ERA5; LE = line through ERA5 at a and b. Reported heights keep their value. (p, q) = 50 m (.37, .19), 100 m (.09, .76), 150 m (.04, 1.02), 200 m (-.01, 1.14), 300 m (-.01, 1.16); refit on 2017-18 before the build
- shapes: gap flag (rows, 5) bool; p, q (5,); x (rows, 2, 5); D stays 179
- fixes: FIXES the training target, so the raw net learns the real step. Nothing is added to the net or after sampling
#### 5. code_insertion_point_and_shipping
- insertion: scripts/global/build_balloon_ft.py:169 (before the blend, u and v only), new output file name; the gap flag comes from the reported wind levels that tempest/ingest/igra_to_heights.py parses
- flag: --wind-gap-fill <npz with gap flags and p, q>, default off
- onnx: unchanged, no new operator
- bundle_mb: 0 added (training only)
- latency_ms: 0 added (training only)
- parity: with the flag off the built file is bit-identical; with it on, only u and v at 50-300 m on flagged rows differ
#### 6. graveyard_clearance
- nearest: balloon-gap-era5-shape (iss.54, on hold), native-level-mask and collinear-fill-mask (mr.30), BUFR1 (closed)
- difference: the on-hold idea puts the full ERA5 curve at every height, which is too strong at 50 m; this one takes a fitted share per height. mr.30 finds gaps by straightness and misses a third of them at 100 m even at tolerance .11; here the raw report says where the gaps are. BUFR1 replaced about 19,000 rows and was scored against filled truth; this corrects every flagged row
#### 7. falsifiable_prediction
- metric: 100-10 m speed step at the open masts, raw arm minus raw arm I, same seed
- flight: the step rises by 0.2 to 0.4 m/s by day and 0.3 to 0.6 m/s by night; no wind cell above 1 km moves by more than 1 %
- why: arm I follows its target (85 % of the file's step by day, 75 % by night), and the target's step rises by 0.28 by day and 0.54 by night
#### 8. discriminating_screen_2019_21
- data: the same high-res pairs for all 131 stations, p and q fitted on 2017-18, scored on 2019 at stations left out of the fit
- hours: 0.3
- pass: error against the high-res wind below the line's at 100, 150 and 200 m with the 95 % station range clear of 0, not clearly worse at 50 m, and at least half of the missing 100-10 m step recovered
- fail: any one of these missed; then close it and keep the mask arm only

## 3. What could make it wrong
- **The mast target stays out of reach.** Open masts report 2.03 by day and 3.35 by night; arm I gives 1.09 and 1.59, the base 1.46 and 2.03. I expect about 1.3-1.5 and 1.9-2.2, roughly back to the base net. The rest of the night gap is not a fill problem.
- **b5 can punish a correct fix.** Its truth at 50-300 m is filled by the same straight line. Judge those heights at masts, or on b5 rows with a reported wind near the height.
- The high-res 10 m wind is 0.37 m/s below the surface report. I measured steps from the file's 10 m wind; against the high-res 10 m wind the missing step would look larger.
- The shape table uses 84 of 131 stations, those with the smallest files, because I capped the reading time. The coefficients include 2019 rows, so they must be refitted on 2017-18.
- High-res flights exist only for 2017-19 in this test. I did not check gap shares or shapes for 1991-2016, which is most of the training file.
- ERA5 has assimilated many of these balloons, so its curve may be better here than at places without one.
- The fill adds no random part, so spread at 50-300 m could come out slightly low.
- The base and arm I stage rows come from different samples than the high-res rows. Compare within a sample, not across.

## 4. Next experiment
**Pass rule first.** Raw arm against raw arm I, same seed, 2019-21, open masts as judge:
1. The 100-10 m step moves toward the mast reports by day and by night, both 95 % ranges clear of 0.
2. Mast wind CRPS at 100 m is not worse by more than 1 % with a clear range.
3. No b5 cell above 1 km is worse by more than 1 % with a clear range; below 1 km count only heights with a reported wind.
Stop after seed 1 if 1 fails; otherwise three seeds decide (D-01).

**Order**
1. Run the screen in blueprint section 8 on all 131 stations.
2. If it passes, extract the gap flags once from the raw IGRA files. I have not timed this for the full archive.
3. Build a new fine-tune file and train arm I on it, seed 100.
4. Before `q7_c1mask` runs, give it the same raw gap flags, or at least tolerance .11. It is the shape-free alternative.

**Not checked:** the effect on training (only the target was tested), T and RH gaps, and gaps above 300 m.
