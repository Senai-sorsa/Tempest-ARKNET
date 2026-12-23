# Wild ideas from waves, signals, dynamical systems and inverse problems (18-80 km)

Written 2026-12-22. Offline CPU checks, no gate run, nothing in the model changed. Fit on 2021 or earlier, 2022-23 (DEV) only looked at.
(M) measured here, (D) derived from measured numbers, (G) guess. All percentages are changes in CRPS; minus is better. [ ] = 95 % range.
Scripts and logs: `scripts_wild_waves/` (w0-w12). The 24 ideas were written before any test and before reading other idea files (`ideas_before_tests.txt`).

## Bottom line
1. **The air at 34-65 km remembers its state for 5 to 10 days, and the chain never uses that.** Shown on rockets only, no reanalysis: the wind (u) seen by the same station 4-6 days earlier cuts the error by 16.6 % at 34-50 km and 12.2 % at 50-65 km; 8-12 days earlier by 10.7 and 6.9 % (M). A state 40 days old gives nothing at 50-65 km. This is a new ability for a launch in the next days. It gives nothing for a date months ahead.
2. **The source of that state matters.** ERA5 from 5 days ago helps T on MLS below 50 km (-13 and -10 %) but does harm above it (+9 % at 50-65, +36 % at 65-75 km) (M). ERA5 scored against itself promised -27 to -43 % there: a false win. An MLS map 10 days old, judged on SABER, helps everywhere (-5.3, -3.4, -2.8 %) but misses the 5 % rule above 50 km.
3. **A GFS forecast carries 18-50 km for about 5 days:** T at 34-50 km -31 % at 24 h and -23 % at 120 h on MLS (M, only 3 satellite dates). Above 50 km it adds little (-4 % at 120 h), so by its own rule the test FAILED narrowly.
4. **More QBO levels help tropical u above 26 km, but not yet safely.** In a copy of the 18-34 km net trained to 2014, last month's wind at seven levels gives tropical u -5.4 % at 19-34 km and -20 % at 27-30 km on balloons of 2015-21 (M). It also made u and T at 20-55 degrees about 1.3 % worse, so it FAILED its own rule. The obvious fix (extra levels switched off outside the tropics) is not tested.
5. Without any recent data the ring of planetary waves at 16-18 km is the only new input that helps: T on MLS -10 % at 18-34 km, polar T -7 % at 34-50 km (M), in a linear model that is weaker than the real chain.

## What the chain does not use
It sees its own 16-18 km column, place, date, hour, QBO now, and above 34 km its own 18-34 km column. It does not see other longitudes, any past day, or the known state of last week.
Above 34 km the 16-18 km column says almost nothing about the day: a linear fit is within 4 % of plain climatology at 50-75 km (M, T1).

## Tests
| # | Idea | Truth | Rule | Verdict |
|---|---|---|---|---|
| T1 | wave ring, past wave push, wind at 60 N, state 5-10 days ago | ERA5 2015-21 | 5 % in a band | PASS on paper, see T1b |
| T1b | the same, judged by another instrument | MLS T, 250 days, 429,661 profiles | 5 % in two bands | PASS below 50 km, FAIL above |
| T2 | tropical clock: older QBO months; more QBO levels | ERA5 2015-21 | 5 % | older months FAIL, levels PASS on paper, see T6 |
| T3 | GFS fields above 18 km | MLS, SABER, lidar, 2021 | 5 % at 34-50 and 50-65 km | FAIL; repair FAIL narrowly, good at 18-50 km |
| T4 | wind gates decide the small-wave spread | SABER, 121,817 profiles | 5 % | FAIL, dropped |
| T5 | memory of the real air (repair of the late state) | rockets 1979-88 | 5 % at 50-65 km | PASS for u; T not proven |
| T7 | last week's MLS map (decider for T5) | SABER, 94,132 profiles 2015-21 | 5 % at 50-65 km | FAIL (-3.4 %), not killed; 34-50 km -5.3 % |
| T6 | QBO levels on balloons, on the shipped net | 68,722 tropical balloons 2015-21 | 5 % | FAIL; repair FAIL narrowly (tropics pass, middle latitudes +1.3 %) |

**T1b (M), T on MLS, whole globe.** Linear fit on ERA5 1991-2014, base = own 16-18 km column + QBO. Own base CRPS: 1.36, 2.46, 2.89, 4.00 K.
| Extra input | 18-34 km | 34-50 | 50-65 | 65-75 |
|---|---|---|---|---|
| wave ring + wave push + wind at 60 N | -10.3 [-12.6, -8.4] | -2.2 | +1.5 | +3.1 |
| ERA5 state 5 days ago | -13.0 [-15.9, -10.2] | -10.2 [-11.6, -8.6] | +8.6 | +35.6 |
| ERA5 state 10 days ago | -9.5 [-11.6, -7.4] | -6.0 [-7.0, -4.9] | +7.9 | +32.6 |
| ERA5 state 40 days ago | -4.0 | -1.2 | +5.3 | +22.8 |
| ERA5 state a year ago (control) | +0.2 | 0.0 | +3.4 | +9.5 |
| waves + state 10 days ago | -15.1 | -8.3 | +6.7 | +31.7 |

The control is near zero below 50 km, so the gain there is weather memory and not a slow drift. Poles: waves -12.8 and -7.3 %, 5 days ago -9.2 and -12.5 %. Tropics: 5 days ago -21.8 and -10.4 %. DEV shows the same signs (5 days: -14.6, -15.0, +2.7, +11.5).
MLS measures no wind, so all u gains from T1 (waves: u -8.7 and -7.1 % at 18-50 km) rest on ERA5 alone.

**T5 (M), rockets, fit 1969-78, judged 1979-88, 11 stations.** Base = station climatology + the same day's wind and T at 23-26 km.
| Age of the past launch | u 34-50 km | u 50-65 | u 65-76 | T 34-50 | T 50-65 |
|---|---|---|---|---|---|
| 4-6 days | -16.6 [-19.0, -14.3] | -12.2 [-15.0, -9.5] | -3.0 [-6.6, +0.4] | -10.2 | -11.6 |
| 8-12 days | -10.7 [-12.6, -8.6] | -6.9 [-8.7, -5.2] | -1.1 [-4.1, +2.5] | -7.7 | -10.8 |
| 35-45 days (control) | -2.7 | +1.6 | +2.2 | -3.1 | -7.8 |
| about a year (control) | 0.0 | +0.2 | +4.7 | -2.4 | -10.5 |

- u: holds in tropics, middle latitudes and poles, each on its own (4-6 days, 50-65 km: -13.3, -10.7, -12.5).
- T at 50-65 km: a launch a year old helps as much as one 5 days old. That is an offset between station, sensor and years, not weather. Not counted.
- The same day's 23-26 km wind gives nothing at 50-65 km (+0.5 % against climatology), so what helps there cannot come from below.
- Each age has its own set of launches, so compare the rows only roughly. Station memory is the best case: a satellite analysis will give less (G).

**T3 repair (M), 2021, leave one date out.** Blend of climatology, GFS, and GFS 18-34 km sent straight into the upper net, against the chain fed with GFS at 16-18 km.
| Truth, lead | 20-34 km | 34-50 | 50-65 | 65-76 |
|---|---|---|---|---|
| MLS T, 24 h | -49 | -31 [-36, -25] | -6 [-13, -2] | -6 |
| MLS T, 120 h | -37 | -23 [-26, -17] | -4 [-10, 0] | -6 |
| MLS T, 240 h | -20 | -11 | +3 | -5 |
| SABER T, 120 h | -20 | -18 | -6 | -5 |
| ERA5 u, 120 h | -47 | -45 | +1 | -10 |

- Failed because 50-65 km at 120 h needed -5 % and got -4 %. Raw GFS above 50 km is worse than the chain on MLS (+10 to +37 %).
- No fitted weights at all (GFS 18-34 km into the upper net): MLS T at 34-50 km -17, -17, -11 % at 24, 120, 240 h.
- Lidar 34-65 km: -19, -25, -9 % (7 nights). Warning: on DEV the lidar at 20-34 km got worse (+9 to +34 %, 7 nights).
- Few cases: 3 satellite dates, 5 ERA5 dates, 7 lidar nights. The upper net was probably trained on data that include 2021, which favours the chain.

**T4 (M).** Error in the log of small-scale T variance: winds at 16-50 km -2.7, -1.7, -0.6 % (30-45, 45-60, 60-75 km); share of open phase speeds alone -0.4 to -0.1 %. Needed -5 %.

**T7 (M), last week's MLS map, truth SABER** (another instrument; fit 2005-14, 94,132 profiles 2015-21). Base = climatology + the same day's MLS map at 17 and 20 km.
| Age of the MLS map | 34-50 km | 50-65 | 65-77 |
|---|---|---|---|
| 10 days, globe | -5.3 [-7.1, -3.9] | -3.4 [-4.5, -2.5] | -2.8 [-3.4, -2.1] |
| 10 days, tropics | -9.1 [-10.8, -7.8] | -4.3 [-6.8, -2.6] | -4.5 [-5.3, -3.5] |
| 40 days, globe (control) | +0.4 | +0.6 | +0.2 |
| a year, globe (control) | +0.8 | +0.4 | +0.3 |

The rule asked for -5 % at 50-65 km: FAIL, but above the kill line (2 %), in every zone and in DEV (-7.0, -4.4, -4.0). Unlike ERA5 it does no harm above 50 km. MLS is on disk only every 10th day, so 5 days could not be tested; by the rocket ratio of the two ages it would give about -6 % at 50-65 km (G).

**T6 (M), tropical u on balloons.** First run: a correction from seven QBO levels on top of the shipped net, against the same correction from two levels: -0.1 % [-1.5, +1.3] at 19-34 km: FAIL. The shipped net had learned 2015-20, so that test was unfair. Repair: a CPU copy of the net trained on 1991-2014, two seeds, 2015-21 unseen.
| Seven levels, last month, against | 19-34 km | 19-22 | 23-26 | 27-30 | 32-34 |
|---|---|---|---|---|---|
| two levels, same month (as shipped; sees later days) | -5.4 [-7.2, -3.7] | +1.1 | -1.1 | -20.3 [-25.5, -15.2] | -12.6 [-17.4, -7.6] |
| two levels, last month | -13.2 [-16.6, -10.1] | -4.4 | -12.5 | -28.0 | -14.2 |
| only 2021, against same month | -1.8 [-3.4, 0.0] | -1.0 | +2.3 | -7.6 [-13.6, -1.7] | -12.7 [-16.8, -7.0] |

- Harm outside the tropics: 20-55 degrees u +1.3 [+0.7, +1.9], T +1.2 [+0.6, +1.8]. Above 55 degrees u +0.3, but +2.1 [+0.8, +3.3] in 2021 alone. The rule allowed 1 %. No second repair was made.
- An earlier test on the shipped net found no gain (`carry_over.md`, part 2, no. 2). Likely reason: that net already knew the years it was scored on (G).
- T2 on ERA5 (-23.6 % at 20-34 km) used a weak linear base and the running month. Do not quote it as a gain for the chain.

## Ranked proposals
1. **Start 18-65 km from last week's state (launches within about 10 days).** Inputs: ERA5 5-10 days old for 18-50 km, satellite T map for 50-65 km, faded out by age; off for later dates. Cost: CPU, hours. Risk: the gain overlaps with forecasts; satellite delay not checked.
   Next test: `strat_v2_fit2021` + F1a columns, corrected with the state 5 and 10 days old; fit to 2014, judge 2015-21.
   PASS: T on MLS or SABER at least 5 % better than the chain at 18-34 and 34-50 km, range below 0, 50-65 km not worse, the 40-day control under 2 %. KILL: under 2 % at 34-50 km.
2. **GFS forecast at 18-50 km for leads to 5 days.** Send GFS 18-34 km into F1a and blend up to 50 km; above that leave the chain. Cost: more past GFS dates; CPU.
   PASS: at least 20 dates to 2021; T at 34-50 km on MLS at least 5 % better at 24 and 120 h, better on 80 % of the dates, lidar and balloons at 20-34 km not worse. KILL: under 5 % at 120 h, or balloons worse. If 1 and 2 both pass, test them together: 2 should win to 5 days, 1 after that (G).
3. **Seven QBO levels (last month), tropics only.** Extra five levels multiplied by exp(-(lat/18)^2), so they vanish outside the tropics; full refit of the 18-34 km net on the same years as now. Cost: minutes per seed.
   PASS: three seeds, tropical u at 27-34 km at least 5 % better than two levels on years left out, 19-26 km and all other zones within 1 %. KILL: 20-55 degrees still more than 1 % worse, or under 2 % in the tropics. It needs a published index: for dates after the table the levels are guessed too.
4. **Ring of planetary waves at 16-18 km (waves 1-3, heat flux) for the winter poles.** Works without recent data only if members of one date share a ring, so it needs a coherent globe first. Cost: high.
   PASS: on top of the real chain, polar T on MLS at least 5 % better at 18-34 and 34-50 km. KILL: under 2 % once the real chain is the base.

## What was left, ranked without a test
| Idea | New information? | Why not tested (G unless marked) |
|---|---|---|
| step operator (Koopman) for the late state | no, better use of T5 | next after proposal 1; a plain fit already gets the gain |
| MLS minus ERA5 as a function of the vortex | yes | above 50 km the ERA5 error is large (M), so worth it if ERA5 stays a target there |
| one real past day for the whole globe | new ability: coherent routes | the shared-state work covers it |
| other pole, slowing down before warmings, bred vectors, two-branch winter spread | half | touches spread only; needs the wave ring first |
| vortex coordinate, final-warming clock | follow from the wave ring | proposal 4 decides |
| echo in the balloon, top-down bridge, Backus-Gilbert, Charney-Drazin product | no | reshuffles the same inputs |
| tides, sound path, real ozone | small or no truth here | not checked |

## Dropped
Percolation of critical layers (T4). Past wave push alone (-0.5 to -3 %, M). QBO memory over 3-12 months (-7.0 [-24, +14], M). GFS or ERA5 state above 50 km. A QBO correction added on top of the shipped net (T6, first run).

## Not checked
- None of the winners was run in the served chain or through a gate. T1, T1b, T2, T5 and T7 use linear fits, not the real nets.
- A satellite map 5 days old, and wind derived from it. MLS near-real-time delay and its remaining life were not looked up.
- Wind above 50 km after 1988: no independent truth was used.
- Overlap: the 50 hPa IFS input (`forecast_50hpa.md`) already covers part of proposal 2 at 19-22 km; the shared-state work may cover part of proposal 1.
- Data that would help: more GFS forecast dates at 18-50 km (open, no login; size not measured) would decide proposal 2.
