# task_023: Crucible: hourly-surface-training (mr.44), before the rest of task_022

created 2026-12-25 11:06

## Question
**Order: please do this packet BEFORE the rest of task_022.** The lowest 30 m is a top goal of the user (order of 2026-12-25), and this blueprint waits only for your attack.

Task: Crucible of `hourly-surface-training` (mr.44). I am the author, you are the critic. Try to kill it. Verdict per playbook: KILL with code, or SURVIVES with the exact changes you require. Read-only, no GPU, CPU at most 4 threads.

Files: `data/kit/v3/mr44/blueprint_hourly-surface-training.md` (full text below), `data/kit/v3/mr44/ceil44.py` (ceiling check), `data/kit/v3/mr44/match44.py` (bank match), `scripts/global/airport_pairs.py`, `data/train/airport_pairs_fit_le2018.npz`, `data/kit/v3/mr44/pairs_judge_1921.npz`, `scripts/global/v3_mr18_lowlevel_judge.py`, `tempest/generator/train.py` (1405-1470, 1532-1602, 1845-1960), base config `configs/rebuild/mr33_siteT10_lw3.toml`.

Questions I cannot settle alone:
1. **Share of airport rows.** `balance_groups` draws a Koeppen group, then a row. 200,000 airport rows in their own groups would be about 19 % of the land and sea rows, more in dry groups. 277 places then shape the upper air of those groups too. Cap per group, own group, or score only the lowest 200 m on airport rows?
2. **Masked 10 m level on ERA5 land rows.** The net learns 10 m wind over land only from 277 airports. Where do its inputs leave the airport range (high ground, ice, forest, deserts)? Would a net fall back on something wild there? Is a small weight of ERA5 better than none, or does it bring the ERA5 cycle back in proportion?
3. **The match.** d(10 m) of balloons is at 00/12 UTC, airport errors at all hours. Is the tie between the 10 m error and the 50-200 m error the same by day (mixed) and by night (stable)? Should the match also use local solar time or the ERA5 10-100 m T difference? Please measure it from `depart_bank_le2018_siteT10.npz` as far as the bank allows (it has lat, month, shear15, no hour).
4. **Recipe's own scaling.** Wind departures are x0.5 at the ground and full from 1 km; the report at 10 m is full size. Does that break the 10-50 m join the match just repaired? If so: unscaled below 200 m on airport rows?
5. **Fair judge.** Airports are flat and open. Does passing at judge airports say anything about towers and pads elsewhere? Name the reading that would show an airport-only gain.
6. **Calm = 0.** 9 % of reports are calm. A spike at exactly 0 in training: harmless, or spread it below 1 m/s?
7. **Fine-tune.** The served net is fine-tuned on balloons (00/12 UTC). Does that stage wash the cycle out? What must the fine-tune keep (hour-free rows, same mask, airport rows again)?
8. `ceil44.py`: is the cross-half estimate honest, and is "climate inputs only" a fair stand-in for the net's inputs (it uses the judge years' own ERA5 monthly means)?

Rank your findings by how much they change the result. Give the smallest change that repairs each.

---

# Blueprint: hourly-surface-training (mr.44)

## 1. id_and_title
- id: hourly-surface-training
- title: Learn the 10 m wind over land from hourly airport reports, with a balloon departure of the same ground error above it

## 2. target_bottleneck
- target: iss.12, iss.45, mr.44
- gap: ERA5 holds .47 [.37, .58] of the real day cycle of the 10 m wind at 71 judge airports (2019-21), .36 inland poleward of 30 deg, so a net trained on ERA5 cannot hold more. Balloons fly at 00 and 12 UTC and cannot show the cycle.

## 3. thinking_move
- move: ASSUMPTION_DELETER
- The assumption deleted: "over land the ERA5 10 m wind is the truth". Land rows stop scoring it. The reports teach it.

## 4. exact_math_and_mechanism
- equation: Row kinds. (a) Sea rows: unchanged. (b) ERA5 land rows (lsm >= .5): for u and v the member's 10 m LEVEL is replaced by the target's before the score, x'(z1) = y(z1), x'(z) = x(z) for z > z1, done in level space (cumulative sums), so no gradient at 10 m and no shift aloft. (c) New airport rows: station i, store hour t, ERA5 profile E(z) of the nearest land point, report r = -w (sin a, cos a) within 30 min, calm = 0. Ground error e = r - E(10 m). Departure d(z) = one of the 8 rows of the balloon bank in the same latitude zone x month whose own d(10 m) is nearest to e, drawn at random. Target y(z) = E(z) + d_s(z) for z > 10 m and y(10 m) = r, for u and v, with d_s the bank row after the recipe's own scaling; T and RH take E + d_s of the same bank row at all heights (T at 10 m is not taken from the report in this arm).
- shapes: about 200,000 airport rows x (4 x 44) targets beside 847,882 base rows; land flag (n,) bool; bank 163,490 x 4 x 44.
- why the match: with a random departure the wind difference between 50 m and 10 m gets a false spread of 3.06 m/s; matched 1.14; in the balloon bank itself 1.02 (100 m: 3.11 | 1.69 | 1.53). Neighbour distance: median .22, 90 % .80 m/s. Script data/kit/v3/mr44/match44.py.
- fixes: FIXES the cause: the training target itself is wrong over land. No blend, no inflation, no step after sampling.

## 5. code_insertion_point_and_shipping
- insertion: tempest/generator/train.py:1562-1563, tempest/generator/train.py:1592-1602, tempest/generator/train.py:1954-1954
- flag: ground_unscored_array (default none = bit identical, no random draw); airport rows carry their departure from the build and use the existing depart_skip_array
- onnx: none, training only
- bundle_mb: 0 added (training only)
- latency_ms: 0 added (training only)
- parity: same inputs and outputs of the net; the array and the airport rows live only in the training file

## 6. graveyard_clearance
- nearest: the daily-mean surface blend (moved the 10 m swing from 3 % to 21 %), the airport correction carried upward (0x32), the balloon stability table (.46)
- difference: the blend kept ERA5 as target and patched the output; here the target changes. 0x32 carried the airport cycle upward and broke 60-98 m at the mast; here only the 10 m level is reported wind and everything above comes from ERA5 plus a real balloon error. The table used balloons only, at two UTC hours.

## 7. falsifiable_prediction
- metric: 10 m wind swing share in the mr.18 judge, land sites without forest masts, raw net, seed 0, 2019-21, against mr33_siteT10_lw3: at least .60, peak within 1.5 h, coast sites read apart. Ceiling check: inputs without the site's own reports reach .70 [.63, .79] at unseen airports (inland .68, coast .69), so .60 is .86 of the ceiling.
- flight: pad wind at launch hour, rail exit and terminal drift; the afternoon pad wind is now too weak and the night wind too strong.
- why: solar hour, season, relief, land share and climate wind are all inputs already, and they carry the cycle to unseen airports.

## 8. discriminating_screen_2019_21
- data: fit airports 2006 to 2018 (277 stations, 844,638 pairs, none of them judge or locked stations), judge 2019-21 only
- hours: 0.9
- pass: (1) swing share >= .60 on land with its range above the reference's value and the gain larger than the two-seed gap; (2) peak error < 1.5 h; (3) 10 m wind CRPS at land judge sites lower, range below 0; (4) 30-100 m wind at towers not worse than 1 %, forest masts apart; (5) CRPS u, v, T, RH 0-18 km not over .5 % worse on the balloon judge, no cell over 1 % worse with a clear range; (6) speed difference 50 m minus 10 m at night not further from the towers than the reference.
- fail: swing < .45: close this form. .45 to .60: one variant (share of airport rows). Line 4 or 6 missed with line 1 held: the match or the masked 10 m level is at fault, look there first.

## Rules for this task
- Read only, with one exception: your answer and your own `proactive_NNN.md` files in `data/kit/v3/agent_bridge/outbox/`. Change, add or move no other file, do not use git, do not start, stop or queue a job. The Main Queue Manager does all of that.
- `docs/plans/CLAUDE3_RESEARCH_BRIEF.md` is your brief.
- `docs/plans/HANDOVER_RULES_AND_LOCKS.md` holds. DEV is 2022-23; never read or score 2024, 2025, 2026 or the locked holdout stations.
- No secrets, no personal data and no absolute Earth-GRAM numbers in the answer.
- Give the evidence (file and line, or the numbers) for each claim, and say what you did not check.

## Answer format
1. Answer in 3 lines or less. 2. Evidence. 3. What could make it wrong. 4. Next experiment, with a pass rule written first.
