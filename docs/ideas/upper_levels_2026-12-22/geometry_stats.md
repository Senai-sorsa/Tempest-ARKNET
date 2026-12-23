# Upper levels: ideas from geometry, transport and statistics (2026-12-22)

CPU only, no gate run, no commit. Everything is an offline copy of the chain above 34 km (net F1a plus the wind climatology layer), not the served
product. Changes are CRPS in % over 36-70 km, minus = better, [95 % range] from resampling days (2022-23) or station-months (rockets).
(m) measured here, (d) derived, (g) guessed. Scripts and logs: `scripts_geometry_stats/`.
Rows: fit 2016-21 (15,730), DEV 2022-23 (7,865 rows, 72 days, looked at only), rocketsonde winds 1969-88 (20,048 soundings).
"Balance wind" = wind worked out from MLS pressure fields. "Table" = error size per latitude zone, season and height (336 numbers).

## Bottom line
- **New ability, PASS (G7): a 90 % wind range that is honest against real measured wind,** at stations not used in the fit and in a later decade.
  At 40/50/60/70 km, 15 deg or more from the equator, the range holds .87/.92/.91/.88 of the u values and .88/.91/.90/.87 of the v values.
  Today it holds .72/.61/.52/.38 (u) and .61/.36/.23/.12 (v). (m)
- **The whole package against today's served wind, same rockets:** u -6.6 % [-7.1, -6.2], v -21.9 % [-22.6, -21.2], better at 10 of 10 stations;
  tropics u -10.4 %, v -22.9 %, 2 of 2 stations (m). Package = half F1a + half layer for u and v, spread from 5 numbers, wave term of 2 numbers.
- Much of that gain was already known (`rocket_wind.md`, plan rows s1.158 and s1.159). New here: 5 numbers do the work of the 336-number table and
  follow the state of the day; the wave term; v weight .5 now also holds on DEV; the u spread now passes on MERRA-2 and balance wind too.
- **The catch:** the wave term makes scores worse against the smooth references (table under G7). Which truth counts is a product choice.
- **Not solved:** the mean near the winter poles (nothing helped) and the tropical u mean (FAIL).

## The draw (seed 20261222, one draw, written before looking for links; `draw.log`)
Spatial point processes (at most 5 fitted numbers) | extreme values (from the top down) | vortex-following coordinates (only place and date) |
topology (one observation) | stochastic orders (no input below 18 km) | copulas (no neural network) | vines (no height coordinate) | hierarchical
Bayes (no input below 18 km) | information geometry (one observation) | EMOS (at most 5 numbers) | empirical likelihood (from the top down) |
moving frames (no input below 18 km) | quantile methods (from the top down) | state mixtures (only place and date).

## Ideas (29; full text and scores in `ideas.txt`, second ranking in `ideas_rank2.txt`)
| group | ideas | outcome |
| --- | --- | --- |
| spread from the state of the day | 10.1 five numbers (9.1 as a term), 10.2 same for T | G1 PASS |
| three biased sensors | 8.3 what rockets see beyond the smooth truths | G7 PASS |
| mean weight | 10.3 weight by distance between the two guesses; .5 for v | G6 FAIL; G8 PASS |
| pooled rocket climatology | 8.1 tropical u, 8.2 v and mid-latitude u | G2 FAIL |
| wind frame | 3.3 and 12.2 corrector along / across the 34 km wind | G3 FAIL |
| joint noise | 12.1 error ellipse along the wind, 6.1 link of T, u, v errors | G4 FAIL |
| tails | 2.1 generalised Pareto and Student tails | G5 FAIL on score, useful for the 99 % range |
| not tested, ranked lower | 2.2, 4.1, 4.2, 5.1, 7.1, 7.2, 9.1 alone, 11.1, 13.1 | about 3 of 6 points |
| not tested, close to known failures or not testable here | 1.1, 1.2, 3.1, 3.2, 5.2, 6.2, 9.2, 11.2, 14.1 | 2 of 6 or less |

## Tests (all m; rules are at the top of each script, written before its run)
**G1 spread from five numbers, PASS** (`g1_spread`). log sd = a0 + a1 (z-55)/20 + b1 log(|F1a - layer| + 3) + b2 (34 km wind speed / 30) + b3 log(net's own sd).

| DEV 2022-23 | against served | against the table |
| --- | --- | --- |
| u, MERRA-2 | -5.7 % [-6.1, -5.3] | -0.6 % [-0.9, -0.4] |
| u, balance wind | -3.5 % [-4.0, -3.0] | -0.5 % [-0.8, -0.2] |
| v (mean as served), MERRA-2 | -17.9 % [-18.3, -17.6] | -2.1 % [-2.5, -1.8] |
| v (mean as served), balance wind | -4.4 % [-6.0, -2.8]; 68-76 km +4.9 % | -0.9 % [-1.5, -0.4] |
| T, SABER / MLS | -1.3 % [-1.4, -1.1] | -0.4 % [-0.6, -0.3] |

- The breakthrough mark set for it (5 % on both truths for u) was missed: 3.5 % on balance wind.
- Numbers a0, a1, b1, b2, b3: u .848 -.127 .189 .053 .538; v .326 -.024 .531 .039 .465 (v mean = layer only; refit for weight .5).
  T .779 .295 0 .023 .635, where the b1 term uses |v at 34 km| in place of |F1a - layer|.

**G1 carried to rockets, unchanged, PASS but tiny against the table** (`g2_transfer`). Against served: u -6.4 %, v -15.0 %; tropics -8.8 %, -13.8 %.
Against the table: u -0.1 %, v -0.4 % (tropics u +0.3 %). u weight .5 stays the best choice (.75 ties, 0, .25 and 1 are worse).

**G7 wave term, PASS** (`g7_waves`, `g8_check`). MERRA-2 and balance wind are smooth; a rocket sees small waves too. sd^2 = five^2 + extra^2.
Extra sd at 40/50/60/70 km: u about 4/6/10/16 m/s, v about 4/6/8/12 m/s (mean of the two halves). Fitted on 1969-78 at half of the stations,
scored on 1979-88 at the other half, both ways.

| wave term against G1 alone | u | v |
| --- | --- | --- |
| rockets, 15 deg or more (4,220 soundings, 13 stations) | -0.4 % [-0.5, -0.3] | -1.1 % [-1.2, -0.9] |
| rockets, tropics (1,067 soundings, 3 stations) | -0.8 % [-1.0, -0.6] | -0.9 % [-1.1, -0.6] |
| values outside the 99 % range at 70 km, 15 deg or more | 10.8 -> 1.7 % | 13.1 -> 2.2 % |
| DEV MERRA-2 | +1.3 % [1.1, 1.5] | +2.4 % [2.1, 2.7] |
| DEV balance wind (68-76 km: u +9.6 %, v +21.1 %) | +2.1 % [1.7, 2.4] | +5.6 % [5.0, 6.2] |

- The gain is in honesty of the range, not in CRPS. Tropical u stays slightly narrow (.86-.89).
- The extra also holds rocket sensor noise and changes since 1988, so it is an upper limit for the real waves, mostly at 70 km (d).

**G8 v mean weight .5 with five numbers against weight .25 with the table, PASS** (`g7_waves`). Rockets -3.0 % [-3.3, -2.8], tropics -5.1 %,
DEV MERRA-2 -8.1 % [-8.6, -7.6], DEV balance wind -1.1 % [-1.8, -0.3]. Against served on balance wind -9.1 % [-11.0, -7.1], 68-76 km +1.7 %.
The weight .5 was picked after seeing the rockets, so the balance wind is the only clean check: F1a was trained on MERRA-2.

**G2 rocket climatology of the mean, FAIL** (`g3_tropics`). u within 25 deg of the equator -2.1 % (rule 5 %), at a new place +0.4 %; on DEV MERRA-2 +9.7 %.
Within 15 deg -5.0 %, but that is known stations only (new place -1.4 %, range reaches 0). v within 25 deg -1.7 %, new place 0.0 %, DEV MERRA-2 +2.4 %.

**G3 corrector in the wind's own frame, FAIL** (`g4_frame`). T in polar winter -0.4 % [-1.1, +0.2], no better than plain east / north (tie).
Side find: a plain linear corrector gives T -1.6 %, u -3.9 %, v -4.7 % over all rows, but nothing for T and u in polar winter. The site's own
18-34 km column holds no more usable information (linear) about the winter-pole mean. Wind gain is against MERRA-2 only, so not proposed.

**G4 error ellipse and links, FAIL** (`g4_frame`). Links between T, u and v errors are .10 or less, so independent noise is right.
Wind speed CRPS gets 0.5-0.6 % worse with the turned ellipse.

**G5 tails, FAIL as a score rule** (`g4_frame`; score of the outer quantiles). DEV T -1.0 %, u -0.1 %, v +0.1 %, all ties; rockets u -11.9 %, v -20.1 %
(before the wave term). Useful: the share outside the 99 % range falls from 1.6-2.0 % to 0.9-1.0 % on DEV. The 99.5 % point is 2.86 sd (T),
2.95 (u), 3.08 (v) instead of 2.58.

**G6 u weight by distance between the guesses, FAIL.** MERRA-2 -5.7 %, but balance wind +5.5 % and rockets +2.8 %. MERRA-2 favours the net that was
trained on it: never choose the F1a weight on MERRA-2 alone.

No repair was used. The one invalid set of numbers: the line marked "as built" in `g2_check.log` (pressure in hPa given to a net that needs Pa, wind
bias of 20-60 m/s). It is kept as the diagnosis; every rocket number above comes from after the repair. `scripts_main/rocket_wind.log`
has the same fault in its F1a arms; use `rocket_wind2.log`.

## Proposals, best first (all CPU, served members, before any default changes)
1. **Change to s1.158 / s1.159: five-number spread in place of the table, v weight .5.**
   Pass: v 36-70 km at least 5 % better than today on rockets and on balance wind, and better than arm (b) of s1.158 on both; u at least 3 % better on
   rockets and on balance wind; CI clear of 0. Kill: worse than the table on either reference, or a jump at 34-38 km, or 19-34 km changed.
   Cost: hours of work, no training. Risk: F1a is refitted (s1.168), then the numbers must be refitted as well.
2. **Wave term as an option "range for real wind",** default decided by the user, because it costs 1-6 % against the smooth references.
   Pass: cov90 .87-.93 at 40-70 km on rockets 1979-88 at stations not used, u and v, 15 deg or more. Kill: served members already hold these waves
   (cov90 above .93), or the extra makes layer-to-layer jumps larger than in rocket profiles: it must be drawn as smooth waves in height, not level by level.
   Cost: small. Risk: at 70 km part of it is sensor noise (3,584 soundings reach 70 km).
3. **Heavier tails for members above 34 km** (map the outer 5 % with the G5 points), only if 99 % ranges matter to users.
   Pass: share outside the 99 % range .8-1.2 % on DEV for T, u, v with CRPS within 0.1 %. Kill: CRPS worse by more, or T profiles with impossible lapse rates.
4. **Winter-pole mean: stop site-column correctors.** It needs information from elsewhere (live wave state or satellite T). (g)

## Not checked
- The served API and real members: all inputs at 34 km are emulated, so errors that come up from below may change the sizes.
- Vertical link of the wave term, member smoothness, wind shear, pressure and density with the new wind.
- How much of the wave term is rocket sensor noise; rockets were mostly launched near local noon, so tides at other hours are not covered.
- Winter poles against rockets above 60 km (few soundings). Data of 2024 or later was not touched.
- The 1979-88 rockets were seen in G1/G2 before G7; the wave numbers are held out, but the choice of the idea is not.
