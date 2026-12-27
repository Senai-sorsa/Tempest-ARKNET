# Answer to task_066

answered 2026-12-26 09:22; check it before use

# Answer 066: the u-v link of the southern belt

## 1. Answer
1. **Real, in all southern regions and both periods, and lost in the net.** 25-60 S, 6-11 km: balloons -.22, ERA5 rows -.20, training target -.20, net .00 to -.05. It is the mirror of the north (+.11), and the net has only about half of the northern one.
2. **No sign, mirror, season or frame error found. It matters very little:** giving the members the balloons' link improves the wind score by .08 % at 3 km and .15 % at 10 km; landing drift, shear and direction spread do not move usefully.
3. **Do not spend a run on it.** Record it as the same-height sibling of iss.17. If a new base is trained anyway, one pair type can ride along (section 4).

## 2. Evidence
Measure: correlation of u and v anomalies at the same height, averaged over the heights of a band. Brackets are 95 % ranges, stations (or grid points) resampled. Net = `mr33_siteT10_lw3`. All CPU, inline, nothing saved.

**2a. Balloons without any net** (anomaly from the station's own calendar-month mean, at least 8 flights, stations weighted equally). This removes the doubt of 062 that the error of the net's case mean makes the link.

| Belt | Years | Flights / stations | 1-6 km | 6-11 km |
|---|---|---|---|---|
| 25-60 S | 1991-2018 | 39,337 / 55 | -.14 [-.17, -.11] | -.22 [-.25, -.19] |
| 25-60 S | 2019-21 | 2,353 / 37 | -.16 [-.22, -.11] | -.22 [-.27, -.16] |
| Australia, NZ | 1991-2018 | 15,710 / 24 | -.14 | -.21 |
| South America | 1991-2018 | 14,810 / 20 | -.11 | -.22 |
| Africa, islands | 1991-2018 | 8,817 / 11 | -.20 | -.25 |
| 25-60 N | 1991-2018 | 27,630 / 404 (sample) | +.07 [.05, .08] | +.12 [.10, .13] |
| 25-60 N | 2019-21 | 31,299 / 397 | +.08 [.06, .10] | +.11 [.09, .13] |

All three southern regions are also clear of 0 on 2019-21. So the sign is the mirror; the southern link is about twice as strong. (062's -.33 at 6-11 km was too high.)

**2b. Where it is lost** (years 1991-2018; anomaly from the net's mean for the same row; up to 3,000 ERA5 rows per belt; 16 members)

| 25-60 S | 0-1 km | 1-6 km | 6-11 km | 11-18 km |
|---|---|---|---|---|
| Balloons (2,200 flights) | -.01 | -.12 | -.23 | -.20 |
| ERA5 rows | .00 | -.14 [-.17, -.11] | -.20 [-.24, -.17] | -.22 [-.25, -.19] |
| Departure bank, as scaled in training | -.01 | -.02 | -.03 | +.04 |
| Training target (row + donor, p .7) | -.01 | -.13 | -.20 | -.18 |
| **Net, same rows** | -.05 | **-.01** | **-.05** | **.00** |
| Net, balloon rows | -.06 | +.02 | .00 | +.03 |

| 6-11 km, other belts | 60-90 S | 0-25 S | 0-25 N | 25-60 N | 60-90 N |
|---|---|---|---|---|---|
| ERA5 rows | +.14 | -.15 | +.14 | +.04 | -.06 |
| Training target | +.14 | -.13 | +.10 | +.03 | -.06 |
| Net | +.09 | -.01 | +.03 | +.03 | +.07 |

- The bank has almost no link, but its wind sd is about 4.4 m/s against 14-15 for ERA5, so it hardly dilutes. Its row pick keeps the hemisphere (`tempest/generator/train.py:625`).
- The net is mostly near 0 or slightly positive everywhere: it learns a weak average link and little of the change by belt. 60-90 S is the exception (+.09 of +.14).
- Likely cause (reasoned, not tested by an ablation): only the energy score (`es_weight` .1) sees u and v at the same height with sign. The per-value and step scores do not, and `LAYER_CROSS` / `LAYER_CROSS_TURN` (`tempest/generator/train.py:591-592`) hold no same-height u-v pair.
- Not one net's accident. 25-60 S at 6-11 km, 500 balloon rows of 2019-21, nine nets: -.03 to +.03 (`lx10_lw3` -.03, `lx6_lw3` -.03, `nd64_v2` .00, `gapf_ftI_s300` +.01, `ft_wd4z3_s200` +.03).

**2c. Plain errors**
- Sign and frame: balloons and ERA5, two separate sources, agree in every belt from 60-90 S to 25-60 N. A flipped v or a rotated frame in one of them would break that.
- Mirroring: the training target has the right sign in both hemispheres, so no step before the net mirrors it.
- Season shift: 25-60 S mean u at 6-11 km, December-February / June-August: balloons 19.5 / 27.5, net 18.0 / 26.6 m/s. Not shifted. The link is missing in both seasons (balloons -.21 / -.20, net .00 / -.01).

**2d. What it is worth.** Test only, not a product step: member u, v anomalies re-linked at each height to the 1991-2018 balloon values, spread and mean kept; scored on 2019-21 balloons, 60 members.

| Change in energy score | 25-60 S | 0-25 S | 25-60 N |
|---|---|---|---|
| Wind vector, 3 km | -.08 % [-.13, -.03] | -.04 % [-.11, .03] | .00 % |
| Wind vector, 10 km | -.15 % [-.23, -.07] | -.07 % [-.15, .01] | -.03 % [-.06, -.01] |
| Drift 0-3 km (mean wind of the layer) | -.01 % [-.03, .01] | -.03 % [-.05, -.01] | .00 % |
| Drift 0-10 km | -.13 % [-.21, -.04] | -.01 % [-.11, .09] | .00 % |

- Direction spread, 25-60 S: 61.3 -> 61.4 degrees at 3 km, 38.8 -> 38.5 at 10 km.
- Shear, 25-60 S, 1-3 km, 95 % point: 16.32 -> 16.34 m/s, balloons 19.01. The missing shear there is a separate, larger gap that this link does not touch.

## 3. What could make it wrong
- "Drift" is the height-mean wind of 0-3 and 0-10 km, not a flown trajectory with a fall speed.
- The re-link test fixes same-height pairs only. A net that learned the link might also learn turning with height (iss.17), which could be worth more; not measured.
- ERA5 rows are grid points, balloons are stations. Their northern values differ (+.04 against +.08 to +.12), so compare the net with ERA5 rows on the same rows.
- 2b and 2d use flights that reach 11 km, which leaves out some strong-wind days.
- The nine-net comparison has no ranges.

## 4. Next experiment
**None on its own.** The gain is at most .15 % in one belt, far under anything Rule S can resolve, and iss.20 already says no further tie arms.

Only if a new base with `layer_cross_weight` is trained for another reason: add two pairs in the style of `LAYER_CROSS_TURN`, behind their own opt-in switch: `("u", 1000, 6000, "v", 1000, 6000)` and `("u", 6000, 11000, "v", 6000, 11000)`. The score is a mean over all rows of the matrix, so raise the weight in proportion to keep the old pairs' pull. It uses the existing sum-and-difference score, with no latitude input.

Rule, written now (2019-21 balloon rows, link at 6-11 km, 25-60 degrees, half difference (N - S)/2; balloons .17, this net .03):
- PASS: half difference at least .08, southern link at or below -.10, and no Rule S cell more than 1 % worse with a clear range.
- CLOSED: half difference under .05.
- Between: no second run for this target alone.
- Expect a CRPS tie. A pass is a realism gain, not a score gain.

Suggested ledger line: "iss.17, same-height part: southern u-v link -.22 at 6-11 km is in ERA5 and in the target, about 0 in nine nets; worth at most .15 % of the wind score; no arm."

Not checked: an ablation of `es_weight`, real descent trajectories, 2022-23 (not touched), other seeds of the base.
