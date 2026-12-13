# Plan C: finishing and realism queue (2026-12-11)

The master list stays `docs/plans/FINISHING_PLAN.md`. This file is only the open-item index, in work order, with pointers. Rules: `HANDOVER_RULES_AND_LOCKS.md`.

## C0. Running job (do not restart, do not start a second copy)

- **The raw BUFR wind-only extract is running.** Command:
  ```
  .venv/Scripts/python.exe -E -P data/kit/rebuild/gx21_raw_refit.py extract data/raw/dl_bufr_seasonal_1719/*.tar.gz --per-tar 1500
  ```
  - Log: `data/kit/rebuild/gx21_raw_extract2.log`.
  - ECCODES decode errors in the log are normal.
  - It takes about 2 h per tar. On 2026-12-11, 3 of 10 tars were done before the restart.
- **Check progress:** look at the extract output dir and the log tail. If the process is gone and the log has no finish line, treat it as killed. Write that in `Questionstoasklater.md`; **do not restart it** (user rule).
- **Judges that wait for all 10 tars** (final fit 2017-18, judge 2019; all rules already set in FINISHING_PLAN §2d):
  - **FR-3:** final `--brk` broken-spectrum fit, giving the final `PARAMS_RAW`.
  - **FR-4:** `fr4_cond_amp.py`. Needs the final FR-3 fit and the T extract (`gx21_raw_t_extract.log`; `data/kit/rebuild/gx21_raw_t/*.npz`, 10 files 2017-19).
  - **FR-5:** `fr5_rotary.py`. The early run fails by one cell, SH 2-10 km corr.
  - **FR-6:** `fr6_ledger.py`, pre-registered V7, lam_c 20 m, s3 0.3.
  - **FR-8 S3:** pre-registered arms s 0.6/0.6/0.3 vs 0.4/0.45/0.1.
- **Order once it finishes:** FR-3 final fit, then FR-4, FR-5 and FR-6 (CPU, in parallel, at most 2 heavy jobs), then FR-8 S3.

## C1. Open FR items you can do now

- **FR-0 BUFR reference row.** The numbers exist in `fr6_ledger` / `fr10_tsub lineT`. Add the row to the card output (new log tag). Cheap.
- **FR-10:** done or decided, apart from the queue items below.
- **FR-13 R9-S2/S3:** not built. Low priority after Plan B.
- **FR-15 R1-S6:** last resort only. Start it only if FR-3 to FR-6 all fail.

## C2. Queued decisions (already in Questionstoasklater.md; do not flip them yourself)

- **0m8:** default flip for the realism convective adjustment (a1 + cap 9 K/km, 1-12 km).
- **0m9:** opt-in R1-S5 shear-sheet T′ below 10 km in `tempest_arknet/subgrid.py`. This can be **built** opt-in now (default off, bit-for-bit, test). Only the default flip needs the OK.
- **D12:** freeze, then the final test, then F2. User: not yet.
- **G1/G2:** commit.
- **C4:** holdout split. Locked.

## C3. Pre-freeze order (MEMORY: pre-freeze-order; FINISHING_PLAN §2b)

1. Mode F fixes and retrain. The candidate list is in §2b.1:
   - MF-src retrain on GEFS to 384 h;
   - GEFS-input training;
   - fold in the D5 mix and clim prior;
   - rep_sd and lead-gate re-check;
   - engression.
   - The 2026-12-11 memory note "run all idea variants (≤ 10 each) without approval" covers the MODEF_IDEAS list (`docs/plans/MODEF_IDEAS_2026-12-11.md`).
   - **The retrain itself should still be noted in Questionstoasklater before it runs** (§2b says "only after your approval"). If that approval is not on record, build and test the scripts, and run the smaller idea variants only.
2. Default-settings decision table: `FINAL_COMBINATION.md` §5. It waits on the user.
3. Freeze (`FREEZE_CHECKLIST_DRAFT.md`). Never run it without an explicit OK.

## C4. Killed jobs that are not restarted (system rule)

- I5 scoring, I12b and I20 were killed for low RAM. I20 has since been rerun as 0lm.
- **I12b** (Student-t mix CRPS) is still open. It may be **re-planned** as a new run with a new tag; that is not a restart of the killed process. It runs on light RAM. Decide this yourself under the reruns rule.

## C5. Other references

- `docs/plans/MASTER_PLAN.md` §7: the experiment log. The last ids are about 0m2-0ma.
- `docs/results/REBUILD_LOCAL_EXPERIMENTS.md`: sections up to 0ma.
- `docs/results/FINAL_COMBINATION.md`: the final stack (GX22k s100 + RV1 V3 + CM1c, opt-in `StackAtmosphere()`).
- `docs/plans/FREEZE_CHECKLIST_DRAFT.md`.
- `docs/plans/INNOVATIVE_IDEAS.md`.
- `docs/plans/MODEF_IDEAS_2026-12-11.md` (untracked).
- `Fixing-realism.md`: the realism source file (untracked).
- Earlier handovers: `docs/agent/handovers/HANDOVER_2026-12-07_BR10e.md`, `docs/agent/HANDOVER.md`, `START_PROMPT.md`, `ASK_LATER.md`.
