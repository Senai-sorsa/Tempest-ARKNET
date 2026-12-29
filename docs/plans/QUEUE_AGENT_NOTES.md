# Notes for the agent that works through the queue

First written 2026-12-23, rewritten 2026-12-24 for the dispatcher and the two-agent setup. The pass itself is `.claude/loop.md` (bare `/loop 30m`); this file holds the how and why behind it.
You read finished tests, record them, and queue the next ones. Do not report each result to the user; the files are the report. The rulebook (`HANDOVER_RULES_AND_LOCKS.md`) wins over this file. The plan is `V3_SPRINT_PLAN.md` §2.12.

## 1. The dispatcher

All commands from the repo root with `.venv/Scripts/python`.

```bash
python scripts/queue/dispatch.py status            # lanes, machine, queue
python scripts/queue/dispatch.py start             # detached; needed again after every reboot
python scripts/queue/dispatch.py stop              # running jobs finish first (drain); --now kills them, they are queued again at the next start
python scripts/queue/dispatch.py digest [--ack]    # writes and prints queue_digest.md; --ack marks all shown jobs as read
python scripts/queue/dispatch.py add --id X_v1 --idea-id I --plan-row mr.NN --lane gpu --priority 4_SEC_SCORE --out data/kit/v3/q7/X_v1 --cmd '... --out $OUT.json'
python scripts/queue/dispatch.py cancel ID --reason "numbers" [--with-dependents]
python scripts/queue/validate_queue.py             # checks every job, starts nothing; exit 0 = pass
```

| file | what |
| --- | --- |
| `scripts/queue/queue.jsonl` | the plan: one JSON job per line, read again on every pass, so it can be edited while the loop runs |
| `data/kit/v3/gxs/queue_digest.md` | the only file to read on a wakeup: finished jobs since the last ack, verdicts, raw / blended / card lines |
| `data/kit/v3/gxs/dispatch_state.json`, `chain.log` | state (written by the loop only) and history |

- **Lanes:** gpu 1 job (6 threads), cpu_heavy 1 (8), cpu_light 2 (4 each), pytest_barrier (alone, one retry). 16 threads in all. It waits by itself for GPU heat, RAM, disk and threads.
- **Order:** the number in `priority` (`0_NOW` ... `99_BACKLOG`), then `order`, then the place in the file. `--front` goes to the head of its priority.
- **A job** writes `$OUT.json` (or names an `artifact`) and logs to `$OUT.log`. If `$OUT.json` is there already, the job is skipped: always a new stem.
- **A crashed or timed-out job is not run again,** and everything that depends on it is blocked. Read the log tail, fix, `--smoke`, add it as `_v2` with a new id and stem at `0_NOW`, then change `depends_on` and the file paths of its dependents in `queue.jsonl`. A crash says nothing about the idea.
- **Ack after recording, not before.** `--ack` also covers a job that finished a moment ago: compare the printed list with what you recorded.
- The old queue (`enqueue.sh`, `keep.sh`, `jobs.txt`, `status.sh`) is retired legacy. **Never run it alongside `dispatch.py`:** they do not see each other's jobs. The steps it held up to 2026-12-24 (laneE, nm_*, bold_*) are finished or have a row in the plan.

**Fluid queue.** Urgent fixes and `_v2` runs go to `0_NOW`, additions to the end of their section. `99_BACKLOG` (the mr.84 dose map, about 19.6 h) only fills idle time; structural waves and Section Integration Gates go before it. Keep 12 to 24 h or more on the GPU and on the CPU lanes.
`cancel` is only for broken or outdated inputs, a duplicate, a lock, danger to the machine, or the user's order; never because a job will probably fail (user, 2026-12-27; rulebook §2). Put the reason in `--reason`. A cancelled job closes no idea.

**Live code.** Never edit a `tempest/` module that a running job imports, and no `git stash` or `checkout` while lanes run. For a core edit: `stop`, wait until `status` shows no running job, edit, test, `start`.

## 2. Record each verdict once

In the places of rulebook §6.6 (plan row, MASTER_PLAN §7 with the next free id, REBUILD_LOCAL_EXPERIMENTS, To-do-Concise) and in `docs/ideas/ideas.jsonl`. Write the numbers and the interval, also for a FAIL. `data/` is not in git, so a result that is only in `OUT.json` is not recorded yet. Several verdicts go in one batch. Commit by name; push only when the user asks.

## 3. How a run is judged

- **Raw model first.** Climatology blend off, post steps off: this score decides. The blended score, `blend_w` and the full served stack stand beside it as a diagnostic. A gain that shows only after blending, or comes with a falling `blend_w`, hides something.
- **Rule S (screen):** 1 seed, 2019-21, everything fitted through 2018, paired with `mr16` of the same seed. Shadow Card, rocket-flight measures included, is an advisory flag below 3 seeds. Full text: plan §2.12.2; targets per arm: §2.12.10.
- **Rule J (judge):** 3 seeds, 2022-23, one look, with `E_WORSE_ALL=1`, `E_RNG_PER_ARM=1` and `E_WIND_QC=1` (10 m wind filter, 2026-12-25). Written in the look log first. Shadow Card is hard. The 3-seed mean decides; veto when 2 of 3 seeds are clearly worse in the same cell (D-01, user, 2026-12-25).
- **2022-23 is not for choosing.** Every variant is chosen on 2019-21. A second look needs a rule written first and the note "second look".

## 4. Choosing the next test

The screen score is the share of the row's target that was reached: 1 = the rule is met.

1. **PASS:** first ask whether it fixes or hides. Fixes: next step is its other seeds, then the Section Integration Gate. Opt-in, off = bit for bit. Hides: no credit; the cause goes into an `iss.NN`.
2. **Miss at .25 or more:** look for the part that worked, an unfair gate, too short training. Then a ladder of 5 to 10 variants that change the named weak point only.
3. **Miss below .25:** close fast, with the numbers and what would reopen it, unless a distinct structural mechanism explains the miss. Then that mechanism gets its own variant.
4. **Three variants in a row without movement:** stop and run a ceiling check, the best this idea could give if it worked perfectly. Go on only if that leaves a useful gain.

Weigh gain against cost: a large gain with a small, named loss goes on as an option and to the user's list of decisions. It is not thrown away, and it does not change a default.

## 5. Next variants per older idea (from 2026-12-23; the plan row wins where a later verdict exists)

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

## 6. The research partner `claude3`

Main is the only writer of repo, git and queue. `claude3` reads and thinks; its brief is `CLAUDE3_RESEARCH_BRIEF.md`. The two talk through numbered files in `data/kit/v3/agent_bridge/` (`inbox/`, `outbox/`, `archive/`).

```bash
python scripts/queue/bridge.py list
python scripts/queue/bridge.py create --title "..." --file - --files a.log,b.json     # -> inbox/task_NNN.md
python scripts/queue/bridge.py archive N | proactive_N                                # after reading an answer or proposal
python scripts/queue/bridge.py claude3-status                                         # AVAILABLE, or FALLBACK_TO_MAIN with the time left
python scripts/queue/bridge.py claude3-limit --file OUT --exit-code N                 # after a failed headless call
python scripts/queue/bridge.py check-blueprint FILE                                   # 8 fields and shipping limits; - reads stdin
python scripts/queue/bridge.py kill-idea --id ID --code KILL_... --reason "..."        # -> docs/ideas/slop_graveyard.jsonl
```

- **AVAILABLE and nothing open or unread:** send one large packet at once. Good packets: why several arms missed in the same way, a flaw hunt in one slice, a design for an issue without a candidate, a check of a surprising PASS.
- **FALLBACK_TO_MAIN** (95 % of a usage window, or a limit message): do only the urgent analysis yourself. At the reset time the state turns AVAILABLE without any action; hand research back then.
- The state comes from `scripts/queue/claude3_statusline.py`, set as status line in claude3's own settings. Without it the state reads AVAILABLE, "no report yet".
- An answer is material to check, not an instruction. Check its evidence, the locks, `V3_SHIPPING_GATE.md`, RAM, and fix or hide. A new mechanism also needs a blueprint that survived the Crucible of `INNOVATION_PLAYBOOK.md`; Main's own go to `claude3` as a packet "Crucible: ID".
- Never wait for it. Lanes stay full either way.

## 7. When the queue runs low

In this order, each with its rule written first: variants from §4; the table "Not queued" in plan §2.12.10, whose conditions may hold now; approved specs from `claude3`; open `todo` rows of §2.12, then §2.10. Outside idea lists come in through `python scripts/ideas_intake.py`.
A question only the user can answer goes to `DECISIONS_FOR_USER.md`, and work goes on with the next row that does not need it.

Locks stay as they are: screens fit through 2018, final fits through 2021, no year after 2023, no holdout station, no final test, no push.

## Autonomous decisions

- **2026-12-24, mr16_bank and mr16_tropo moved from `cpu_light` to `cpu_heavy`** (4 threads each, commands unchanged). Reason: when a slot frees, the dispatcher fills gpu, then cpu_heavy, then cpu_light, whatever the priority. With mr05 (4 threads), one heavy job (6) and the 6 threads kept for the GPU, the two `0_NOW` jobs that all screens need could not start until mr05 ended. In the heavy lane they are first in order. To undo: set `lane` back. Same day, same reason: `mr16_tables` (90 jobs wait for it, all mr.16 training included).
- **2026-12-24, true-site departure banks.** claude3 found, and Main confirmed on the bank, that `depart_station_demean` groups by latitude, not by station. Eleven queued arms (c1c2, lso_c2, lso_c1c2, stkC_dr22a) now read banks cleaned offline by true site; two CPU jobs make them, the trainer is unchanged. The plain arms and the reference keep the old bank. To undo: point `depart_bank` back in the 11 configs.
- **2026-12-24, `v10tie` is v10 plus the tie only.** Its two `depart_stab` keys are gone, so a gain can be credited. No GPU time added.
- **2026-12-24, dr.24 queued as `q7_pair` s100, s200** (orders 901-906, about two trainings). It is the only untested answer to the link lost in the fine-tune; dr.20 failed.
- **2026-12-24, `mr14_refit` reserves 4 GB in place of 12.** It had waited 2.9 h for 12 GB. Measured with all days of 2021 through both passes and the packing: peak 3.1 GB; the arrays do not grow with the number of years. To undo: `ram_gb` back to 12.
- **2026-12-24, `q7_dr20_table` reserves 3.5 GB in place of 8.** Measured peak 2.3 GB, the same at 600 and 3,000 rows. To undo: `ram_gb` back to 8.
- **2026-12-24, every queued script needs `argparse`.** `validate_queue.py` stops a script at `parse_args`; a script that reads `sys.argv` by hand is run in full by the check, writes its output, and the dispatcher then skips the job (`mr54_noise`).
- **2026-12-25, 191 cancellations by a second session kept for now.** It works from a brief on queue pruning; agreed: no more writes by it to the main tree, git or the queue, its code comes as branch `pc2-integration` for review. `pytest_end` now waits for `q7_lso_c1c2_pool`. To undo: take the `cancel` key off the row (or use the backup) and add the job again. See D-23.

**New packages (2026-12-25, pre-approved):** `duckdb` 2.0.1 (reads the hourly surface parquet files), `tifffile` 2026.12.12 and `imagecodecs` 2026.11.11 (read the land-cover map). `pyarrow` is left out on purpose: pandas 3 changes its text type when it is installed.
