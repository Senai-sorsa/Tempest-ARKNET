# Upper levels: ideas borrowed from other fields (2026-12-22)

CPU only, no gate run, no commit. Fits use 2021 or earlier (SABER, MLS 2016-21; lidar 2002-21). DEV = 2022-23, looked at only.
Everything is an emulation: our 34-76 km net fed with MERRA-2 at 34 km, not the real chain members. Changes are CRPS in %, minus = better,
[95 % range] from resampling days. (m) measured here, (d) derived, (g) guessed. Scripts and logs: `scripts_other_fields/`.

## Bottom line
- **No breakthrough.** 16 problems drawn, 29 ideas, 5 tests and one repair. One small pass, the rest failed or are diagnosis.
- **Who is right above 48 km: SABER is nearer to the lidar than MLS** (m). Mean site bias 1.1 against 3.1 K at 48-56 km, 1.5 against 4.5 K at
  58-66 km. But the lidar itself is only good to 2-3 K, and on DEV lidar the SABER table and the SABER/MLS average score the same.
- **Small pass: correct T only where SABER and MLS agree in sign, by the smaller amount.** Lidar -2.2 %, SABER -3.8 %, MLS -0.1 %, and the 90 % band
  gets closer to 90 % on all three. It is the only correction of the mean tested that harms no instrument.
- **New measurement: only part of our "error" against SABER is real air.** Pairs of SABER and MLS passes put the real part at about 40-75 % of the T
  error variance and 20-75 % of the density one (d). A band fitted to SABER totals is therefore wider than the air needs.
- **A trap found:** a random pressure offset per member looked like a 17-24 % gain on column mass. It needs a perfect 34 km pressure. With a 1 %
  pressure error the gain is about 1 %, and the chain's error at 30 km is 2.4 % (`carry_over.md`). Do not build it for forecasts.

## The draw (seed 20261222, written before looking for links)
Question for each: how do they extend a known lower part upward with honest uncertainty when the instruments disagree?

| # | Field, problem | What solved it there | Transfer here |
|---|---|---|---|
| 1 | Oceanography, surface to depth | a few vertical shapes picked by surface height | 18-34 km thickness picks the column above |
| 2 | Genetics, many tiny effects | shrink all, trust what replicates in a second group | keep a correction only if both satellites show it |
| 3 | Tracking, unknown shared error | covariance intersection | blend SABER and MLS without assuming independence |
| 4 | Seismology, station terms | split error into source, path, site, rest | place terms; real against instrument part of the band |
| 5 | Surveys, interview mode | model the mode, then serve one reference mode | treat the instrument as a mode, serve the lidar mode |
| 6 | Weather regimes | error size depends on the state | spread that depends on the day |
| 7 | Guidance, ballistic wind and density | one weighted number with the same effect as the profile | score column mass, not only levels |
| 8 | Metrology, Youden pairs | two labs measure one sample; what they share is the sample | error shared by SABER and MLS is our own |
| 9 | Super-resolution | sharp mean and realistic texture cannot both be best | two products |
| 10 | Insurance credibility | own data weighted n/(n+k) against the group | correction per map cell |
| 11 | Speech, phase generation | phases rebuilt from the spectrum | random phases on the SABER spectrum |
| 12 | Audio bandwidth extension | smooth envelope times real fine structure | sd envelope times real error columns |
| 13 | Materials, cheap and costly data | learn costly minus cheap | MERRA-2, then SABER, then lidar |
| 14 | Forecast contests | average quantiles, not mixtures | average of a SABER and an MLS model |
| 15 | Language models | look up documents at run time | look up past columns |
| 16 | Finance, filtered historical simulation | real past shocks, rescaled to today | real T and density error columns, rescaled |

## Ideas (written and scored 0-6 before any test; full text in `ideas_before_tests.txt`)
Forced limits: no neural net, one observation, top-down, a sound path, nothing from below 18 km. Reversed: order, height as coordinate, one day at a
time, bell-shaped errors, reanalysis as truth.
- **Batch 1, who is right:** 1 lidar as referee (6); 2 consensus with extra "dark" spread (5); 3 mode effect, serve the lidar mode (6); 4 is it only
  resolution (5); 5 three-rung fidelity (5); 6 covariance intersection (3); 7 replication across instruments (5).
- **Batch 2, density spread:** 8 real T+density error columns (6); 9 calibrate the path number (5); 10 a ballistic density number as output (4);
  11 envelope and excitation (3); 12 random phases (2); 13 two products (2); 14 pressure offset at 34 km (5).
- **Batch 3, place and state:** 15 station terms (4); 16 credibility cells (4); 17 spread by day (5); 18 quantile average (3); 19 thickness only (3);
  20 look-up of past columns (3).
- **Batch 4, other ends:** 21 top-down (3); 22 split the band into real and instrument part (4); 23 bias in drag units (3); 24 correction that drifts
  in time (4); 25 pressure as coordinate (2); 26 density error tied to pressure error (2); 27 many tiny predictors (3); 28 yesterday's error size
  sets the spread (3); 29 weight rows by launch hour and latitude (3).

Tested: 1-5, 7-10, 14-18, 22, 24. Not tested because of low score: the others.

## Tests and results
**A. Lidar as referee** (4 northern sites 19.5-47.8 N, night, 2002-21; 807 SABER and 567 MLS site-nights; match 3 deg, 15 deg, 6 h).
Rule: "nearer" needs a gap over 0.5 K with the range above 0.

| km | site bias SABER | MLS | MLS minus SABER | verdict |
|---|---|---|---|---|
| 34-46 | 0.58 K | 0.90 K | +0.32 [+0.15, +0.49] | undecided |
| 48-56 | 1.08 | 3.10 | +2.02 [+1.67, +2.42] | SABER |
| 58-66 | 1.47 | 4.45 | +2.98 [+2.39, +3.58] | SABER |
| 68-76 | 2.93 | 6.88 | +3.94 [+2.95, +4.86] | SABER |

- MLS is 4.6-5.3 K colder than the lidar at 54 km and 6-7 K at 58 km, at all four sites. SABER is also mostly colder, by about 1 K at 50-60 km and 3 K at 70+.
- Resolution is not the reason: SABER smoothed to a guessed MLS width (g) moves the gap from 2.67 to 3.13 K.
- Limit (A2, m): at the 44 N site SABER minus lidar at 48-60 km was about -1 K in 2007-11, -3 to -6 K in 2012-16 and +1 to +2 K in 2019-21. An offset
  learned from lidar cannot be carried to other years.

**B. One T correction when instruments disagree** (DEV rows: lidar 643, 427 of them usable and all from one site at 44 N; SABER 7,920; MLS 7,810).
Rule: lidar better than the net, SABER and MLS not worse than +1 %, coverage nearer 0.90 on all three. T CRPS 36-70 km against the net:

| Correction | lidar | SABER | MLS | verdict |
|---|---|---|---|---|
| SABER table | -2.7 [-4.0, -1.5] | -11.4 | +21.9 | yardstick |
| MLS table | +1.7 [+0.8, +2.7] | +2.6 | -4.7 | yardstick |
| average + dark spread | -2.7 [-3.6, -1.8] | -8.7 | +4.2 | FAIL on MLS |
| quantile average | -2.7 [-3.5, -1.8] | -8.8 | +3.9 | FAIL on MLS |
| **agree in sign, smaller amount** | **-2.2 [-2.8, -1.6]** | **-3.8 [-4.2, -3.5]** | **-0.1 [-0.5, +0.3]** | **PASS**, under 5 % |
| lidar mode | as SABER table | same | same | FAIL, chosen weight 0 |

- Coverage of the passing arm by band (36-46, 48-56, 58-66, 68-76 km style bands): lidar .73 .65 .74 .57 -> .81 .81 .90 .80; SABER .79 .70 .71 .64 ->
  .89 .87 .88 .87; MLS .83 .83 .80 .73 -> .92 .95 .94 .95. Much of its lidar gain is spread: widening the net alone gives -1.8.
- The first run counted lidar rows without a prediction as misses. Fixed and rerun; CRPS did not change (`b_labs_first.log` is the old one).

**C. Real error columns and path numbers** (DEV SABER 3,960 and MLS 1,953 rows, 60 members, perfect 34 km pressure).
Rule: better than "T spread refitted" on density and on both mass numbers, 36-76 and 50-76 km.

| Against T spread refitted | density | mass 36-76 | mass 50-76 | mass 36-76 on MLS | mass 50-76 on MLS |
|---|---|---|---|---|---|
| real columns | -1.0 [-1.4, -0.6] | -20.0 | -0.6 [-1.4, +0.2] | -18.2 | +3.5 |
| pressure offset 1.1 % | -0.3 [-0.4, -0.1] | -17.1 | +1.3 | -24.2 | -0.5 |

**FAIL**: mass at 50-76 km is not better. The shipped net's 90 % band holds the 36-76 km mass only 6 % of the time on SABER and 2 % on MLS (perfect knot).

**C2. The one repair, plus Youden pairs** (2,750 SABER-MLS pairs on 213 days, 2016-21). Spread of our error, by level:

| km | 36 | 44 | 52 | 60 | 68 | 76 |
|---|---|---|---|---|---|---|
| T against SABER, K | 2.3 | 4.6 | 5.4 | 5.7 | 7.4 | 10.5 |
| T shared by both, K | 1.5 | 4.0 | 4.0 | 4.3 | 5.2 | 6.8 |
| density against SABER, % | 1.2 | 1.6 | 2.5 | 3.9 | 5.2 | 7.1 |
| density shared, % | 0.6 | 1.0 | 1.9 | 3.3 | 4.2 | 4.9 |

- The shared part is probably a little low because MERRA-2 has already used MLS, or high if both satellites share a matching error (g).
- Pressure offset at its honest size (0.57 %), mass 36-76 km on SABER / MLS, by error of the 34 km pressure: 0 %: -17.0 / -15.9; 0.5 %: -4.9 / -3.1;
  1 %: -1.2 / -0.7; 2 %: -0.2 / -0.0. Rule was 5 % at 0.5 and 1 % on both: **FAIL**.

**D, E. Place, drift, day** (same DEV rows, against the SABER table). Station waves -0.23 % on SABER, +0.09 on MLS; cells -0.51, +0.14; drift in time
-0.12, +0.01; spread by day -0.29, +0.85; the same fitted on both satellites -0.29, -0.09 [-0.26, +0.07]. **All FAIL**: tiny and not seen by MLS.

## Ranked proposals
1. **Serve the "both agree" correction, or use it as the safe default** (idea 7). Why: the only tested change of the mean that no instrument punishes.
   Who notices: any user above 48 km; the gain is small. Cost: a small table. Risk: real chain members may differ. Pass: on real members, lidar and SABER
   T CRPS better with the range below 0, MLS not worse than +1 %. Kill: any instrument worse than +1 %.
2. **Teach the 48-76 km net with SABER as T truth, not MLS** (idea 1). Changes what the model learns from. This is a training job for the main session.
   Pass: at least 5 % better on SABER and better on lidar outside the 44 N site. Kill: an independent source (rocketsondes) sides with MLS, or lidar is no
   better than with proposal 1. Known price: about 22 % worse when judged by MLS.
3. **Report the band in two parts, real air and instrument** (ideas 8, 22). New ability, not a score gain. Fit member spread to the shared part and add the
   instrument part only when scoring against a satellite. Smallest next test: do that on DEV pairs. Pass: coverage 0.87-0.93 on SABER and MLS with each
   instrument's own noise added. Kill: the shared part changes by more than 30 % between 2016-18 and 2019-21.
4. **Add column mass 36-76 km to the scorecard** (idea 9). Level scores hide this fault. First measure how much the real members differ in pressure at 34 km:
   if by 1-2 %, coverage is probably already near 0.8-0.9 (d, from C2) and nothing needs fixing.
5. **Pressure offset only when the lower column is measured** (34 km pressure good to 0.5 % or better). Worth 3-5 % at best. Kill for forecasts.

## Killed
- Averaging SABER and MLS, with or without extra spread, and averaging quantiles: MLS 4 % worse. Lidar offset as a served "mode": weight 0.
- Resolution as the reason for the disagreement. Station terms, map cells, drift in time, spread by day: 0.5 % or less.
- Pressure offset in forecasts. Real columns as a cure for density: 1 %, not confirmed on MLS.

## Not checked
- Real chain members; everything above is emulation. Winds were not tested at all here.
- Lidar in the Southern Hemisphere, deep tropics, polar night or daytime. Tide error inside the 6 h match. Lidar start-up error above 70 km.
- The MLS vertical width is guessed. Ideas 6, 11-13, 19-21, 23, 25-29 were ranked, not run.

## Sources (search summaries only, papers not read)
- One weighted number for a whole wind profile: law.cornell.edu/cfr/text/14/450.111; apps.dtic.mil/sti/tr/pdf/AD0743458.pdf
- Dark uncertainty between labs: consensus.nist.gov (consensus builder manual); a bias shared by all labs cannot be seen: arxiv 2101.09517
- Extrapolating a curve past its last known point: arxiv 1312.5073
- Lidar against SABER and MLS, both cold at the winter stratopause: amt.copernicus.org/articles/11/6703/2018
