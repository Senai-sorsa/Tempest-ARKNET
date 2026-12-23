# Middle-atmosphere physics and what instruments really see, 18-80 km, 2026-12-22

CPU only, no gate run, no commit. The served chain was rebuilt offline (same copy as `rocket_wind.md`), so gains must be repeated on real members.
Marks: (m) measured, (d) derived, (g) guessed. Scripts and logs: `scripts_physics_instr/`. Pass rules stand at the top of each script and were written first.

## Bottom line
- **The served wind above 34 km has no hour of day. Adding the daily (24 h) tide from a MERRA-2 table fixes a real miss.** On rocketsondes v CRPS
  falls 4.5 % outside the tropics, 12 of 12 stations; at 48-56 km the v bias at launch hour goes from -4.3 to +0.3 m/s (m).
- **The gain adds to the honest v spread table, it is not shared:** -4.7 % on top of the table (m). Table, tide and an F1a weight of 0.25 together:
  -20.9 % against served, against -14.7 % for the table alone (m).
- **A modern independent instrument agrees with the tide.** A ground wind radiometer (2017 at 21 S, 2018 at 69 N) shows the same v tide: slope 1.03 and
  1.12, hour of maximum mostly within 1-3 hours at 46-66 km (m).
- **The 12 h tide is missing everywhere in our tables** and the radiometer shows a steady one of about 1-9 m/s, typically 3 (m). New gap, not fixed.
- The joined SABER + MERRA-2 table for tropical u does **not** help in CRPS: FAIL.
- Part of the density excess at 78-88 km goes away with a year trend in MSIS, but the gain is only 2 %.

## Data
| data | used for | limits |
| --- | --- | --- |
| Rocketsondes 1969-88, 20,048 usable for the full chain | judge of wind | near local noon; old decades; 3 tropical stations with 100+ even-year soundings |
| MERRA-2 month means at 00 and 12 UTC, fit to 2021 | the tide table | two hours a day: holds the 24 h tide, cannot hold the 12 h tide |
| Wind radiometer WIRA-C, 2017 and 2018, one value per 2 h | modern check of the tide | 3 months per site; each value is a 12-day mean, so only about 8 independent blocks |
| SABER 2002-21 | tropical balance wind, density trend | instrument drift can look like a trend; 2022-23 only looked at |

## Tests
| # | test (idea) | result | verdict |
| --- | --- | --- | --- |
| T1 | tide in v (21), rockets, even years | \|lat\| >= 15: -4.1 % [-4.6, -3.6], 13/13 stations; < 15: -4.9 % [-5.8, -3.9], 4/4 (m) | **PASS** |
| T1 | tide in u | on top of F1a weight 0.5: -0.12 % [-0.26, 0.02] | TIE |
| T1c2 | tide + F1a weight 0.25 in v, each arm with its own honest spread | -7.1 % [-7.6, -6.6], 12/12 | **PASS, over 5 %** |
| T5 | setting per zone, and with the spread table | see below | **PASS in all zones** |
| T6 | tide against the radiometer, 40-66 km | v at 21 S: slope 1.03 [0.83, 1.23], daily 24 h part 24 % smaller once removed | **PASS** |
| T2 | tropical u from SABER pressure (8, 26, 29) | 12.2 m/s rms error against 7.1 served; average with MERRA-2 7.2 | FAIL, repair FAIL |
| T7 | that average as a table high up, in CRPS | see below | FAIL |
| T3 | is the density excess the age of MSIS? (14, 17) | 78-88 km density error -2.1 % [-2.9, -1.2] | own rule PASS, too small |
| T4 | three-way T comparison (7, 30) | crashed on the file layout; not repaired, since `other_fields.md` did this comparison | NOT DONE |

### T5: which v weight and tide would I ship? (`t5_ship.log`)
Mean = w x F1a + (1 - w) x (today's layer + tide). F1a knows the hour already, so the tide goes only on the other part. Chosen on odd years; "ship" is the
smallest w within 0.5 % of the best. Judged on even years, 36-70 km, spread table refitted for each mean and never fitted on rockets. All (m).

| zone | odd-year choice (w, tide) | CRPS against spread table alone | against served | stations | tide only, against table alone |
| --- | --- | --- | --- | --- | --- |
| < 15 | 1, none needed | -15.7 % [-17.1, -14.1] | -26.2 % | 3/3 | -4.7 % |
| 15-30 | 0.75, full | -12.5 % [-13.6, -11.4] | -24.7 % | 3/3 | -4.4 % |
| 30-50 | 0.75, full | -8.9 % [-10.1, -7.7] | -22.5 % | 4/4 | -5.8 % |
| >= 50 | 0.5, half | -5.8 % [-7.1, -4.4] | -20.1 % | 5/5 | -3.6 % |
| all >= 15 | as above | -8.9 % [-9.6, -8.2] | -22.3 % | 12/12 | -4.7 % |
| all >= 15 | 0.25, full (cautious) | -7.3 % [-7.9, -6.7] | -20.9 % | 12/12 | |

- Added or shared: the tide keeps 105 % of its size with the table in place (94-127 % by zone): **added**.
- It **is** partly shared with the F1a weight: at w 0.75 the tide adds only about 1 % more (odd years), because F1a holds much of the tide.
- **My advice: do not ship 0.75.** `upper_34_80.md` found v at 0.75 no better than served on MLS balance wind (tie) and clearly worse at 66-72 km.
  On that judge 0.25 and 0.5 pass. So: **full tide, w 0.25 outside 15 degrees**; w 0.5 is the next step (-8.5 % against -7.1 % with constant
  spread). This advice uses a judge outside the odd/even choice, so it is a judgement (g), not the result of the rule.
- Above 66 km the per-zone choice gains nothing over the table alone (+0.4 %), while w 0.25 keeps -2.5 %: another reason for the low weight.
- Tropics: rockets want w 1, but with 3 stations, and balance wind cannot judge there. Tide + w 0.25 already gives -20.5 % against served.

### T6: is the tide real today? (`t6_wira.log`, `t6b_halfday.log`)
| wind, site | slope of radiometer on tide | daily 24 h part left after removing it | same, monthly mean |
| --- | --- | --- | --- |
| v, 21 S, Apr-Jun 2017 | 1.03 [0.83, 1.23] | -24 % [-31, -17] | -44 % |
| v, 69 N, Sep-Nov 2018 | 1.12 [0.80, 1.37] | -26 % [-33, -16] | -46 % |
| u, 21 S | 1.04 [0.45, 1.63] | -6 % [-12, +1] | -19 % |
| u, 69 N | 1.12 [0.81, 1.37] | -27 % [-36, -15] | -57 % |

- The daily numbers contain radiometer noise, so -24 % does not mean the tide is only a quarter right. The month means are the fairer look (no rule set).
- If the radiometer blurs over about 12 km (g), the true tide at 21 S is about 1.6 times the MERRA-2 one. Do not scale it up: rockets give slopes near 0.9.
- 12 h tide: steady size 1-9 m/s, up to 9 in u at 69 N in November at 50-54 km. Part of it may be noise.
- TIDI satellite winds do not check this table: they start at 82.5 km, the table ends at 77 km. TIDI shows 7-31 m/s of 24 h v tide at 82.5-85 km, growing
  upward (m). The size fits a tide that keeps growing, but the hour of maximum jumps by 7-12 h across the 5 km gap at 15-35 degrees. Not explained,
  so TIDI is no support for the table's phase near its top.
- SABER tides were not used: they are temperature tides and need theory to become wind.

### T7: joined SABER + MERRA-2 table for tropical u (`t7_tropu.log`)
- In month means the bias above 66 km did fall from about 15 m/s to near 0 (T2). But that was the bias of the layer **without F1a**.
  With F1a at weight 0.5, as served, the even-year u bias at 68-76 km is only -1.3 m/s. Adding the table from 66 km makes it -6.8 m/s.
- CRPS, even years, 56-76 km: table from 66 km **+0.2 % [-0.2, +0.7]** (tie). Best odd-year setting (table from 54 km, F1a weight 0.25): -3.1 % [-5.1, -0.9],
  but only 2/3 stations (rule 80 %) and no better than the lower weight alone (+0.3 % [-1.6, 2.3]). **FAIL: the table is not needed.**
- Lowering the tropical F1a u weight from 0.5 to 0.25 above 54 km gives -3.4 % there, also 2/3 stations: not enough to propose.
- Useful: the served layer has the half-year wind swing right (24.0 m/s at 50 km in rockets, 22.9 served) and beats the MERRA-2 table by 44 % in rms error.
  MERRA-2 is 14-16 m/s too easterly above 58 km. This supports leaving `UPPER_WIND_EQ` off for u.

### T3: age of MSIS
MSIS minus SABER density grows 1.2-1.9 % per decade at 78-88 km. Taking a year trend and solar flux out leaves -0.1 to -0.6 % of the 2.0-2.7 % mean excess in
2016-21, but 1.3-1.9 % of 2.4-3.0 % stays in 2022-23 (look only). Solar flux alone fails there (error +4.5 %). SABER drift could cause the same trend. Rockets cannot settle it: they are about 15 % denser
than MSIS at every height from 70 to 88 km. A constant ratio points to a pressure reference problem in that file (d), so do not use its density as a judge.

## Ideas: 30 written before any test (`ideas_before_tests.txt`; draw of 14 topics in `d0_draw.log`, seed 20261222)
- Tested: 21 tide from ozone heating; 8 balance wind at the equator; 26 harmonics of tropical wind; 29 choose climatology by rockets; 14 and 17 cooling trend.
- Best untested: 12 wave wind from wave temperature, checked on rockets that carry both; 24 tropical u swing steered by the QBO; 3 u at 34 km decides
  whether waves rise, so it sets the spread; 27 warmings as a mixture of two states; 16 radio occultation T as fourth voter at 30-40 km.
- Weak: 1 and 2 infrasound duct; 5 wave drag integral; 9 thermal wind downward as an error meter; 10 spread from the u gradient; 11 dry adiabat cap;
  13 stacked soundings; 15 sound travel time; 18 tide size and ozone loss; 22 relaxation time as memory.
- Need data or follow-up: 6, 25 meteor radar; 19, 20 airglow; 4, 23, 28 wave index, solar tail, late stratopause. Done elsewhere: 7, 30 three-way T.

## Ranked proposals
1. **Daily tide in v above 34 km** (new ability: the wind knows the hour). Table month x latitude x height, two numbers each, on the layer part only, faded
   from 34 km like the offset. Cost: small table, about 20 lines, one gate run. Who notices: anyone comparing morning and evening launches; 7-8 m/s at 50-60 km.
   Risk: the tide changes from day to day. Pass: on real members with the spread table on, rockets \|lat\| >= 15 v CRPS at least 3 % better, CI < 0, 80 % of
   stations. Kill: gain under 2 %, or MERRA-2 rows at 00 / 12 UTC get worse.
2. **Ship it with the v spread table and F1a weight 0.25**, refitting the table with the tide in the mean. Pass: at least 5 % better than the table alone on
   rockets, and not worse on MLS daily-mean balance wind. Kill for the weight: balance wind worse with CI > 0. Try 0.5 as second arm; not 0.75.
3. **12 h tide.** Needs winds at 4 or more hours a day: MERRA-2 month means by hour (name and size not checked). Pass: removes at least 20 % of the
   radiometer's steady 12 h part at both sites and improves rocket v by 1 %. Kill: under 10 % at either site.
4. **Tide in u**: only for consistency with v; no CRPS gain at weight 0.5. Pass: not worse by 0.3 %. Kill: any zone worse with CI > 0.
5. **Year trend in density at 78-88 km**: 2 %. Hold until a second instrument shows the trend. Kill: an independent trend under 0.5 % per decade.

## Killed
- Tropical u from SABER balance, alone or averaged with MERRA-2, as a table at any start height 54-66 km.
- Tuning the tide size per zone: no real gain over size 1. Solar flux alone for density.

## Not checked
- The real served chain and its members; joint u-v-T use; the jump the tide may cause at 34 km and at 77 km, where the table ends.
- The v weight against the radiometer. The tide on MLS balance wind (daily means cannot see it).
- Rocket gain split by hemisphere; the radiometer has one southern site (21 S). Radiometer seasons other than Apr-Jun and Sep-Nov.
- Zone choices rest on 3-5 stations each. The odd/even split shares stations and decades, so it is weaker than new stations.
- Wave wind from wave temperature on rockets (idea 12), the QBO-steered swing (24), the cause of the 15 % rocket density offset.
- `t4_threeway.log` is a crash trace with local paths: do not commit it.
- `t1c_combo.log` is void (pressure converted twice); `t1c2_combo.log` replaces it. No web search and no download was made.
