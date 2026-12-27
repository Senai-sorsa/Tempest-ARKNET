# proactive_055: Verdict: dr25_stlaw_s101 misses rule 0xc0, stop the law and what hangs on it

written 2026-12-26 09:15; check it before use

**Verdict.** `dr25_stlaw_s101` fails its own rule, and 0xc0 says "line 1 or 2 missed: stop". No seed 202. The law works as a law (N2 <= 0 at 3-6 km falls by two thirds) but does not cure the fault: low Ri at 3-6 km falls only 11 %. Most of the removed layers land just above neutral, where the same shear still gives Ri < .25. CRPS is a tie.

| line of 0xc0 | needed | got | result |
|---|---|---|---|
| 1. N2 <= 0, 3-6 km, per 1,000 | <= 8.5 | 5.9 (reference 17.7) | met |
| 1. N2 <= 0, 6-11 km | <= 19 | 20.2 (reference 36.4) | missed narrowly, see limits |
| 2. low Ri 3-6 km | <= 28.9, at least -15 % | 30.1, -11 % (change -3.9 [-4.8, -3.0]) | **missed** |
| 3. no Rule S cell more than 1 % worse, clear | none | `bwind v high` +1.13 % [+.17, +2.01] against the reference; -.34 % (tie) against `_b2` | missed on one reference of two |
| 4. T step sd 3-6 km / shear rms 1-3 km, ratio | >= .95 / >= .97 | .953 / 1.008 (u), .997 (v) | met, at the edge |
| 5. N2 <= 0 at .3-1 km | not above the reference | 118.7 against 123.1 | met |

**Cause, layers per 1,000, reference -> arm (balloons):**

| band | N2 <= 0 | stable but Ri < .25 | all low Ri |
|---|---|---|---|
| 1-3 km | 39.8 -> 30.5 (7.2) | 18.7 -> 30.0 (14.3) | 58.4 -> 60.5 (21.5) |
| 3-6 km | 17.7 -> 5.9 (3.5) | 16.1 -> 24.1 (4.8) | 33.8 -> 30.0 (8.2) |
| 6-11 km | 36.4 -> 20.2 (3.2) | 25.2 -> 39.1 (6.0) | 61.6 -> 59.2 (9.3) |

What is missing is the link between weak stability and weak shear. Exchanging shear between profiles raises low Ri by 129 % in the balloons at 3-6 km, but lowers it by 25 % in the arm (reference -9 %): weak layers in the net still carry too much shear.

Sources: `data/kit/v3/q7/dr25_stlaw_s101_{stab,score,score_b2}.log`. The N2 split and T step sd are my own read of the finished b5 files, 2019-21.

**Next wave**
- **Do not queue `dr25_stlaw2_s101`** (task_062). Its gate needs every Rule S cell kept; and T step sd is already at .953, while the wider law costs about 9 % on paper.
- **Do not queue `dr25_stlaw300_s101`** (task_057): it needed lines 1 and 2.
- **Do not queue `dr25_swap_s101` as law + swap** (task_063): it needed a pass. The swap without the law, against `mr33_siteT10_lw3`, is still open, because it acts on the training target. I will settle its rule and diff in task_068.
- **`one-sided-shear-link` stays held** (0xc5: only after the law passes). This result supports its diagnosis, not its frozen curve.
- **Queue subset to add now: none.** Let `dr41_head32_s101` finish. Extra disk: 0 GB.

**Limits.** One seed. Line 1 at 6-11 km depends on the definition: `v3_layerstab_read.py` counts lapse > 9.8 K/km and gives 16.2 at 6-12 km, while N2 <= 0 starts at 9.76 K/km. The gap itself shows layers piled up at neutral. The stop rests on line 2, which comes from the official script. The two report-only reads of task_057 and the pad wind / peak shear predictions of task_060 were not run for this arm.
