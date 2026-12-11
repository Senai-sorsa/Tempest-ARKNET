# Finishing plan: everything left before the freeze (2026-12-10)

Work goes straight down part 1, one item after another, with no waiting for a wakeup in between. Each item gets a pass rule set before it runs, a MASTER_PLAN §7 row, a REBUILD_LOCAL_EXPERIMENTS section and a To-do line. The crons are only a backup that restarts the work if it has stopped. The locks in the handover still hold: DEV 2022-23 only, fitting on ≤ 2021, no 2024-26 scoring, no holdout stations, and no downloads, commits or freeze without your OK.

Status keys: `[ ]` open, `[~]` running, `[x]` done (with its row id).

## 1. Local work, in order (no OK needed)

| # | Item | What / pass rule (set before) | Status |
|---|---|---|---|
| 1 | Stale markers (G3/G5) | Closed 0fb, 0ey, 0k7 (-> 0k8), todo 0i9 (-> D2), 0j8 (-> 0ja); SP1b stays open as item 5 | [x] |
| 2 | Regression sweep | Full pytest on tempest_arknet + tempest_weather + tests. PASS = the same pass/fail set as before the session's opt-in edits (no new failures) | [x] 0ks: 653 passed, 4 skipped, 0 failed |
| 3 | C2 best combination, sonde side | Final stack GX22k (seeds 100 + 200) + RV1 V3 + CM1c, leave-one-out of each layer, DEV 2022-23, tw on. A layer stays if removing it costs ≥ 0.2 pt in some cell on both seeds | [x] 0kr: every layer kept on both seeds |
| 4 | C1 Mode F / global smoke with GX22k | Run the global builder / Mode F on GX22k for a small val-2021 slice (never --confirm-test, never TEMPEST_FINAL_GLOBAL). PASS = it runs, outputs are finite, and shapes and keys match the S2 run | [x] 0kt: FAIL as a ship path (bench path fine). See 4b |
| 4b | Ship integration for the rebuild stack (D1b: decided build, 2026-12-10) | Opt-in wiring in GlobalAtmosphere: build the 14 extra cond inputs (as rebuild_bench cmd_model does), run the V3 + CM1c post-steps, new bundle dir; default bundle_v3 path stays bit-for-bit. PASS = new path matches the bench output to float tolerance on 20 DEV cases, and the default path is unchanged | [x] 0ky: PASS (max diff 0 on 20 DEV cases; default bit-identical; pytest 653/4) |
| 5 | C3 speed vs Earth-GRAM (SP1b) | One timed CPU run on a quiet machine. Report the speed ratio only | [x] 0ku: PASS 7.2x per profile (path); 0kz: Mode F compute 0.009 ms/profile (GRAM forecast-mode race waits on E7) |
| 6 | E9 closed-loop site-elevation rerun | Rerun the 704-case run that stopped at 200 (RAM is now about 20 GB). PASS = it finishes, and the result is logged next to the 200-case result | [x] decided: not run. All 704 cases are 2024-25 (locked scoring years); moved to the post-freeze final test |
| 7 | Features follow-up | README / CLI notes for every opt-in step held for the freeze (GX22k, V3, CM1c, BR10e T, GX1 r8-14, s150, rep_sd, ONNX --last-year). Docs only | [x] merged into FINAL_COMBINATION.md (the 'how to switch on' column) |
| 8 | Final combination sheet | docs/results/FINAL_COMBINATION.md: the recommended configuration, the evidence row per layer, the known costs (seed-0 T tails, A5 lean, v 0-1 km, A4 seam), and the user decisions that change it | [x] draft written |
| 9 | Freeze checklist (draft only) | What the freeze would contain (models, configs, hashes, tests); nothing is executed | [x] docs/plans/FREEZE_CHECKLIST_DRAFT.md (hash table, checks; nothing executed) |
| 10 | Default-path bit-for-bit vs last commit | Regional API at 79c8b29 vs the working tree, fixed seeds (c4_default_bitcheck.py) | [x] 0kw: PASS; additions only (30 km top, w_sd) |
| 11 | Pre-commit secret scan | Email / name / NetID / cookie patterns over every file a commit would add (names only printed) | [x] 0kx: clean; one untracked note must stay out of G1 |

## 2. Needs your OK or decision (in Questionstoasklater.md)

- **D1** Generator swap to GX22k (seed 100 or 200). It is now proposed, and all C1 bench checks pass. **D1b** (0kt): shipping it needs opt-in runtime wiring and a new bundle (item 4b).
- **D2** v 0-1 km stack rule (A1). **D5** Mode F 3-member mix. **D6** REV reading for the Mode F stack. **D9** the real-time forecast source.
- **C4** Station-holdout split inside ≤ 2021 (BR6 / BR7 / FIN-3): locked ("no holdout stations") until you OK it.
- **C6** Regenerate the golden test file. **C7** the s6 balloon check (locked script). **B4** rh_spread in the shipped path.
- **E** Downloads: vortex driver (A7), MJO replacement (E5), QBO source (E6), raw IGRA (C8, done 0l0), wgrib2 install (E7), ERA5 pilot re-pull (E1). Lidar 2024-26 file hygiene (E2).
- **G1 / G2** Commit everything since 79c8b29; check the deleted tempest_g_bundle.tar.sha256 first.
- **D12** Freeze, then the final test and the final Earth-GRAM 2026 comparison (F2), in that order.

## 3. After the freeze (not part of finishing)

- F1 Tempest V3 (18-80 km). F3 the REBUILD_PLAN gap list against GRAM 2026.

## Known limits that stay documented (no fix planned)

A4 (wind seam coupling), A5 (12-18 km speed-tail lean, seed 0), A6 (wind tie with GRAM at 1-12 km), A7 (ozone-hole springs), A8 (Durban), B1 (v slightly over-confident), B2 (seed noise ~0.4 % on tail cells), seed 0 of GX22k (low-level T tails).
