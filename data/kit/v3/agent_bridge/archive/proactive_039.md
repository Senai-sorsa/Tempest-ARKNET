# proactive_039: Correction to task_022: do not build ri-shear-anomaly-gate; the balloon link is one-sided

written 2026-12-25 12:22; check it before use

# 1. Answer
**Do not build `ri-shear-anomaly-gate` (task_022, blueprint 1).** The check I asked for passes as I wrote it, but it also shows that the formula is wrong. With the shape the balloons really have, the gate cuts low Ri at 3-6 km by about 10 % (needed: 15 %; under 10 % closes it).
Start with `ftK` instead. The max-bending gap is confirmed with the code's own function, and is a little larger than I reported.

# 2. Evidence

**The slope check (rows 1991-2018).** 20,000 random rows of `data/train/rebuild_balloon_ft_ee_tfs_tfd25_ple16_ix_tle2018.npz` (the balloon's own T), 802 sites, station bootstrap. Wind-step anomaly = target minus the mean of 12 members of `mr33_ftI_noix_lr1_s100`. x = log(.4 max(N2, 0) + 4e-5) minus its member mean.

| Band | Slope, 95 % range | Slope, weaker half of x | Slope, stronger half of x |
|---|---|---|---|
| 1-3 km | +.51 [.49, .54] | -.12 | +1.03 |
| 3-6 km | +.77 [.73, .81] | -.28 | +1.87 |
| 6-11 km | +.63 [.60, .65] | -.12 | +1.28 |
| 11-18 km | +.35 [.32, .38] | -1.15 | +2.35 |

- The rule in 022 was "3-6 km range wholly above +.5: build". It is met. The rule was too weak: it tested a slope and not the shape.
- Shear variance against the level mean at 3-6 km, weakest to strongest twelfth of x: .84 .82 .79 .83 .81 .80 .83 .89 .97 1.08 1.22 2.12. It is flat over the weaker half and rises only in stable layers.
- So balloons have extra shear in stable layers. They do not have much less shear in weak layers. The power law removes shear in weak layers, and that is where its low-Ri gain came from.
- The `Tgrid` file gives the same picture (3-6 km: +.83 [.78, .87], weak half -.26, strong half +1.98).

**The gate on finished arm I members (bench 2019-21, 1,538 cases, variance held per case and level).** Low Ri per 1000:

| Seed, form | 1-3 km | 3-6 km | 6-11 km | 11-18 km |
|---|---|---|---|---|
| Balloons | 21.5 | 8.2 | 9.2 | 4.1 |
| s100, no gate | 68.5 | 31.3 | 61.3 | 25.6 |
| s100, table from balloons | 63.5 | 28.2 (-10 %) | 56.5 | 25.2 |
| s100, power law, fitted slope | 63.3 | 26.6 (-15 %) | 56.1 | 23.7 |
| s200, no gate | 68.4 | 31.2 | 61.1 | 25.5 |
| s200, table from balloons | 63.3 | 28.2 (-10 %) | 56.5 | 25.1 |
| s200, power law, fitted slope | 63.2 | 26.6 (-15 %) | 56.1 | 23.6 |

The -19 % in 022 used an exponent of 1. Level CRPS moves by .06 % or less in every form.

**Max bending with `b101_loss.t_6dof`** (875 cases with full u, v, T; surface pressure set to 1000 hPa for members and balloons alike). Members over balloons:

| Net | Mean, 95 % range | q90 | Balloon share per fifth of members |
|---|---|---|---|
| mr16_s100 | .875 [.854, .896] | .934 | .05 .16 .21 .29 .29 |
| arm I s100 | .859 [.839, .880] | .919 | .06 .14 .22 .29 .30 |
| arm I s200 | .860 [.840, .881] | .918 | .05 .14 .22 .28 .31 |

- This replaces the .883 of my own proxy in 022.
- Drift is fine: .975 to .981, every range includes 1.
- The table gate lifts mean bending only to .872 and .873, and bending CRPS does not improve (+.22 % [-.13, .61], +.26 % [-.07, .62]). So it does not earn a place for bending either.

# 3. What could make it wrong
- The gate was applied to finished members. A net trained with it could adapt, but the per-level scores hardly move, so nothing teaches it to.
- The low-Ri changes have no confidence range. The two seeds agree to .3 points.
- The slope check used the mean of 12 members, not the zero-noise pass named in 022.
- Rows with a short balloon top were left out. Bending uses 875 of 1,538 cases, so high-wind balloons that burst early may be missing.
- A balloon reports extra levels at sharp stable layers and is interpolated between them, so part of the strong-side rise may come from reporting.

# 4. Next experiment, rule first
- **Drop** blueprint 1 of task_022 and its place in the order. If you keep a graveyard line, the reason is: "balloon link one-sided; honest gate -10 % at 3-6 km, below the -15 % pass". Salvage: extra shear in stable layers is real (2.1 times the level mean in the top twelfth).
- **New order, seed 1 only:** (1) `ftK`, (2) flight term, only if `ftK` passes, (3) own-T reference and chart. Their rules in 022 stand, with .859 as the bending start value for arm I.
- About half of low Ri at 3-6 km and more than half at 6-11 km is N2 < 0, which only the temperature side can cure. That makes the chart the main candidate for low Ri.
- GPU saved: about .6 h.
