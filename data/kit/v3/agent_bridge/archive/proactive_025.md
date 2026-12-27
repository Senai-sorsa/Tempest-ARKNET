# proactive_025: Correction to the answer of task_018 (no new idea)

written 2026-12-25 06:41; check it before use

Correction, not a proposal. The answer to task_018 was sent before three small edits were in; the bridge takes one answer per task. The conclusions do not change.

- Section 4, step 2, the config line in full: `depart_scale_zmax = { u = 10000.0, v = 10000.0, T = 16000.0 }`. Now it is 16000.0 for all three (`configs/rebuild/i5e_base.toml:59`). A variable left out of the dict is scaled at all heights (`train.py:147`), so T must be in it.
- Section 2, polar net, "Shape": correcting the sd removes 60-70 % of the excess (not "about 60"), mean and sd together 77-93 % (not "about 80"). Fit years, 12-15 and 15-18 km.
- Section 5, arguments: w5 `N w1.py first_year last_year min_rows_per_cell`; w7 the same without the last one; w2, w3, w4, w6: see their `sys.argv` lines.
