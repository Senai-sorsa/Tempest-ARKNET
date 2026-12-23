# Plan D: doc fixes (audit 033-154) and Gemini flaw notes (2026-12-11)

Rules: `HANDOVER_RULES_AND_LOCKS.md`.

## D1. The user's paste, word for word

> auditor probably worked from a packaged copy. Findings still to fix there:
> - 033: "RV1 V3 shrinks only u 0-1 km". It shrinks the u/v mean at all heights.
> - 035: daily AO/AAO is T43, not T38.
> - 145: remove Köppen from the place statics. The code has none.
> - 148: don't list ONNX export (0kj) as done for GX22k; 0kj exported GX22h.
> - 151: SB11b..SB11r should be SB11b..SB11n.
> - 152: "about 60 inputs" should be 72 (bundle_v3) or 86 (rebuild).
> - 154: observed correlation -0.41 should be -0.42.

## D2. Where the packaged copy lives

- The packaged copy is the **gemini-research** branch. Its worktree is `C:/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad/gemwt_1210`.
  - It is at commit a84a587, the same as `origin/gemini-research`.
  - Leave its untracked `scripts/ap_*.sh` and `cpu_*.sh` alone.
  - The worktree is in the scratchpad, which can be wiped. If it is gone, recreate it with `git worktree add <scratchpad>/gemwt_1210 gemini-research`; that is not destructive.
- **Edits there stay uncommitted** until the user gives an OK. Then queue "commit doc fixes on gemini-research and push?" in `Questionstoasklater.md`.
- **Check the main repo too.** Several of these lines also exist in the main repo docs.
- **Fix only the summary or claim lines.** Do **not** rewrite historical §7 rows in MASTER_PLAN or REBUILD_LOCAL_EXPERIMENTS, apart from a factual number that is wrong (154). Mark each such edit with a short "(corrected 2026-12-1x, audit 154)".

## D3. Locations found (2026-12-11)

| Id | Packaged copy (gemwt_1210) | Main repo | Fix |
|---|---|---|---|
| 033 | `RESEARCH_BRIEF.md:63` "RV1 V3 (mean shrink of u 0-1 km)"; `TRIED.md:137` "Mean shrink of u 0-1 km (RV1 V3)"; `docs/FINAL_COMBINATION.md:12` "u 0-1 km half of the RV1 recalibration" | `docs/results/FINAL_COMBINATION.md` (same row; check it); grep `RV1 V3` in `README.md`, `docs/results/*.md` | Write "mean shrink of u and v at all heights (per-band k: u 0.40/0.66/0.72/0.84, v 0.40/0.40/0.68/0.52, row 0i2)". First confirm in the code: grep `v3` in `tempest/calibrate/` and `scripts/global/` (`SC.with_cm1c(..., v3=True)`). |
| 035 | `docs/WHY_THIS_STRUCTURE.md:68` "**Daily AO / AAO:** T38."; `RESEARCH_BRIEF.md:27` lists daily AO/AAO with no id (fine) | grep `AO / AAO` and `AO/AAO` in `docs/` | → "T43" (MASTER_PLAN T43 row = daily tropospheric circulation inputs; `ALL_EXPERIMENTS.md:419` "T43a, daily AO / AAO input"). T38 is the sub-monthly vortex. |
| 145 | `RESEARCH_BRIEF.md:22` "place statics (orography, land fraction, Köppen class, and so on)"; `docs/WHY_THIS_STRUCTURE.md:62` "Orography, land fraction, Köppen class." (`GEMINI.md:22` is already right) | grep `Köppen class` in `docs/results`, `README.md` (`docs/plans/GLOBAL_PLAN.md:60` is an old plan: add "(not built; statics.py has no Köppen)" rather than delete) | Remove Köppen from the statics lists. First confirm `tempest/geo/statics.py` has no Köppen. Köppen is only a holdout-fold label (G4) and `tempest/geo/koppen.py`. |
| 148 | `docs/FINAL_COMBINATION.md:14` "0kj \| works for GX22h; same code path for GX22k" | `docs/results/FINAL_COMBINATION.md` same row | → "0kj exported GX22h only; GX22k not exported yet (same code path, untested)". If an ONNX export of GX22k is wanted, that is a new test with its own row (opt-in, `--last-year 2021`). |
| 151 | `docs/WHY_THIS_STRUCTURE.md:98` "The ladder took 14 rungs (SB11b to SB11r)"; `TRIED.md:103` already says SB11n | grep `SB11b to SB11r` in `docs/` | → "SB11b to SB11n". Re-count the rungs (b..n = 13), and say which rung number is right. Note: SB11r is a real later arm (RH anchor mix, 12-06). Only the ladder **range** is wrong. |
| 152 | `RESEARCH_BRIEF.md:21` "**Inputs** (about 60)" | grep `about 60` and `60 inputs` in `README.md`, `docs/` | → "72 cond inputs (shipped bundle_v3) or 86 (rebuild / GX22k: 72 + 14 extra)". First confirm both counts from code: `bundle_v3` cond_names length and `rebuild_bench` cmd_model. |
| 154 | Obs value "-0.41" for T member corr 1-5/12-18 km: `docs/MASTER_PLAN.md` rows 0je and 0kk; `docs/REBUILD_LOCAL_EXPERIMENTS.md:10657` | same rows in `docs/plans/MASTER_PLAN.md`, `docs/results/REBUILD_LOCAL_EXPERIMENTS.md` (grep `obs -0.41` and `\| -0.41 \|`) | **Verify first** from the diag logs (`data/kit/rebuild/gx22k_tfade3_s200_diag.log`, `gx22h_ssruv_*_diag.log`, `exp_GX22c*.log`). The obs line had no "obs" label in a quick grep, so read the log. If the truth corr rounds to -0.42, fix it with a "(corrected, audit 154)" tag. If the log says -0.41, leave it and note it in `Questionstoasklater.md`. Other -0.41 values (FC5a RH, tele x1, S2 table) are different quantities: do not touch them. |

**Done check:** after the fixes, re-grep each phrase in both copies. Then log one §7 row: "doc fixes audit 033-154".

## D4. Gemini flaw notes: reading list and how to use it (triage DONE 0mm: all 140 audit findings closed, table in docs/reviews/triage/AUDIT_COMPREHENSIVE_TRIAGE_2026-12-11.md)

Packaged copy (gemini-research branch, `gemwt_1210`):

- `GEMINI.md`: reviewer notes 1-41. Notes 35-41 were added at a84a587. Note 36: `StackAtmosphere` away from a balloon station returns the raw generator.
- `docs/WEAKNESSES.md`, `ROADMAP.md`, `TRIED.md`, `RESEARCH_BRIEF.md`, `docs/WHY_THIS_STRUCTURE.md`.

Main repo:

- `docs/plans/GEMINI_AUDIT_4ROUND_REVIEW.md` (2026-12-06; tests in `tests/test_audit4_2026_12_06.py`; row 0ah).
- `docs/plans/GEMINI_HANDOVER_REVIEW.md`.
- `docs/plans/GEMINI_BLUEPRINT_REVIEW.md`: Fixed / Confirmed statuses.
- `docs/GEMINI_BUGS_2026-11-09.md`.
- `docs/reviews/triage/GEMINI_*_TRIAGE.md`.
- `docs/plans/MODEF_IDEAS_2026-12-11.md` (untracked) and `docs/plans/INNOVATIVE_IDEAS.md`.
- `docs/results/WEAKNESSES.md` (358 lines, edited 12-11).
- User Downloads, as input only. Read them; never copy them into the repo verbatim:
  - `tempest_arknet_comprehensive_audit.md` and `tempest_arknet_audit_findings.json`: the AUD-### source. AUD-060, 105 and 112 are done (Plan A).
  - `tempest_arknet_modef_innovations_report.md`;
  - `final_problems.md`, `final_features.md`;
  - `gemini_audit_ignore_list.md`: findings the user already rejected. **Respect it.**
  - `tempest_arknet_4round_deep_audit_report.md`, `tempest_arknet_deep_audit_v2.md`, `tempest_arknet_forensic_audit.md`;
  - `tempest_arknet_earth_gram_parity_gaps.md`.

### Triage procedure
1. Make a table of every finding in `tempest_arknet_audit_findings.json` with its status: done / fixed earlier / ignore-listed / doc-only / open-code / open-experiment.
   - Write the table to a new file, `docs/reviews/triage/AUDIT_COMPREHENSIVE_TRIAGE_2026-12-1x.md`.
2. **Open code bugs:** fix the root cause with an opt-in or bit-for-bit change plus a test, one at a time, logged.
3. **Open experiment findings:** set a rule and run them (≤ 10 variants).
4. **Changes that alter defaults:** queue them in `Questionstoasklater.md`.
5. Never act on a finding that conflicts with a lock. Note it as blocked.
