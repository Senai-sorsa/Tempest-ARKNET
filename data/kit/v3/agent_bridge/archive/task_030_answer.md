# Answer to task_030

answered 2026-12-25 15:36; check it before use

# Answer to task_030: ceiling of wind, T and RH skill at 1-12 km

## 1. Answer
1. **The net is at or near its ceiling at 1-12 km.** What a known station's own past still gives, above 3 km: u .2-.4 %, v .2 % or less, T .2-.3 %, RH .2-.6 %. At 1-3 km: T .8, u .3-.6, v .1-.4, RH .5-.6 %. At places without a station I found nothing for u and v.
2. Take iss.01, .02, .04 and .05 off the target list and keep the cells as guards. **No cure exists, so no blueprint.**
3. **Warning:** a script that compares raw net T with balloons without the site shift sees a false T gap of 2.4-3.4 %. The bench is right (it shifts); the balloon-pair readers are not.

## 2. Evidence
Net `mr16_s100`, raw, one seed. Scored on 2019-21 at 660 unlocked stations. Station climatology fitted on 1999-2018. Correction weights come from the other years inside 2019-21. Member noise credit removed; ranges are 95 % over stations. Percent CRPS against the net, minus = better than the net. Bands: 1-3 | 3-5 | 5-8 | 8-12 km.

### A. Ceiling
**Known stations: the net pulled toward the station's own past (month, hour half, trend).** This is the best place + month + hour + trend forecast I could build. T, RH and wind of the net are moved to station height first ("reindex_all"). 7,902 launches, at most 12 per station:

| | 1-3 | 3-5 | 5-8 | 8-12 |
|---|---|---|---|---|
| u | -.57 [-.85,-.36] | -.37 [-.60,-.13] | -.30 [-.57,-.05] | -.16 [-.33,-.01] |
| v | -.40 [-.65,-.17] | -.14 [-.34,+.05] | -.19 [-.41,+.04] | -.16 [-.33,+.02] |
| T | -.80 [-1.13,-.48] | -.29 [-.51,-.01] | -.27 [-.54,-.01] | -.23 [-.42,-.04] |
| RH | -.60 [-1.03,-.26] | -.19 [-.39,.00] | -.26 [-.45,-.05] | -.63 [-1.04,-.21] |

A second draw (11,825 launches, at most 18 per station, no shift) gave u -.31 | -.31 | -.37 | -.25, v -.12 | -.08 | -.03 | -.06 and RH -.47 | -.27 | -.44 | -.59. So the 1-3 km wind numbers depend on the sample: read u as .3-.6 and v as .1-.4.

**Station climatology alone, against the net (second draw, no shift):** u +.87 | +.83 | +.25 | +1.52, v -.48 | +.12 | +.22 | +.52, RH -1.00 | -.90 | -.22 | +1.25. For T the row is spoiled by the height frame (part B), so I do not quote it as a ceiling.

**Left-out stations (offset learned from neighbours only, 555 stations, no shift):** u and v within .03 %. A ridge on drivers x season x place, fitted to the net's error: .02 % or less, and u 8-12 km worse by .12 %. For T I have no left-out number after the shift. Neighbours cannot know more than the station's own past, so expect no more than the T row above.

**Bound for any slow driver, known or not.** Two launches of one station 8-25 days apart share part of the net's error. Take away the part shared with other years (lasting offset); half of the rest is about the CRPS that any slow driver could win: u about .6 %, v 0-.5 %, T .7-.9 %, RH .3-1 %. This also counts slow anomalies that no lawful input knows. The remaining error is weather.

### B. Where more than .5 % seemed left: T, and it was the height frame
Raw net T counts height from the grid ground, balloons from the station ground. Same launches, same draws:

| T | 1-3 | 3-5 | 5-8 | 8-12 |
|---|---|---|---|---|
| Error slope, no shift (K per km of station minus grid) | -5.4 | -5.6 | -5.9 | -3.9 |
| Error slope, served shift (`reindex`) | +.1 | +.7 | +.9 | +.4 |
| CRPS, served shift minus none | -2.39 [-3.56,-1.40] | -2.95 [-4.26,-1.79] | -3.36 [-4.94,-2.10] | -2.60 [-4.03,-1.44] |
| Same, sites over 150 m off (87 of 660) | -13.8 | -16.8 | -19.6 | -14.0 |
| Station pull still wins, no shift | -2.52 | -2.32 | -2.46 | -1.51 |
| Station pull still wins, served shift | -.80 | -.29 | -.27 | -.23 |

- So the served product already has the cure: `site_shift.DEFAULT = "reindex"` (`tempest/output/site_shift.py`), and `rebuild_bench.py:426` passes the station elevation, `--pt` nets included. **Ledger T cells are not affected.**
- **Affected:** none of the nine `scripts/global/v3_*.py` files that use the balloon pairs mentions a station elevation or a shift, `v3_windtail_read.py` and `v3_tlink_read.py` among them. My earlier T figures made that way carry this error too. It is mainly in station means and T spread between places; steps of T over height are hit much less.
- The shift was chosen on 2024 cases. These 2019-21 numbers support that choice independently, also that winds stay as they are: re-reading winds makes u worse by +.20 [+.09,+.35] at 1-3 km (+1.40 [+.54,+2.36] at the steep sites); v changes by .06 or less.
- The older rule `fade1500` fades out with height: it leaves a slope of -5.3 K/km at 3-5 km and -5.8 at 5-8 km. `tempest/output/atmosphere.py:111` still calls it. If that path is still offered to users, T at 5 km is about 1.7 K off at a site 300 m from the grid ground.
- One constant T shift per level looked useful without the site shift and is worse with it (+.07 to +.26). Do not propose one.
- What is left at 1-3 km (T .8, u, RH) is a lasting difference of single stations. It needs the station's own balloons, so it is a known-station step (dr.21 family), not a training target.
- Spread: widening members by 10 % gains .1-.5 % in every cell (diagnostic only, HIDES as a cure; T without the shift). That is the narrow spread of iss.49 / iss.50 and belongs to task_033.

### Proposed list change
| Issue | Proposal |
|---|---|
| iss.01, iss.02 (v) | off the target list, guard |
| iss.04 (u 5-12) | off, guard; dr.26 stays as it is |
| iss.05 (T 5-12) | off, guard |
| iss.45 (frame) | add: slope after the served shift is +.1 to +.9 K/km; balloon-pair readers must shift T |

### C. Levers with a raw gain on two or more seeds (`data/kit/ledger.jsonl`, 1,044 pairs)
| Cell | Lever | Gain per seed, % |
|---|---|---|
| T 1-5 | stkC (depart scale T 1.4, step weight 1, 6k steps) | -.56 / -.74 / -.78 |
| T 1-5 | stkCnf | -.60 / -.71 |
| T 1-5 | 3k to 4k steps | -.47 / -.61 / -.14 |
| T 1-5 | batch 8k | -.30 / -.40 |
| T 1-5 | gx24b (T smoothing, zone scale, RH censor) | -.23 / -.24 |
| T 5-12 | stkC | -.20 / -.39 / -.51 |
| T 5-12 | zone scale | -.16 / -.05 |
| u 1-5 | wide init with ple inputs (adopted) | -.27 to -.59 |
| u 1-5 | lr 2e-4 | -.24 / -.24 |
| u 5-12, v 1-5 | anchor fade T 3000 | -.10 / -.13 and -.06 / -.09 |
| v 1-5 | 16k base (T pays; closed) | -.13 / -.62 |
| v 5-12 | lr warmup .1 (closed, s300 failed) | -.32 / -.19 / -.07 |

Never combined: the 16k base, or warmup, with any T-side lever (step weight 1, depart scale T 1.4, zone scale, T smoothing, batch 8k, anchor fade, RH censor); also warmup with the 16k base. The only pair with a reason is **16k base + (depart scale T 1.4, step weight 1)**, because the 16k base pays in T. Expect .5 % at most, which is the seed noise of T 1-5 (sd .53 %). I would not spend GPU time on it.

### D. New information
**None found that is lawful in climatology mode.** Place: used up apart from the station's own balloons. Drivers: the ridge finds nothing. Date key: nets without the daily indices recognise their training days less (training gain in u falls from 9-12 % to 4-6 %), but 2019-21 skill does not rise. Ground height, the one input that mattered, is already served.

## 3. What could make it wrong
- One net, one seed. The slope and the station-pull numbers should be repeated on the current best net.
- The pull uses 2019-21 launches of other years for its weights (at most three free years), so it is slightly generous to the station.
- A better station model than mean + two harmonics + trend could find a little more. The shared-error bound limits this, but it is itself a rough estimate ("half" is an approximation).
- RH offsets may be instrument differences, not climate.
- Left-out numbers and the climatology row were made without the site shift; I did not repeat them with it.
- The full runs took 1 to 3 minutes, over the "about a minute" guide. CPU, 4 threads. No 2022-23 scores, no holdout stations, nothing written.

## 4. Next experiment
**Rule first.** On the current best net and one more seed, 2019-21, T moved with `site_shift.apply(x, dz, "reindex")`:
- PASS (close the four issues): slope of station-mean T error against (station - grid) within 1 K/km in all four bands, and station pull at 3-12 km no better than -.5 % for u, v and T on both nets.
- FAIL: any of these cells beyond -.5 % on both nets. Then that cell stays a target.

0 GPU, about 1 minute per net on CPU. With it, add the same shift to the balloon-pair readers before any of them judges T again.
