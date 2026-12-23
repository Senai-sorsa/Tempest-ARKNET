# Bag-mode queues Q1-Q3 (2026-12-11): what runs, where the results are, what to do with them

This runbook is for anyone, human or AI, who picks the work up later, including a Claude session on another account with none of this session's context.
Read `docs/plans/HANDOVER_RULES_AND_LOCKS.md` first. Its locks override everything here.

## 0. Rules you must keep while acting on these results

- **Never** score 2024, 2025 or 2026.
- **Never** read `data/raw/locked_2024_26`, `nexrad_nvw_t3`, the 2025-11/12 ERA5 files, `data/raw/dl_gruan/*.nc` or `gruan_cookie.txt`.
- **Never** set `TEMPEST_FINAL_GLOBAL=1` or pass `--confirm-test`. Never run G6, the freeze or the final test.
- Fit on 2021 or earlier only. DEV is 2022-23 only.
- Never overwrite a log, result or bundle file: use a new tag.
- Never delete anything, and never run destructive git.
- **Need the user's OK** (write the question with your recommended default to `Questionstoasklater.md`, then keep going):
  - commits and pushes;
  - default flips (anything that changes a default path);
  - the Mode F retrain on the full data;
  - the freeze.
- Opt-in variants on the DP6 testbed and DEV analyses need no OK (memory `modef-ideas-autonomous`). The limit is up to 10 variants per idea.
- A result counts only once it is logged in **4 places**:
  - a `docs/plans/MASTER_PLAN.md` §7 row (next free id after `0mq`);
  - a `## <id>` section in `docs/results/REBUILD_LOCAL_EXPERIMENTS.md`;
  - a `- [x] <id> ...` line in `To-do-Concise.md`;
  - a mark in `docs/plans/FINISHING_PLAN.md`.
  - Also update the row in `docs/agent/handovers/HANDOVER_2026-12-11_final.md` §2.
- Run Python as `.venv/Scripts/python.exe -E -P ...` from the repo root, with `PYTHONPATH=.`. Run pytest as `.venv/Scripts/python.exe -m pytest`.

## 1. Is it finished? (first thing to check)

```
tail -n 40 data/kit/rebuild/queue_bag_2026-12-11.log     # one line per step and verdict of all 3 queues
tail -n 5  data/kit/rebuild/thermal_bag_2026-12-11.log   # GPU temp / free RAM every 5 min
ps -ef | grep run_bag_queue                              # still running?
```

- All done = the log has `queue done`, `queue2 done` and `queue3 done (see data/kit/rebuild/q3/REPORT.md)`.
- Lines like `guard wait: ...` mean the machine was too hot (GPU >= 70 C) or short on RAM (< 4 GB free). The queue paused itself; that is not an error.
- If a queue is not running and not done, it was killed (reboot or sleep). **Do not restart it blindly.**
  1. Find the last `start <tag>` line without a matching `judged` line.
  2. Rerun that one step by hand with a **new** tag suffix (for example `_c2a_r`), using the same command as in the queue script.
  3. The queue scripts skip a training step whose checkpoint already exists, so re-launching the whole script would only redo the judges. Never edit a queue script while it is running: bash reads it while it runs.

## 2. Q3: pre-freeze kink checks (`scripts/q3_kinks.py`, queue `run_bag_queue3.sh`)

- Each check appends one JSON line to `data/kit/rebuild/q3/results.jsonl`. The fields are `id`, `time`, `status` (PASS/FAIL/SKIP), `summary`, `next_action` and `doc`. When a check has several records, only its **latest** one counts.
- The per-check detail is in `q3/<id>.log` (K1: `q3/K1_pytest.log`).
- `q3/<id>_error.log` is written only when a check crashes. It is stale if a later record for that id says PASS.
- `PYTHONPATH=. .venv/Scripts/python.exe -P scripts/q3_kinks.py report` writes and prints `q3/REPORT.md`: the latest status of every check plus the whole queue log.
- To rerun one check: `PYTHONPATH=. .venv/Scripts/python.exe -P -W ignore scripts/q3_kinks.py K2`.

| id | what it checks (kink) | PASS means | on FAIL do this |
|---|---|---|---|
| K1 | Full pytest after today's uncommitted patches (coherence re-tie 0mn, Mode F B4 `--rh-bounded`, C2 `--fc-drop`, CON-24 `--fc-derived`, `aud_spacex_dev.py`) | 0 failed / errors | Open `q3/K1_pytest.log`. Fix the root cause in the patch that broke it; pre-patch copies are named `*_before*.py` in the session scratchpads. Rerun K1. No freeze while K1 fails. |
| K2 | **Defaults bit-for-bit** vs `git HEAD` (hard lock): (a) `modeF_global.train` + `predict` with default kwargs on `tests/test_modeF_global.fake_rows(1500)`, seed 0, giving identical checkpoint and predictions; (b) `dp6_gefs.preds` for the shipped arms A and G on the 2019 judge rows, current code vs HEAD code | identical / max diff 0 | A patch changed a default path. Diff against `git show HEAD:<file>` and make the new logic opt-in. Rerun K2. No freeze. |
| K3 | Integrity of the freeze-candidate bench ensembles (`gx22k_tfade3*`, `s2_gx19b_i17c*`, `gx22tp2_s*` `.npz`) on DEV 2022-23 rows: shape (n,100,44), >= 95 % finite, \|u\|,\|v\| <= 150 m/s, T 150-330 K, spread > 0 | all OK (a missing arm is listed, not failed) | Rebench that arm under a new `--model-out` tag and redo every score that used it. |
| K4 | Lock scan of every line **added** since HEAD in changed `scripts/ tempest*/ tests/ data/kit/rebuild` `.py`/`.sh` files, for locked paths and years | 0 breach candidates (assert/raise lines that *enforce* a lock are listed as guards) | Read `q3/K4.log`. A real breach: revert that line to opt-out and record it in the handover. Never read the locked data "to check". |
| K5 | Logging completeness: every `0m*` §7 id has its REBUILD section and To-do line | 0 incomplete | Add the missing section or line from the §7 row text. Do not invent numbers. |
| K6 | Robustness of the AUD-105 decision (row 0mg): split-half replication (2022 vs 2023, even vs odd station; `aud_spacex_dev.py X6`) of `gx22tp2_s{100,200}` vs `gx22k_tfade3_s{100,200}` | wins replicate on both seeds | `next_action` gives the call. In short: gains that don't replicate are noise, so v1 `gx22k_tfade3` stays unless the 0mg ADOPT rule clearly passes. Record the call in the 0mg row. |
| K7 | Queue health: no `failed` lines in the queue log | 0 failed | For each `failed train/judge <tag>`: read `train_dp6_G<tag>.log` / `judge_G<tag>.log`, fix the cause, rerun that tag alone with a new suffix. |

**After Q3:**
- If K1-K5 and K7 all PASS, the code side is clean for the freeze. Write that into the handover §2 (row `Q3`). The freeze itself still needs the user's OK.
- Log Q3 as one §7 row with the K-statuses.

## 3. Q1/Q2: Mode F experiments in the same log (how to read and act)

- All of these use the DP6 GEFS testbed (`scripts/global/dp6_gefs.py`): train 2016-17, val 2018, judge 2019, CPU only.
- Baseline: `results/MF_global/dp6_G.pt`.
- Judge: `judge_ab.py "" <tag>`. It sits in a session scratchpad, `C:/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad/`; if that folder is gone, see the note at the end of this section.
- Judge logs: `data/kit/rebuild/judge_G<tag>.log`. The last line is the house-rule summary.
- `q_rules.py house|ms1|c2|b4 ...` applies each pre-set rule and prints a `PASS/FAIL ...` line. The queue copies that line into the log.
- **House rule:** at 8-10 d, >= 8/16 cells better with CI < 0; no lead x cell > 0.5 % worse with CI > 0; RH 12-18 km at 0-2 d <= +0.3 %.
- A seed-1 twin (`<tag>_s1`) runs for every PASS. **An idea is CONFIRMED only if the twin also PASSes.**

| queue line tag | idea (rule source) | if CONFIRMED (both seeds PASS) | if FAIL |
|---|---|---|---|
| `_st1a`, `_st1b` (MS1) | Stack of the conv trunk (B1) and the HRES-pretrained init (C1). Rule: `run_stack_MS1.sh` header (house + not worse than each single winner) | The stack becomes the Mode F recipe proposal. Write to `Questionstoasklater.md`: "Mode F retrain with conv 64 + HRES init (needs OK)". | Keep the single winners (`_b1a` conv, `_c1c` init). Log "stack adds nothing". |
| `_c2a` / `_c2b` (C2) | Drop the GEFS RH inputs >= 12 km (`--fc-drop RH:12000` / `RH:15000`), because GEFS q above 100 hPa is a copied level. Rule: `run_C2.sh` header (house + RH 12-18 better in >= 2/4 lead bands) | Proposal: `--fc-drop` in the Mode F recipe (opt-in until OK). | The next variant is the clim-ratio row rebuild. It is not coded; it is post-freeze work, so close it as a known limit. |
| `_b4a` / `_b4b` (B4) | RH as a bounded target (`--rh-bounded`, censored-Gaussian CRPS). Judged with `judge_abc.py`. Rule: `run_B4.sh` header | Proposal: `--rh-bounded` in the recipe (needs OK). | Close as a known limit: RH bounds handled by clipping draws (as now). |
| `I12b3` | Student-t vs Gaussian mixture CRPS (`data/kit/info/i12b3_mix_t_crps.log`). Rule in `i12b_mix_t_crps.py` header | T-MIX OK: Student-t mixture allowed for the scored mean and spread. | Student-t only for the 99 % envelope (sampling). |
| `_fd1` / `_fd2` (Q2, CON-24) | Explicit shear / lapse-rate inputs (`--fc-derived`). Rule: `run_bag_queue2.sh` header | Proposal: `--fc-derived` in the recipe (needs OK). | Close: the MLP already sees the whole profile. |

**How to log a queue result:**
1. Copy the verdict line and the judge log's last line into the 4 places (section 0). Cite the log path.
2. On a FAIL, write the closing reason or the next variant, and run the variant if it is in the table.
3. Every "proposal" is a **question for the user**, never a default flip.

If `judge_ab.py` is missing (the scratchpad was cleared), `dp6_gefs.py judge` gives the same 2019 bootstrap table. Run the house rule from its output by hand.

## 3b. Variant spool (`run_bag_spool.sh`, replaces queue 2) and checkups

- The spool starts after `queue done` and runs the lines of `data/kit/rebuild/spool/queue.txt` one at a time. Each line has the form `IDEA|tag|seed|flags|rule`, and finished lines go to `spool/done.txt`. The policy is in the script header:
  - PASS: a seed-1 twin is queued automatically.
  - FAIL with `q_rules.py potential` = POTENTIAL (>= 4/16 cells at 8-10 d better, <= 3 worse), or an idea with fewer than 2 spool arms: the next line of that idea in `spool/ladders.txt` is queued.
  - Anything else is closed. The cap is 10 arms per idea.
  - Ideas: FD = CON-24 (was queue 2); MS1, C2 and B4 are seeded only if queue 1 found no PASS for them.
- **To add a variant: append a line to `spool/queue.txt`** (an existing `dp6_gefs.py train` flag and a new tag). Never edit a running script. Create `spool/STOP` to stop the spool after its current item.
- Queue 2 was stopped while it was still waiting: its sourced helpers lacked the judge path `$J`, so all its judges would have failed. The spool logs `queue2 done (replaced ...)` so that queue 3 can go on.
- Checkups in the original session: one every 30 min (log new verdicts, append variants) and a 2 h backup (snapshot to `data/kit/rebuild/backup/<mmdd_HHMM>/`, Q3 K5/K7/report, handover update). Both live only inside that session. Without internet they do not fire, but the spool keeps adding ladder variants by itself.

## 4. Order of work for the next session

1. Section 1: is everything finished?
2. Q3 `REPORT.md`: fix any FAIL first, because these are pre-freeze kinks.
3. Log every Q1/Q2/Q3 result in the 4 places.
4. Update the handover §2 and §4.
5. Put the user-OK questions into `Questionstoasklater.md`.
6. Then continue the handover §4 order.
