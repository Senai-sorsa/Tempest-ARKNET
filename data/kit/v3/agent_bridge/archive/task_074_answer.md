# Answer to task_074

answered 2026-12-26 11:53; check it before use

# task_074: forest wind bias at 30 m masts

## 1. Answer
1. It is the mast: at 30 m these sensors stand a few metres above the trees, while the net and ERA5 both describe open ground. ERA5 has the same bias at the same masts (+1.6 m/s, arm I +1.5).
2. A canopy formula could win about 35 % at 30 m, but -.6 % (not clear) at 100 m and -.4 % at 200 m. It only works as a step after the draw, and no training row can teach it. **Close; no Blueprint.**
3. **The 30 m bias does not cause the gap-fill veto.** With it removed, the 100 m strong-wind cost is still +7.3 % [3.4, 11.3]. The reopen condition in 0xd6 (from my task_069) is wrong and should be replaced.

## 2. Evidence
CPU reads of finished draws, 2019-21, raw, `truth_v3.npz`, group `tower_forest`; nothing trained or saved. Ranges are 95 %, by mast. Arm I = `mr33_ftI_noix_lr1`, base = `mr33_siteT10_lw3_b2`, fill = `gapf_ftI`. Seed 100 unless said.

**Q1. Net or mast: mast**

| Mast | Sensor, m | Canopy, m | Canopy / sensor | Arm I / observed mean wind | CRPS change with canopy formula |
|---|---|---|---|---|---|
| sodankyla | 32 | 12 | .38 | 1.26 | -5 % |
| svartberget | 35 | 20 | .57 | 1.49 | -21 % |
| ispra | 40 | 25 (guess) | .62 | 1.68 | -32 % |
| hyltemossa | 30 | 19 | .63 | 1.65 | -30 % |
| park_falls | 30 | 24 (nearby site) | .80 | 1.72 | -36 % |
| gartow | 30 | 25 (guess) | .83 | 1.70 | -35 % |
| norunda | 32 | 28 | .88 | 2.50 | -64 % |
| karlsruhe | 30 | 28 (guess) | .93 | 1.76 | -35 % |

- Rank correlation of canopy/sensor height with the bias ratio: .93 over 8 masts; the order is also exact on the 5 without a guessed height.
- **Stability:** day/night is the only split I made. Bias +1.71 by day, +1.72 m/s by night: no difference.
- **Wind speed:** net minus mast at the 10 / 50 / 90 / 97 % point of each distribution: +.23 / +1.38 / +3.67 / +5.35 m/s. It grows with speed, as a sheltering factor does, not a fixed offset.
- **Height:** arm I at 100 m in forest is +.38 m/s by day and -.36 by night (8 masts). The excess is a 30 m matter.
- **Open masts have the opposite sign:** arm I at 30 m -1.32 day, -1.17 night (18 masts). A general cut of 30 m wind would hurt there.

**Q2. ERA5 carries it.** Six masts with both a 30-40 m sensor and ERA5 points near them (land, within 250 km and 300 m of elevation, 2-6 points, 2014-18, 10 and 100 m wind joined by a log curve):

| Bias against the mast, m/s | Day | Night | Mean |
|---|---|---|---|
| ERA5 | +1.36 | +1.86 | +1.61 |
| base | +1.72 | +1.91 | +1.81 |
| arm I | +1.51 | +1.54 | +1.53 |

So the target already contains about 90 % of the base's bias and all of arm I's. The balloon fine-tune takes off about .3 m/s. I found no sign of a separate net fault.

**Q3. Ceiling** (CRPS change against raw arm I)

| | 30 m (8 masts) | 100 m (8) | 200 m (7) |
|---|---|---|---|
| Oracle: each mast's own mean factor | -39.5 [-52.8, -26.9] | -3.0 [-5.2, -.8] | -4.4 [-9.7, -.8] |
| One forest factor, mast left out | -34.5 [-45.2, -20.2] | +.9 [.3, 1.4] | +1.1 [0, 2.5] |
| Net read at sensor height minus .7 canopy | -10.9 [-13.2, -8.0] | +.5 [-.7, 1.6] | +.6 [-.3, 1.3] |
| Canopy log formula from the net's own 200 m wind | -34.7 [-47, -23] | -.6 [-1.4, .3] | -.4 [-1.0, .1] |

- Formula: u(z) = u(200) ln((z-d)/z0) / ln((200-d)/z0), with d = .7 h and z0 = .1 h (textbook constants, not fitted; h = canopy height). Seed 200 at 30 m: -34.5 %. With h x .8, x 1.2 or a flat 20 m: -27 to -32 %.
- The equal mean of the three bands falls by about 8 %. **So your "below 1 %" line is not what closes this.** What closes it:
  1. *No training route.* 0x84: airports in forest have sensors in clearings, ln(report / ERA5) only -.05 from open sites. Masts are CC BY-NC, judge only. Nothing we may train on shows wind just above trees.
  2. *Post-hoc.* What remains is a formula on finished draws. By our own gates that is KILL_POSTHOC, and it says nothing about whether the net is good.
  3. *No goal gains.* The gain sits only at 30 m over trees. Airport and balloon scores do not contain such points.
- It could be an optional tool setting ("I am above a forest of h metres", off by default). That is a product choice for the user, not a score gain.

**The gap-fill veto (0xd6)**
Fill against arm I, threshold-weighted CRPS above each mast's q90, seeds 100 / 200:

| Forest masts | Raw | Both with canopy formula | Both with own-mast factor (oracle) |
|---|---|---|---|
| 30 m | +3.9 / +3.9 | +11.9 / +11.1 | +.1 / 0 |
| 100 m | **+11.6 / +11.2** | **+7.3 / +7.1** | -.3 / -.3 |
| 200 m | +5.7 / +5.3 | +4.9 / +4.6 | -.2 / -.2 |

- Raw 100 m reproduces task_069 (+11.6 / +11.1), so the setup matches. Except in the oracle column, every cell is clear of 0.
- With the 30 m bias gone, most of the 100 m cost stays, and at 30 m it grows.
- The oracle column names the cause: the fill makes the mean wind at these masts too strong at 100 m. By day: mast 5.09, arm I 5.47, fill 5.82 m/s. By night the fill is right (5.84 / 5.48 / 5.92). The shape of its distribution is fine.

## 3. What could make it wrong
- Canopy heights: three are my guesses (gartow, karlsruhe, ispra) and Park Falls comes from the neighbouring Willow Creek site. The result survives +-20 %.
- Eight masts, mostly Europe. Norunda has the largest gain, but only sodankyla falls below 20 %.
- ERA5 is from nearby points and 2014-18, the masts from 2019-21. Norunda and svartberget have no ERA5 point in range.
- I tried two canopy forms and show both. The masts were already known to me, so this is a diagnosis, not a clean test.
- With the outcome-selected tail (only reports above q90) the fill looks *better* by 9.4 % at 100 m. That form rewards any arm with more wind; the table uses the registered kind.
- Not checked: stability from the masts' own temperature step, wind direction, season, seed 300.

## 4. Next experiment
**None for the forest bias: no training, no rows.** Suggested record: *closed; mast exposure above the canopy, shared by ERA5; not a net fault. Print the forest 30 m line as information only.*

**Suggested replacement for the reopen line of 0xd6:** drop "after the forest wind bias at 30 m masts is removed". Reopen only for a fill whose *daytime* 100 m wind is not raised above the masts. Rule, written now, seed 100 first:
1. forest masts 80-132 m, threshold-weighted CRPS above q90: not more than 1 % worse than arm I with a clear range;
2. mean daytime 100 m wind at those masts: at most +.10 m/s over arm I;
3. night step 10-100 m at the seven open masts: keeps at least 80 % of the fill's gain (+.35 m/s);
4. the registered b5 veto cell: not more than .5 % worse, clear.

A fill by night only is the obvious candidate. I do not recommend it yet: it is an idea from this same data, task_059 found no reason to split the fill weights by day and night, and 79 % of the b5 cost falls between 18 and 06 sun time, so line 4 would probably fail.

**Sources for canopy heights**
- Norunda 28 m: https://acp.copernicus.org/articles/23/7839/2023/
- Hyltemossa and Svartberget 19-20 m: https://sweden.icos-cp.eu/ecosystem , https://sweden.icos-cp.eu/Svartberget
- Sodankyla 12 m: https://en.ilmatieteenlaitos.fi/ghg-sodankylaicos
- Willow Creek 24.3 m: https://cheas.psu.edu/fieldsites/wcreek/wcreek.html
(read through search summaries, not the full pages)
