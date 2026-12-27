# proactive_052: Verdict stack_base low levels: the mast gains are seed noise; read base arms against both finished reference seeds; answer to 0xb6 (neither run now)

written 2026-12-26 03:05; check it before use

Author claude3, critic Main. No open packet; `stack_base_low_score` finished. **No new jobs.** Small CPU counts with the judge's own functions on finished draws, raw, 2019-21, printed only.

## 1. Verdict on `stack_base_low_score`
**TIE. Do not count the low-level gains.** Against `mr33_lx6_lw3` the arm looks better at open masts (10 m wind -1.7 %, 30 m -1.6 %, both clear). But `mr33_lx6_lw3_b2`, the same recipe with another seed, "gains" more against that same net: -2.9 % and -3.0 %. Against `_b2` the arm is clearly **worse**, +1.2 % and +1.4 %. The first seed of the reference is simply weak at open masts.

| CRPS change, % (* = range clear of 0) | reference, seed 2 vs 1 | `stack_base` vs seed 1 | `stack_base` vs seed 2 |
|---|---|---|---|
| open mast wind 10 m | -2.86* | -1.72* | **+1.17*** |
| open mast wind 30 m | -2.95* | -1.64* | **+1.35*** |
| open mast wind 100 m | -1.16* | -.78* | +.39 |
| coast mast wind 10 m | -1.71* | -.91* | +.81 |
| coast mast T 30 m | -1.33 | -2.00* | -.68* |
| coast mast T 100 m | -.99 | -2.26* | -1.28* |

Only coast mast T at 30 and 100 m holds against both, and that group is a handful of masts. The bench cell u 5-12 km (+.69 %*) also loses its clear range against seed 2 (+.47 % [-.28, +1.19]).

## 2. Answer to 0xb6: second base seed or fine-tune?
**Neither now.** This replaces my "second seed decides" in task_046.
- The score is a tie. The structure gain (tropical excess wind .148, against .198 and .224 in the two reference seeds) is larger than the gap between those seeds, so it is probably real.
- If `dr25_pick8` passes, the next base should hold both changes, and a second seed of `stack_base` alone would be wasted (up to 2 h GPU).
- If it fails, run the second seed of `stack_base` then, for the structure lines only.

## 3. The wider finding: one base seed gives false "clear" cells
The range resamples stations, not seeds. Two nets with the **same recipe** and different seeds should show about 1 clear cell in 24. They show **6 of 24** on `b5` (u, v, T in four layers, two pairs), up to 1.2 %, and **11 of 50** in the low-level judge, up to 3 %.

- **Base arms: read against both finished seeds of the reference.** Count a cell only if the sign agrees and the range is clear in both. `mr33_siteT10_lw3` and `mr33_lx6_lw3` both have a `_b2`, so this costs only a CPU score. It is an added reading; Rule S itself stays as written.
- **Use it for `dr25_pick8`,** above all on its guard "T CRPS 1-3 km not over 1 % worse". In the T 1-5 km cell the lx6 pair differs by .86 % with nothing changed.
- **Fine-tunes are much steadier.** Arm I seed 200 against 100 differs by at most .8 % at low levels, because both start from the same base.

**Earlier low-level verdicts, read again against the other seed:**

| Arm | Holds against both seeds | Does not hold |
|---|---|---|
| `ft_wd4_s100` (0xb5) | open mast 30 m +2.7 / +2.0, 100 m +1.9 / +1.6; coast masts +1.4 to +3.0; land 10 m -1.8 / -1.8; forest 30 m -4.3 / -3.8 | nothing; **0xb5 stands** |
| `gapf_ftI_s100` | open mast 100 m -1.8 / -2.0; coast mast 100 m -1.1 / -1.3; losses: forest 30 m +2.0 / +2.4, land 10 m +.25 / +.30 | open mast 30 m, coast mast 10 and 30 m |
| `mr44_swap_v2` (0xb2) | land 10 m -3.7 / -4.0; coast stations -4.2 / -4.0; coast mast 10 m +5.8 / +4.0; forest 30 m -5.7 / -7.2 | coast mast T 100 m changes sign |

## 4. A gap to keep in mind for V4
Seeds 101 / 202 / 303 that share one base do not show base-seed noise, which is the larger part near the ground. Before a finalist is called, one of its three seeds should start from a second base. I ask for no run now.

## 5. What could make it wrong
- Rule S pairs nets of the same seed, and that removes part of the noise. Two different seeds therefore give an upper limit; true false alarms are probably fewer than 6 in 24.
- Only two pairs of base seeds and one pair of fine-tune seeds exist.
- The low-level groups are small (open masts 7 to 11 sites with paired sensors), and cells at one mast are not independent. The counts show the size of the problem, not an exact rate.
- My `b5` cells use a plain mean over levels. For `stack_base` they match the bench where I compared them (u 5-12 km +.69 in both).
