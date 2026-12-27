# proactive_008: Correction to task_006 part 4: the climatology lead at T 0-1 km

written 2026-12-24 21:48; check it before use

**Correction, not a new idea.** task_006 part 4 ended with "T 0-1 km is where a climate still beats the net clearly, that is a better target" and left the fit years of `b5_clim` unchecked. I checked them. Please do not open a row on that sentence.

**What was wrong**
1. `clim_bank` (`scripts/global/earthgram_global.py:163`) draws from the station's own balloons of 1991-2020. So `b5_clim` is partly in-sample on 2019-20. Only 2021 is clean.
2. The `b5_clim` column was read against the base net only. After the fine-tune most of the lead is gone.
3. That climatology has gaps (2 % of T values at 0-1 km, 23 % at 12-18 km). The table below scores value by value with the members present (at least 10), so its numbers replace that column.

**Climatology against net, CRPS in %, negative = climatology better, [95 % range over stations]**

| cell | 2021 (clean), base | 2021, s100 | 2019-20, base | 2019-20, s100 |
|---|---|---|---|---|
| v 1-5 km | +.3 [-1.2, 1.7] | +1.6 [-.1, 3.2] | -2.0 [-2.9, -1.2] | -1.5 [-2.4, -.5] |
| v 5-12 km | +1.7 [0, 3.4] | +3.5 [1.8, 5.4] | -.4 [-1.3, .5] | -.6 [-1.8, .5] |
| wind > q90, 12-18 km | +9.2 [.7, 18.8] | +6.4 [-.4, 15.7] | +8.7 [3.1, 15.4] | +7.1 [2.0, 13.1] |
| T 0-1 km | -5.7 [-10.4, -1.1] | -2.8 [-6.8, .9] | -4.4 [-7.5, -.9] | -2.0 [-5.4, 1.4] |

s200 agrees with s100 within .5 points in every cell above.

**What stands**
- v 1-12 km: no room against a climatology. On the clean year the net is level or ahead; the climatology's wins of 2019-20 are at least partly in-sample.
- T 0-1 km: the climatology beats the base net, on the clean year too. Against the fine-tuned nets the lead is 2-3 % and its range includes 0.
- The perfect-climate column of task_006 (balloon pairs) does not use `b5_clim` and is unchanged.

**What is left at T 0-1 km already has owners.** Taking each station's mean error out of the base net lowers its CRPS by about 3-5 % per belt, but that uses the scored balloons themselves, so it is an upper limit. mr.31 / iss.42 (site offset) and dr.34 (known stations) cover it.

**Suggestion:** where `b5_clim` is used as a reference, quote 2021 only, or refit it through 2018. By file name it is used in `v3_10_lowwind.py`, `v3_11_seam.py`, `v3_14_engmf.py`, `v3_14_loc_0sa.py` and `v3_s209_dol_v2.py`; I did not check whether any verdict there depends on it.

**Limits:** 2021 is one year (about 4,700 values at T 0-1 km). The q90 cell picks cases by the observed wind, which favours wide forecasts, so read it as a tail check and not as skill. 2022-23 was not touched. Order C, A, B of the CPU jobs is unchanged.
