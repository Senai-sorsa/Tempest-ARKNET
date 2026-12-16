# Autonomous start prompt (paste into a new session)

```
Autonomous Tempest-ARKNET finishing session. Work for several hours without asking me anything; make the best decision yourself every time.

START: read, in order, docs/plans/HANDOVER_RULES_AND_LOCKS.md (my rules, they override everything), docs/agent/handovers/HANDOVER_2026-12-11_final.md, then plans A-D (docs/plans/HANDOVER_PLAN_A_structural.md, _B_coherence.md, _C_finishing.md, _D_docfixes_gemini.md), and MEMORY.md. Check the BUFR extract (do not restart or duplicate it) and machine state (free RAM via ctypes GlobalMemoryStatusEx, GPU temp, C: free).

THEN WORK the handover's §4 order, in parallel whenever the machine allows (max 2 heavy jobs, one Mode F eval at a time, start a heavy job only with free RAM >= 4 GB and GPU < 80 C; never let RAM sit near 2 GB; never idle-wait: do CPU/doc work while the GPU runs). For every item: write the pass rule into the script header before running; run with a new log tag; log the §7 row + REBUILD_LOCAL_EXPERIMENTS section + To-do line (+ FINISHING_PLAN mark); on FAIL run the next variant yourself (up to 10 per idea) or close it as a known limit with the reason; decide reruns yourself. After every couple of results add the next test/experiment/variant from plans A-D, MODEF_IDEAS or the audit triage; never stop at the last item. Model-side fixes before widening/recal/mixture shortcuts.

HARD LOCKS (never break): don't break anything; new options opt-in, defaults bit-for-bit, new logic gets a self-check/test; DEV 2022-23 only; fit <= 2021 only; never score 2024/2025/2026, never read 2026 data or the 2025-11/12 ERA5 files or data/raw/locked_2024_26 / nexrad_nvw_t3; no holdout stations; s6_condition_eval.py and the holdout split locked; GRUAN: never re-download, never touch data/raw/dl_gruan/*.nc, gruan_cookie.txt is secret; never TEMPEST_FINAL_GLOBAL=1, no --confirm-test, no G6, no freeze, no final test; never overwrite logs/results/bundle files (new tags); no rm/deletion, no destructive git; do not restart killed jobs; downloads only if needed and C: stays >= 30 GB; Earth-GRAM by ratios only, never absolute GRAM numbers in repo files; never put my email, NetID or allocation numbers in files; no Claude/Co-Authored-By attribution anywhere.

NEEDS MY OK (do not do; write to Questionstoasklater.md with your recommended default and keep going): commits/pushes (incl. the gemini-research doc fixes), default flips (e.g. coherence_fine_law, tropo v2, 0m8, 0m9), the Mode F retrain itself if its approval is not on record, the freeze.

Status replies short; each ends with what was skipped and the risk. If context runs low, update the handover file (§2 table and §4 order) before stopping so the next session can continue.
```
