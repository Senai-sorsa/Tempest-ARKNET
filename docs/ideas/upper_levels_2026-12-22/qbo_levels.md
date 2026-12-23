# Seven QBO levels in the 18-34 km net: keeping the tropical gain without the harm

Marks: (M) measured, (D) derived, (G) guessed. Changes are CRPS change in % (negative = better), with 95 % ranges
from resampling months. Fits are small CPU copies of the 18-34 km net, 3 seeds, no gate run.

## Bottom line

1. **It works: arm 3 passes.** A second net that sees seven QBO levels (10-70 hPa, last month's values), is fitted
   only on rows within 30 degrees, and is faded into the shipped net at 15-25 degrees. Tropical u at 27-34 km
   **-19.9 % [-24.3, -15.8]** (about 5.1 to 4.1 m/s); 19-26 km -0.6 % [-1.8, +0.7]; beyond 25 degrees the output is the
   shipped net's by construction. (M)
2. **Arms 1 and 2 fail.** Fading the extra levels with latitude removes the 20-55 degree harm, but makes tropical u
   at 19-26 km 7-9 % worse. (M)
3. **It helps only when the QBO is known or can be forecast.** Last month's levels or a forecast 1, 3 or 6 months
   ahead: about -17 to -20 %. At 12 months, or with a random past year: no gain and no harm. Most any-date requests
   for the far future therefore get nothing from it, and it should be switched off there. (M)
4. **It does not reliably reach above 36 km.** One test says -3.7 %, the other +2.2 % (range includes zero).
   The worry itself is right: with a perfect 18-34 km layer, tropical u at 36-46 km would be 17-20 % better. (M)

## Rule set beforehand (plan row s1.174)

3 seeds, balloons of 2015-21 (years left out of the fit). PASS: tropical u 27-34 km at least 5 % better than two
levels, and 19-26 km and all other zones within 1 %. KILL: 20-55 degrees still more than 1 % worse, or under 2 % in
the tropics. 2022-23 is for looking only. An arm that is neither is called "fails (between)".

## Set-up

- Fit: train stations 1991-2014, 235,248 rows (94,091 within 30 degrees). Judge: 2015-21, 128,722 rows, 68,722 of
  them within 20 degrees, 84 months. Look: 2022-23, 24 months.
- Reference: the net as shipped, two levels (30 and 50 hPa) of the launch month.
- All new arms use the month before the launch, because that is what can be published in time.
- Seed noise when nothing changes: tropical u 27-34 km +-0.5 %, elsewhere up to +-0.9 %.

## Experiment 1: the arms, 2015-21 (M)

| arm | trop u 27-34 km | trop u 19-26 km | trop T | 20-55 deg u / T | above 55 u / T | verdict |
|---|---|---|---|---|---|---|
| seven raw levels everywhere (the old idea) | -18.9 [-23.6, -14.4] | +0.1 | -0.2 | +1.4 [+0.7, +2.0] / +1.3 | +0.5 / -0.2 | KILL |
| 1: extra five levels x exp(-(lat/18)^2) | -16.8 [-21.6, -12.1] | **+8.7 [+5.7, +11.9]** | +2.2 [+0.5, +4.0] | +0.2 / +0.2 | +0.2 / +0.1 | fails (between) |
| 1b: same, 30/50 hPa also last month | -15.7 [-20.8, -10.2] | +8.0 [+5.0, +10.9] | +2.6 | 0.0 / 0.0 | -0.4 / -0.4 | fails (between) |
| 2: two phase numbers x fade | -14.3 [-19.6, -9.3] | +7.4 [+4.6, +10.4] | +0.3 | -0.6 / -0.3 | -2.1 / -1.8 | fails (between) |
| 2b: two phase numbers, no fade | -15.4 [-20.1, -11.0] | +4.0 [+1.9, +6.6] | -1.0 | -0.1 / +0.4 | -0.1 / -0.5 | fails (between) |
| **3: tropical net, faded in at 15-25 deg** | **-19.9 [-24.3, -15.8]** | -0.6 [-1.8, +0.7] | -1.4 [-2.5, -0.2] | -0.1 / 0.0 | 0 / 0 | **PASS** |
| 3b: "seven raw everywhere" net faded in likewise | -19.2 [-23.8, -14.8] | -0.1 [-1.2, +1.1] | -0.4 | -0.1 / 0.0 | 0 / 0 | **PASS** |

- Arm 3 seeds: -20.4, -19.7, -19.6. Arm 1b was run first by my mistake (it also moved the two shipped levels back a
  month); arm 1 as asked was added after seeing that result and fails in the same place.
- Arm 3 by band: 19-22 km +0.9 [-0.6, +2.5]; 23-26 km -2.4 [-4.4, -0.4]; 27-30 km -20.8 [-25.4, -16.1];
  32-34 km -15.5 [-19.6, -11.3]. The band 15-25 degrees, where the nets mix: u -2.7 [-4.0, -1.3]. v -0.2.
- Using last month instead of this month costs the two-level net +9.1 % [+4.3, +15.0] at 27-34 km and +8.7 %
  [+6.0, +11.7] at 19-26 km. Seven levels more than make up for that. Against a two-level net that also uses last
  month, arm 3 is -26.6 % [-31.7, -21.8].
- **2021 alone** (12 months): arm 3 -11.3 % [-15.9, -6.5], 19-26 km -0.4 [-2.3, +1.6]. Still a pass, half the gain.
- **2022-23, look only:** arm 3 -17.5 % [-24.0, -11.0], 19-26 km -5.9 [-9.7, -2.1], no harm elsewhere.

Two leading patterns hold 88 % of the seven-level variance. Two smooth numbers get most of the 27-34 km gain, but the
part they drop seems to matter at 19-26 km (D).

## Experiment 2: a guessed QBO (M)

16,091 rows of 2015-21, 8 guesses per row. Each number compares arm 3 with the two-level net given **the same guess**.
Rule set beforehand: stay on only if 27-34 km is better with the whole range below zero and 19-26 km is at most +1 %.

| what is known | two-level net's own loss, 27-34 km | arm 3, u 27-34 km | arm 3, u 19-26 km | use it? |
|---|---|---|---|---|
| last month's levels | 0 | -26.2 [-31.3, -21.5] | -8.3 [-10.8, -5.9] | on |
| forecast 1 month | -1 % | -19.5 [-24.6, -14.7] | -5.1 [-7.0, -3.2] | on |
| forecast 3 months | +9 % | -16.6 [-22.6, -11.2] | -7.5 [-11.4, -3.9] | on |
| forecast 6 months | +33 % | -17.7 [-23.3, -11.7] | -8.5 [-11.7, -5.4] | on |
| forecast 12 months | +20 % | -1.0 [-6.4, +4.3] | -2.8 [-4.7, -0.8] | off |
| random past year | +34 % | -0.4 [-2.5, +1.9] | -0.6 [-1.4, +0.3] | off |
| levels 1 month too old, used as if current | +4 % | -18.9 [-24.5, -13.0] | -5.8 [-8.7, -3.0] | on |
| levels 3 months too old, used as if current | +29 % | -4.8 [-12.2, +3.0] | +0.6 [-2.5, +3.9] | off |

- Outside the tropics arm 3 was never worse in any row. Arm 1b is worse at 19-26 km in several (up to +9.6 %).
- **Switching off:** set the weight of the tropical net to 0. The answer is then the shipped two-level net, bit for
  bit. Do so when no published month exists and the date is more than about 6 months after the last one.
- With levels older than about a month, draw all seven from a forecast; do not use the old values as they are.
- The forecast here is a plain linear one (error 4-6.5 m/s at 1 month, 11-14 m/s at 12, levels 10-40 hPa).

## Experiment 3: does it reach above 36 km? (M)

Served chain above 34 km (half F1a, half the layer tied to the 34 km value), fed with the real errors of 3,481
tropical balloons to 34 km, 2016-21. The rule needed a gain in both tests.

| tropical u, 36-46 km | arm 3 | a perfect 18-34 km layer |
|---|---|---|
| test 1, MERRA-2, 3,330 columns, 72 months | +2.2 [-0.4, +5.0] | -20.1 [-23.9, -16.3] |
| test 2, 3,863 rocketsondes, 1969-88, 5 stations, error size only | -3.7 [-4.7, -2.6] | -17.1 [-19.1, -15.3] |
| test 1 again, error size only (run afterwards to explain) | -1.4 [-2.6, -0.2] | -23.2 [-25.5, -20.8] |

- **Verdict: fails.** No gain above 36 km may be claimed. On rockets, 58-66 km is slightly worse (+1.3 [+0.8, +1.8]).
- Errors do travel up: strongly to 36-46 km, 3-9 % at 48-56 km, about nothing above 58 km.
- Why so little arrives: the wind error at 34 km falls only from 12.0 to 10.9 m/s (at 30 km from 10.1 to 8.4).
  Also, the shipped net errs towards the average, and that kind of error may do little harm higher up (D, not proven).

## Proposal (one)

**Tropical 18-34 km net with seven QBO levels, faded into the shipped net at 15-25 degrees.**
- Why: the wind at 27-34 km follows levels (10-20 hPa) that the two shipped numbers do not contain.
- Cost: one CPU fit of about 35 s per seed; one more small net at run time; a seven-level table that must be kept up to
  date for live use. The table used here ends in December 2023. The 2026 cut-off was not touched and stays.
- Risk: 2021 shows half the gain; the spread at 34 km that feeds the layer above will change.

Ready plan row:

> **Tropical 18-34 km net, seven QBO levels.** Same net size, inputs 10-70 hPa from the last published month, fitted on
> rows within 30 degrees and the shipped net's fit years; smooth fade to the shipped net at 15-25 degrees; weight 0
> beyond 25 degrees, and when the date is more than 6 months after the last published month; forecast draws of all
> seven levels in between. PASS (3 seeds, left-out years): tropical u 27-34 km at least 5 % better than two levels with
> the month range below zero; 19-26 km, T and all other zones within 1 %; 90 % range coverage no worse; output beyond
> 25 degrees identical. KILL: under 2 % in the tropics, or 19-26 km or T more than 1 % worse, or more than 1 % worse
> than two levels under a guessed QBO. No claim above 36 km.

## Killed

- Seven raw levels everywhere: harm at 20-55 degrees confirmed (+1.4 %).
- Latitude fade on the inputs (arms 1, 1b, 2): moves the harm to tropical 19-26 km.
- "This fix also repairs 36-46 km": not shown.

## Not checked

- Comparison stations, a station bootstrap, and the full refit on the shipped net's years.
- Coverage of the 90 % range.
- The net was given true 16-18 km values; any-date requests get modelled ones, so the gain there may be smaller (G).
- Forecasts of 2, 4-5 and 7-11 months: the 6-month switch point is only bracketed between 6 and 12.
- Several arms were judged on the same years, so the winner's number may be slightly flattering; arm 3 was one of the
  arms named beforehand, and its margin is far larger than the differences between seeds.

Scripts and logs: `scripts_qbo_levels/` (`a_fit.py`, `b_judge.py`, `c_guess.py`, `d_carry.py`, `run.sh`). Valid logs:
`b_judge_judge_v2.log`, `b_judge_2021.log`, `b_judge_dev.log`, `c_guess_v2.log`, `d_carry.log`, `d_carry_why.log`.
`c_guess.log` is a stopped run and must be ignored.
