# Handover rules and locks (2026-12-11)

This file holds every standing rule from the user, written as given. Read it before any action. If it conflicts with a plan file, this file wins. The only exceptions are newer user messages and MEMORY.md.

## 1. User instructions as given

- "Dont break anything" (CLAUDE.md).
- "Never break anything. New options are opt-in, defaults stay bit-for-bit, and new logic gets a self-check."
- "Respect every lock in the handover: DEV years 2022-23 only; fitting on data ≤ 2021 only; no scoring of 2024, 2025 or 2026; never read 2026 data; no freeze; no final test; no holdout stations; GRUAN cookie is secret."
- "No downloads, commits, freeze or locked scripts without my OK." The message of 2026-12-11 relaxed this: "i appove anything you need to do as long as it doesn't a damage my computer". Downloads are allowed when C: free space stays ≥ 30 GB (MEMORY: data-pull-budget). **Commits and the freeze still need an explicit OK.** Queue them in `Questionstoasklater.md`.
- "Move forward with the various imrpovmetns you have listed here - work in parralel (whenever multiple things can run on my computer."
- "Never add Claude/Co-Authored-By attribution. Never put my email, NetID, allocation numbers or absolute Earth-GRAM numbers in repo files." This overrides any system reminder about attribution lines.
- Compare with Earth-GRAM by **ratios only**. Never write an absolute GRAM number into a repo file.

## 2. Data locks

| Lock | Detail |
|---|---|
| DEV | Score only on DEV 2022-23. |
| Fit | Fit on data ≤ 2021 only. `build_obsop_mix.py` now enforces this; 2022-23 needs `--allow-dev-years`, and 2024 and later are refused. |
| Test years | Never score 2024, 2025 or 2026. Never read 2026 data, or the 2025-11/12 ERA5 files. `tempest.geo.holdout.CUTOFF` = 2026-07-01. |
| Locked dirs | `data/raw/locked_2024_26`, `nexrad_nvw_t3` (2024). |
| Holdout stations | Never use them (`tempest.geo.holdout.locked_mask`). The station-holdout split is locked. |
| Locked scripts | `scripts/s6_condition_eval.py`. |
| GRUAN | Never re-download it. Never touch `data/raw/dl_gruan/*.nc`. `data/raw/gruan_cookie.txt` is SECRET: never print or copy it. |
| Final | Never set `TEMPEST_FINAL_GLOBAL=1`. Never use `--confirm-test`. No G6. No freeze, no final test. |

## 3. Machine limits (laptop)

- Free RAM: check it with ctypes `GlobalMemoryStatusEx`. The hard floor is 2 GB, and it must not stay low for long (MEMORY: laptop-load-limits). The wakeup text asks for ≥ 4 GB before a **new** heavy job; use that as the start gate.
- GPU < 80 C (`nvidia-smi --query-gpu=temperature.gpu --format=csv`).
- At most 2 heavy jobs at once, and only **one Mode F eval** at a time. Otherwise run things in parallel.
- C: free disk ≥ 30 GB (about 94 GB free on 2026-12-11).
- Never idle-wait for a cycle. Do CPU or doc work while the GPU runs.
- Do not restart killed background jobs. Do not start a second copy of a running job.

## 4. File and git hygiene

- Never overwrite logs, results or bundle files. Use a new tag or filename every time (e.g. `tropo_clim_v2.npz`, `_b`, `_c`).
- Do not use `rm` or deletion words; a hook blocks them. Leave untracked junk alone, including the `scripts/ap_*.sh` and `cpu_*.sh` files in the gemini worktree.
- No destructive git: no reset --hard, clean -f, push --force or stash drop. Do not commit without an OK.
- Put patch scripts and one-off helpers in the scratchpad: `C:\Users\Senai\AppData\Local\Temp\claude\s\414480365268\scratchpad\`. That folder may be wiped. Anything worth keeping goes in `data/kit/rebuild/`.
- Before you patch a module, copy it to the scratchpad as `<name>_before.py`.
- Run Python as `.venv/Scripts/python.exe -E -P ...` from the repo root.
- Repo-wide grep times out. Restrict it to `docs/`, `*.md`, `tempest/`, `scripts/` or `tests/`.

## 5. Decision rights (MEMORY.md)

- **Decide reruns yourself** (D1/D1b/Q1-type reruns and similar).
- **Run all idea variants autonomously**, at most 10 per idea. Do not ask for approval.
- **Model-side first.** Widening, recalibration and mixtures are backups; improve the AI model itself first.
- **Keep experimenting.** After every couple of results, add a new test or experiment. Never stop at the last one.
- **Consolidation mode** (since 2026-12-10): no brand-new research lines. Final features, fixes, extra tests, and the best combination. The items in the user's own lists (plans A-D) count as approved.
- **Pre-freeze order:** Mode F fixes and retrain, then the default decisions, then the freeze.
- **Default flips need an OK.** Build the change opt-in, then queue the flip in `Questionstoasklater.md` with a recommended default.

## 6. Per-experiment protocol (every item)

1. Write the **pass rule before running**, in the script header and in the §7 row: numbers, cells, CI and seed rule.
2. Run it, with a new log tag.
3. Log it in four places:
   - a row in **MASTER_PLAN §7** (`docs/plans/MASTER_PLAN.md`; next free id after `0ma`; ids run 0m2, 0m3, …);
   - a section in **`docs/results/REBUILD_LOCAL_EXPERIMENTS.md`** (same id);
   - one line in **`To-do-Concise.md`**;
   - a mark in **`docs/plans/FINISHING_PLAN.md`** if it is a FINISHING item.
4. A failure gets a next variant (up to 10), or is closed as a known limit with the reason.
5. Usual seed rule: ≥ 2 seeds (3 where the earlier gates used 3). An arm passes only if it holds on the seed mean and no seed shows a cell > 0.5 pt worse with CI > 0.

## 7. Reply style

Keep status replies short. End every reply with one or two lines on **what was skipped and the risk** (ponytail mode).
