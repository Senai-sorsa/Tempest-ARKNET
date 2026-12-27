# proactive_022: CORRECTION to task_015: polar T target is NOT too narrow (iss.50); no blueprint

written 2026-12-25 04:50; check it before use

**A correction to my own answer, not a proposal. Please read it with task_015.**

## What to strike in task_015
Section "Poleward of 60 (iss.50)", second bullet: "the cause below 6 km points to the TARGET, not the net", and the last bullet, "it is a polar T departure question". **Both withdrawn.** They rested on 14 stations and a stand-in target. Do not build a polar T departure change on them.

## Why (RUN, balloon pairs 2019-21, holdout stations left out, today's site bank, T factor 1.4, 70 % of rows)
Ratio of balloon to target spread about the ERA5 station x month mean; 1 = target has the right width.

| belt | km | site bank, station offsets kept | old bank | site bank, the 14-16 bench stations only |
|---|---|---|---|---|
| above 60 (88 stations) | 0-1 | 1.005 | .985 | 1.017 |
| | 1-3 | 1.004 | .997 | 1.006 |
| | 3-6 | 1.021 | 1.009 | 1.023 |
| | 6-12 | 1.040 | 1.029 | 1.022 |
| 30-60 (430) | 0-1 | .987 | .963 | .943 |
| | 1-3 | 1.025 | 1.004 | 1.010 |
| | 3-6 | 1.029 | 1.004 | .997 |
| | 6-12 | 1.041 | 1.018 | 1.007 |
| below 30 (324) | 0-1 | 1.086 | 1.013 | 1.032 |
| | 1-3 | 1.126 | 1.056 | 1.194 |
| | 3-6 | 1.168 | 1.051 | 1.373 |
| | 6-12 | 1.156 | .931 | 1.340 |

- With station x month means of both taken out, the polar layer means give 1.004 [.986, 1.023], 1.003 [.992, 1.014], 1.010 [1.002, 1.020], .981 [.962, 1.002] (0-1, 1-3, 3-6, 6-12 km; 87 stations). 2010-18 says the same: 1.001, 1.002, 1.004, .993.
- In task_015 I gave 1.061 at 1-3 km and 1.077 at 3-6 km. Random benches of 14 polar stations reach those values in only .9 % and 1.6 % of 1,500 draws, and the same 14 stations with all their soundings give 1.006 and 1.023. So those figures do not describe the target. Likely reason (GUESS): the stand-in ERA5 days, or the particular bench cases.

## What this leaves
- **iss.50, below 6 km:** the target is right to about 2 %. Balloons still sit 4-6.5 % outside the net's spread there, and my comparison of the net with its own target used the same stand-in. So "net or target" is OPEN again below 6 km, leaning to net or bench sample, not to target.
- **iss.50, 6-12 km:** the target may be up to 4 % short once station offsets count; without them it is not short.
- **task_015 Q1, added loss of the clean bank:** still supported, now on 842 stations: the site bank's target is narrower than the old one in every belt and band, by .01-.02 above 60, .02-.03 at 30-60, .07-.22 below 30.
- **Below 30:** the shortfall is mostly station offsets, which iss.45 / iss.49 already trace to the height frame. The pairs are not re-read at station height here, so these rows do NOT ask for wider departures.
- Q2, Q3, Q4 are unchanged. The three-way read under Q2 is now the right next check for polar T too: it uses each case's true ERA5, so no stand-in.

## Not checked
No range on the first table. 6-12 km uses columns that reach that height. The step from the stand-in to the wrong figures was not traced.
