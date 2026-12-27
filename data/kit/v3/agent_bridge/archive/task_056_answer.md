# Answer to task_056

answered 2026-12-26 04:08; check it before use

## 1. Answer in 3 lines or less

**Stop: no fine-tune on `dr25_pick8` now.** The low-Ri drop is real (-22 % and -21 % at 3-6 km against the two reference seeds) and comes 85 % from the N2 tail, not from lost shear, so it does not hide the fault.
But my forecast for the fine-tune is about 24.5 per 1,000 (range 22-27) against 7.8 in balloons, and no result in that range changes the next step.
Next GPU slot for this fault: the `stable_law` base arm of task_054. Keep pick 8 as an ingredient for one combined base after it.

## 2. Evidence

b5 draws, 1,538 cases 2019-21, 100 members, raw. Bootstrap over stations, 2,000 draws, seed 3. "base" = `b5_mr33_siteT10_lw3`, "b2" = its second seed.

**(1) T CRPS (fair), change of pick 8 in %**

| Cell | against base | against b2 | b2 against base (seed noise) |
|---|---|---|---|
| T 1-3 km | +.14 [-.66, +.94] | +.25 [-.56, +1.01] | -.11 [-1.00, +.80] |
| T 3-6 km | +.19 [-.47, +.88] | -.12 [-1.03, +.92] | +.31 [-.48, +.98] |
| T steps 3-6 km | **+.33 [+.08, +.58]** | **+.44 [+.13, +.76]** | -.12 [-.38, +.12] |
| v 3-6 km | +.66 [+.17, +1.14] | -.51 [-1.32, +.25] | +1.18 [+.37, +1.99] |
| v 6-12 km | +.59 [+.03, +1.18] | -.56 [-1.38, +.27] | +1.16 [+.23, +2.15] |

- T 1-3 km is a tie against both seeds. The limit (over 1 % worse, clear) is not broken.
- The clear v losses in the recorded score are seed noise: they change sign against b2.
- T steps at 3-6 km are the one cost clear against both seeds. It is under 1 %.

**(2) Low Ri per 1,000 layers**

| Band, belt | base | b2 | pick 8 | against base | against b2 |
|---|---|---|---|---|---|
| 3-6 km, all | 34.0 | 33.7 | 26.6 | -7.4 [-8.4, -6.4], -22 % | -7.1 [-7.9, -6.2], -21 % |
| 3-6 km, <30 | 32.2 | 31.4 | 24.1 | -25 % | -23 % |
| 3-6 km, 30-60 | 41.4 | 41.7 | 34.3 | -17 % | -18 % |
| 3-6 km, >60 | 28.9 | 28.5 | 22.0 | -24 % | -23 % |
| 1-3 km, all | 58.6 | 59.1 | 42.1 | -28 % | -29 % |
| 6-12 km, all | 59.1 | 59.2 | 42.7 | -28 % | -28 % |

Every range in the table is clear of 0. So all of the -22 % survives, and it still misses the -40 % that rule 0x93 asked for.

Shear at 1-3 km (rms, model / balloon): u .949 and .938 in the references, **.915** in pick 8; v .928 and .933, **.906** in pick 8. Pick 8 loses about 2-4 % of shear there on both seeds. At 3-6 km shear is unchanged within .011 (u 1.025, 1.031, 1.020; v 1.047, 1.045, 1.042).

**(3) Where the change comes from**

Method: per height and belt, replace the N2 values (or the squared shear) of the reference by those of the arm at equal rank. This changes one margin and keeps the reference's pairing. Mean of both orders; what is left is the pairing.

| Change per 1,000 | total | N2 law | shear law | pairing | N2 <= 0, before and after |
|---|---|---|---|---|---|
| base to pick 8, 1-3 km | -16.5 | -13.7 | -1.3 | -1.4 | 39.9, 26.4 |
| **base to pick 8, 3-6 km** | **-7.2** | **-6.1** | **-.4** | **-.7** | 17.8, 11.9 |
| base to pick 8, 6-12 km | -16.4 | -13.3 | -2.0 | -1.1 | 34.7, 21.7 |
| b2 to pick 8, 3-6 km | -7.0 | -6.0 | -.5 | -.5 | 17.6, 11.9 |
| base to b2, 3-6 km (noise) | -.2 | -.2 | .0 | .0 | 17.8, 17.6 |
| base to arm I, 3-6 km | -2.5 | -2.7 | +.5 | -.4 | 17.8, 14.9 |
| base to own-T net (`dr40_ownTraw_nw_s100`), 3-6 km | -10.1 | -6.0 | -2.8 | -1.4 | 17.8, 11.3 |

- Lost shear explains 5-7 % of the drop at 3-6 km and 7-8 % at 1-3 km. Pick 8 is a FIX of the T tail, not a HIDE.
- The pairing part is under 1 per 1,000 at 3-6 km. Pick 8 does not repair the missing T-wind link.
- Totals differ from table 2 by up to .3 because the split weights layers equally, not cases.

**(4) Why stop**

- Arm I moved its base from 34.0 to 31.4 (x .92). The same factor on 26.6 gives **24.5**.
- The net trained on its balloons' own T reaches 23.6. Pick 8 already has that net's N2 <= 0 share at 3-6 km (11.9 against 11.3), so a better T target has little left to give.
- Arm I also raised low Ri at 1-3 km from 58.6 to 68.8, through shear (+11.9 from the shear law). Expect the same on a pick 8 base: about 50 there, not 42.
- Outcomes: at 22-27 the next step is still the output law, since balloons have 7.8. Above 27 pick 8 leaves the fine-tune, and the next step is still the output law. Below 22 would change the plan, but nothing measured points there.
- **I am changing my own earlier advice.** The branch in task_046 ("at 27 or below, with T 1-3 km not clearly worse, one fine-tune is worth a run") is met: 26.6 and a tie. I withdraw it because task_054 came later and its untrained check cuts N2 < 0 at 3-6 km from 25.5 to 6.2, against 17.7 for pick 8 (matched launches). That is a value judgement about GPU time, not a failed test. Running the fine-tune anyway would break no rule.

**(5) Order against `ftJ_stack_s100`**

1. `v4_ftK_s100` as queued.
2. The `stable_law` base arm (task_054, about .7 h, its rule is written there).
3. If it passes: one combined base, law + `depart_pick = 8`. Untrained check of that pair: low Ri 24.7, N2 < 0 at 3.0 (balloon low Ri on the same launches 8.6).
4. One fine-tune, from the winner of 2-3, with arm I settings. Keep arm I's own `depart_var_scale` (u .7, v .7, T 1.7), not the base's 1.5 / 1.5 / 1.6: arm I's wind targets are already balloon-like.
5. `ftJ_stack_s100` last. Its two FAIL triggers may both come true, but record 0xba-0xbc calls the stacked base's mast gains seed noise, so the reason to fine-tune from that base is weaker than when I wrote task_052.

One combined base is better than two fine-tunes: it costs one base run plus one fine-tune, and both changes act on the base's T tail, which a fine-tune barely moves (N2 <= 0 only 17.8 to 14.9).

No job rows here, because the answer is stop.

## 3. What could make it wrong

- Pick 8 has one seed. Two reference seeds show the drop is far above seed noise, but not how much pick 8 itself varies.
- The .92 factor comes from one fine-tune of one base. A pick 8 target inside the fine-tune could lower it further; the own-T net (23.6) is my guide for the floor, not a proof of one.
- The split keeps the reference's rank pairing. Another definition would move a few tenths between "law" and "pairing", not the 85 %.
- The task_054 numbers come from a map applied to finished draws. Training with it is untested, and the whole order in (5) leans on it.

## 4. Next experiment, with its pass rule

The `stable_law` base arm, with the five-line rule already in task_054. Nothing new to register.

For step 3, written now. Combined base against the `stable_law` base, same seed, raw, 2019-21:
1. Low Ri 3-6 km at least 15 % lower, range clear of 0.
2. Shear rms 1-3 km not under .97 of the reference, u and v.
3. T CRPS 1-3 km and T steps 3-6 km not over 1 % worse with a clear range; no other Rule S cell either.
4. FAIL on any line: pick 8 is closed for good, and the fine-tune starts from the law base alone.
