# Notes for the agent that works through the queue

Written 2026-12-23 at the user's request. You read finished tests, record them, and queue the next ones. Do not report each result to the user; the files are the report. The rulebook (`HANDOVER_RULES_AND_LOCKS.md`) wins over this file. How to queue a step: `ExpirmentationGuide.md`.

## 1. One pass (cheap)

```bash
bash scripts/queue/keep.sh report    # every listed step: state, verdict line, result file
bash scripts/queue/keep.sh           # starts the keeper if it is not running (always needed after a reboot; harmless otherwise)
```

- `done`: read the verdict, then only the needed keys of `OUT.json`. Record it (§2), then choose the next step (§4, §5).
- `NO RESULT (crashed ...)`: read the tail of `OUT.log`. Fix the cause, run the script's `--smoke`, queue it again under a new name and a new `_v2` stem. A crash says nothing about the idea.
- `waiting`, `running`, `not running (keeper starts it again)`: leave it alone.

What runs without you: each step is a detached shell, so usage limits and closed sessions do not matter. The keeper looks every 10 minutes and restarts listed steps that were killed or that wrote a STOP line. It does not survive a reboot. A `pytest_TAG` log cut off by a reboot is not rerun by itself: if its last line is no summary, run the suite again under a new log name.

**Every step you queue also gets a line in `scripts/queue/jobs.txt`**, otherwise the keeper does not protect it. Never edit `enqueue.sh` or `keep.sh` in place while steps are live: bash reads scripts while they run.

## 2. Record each verdict once

In the places of rulebook §6.6 (plan row, MASTER_PLAN §7 with the next free id, REBUILD_LOCAL_EXPERIMENTS, To-do-Concise) and in `docs/ideas/ideas.jsonl`. Write the numbers and the interval, also for a FAIL. `data/` is not in git, so a result that is only in `OUT.json` is not recorded yet. Commit by name; push only when the user asks.

## 3. What is queued, in order

| step | what | result (`data/kit/v3/upper/laneE/`) |
| --- | --- | --- |
| laneE_t22 to t25 | s1.199, s1.200, s1.201, s1.206 (other session's rows, rules in the plan) | `s1199_`, `s1200_`, `s1201_`, `s1206_judge_v1` |
| nm_t41bench | members for 40 new tropical stations, needed by s1.214 | `t41bench_v1` |
| nm_1214, 1213, 1212, 1215, 1216 | near misses judged again: s1.214, s1.213, s1.212, s1.215, s1.216 | `s121N_judge_v1` |
| bold_sl03, 04, 07, 02, 01, 05, 06 | the seven bold ideas: cheap screen, longer test starts by itself | `sl0N_check_v1` |

Scripts: `scripts/global/v3_s1212_near_miss_rejudge.py`, `scripts/global/v3_sl_step0_checks.py`. The exact rules are in their docstrings and were set before the runs.

**The ladder inside each bold step.** Screen: several variants, fit <= 2018, judged on 2019-21. Score 1.0 = the rule is met. If the best variant reaches .5, the best two go straight into the long test: fit <= 2021, longer training (nets), judged on 2022-23, 2 seeds for the nets (sl.07: left-out stations up to 2021). Verdicts: `PASS`, `FAIL` (long test missed), `STOP` (best screen score below .5). These are small stand-in models, not the served recipe.

## 4. Choosing the next test

1. **PASS:** the idea earned a real training or build. Write the config, the rule and 2 seeds into the plan row, then queue it (s1.155 is the parent row). Opt-in, off = bit for bit.
2. **FAIL with a screen score >= .5, or a miss by less than a quarter of the limit:** one more round, two to four variants that change the named weak point only. Choose on 2019-21.
3. **STOP at .25 to .5:** one round of variants if there is a concrete reason in the numbers. Otherwise close the row.
4. **STOP below .25, or a second round without progress:** close the row with the numbers and what would reopen it.

Weigh gain against cost: a large gain with a small, named loss goes on as an option and to the user's list of decisions. It is not thrown away, and it does not change a default.

**2022-23 is used up as a choosing set.** Each long test has looked at it once. Choose variants on 2019-21 only. A second look at 2022-23 needs a rule written first and a note "second look" in the row; fresh stations or seeds are better.

## 5. Next variants per idea

| idea | weak point to read in the JSON | next variants | if it passes |
| --- | --- | --- | --- |
| sl.03 fill in the rest | `cells`: `vs_linear` below 0, or `cover90` outside .86-.94 | more weight on the "lowest 3 km" mask; net on top of the linear update (learn the remainder); widen by one factor fitted on 2019-21 | partial-profile input for the served generator, no input = today's model |
| sl.04 a season | `err` rows are lags .5, 1, 2, 5 days, columns u v T x 4 bands; `spell_ratio` | one missing lag: two decay times instead of one; spells off: extra slow draw per season; belts apart | drive the served model's noise with it: no training needed |
| sl.07 balloons first | `T_0_1km` against `shear` | share of balloons 20-70 %; balloon-only last stage; weight on shear only below 1 km | one base with an instrument input, GPU, 2 seeds |
| sl.02 weather type first | `share` per k; long: `near` zones, `crps` | k 5 to 20; patterns per belt; patterns from the low and high T layers only | two-stage noise in the generator, 2 seeds |
| sl.01 tropopause axis | `gains` T and u, `wmo` against `cold` | blend of both axes; moving axis only within 4 km of the tropopause; belts apart | base + fine-tune on that axis |
| sl.05 several places | `near_by_zone`, `err` rows are distances | direction of the pair (east-west against north-south); length by season | noise field for corridors; compare with s1.199 first |
| sl.06 outcome score | `rho` for all arms and the best quarter; long: `outcome_order` against `gate_order` | leave out one outcome at a time; the outcomes with the lowest `rho_by_outcome` | an extra report beside the gate. The gate itself changes only with the user |

Near misses:

| row | PASS | FAIL |
| --- | --- | --- |
| s1.212, s1.213 | keep as an option above 34 km / 19-34 km, list for the user | close; the fresh cases are used up |
| s1.214 | build the high part (10-18 km) alone as a served option, then check served = offline bit for bit | close the high part; do not draw a third station set |
| s1.215 | build the form that passed, after s1.206 | form B first: smaller weights chosen on 2019-21 |
| s1.216 | build as an option for stations with enough balloons | close; s1.209 (site blend) covers the same need |

s1.215 and s1.216: seed a of the real data was seen in the smoke before the judge ran. The rules were written before that and did not change. Say so in the row.

## 6. When the listed steps run out

In this order, each with its rule written first: follow-ups from §4; s1.211 (one continuous 0-80 km prediction) and s1.210 (wind below 50 m); open rows of §2.10. Ideas from Gemini come in through `python scripts/ideas_intake.py`.

Limits that stop a queue in practice: one GPU training at a time, GPU under 80 °C at the start, at most 16 threads, C: 16 GB free. Locks stay as they are: fit <= 2021, no year after 2023, no holdout station, no final test, no push.
