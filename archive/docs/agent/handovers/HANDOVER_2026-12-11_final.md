# Handover 2026-12-11: structural fixes, coherence, finishing queue, doc fixes

This file is the starting point for the next session. Read these first, in order:

1. `docs/plans/HANDOVER_RULES_AND_LOCKS.md`: all user rules and locks, verbatim. **They override everything.**
2. This file.
3. The plan files:
   - A `docs/plans/HANDOVER_PLAN_A_structural.md`: AUD-105 / AUD-112 / AUD-060.
   - B `docs/plans/HANDOVER_PLAN_B_coherence.md`: time-coherence steps 1-4.
   - C `docs/plans/HANDOVER_PLAN_C_finishing.md`: the FINISHING_PLAN queue, the running BUFR extract, the pre-freeze order.
   - D `docs/plans/HANDOVER_PLAN_D_docfixes_gemini.md`: audit doc fixes 033-154, and the Gemini flaw notes with triage.
4. Background:
   - `docs/plans/FINISHING_PLAN.md`;
   - `docs/plans/MASTER_PLAN.md` §7;
   - `docs/results/REBUILD_LOCAL_EXPERIMENTS.md`;
   - `docs/results/FINAL_COMBINATION.md`;
   - `Questionstoasklater.md`;
   - `To-do-Concise.md`;
   - `MEMORY.md` (auto-memory).

## 1. Project state in one paragraph

Tempest-ARKNET is an AI atmosphere generator, 0-18 km, with a Mode F forecast head. It is being finished for a freeze (the "28.5 freeze") and compared with Earth-GRAM 2026 by ratios only.

- **Branch:** `earthgram-comparison`.
- **Last commit:** 24cd7c2. Everything since is uncommitted (a long list of modified files). **Do not commit without an OK.**
- **Recommended final stack:** GX22k seed 100 + RV1 V3 + CM1c. It is opt-in (`tempest.output.stack_atmosphere.StackAtmosphere()`, bundle `models/global/bundle_v3_gx22k/`). The default bundle_v3 path is bit-for-bit unchanged.
- **Mode:** consolidation. No new research lines; finish the user's listed items, the fixes and the tests.

## 2. What this session did (2026-12-11, late)

| Item | State | Files |
|---|---|---|
| AUD-112 obsop mixer guard | DONE + verified; **not logged yet** | `scripts/global/build_obsop_mix.py` |
| AUD-060 index forecast calendar | DONE + verified (byte-identical draws, new gap test); **not logged** | `tempest/ingest/index_forecast.py`, `tests/test_index_forecast.py` |
| AUD-105 tropopause next-level | code + test + v1/v2 comparison DONE; decision: subtropics move ~10 % by −2.4 km, so retrain per the user's step 6; **not logged** | `tempest/geo/tropo_clim.py`, `tempest/calibrate/tropo.py`, `tests/test_tropo_next_level.py`, `data/kit/rebuild/aud105_compare.py`, `data/kit/rebuild/aud105/compare.log` |
| Coherence step 1 (R8-S1 law opt-in) | code + test DONE; **score not run** | `tempest_weather/coherence.py`, `tempest_weather/api.py` (`OPTIONS["coherence_fine_law"]`), `tests/test_coherence_fine.py` |
| Coherence steps 2-4 | not started | Plan B |
| Doc fixes 033-154 | located (table in Plan D §D3); **not edited** | Plan D |
| Handover files | this file + 5 plan files | `docs/agent/handovers/`, `docs/plans/HANDOVER_*` |

**Backups of the pre-patch modules** are in the scratchpad (`C:\Users\Senai\AppData\Local\Temp\claude\s\414480365268\scratchpad\`):
- `index_forecast_before.py`, `coherence_before.py`, `api_before.py`;
- patch scripts `patch_mix.py`, `patch_idx.py`, `patch_coh.py`;
- check scripts `scan_mix.py`, `idx_ident.py`.

The scratchpad can be wiped. `git diff` on those files is the durable record.

## 2b. Autonomous session (2026-12-11, evening): what it did

| Id | Item | State |
|---|---|---|
| 0mb-0me | log AUD-112 / AUD-060 / AUD-105 / coherence step 1 code | DONE (logged) |
| 0mf | coherence step 1 score (`fr13_coh_wire.py`) | FAIL; variant 1 `fr13_coh_split.py` FAIL (0-1 km 0.145); variant 2 `fr13_coh_split2.py` (keep ensemble-mean residual, re-tie member anomalies only) PASS both seeds (max err 0.090-0.100) |
| 0mn | variant 2 ported as opt-in `OPTIONS["coherence_fine_retie"]` (`tempest_weather/coherence.py` `fine_retie`) | DONE: pkg == kit (0.0), tests pass; default flip in Questionstoasklater |
| MS1 (0mr) | Mode F stack B1 conv + C1 init | _st1a FAIL; **_st1b PASS**; twin _st1b_s1 CONFIRMED (vs _b1a 10/16, vs _c1c 12/16) -> retrain candidate, needs OK |
| C2 (0ms) | Mode F GEFS RH input drop (`--fc-drop`) | _c2a, _c2b, _c2c FAIL; `_c2d` last, else close as known limit |
| 0mg/0mt | AUD-105 retrain GX22tp2 s100/s200 | DONE: 0/0 wins vs gx22k_tfade3 on both seeds (K6) -> keep v1 gx22k_tfade3 |
| 0mh | doc fixes D3 | DONE |
| 0mi | coherence step 2 | CLOSED |
| 0ml | coherence step 4 vertical check | DONE, FAIL |
| 0mj | AUD-060 follow-up (indices gaps) | DONE |
| 0mk | 0m9 opt-in (`subgrid_t`) | DONE; flip queued for OK |
| 0mm | audit triage `docs/reviews/triage/AUDIT_COMPREHENSIVE_TRIAGE_2026-12-11.md` | DONE: 0 open code items; gemini worktree doc rows ported (uncommitted) |
| I12b (0mv) | Student-t mix CRPS | i12b3 stopped at its grid self-check (T5-12 0.24 % > 0.2 %); **I12b4** (k 3201, same rule) running `data/kit/info/i12b4_mix_t_crps.log` |
| B4 (0mu) | Mode F RH bounded target (`--rh-bounded`) | _b4a FAIL, _b4b FAIL with potential (4/16 RH cells), _b4c FAIL (bad 20); left `_b4d`, `_b4e` |
| X6 | SpaceX audit CON-04 winner's curse: `scripts/global/aud_spacex_dev.py X6` (gx22k_tfade3 vs s2_gx19b_i17c, DEV) | seed 0 PASS: 4/4 full-DEV wins replicate in 2022, 2023, even and odd stations; seed 100/200 twins running (`aud_sx_X6_gx22k_vs_i17c_s{100,200}.log`). X1-X3, X5, X7 in the same script are post-training diagnostics: parked (user: pre-freeze work only) |
| CON-24 (FD, 0mw) | Mode F shear / lapse inputs `--fc-derived` | `_fd1` FAIL (4/16, 3 bad); spool `_fd2`..`_fd4` |
| Q3 (0mq/0mt) | Pre-freeze kink checks `scripts/q3_kinks.py` K1-K7 | K2-K5 PASS; K1 FAIL was OMP_NUM_THREADS=8 only (golden tests thread-sensitive; default env 79 passed), K1 rerun PASS (643 passed, default thread env); K6 no win; K7 FAIL only on 3 explained lines (0mu REBUILD note); REPORT `data/kit/rebuild/q3/REPORT.md`; queues 1-3 DONE; spool |

## 3. Running background jobs

- **BUFR wind-only extract** (`gx21_raw_refit.py extract ... --per-tar 1500`, log `data/kit/rebuild/gx21_raw_extract2.log`).
  - It runs at about 2 h per tar, 10 tars. FR-3/4/5/6 and FR-8 S3 judges wait for it.
  - **Do not restart it, and do not start a second copy.** If it has died, record that and move on.
- A stray grep (harmless). Ignore it.
- **Bag-mode queues (2026-12-11 16:00, ~5 h unattended):** `data/kit/rebuild/run_bag_queue.sh` (waits MS1 done -> MS1 twins for a PASS -> C2a/C2b (+twin) -> B4a/B4b (+twin) -> I12b3 after GX22tp2) then `run_bag_queue2.sh` (CON-24 `_fd1`/`_fd2` +twin). Guards GPU < 70 C, free RAM >= 4 GB, 3 min cooldown, 8 threads. **Every verdict is in `data/kit/rebuild/queue_bag_2026-12-11.log`** (q_rules.py applies the header rules); thermal log `thermal_bag_2026-12-11.log`. Next session: read that log, then log each result in the 4 places (none of the queue results are logged yet). Queue 3 (`run_bag_queue3.sh`, Q3 kinks) runs beside them and ends with `data/kit/rebuild/q3/REPORT.md`. **Runbook for all three queues, with what to do on each PASS / FAIL: `data/kit/rebuild/q3/README_Q3.md`.** Queue 2 was replaced at 16:51 by `run_bag_spool.sh`: an auto variant ladder (`spool/ladders.txt`, twin on PASS, next variant on FAIL with potential, up to 10 per idea); add variants by appending to `spool/queue.txt`. Checkups: 30 min plus a 2 h backup (session-only crons).

## 4. Work order for the next session (parallel where possible)

**00:3x state (2026-12-12, newest):** final combination test in progress (plan docs/plans/FINAL_VARIANT_TEST_PLAN.md, table data/kit/rebuild/final_combo/REPORT.md). Logged: 0n0 F/G flight PASS, 0n1 I e2e flight PASS, 0n2 A/B profile (keep all; v 0-1 km 0.9 %), 0n3 D Mode F stack PASS, 0n4 H card pair FAIL (Ri<0.25 returns; the first H runs lacked --reorder-w and are adjust-only). Running: run_fc_H3.sh (H3a FAIL logged 0n5; H3b gauss <= 12 km CUT at 00:3x on user request, rerun later as fc_h3b_s0r via run_fc_H3.sh logic), run_mf_retrain_g85.sh (mfr_plain_s0 trained, mfr_conv64_s0 training, judges next), run_mf_stage2.sh (waits), I12b4r (decides F9, block E). BUFR extract CUT 00:3x on user request (resumable: rerun gx21_raw_refit.py extract, done months skipped; newest 201812). Paused 00:14-00:23 on user request, resumed by user. Backup 1212_0023. q3_kinks K5 PASS, K7 FAIL only on old known lines (I12b3 19:xx, K1 pytest 16:49). Next: judge H3b -> log H3a+H3b as 0n5 (twin seed 1 for a passing arm); mfr judges -> block C; I12b4r -> block E; then REPORT + FINAL_COMBINATION §5, full pytest, audit, investigation; freeze/commit need user OK.


**23:3x state (newest):** queues as below, but the retrain queue now runs as `run_mf_retrain_g85.sh` (copy with guard GPU < 85 C; the 80 C guard never cleared because the laptop GPU idles at 80-81 C and training is CPU-only). After a power-off relaunch `run_mf_retrain_g85.sh`, `run_final_combo.sh`, `run_mf_stage2.sh` (each skips finished steps).
- Done: 0n0 flight blocks F/G PASS (`fc_flight.py`: full 35/35 vs tables 7; keep sub-grid wind + T'; Dryden-hp20 + l_blend pbl kept on own evidence), 0n1 block I flight e2e PASS (`fc_e2e_flight.py`).
- fc_A s100 (profile, gx22k s100): 0h2 rule FAIL only on v 0-1 km (-0.9 %, the known 0kr cost); LOO keeps all layers. Same as 0kr. Wait for s200, then log.
- 0n2 blocks A/B logged (keep all). 0n3 block D PASS logged. 0n4 block H FAIL logged (queue line lacked --reorder-w; rerun fc_H2). 0n5 H3a FAIL logged. 0n6 I12b4r logged (F9 envelope only). 0n7 H3b FAIL logged. 0n8 H3c FAIL logged; block H CLOSED (no card pair). 0n9 mfr conv64 s0 FAIL logged (rung conv64i in the queue). 01:1x BUFR extract resumed (log `data/kit/rebuild/gx21_raw_extract4.log`, resumable, skips done months); running = mfr queue + extract (user: at most ~2 parallel). 0na info (fix_rh rows cost T 1-2 % below 5 km; block C watch item). 0nb info (stage-1 conv64 vs shipped: worse 39 cells, expected; stage 2 decides). 01:26 bag mode ENDED (user): full capacity + GPU. CPU stage-2 queue stopped before any step; GPU copy `data/kit/rebuild/run_mf_stage2_gpu.sh` running (tags mf2g_*; rows build + plain s0 now, recipe nets after stage 1 verdict). 01:3x GPU in use (CUDA torch works; the NVIDIA RTX 5070 is CUDA device 0, Task Manager 'GPU 1'): `run_mfr_twin_gpu.sh` (seed-1 twin plain_s1g -> conv64i_s1g + judge) and `run_mfr_s0g.sh` (GPU copy of conv64i s0, early verdict; the CPU queue's own conv64i_s0 stays the gate stage 2 reads). User: keep GPU/CPU in a safe range -> seed-2 run `run_mfr_s2_gpu.sh` and the BUFR extract stopped (both restartable); 2 GPU trainings max, GPU ~75 C. 0nc conv64i GPU twins FAIL (12-18 km only) logged; new opt-in train flags --col-weight/--rh-bounded/--swa; rung `data/kit/rebuild/run_mfr_cw_gpu.sh` (cw2 s0g, s1g; judge logs mfr_judge_conv64i_cw2_s*g_vs_plain_s*.log). 0nd cw2 FAIL logged (one 12-18 km 0-2 d cell per seed); rung cwT2rb `data/kit/rebuild/run_mfr_cwrb_gpu.sh` (s0g FAIL RH +0.32 %, s1g running). 0ne cwT2rb FAIL logged; rung cwT3rb `data/kit/rebuild/run_mfr_cwT3rb_gpu.sh` (T x3 + rh-bounded). 0nf CPU gate conv64i s0 FAIL logged (stage 2 trains no recipe net). cwT3rb s0g PASS; s1g running. If both PASS: new stage-2b GPU queue with the cwT3rb recipe. 0ng cwT3rb POTENTIAL logged; rungs 5/6 `bash data/kit/rebuild/run_mfr_rung_gpu.sh cwT3rbswa|cwT3rblr15 FLAGS` running. 0nh block C info: mf2g_plain_s0 passes the swap rule vs shipped (seed 1 twin next). 03:11 resumed on another account after the 02:3x stop (nothing was running): 0ni swa5 FAIL and 0nj lr1.5e-4 POTENTIAL logged; running `run_mf2g_plain_s1.sh` (0nh twin) and rungs `run_mfr_rung_gpu.sh cwT3rblr2` / `cwT3RH15rblr15` (verdicts as `mfr-<tag>` lines in queue_bag_2026-12-11.log). 0nk: plain-retrain twin FAIL, 0nh corrected (swap rule fails on both seeds; read the `net swap` line, not the stack RULE line). 0nl: rung cwT3rblr2 CONFIRMED; stage 2b `bash data/kit/rebuild/run_mf2r_rec.sh` (lines `mf2r ...`; swap verdict via swap_verdict.py) running. 0nm: block I pytest PASS (golden in default env). 0nn: rung 9 also CONFIRMED (fallback recipe). BUFR extract restarted 03:3x (`gx21_raw_extract5.log`). 0no: ship-form rec s0 gate FAIL, block C SWAP PASS; running `run_mf2r_var.sh rh15`, `run_mf2r_var2.sh scr` and `run_mf2r_var3.sh rec` (SEEDS=1); the last two wait for the rh15 s0 info judge (RAM: that judge needs ~18.5 GB). 0np: rh15 s0 gate FAIL 6/16, SWAP PASS; s1 twins rec + rh15 and scr s0 running. 0nq: scr from scratch gate FAIL, closed. rec s1 gate PASS 14/16; follow-ups run serially in `run_mf2r_chain5.sh` (never two p300 judges at once). 0nr: rec s1 gate PASS, swap FAIL by headline CI; rec 1/2 seeds on both rules. Block C decision waits for the rh15 s1 twin (chain5). 0ns: rh15 s1 gate PASS, swap FAIL; seed 0 nets all swap PASS, seed 1 all miss. 0nt: seed ensembles (`mf_seed_ens.py`, `run_mf_ens_chain6.sh`) running. 0nt: seed ensembles PASS; block C pick mf2r_rec_ens2 (needs an opt-in ensemble path + OK to ship). Next: clim-arm Q retrain + mix refit on 2021, block D LOO. 0nv block D LOO keep rep_sd/rep_bias; 0nw conv + ensemble bundle export (opt-in, tested). 0nu clim Q + mix refit PASS 16/16 (weights final_combo/mf2q_mix3_rec_b_w.npz). 0nx D5 mix bundle path (opt-in, tested). 0ny mix in full stack: v1/v2 FAIL, v3 (Q off at 0-2 d) PASS; lead-banded bundle weights (opt-in). 0nz rec-recipe clim arm: v3 stays. 0o0 seed agreement for v3 PASS. Next free id: **0o1**. paused 00:14 then resumed by user 00:2x. I12b4r (`data/kit/info/i12b4r_mix_t_crps.log`, process from the earlier session) still needs its own id.
- Then: H card pair, D Mode F shipped net, stage 2 C/D, write `data/kit/rebuild/final_combo/REPORT.md`, decide FINAL_COMBINATION §5, external audit + fixes, final investigation, freeze (OK needed).

**23:1x state:** three queues run, verdicts in `data/kit/rebuild/queue_bag_2026-12-11.log`.
- `run_mf_retrain.sh` (0my, `mfr ...` lines).
- `run_final_combo.sh` (0mz, phase 1 of the combination test, `fc ...` lines, logs in `data/kit/rebuild/final_combo/`).
- `run_mf_stage2.sh` (0mz, `mf2 ...` lines). It waits for "mfr queue done", then builds the ship-form net on new p300 fix_rh rows and the stack C/D logs `final_combo/fc_C_mf2_*.log`.
- Each queue skips the steps whose output exists, so after a power-off relaunch the same script. Never edit a running one.
- Next free id: **0n0**. I12b4r still needs its own id when it finishes.
- Phase 2 still to build: flight blocks F/G (fr6_ledger / fr10_tsub with the flight settings after the BUFR extract ends), then block I end-to-end.

**23:0x state:** spool STOPPED on purpose (0mx cuts; do NOT relaunch it). Running: `run_mf_retrain.sh` (0my, rows build then trains; verdicts in queue_bag_2026-12-11.log lines `mfr ...`), BUFR extract (`gx21_raw_extract3.log`), I12b4r (`data/kit/info/i12b4r_mix_t_crps.log`, log as 0mz). Next free id **0mz**. If the machine dies: rows build restarts from scratch with a new log name (rows file is written only at the end); the queue skips trained .pt files.

**USER 2026-12-11 22:3x, the order from now on: `docs/plans/FINAL_VARIANT_TEST_PLAN.md`.** (1) drain the spool; (2) cut the failed ideas (plan §2); (3) Mode F retrain, approved, MS1 recipe (plan §4); (4) 7-8 h combination test (plan §5, driver `data/kit/rebuild/run_final_combo.sh`, still to build); (5) decide the final model (FINAL_COMBINATION §5); (6) final external audit + fixes; (7) final investigation; (8) freeze (OK needed). BUFR extract restarted with the user's OK at 22:47 (`gx21_raw_extract3.log`, resumes at tar 7/10).

**RESUMED 22:41 (2026-12-11) after the real power-off (~22:3x):** new spool running (`_c2d`, `_b4d`, `_fd2r`, then seeded `_c2e`, `_b4e`); I12b4 rerun as `data/kit/info/i12b4r_mix_t_crps.log`; `_fd2` line moved to `spool/done.txt` without a verdict (cut off; rerun `_fd2r`). BUFR extract still dead, waiting for user OK. The block below was written at 20:08 as a warning and is now done.

**Shutdown 20:08 (2026-12-11): the laptop powered off; every background job died.** Snapshot: `data/kit/rebuild/backup/1211_2008_shutdown/`.
First check the queue log tail: if `_fd2`, I12b4 or later spool items have verdict lines, they finished before power-off and need no rerun (at 20:13 the laptop was still running them). Cut off mid-run (no verdict; rerun with a NEW tag suffix, never reuse the old tag/log):
- spool FD `_fd2` (`--fc-derived --epochs 25`, house) -> rerun as `_fd2r`.
- I12b4 (`python -u data/kit/info/i12b4_mix_t_crps.py C:/Users/Senai/AppData/Local/Temp/claude/s/414480365268/scratchpad`, CPU, rule in header) -> new log `i12b4r_mix_t_crps.log`. The scratchpad folder may be gone after reboot: then copy `dp10q_poolvb.py` back or close I12b as not runnable.
- BUFR wind-only extract (`gx21_raw_extract2.log`): killed by power loss; per rules do NOT restart blindly; record it and ask the user (Questionstoasklater).
Still queued in the spool when it died (`spool/queue.txt` minus `spool/done.txt`): FD `_fd2`, C2 `_c2d` (last C2 step, else close C2 as known limit), B4 `_b4d` (init dp6_G lr 1e-4), then ladder `_b4e`, `_fd3`, `_fd4`.
To resume: check machine state, then launch a NEW spool: `nohup bash data/kit/rebuild/run_bag_spool.sh >/dev/null 2>&1 &` after writing the unfinished lines above (with `r` tags) into `spool/queue.txt`; it logs to `queue_bag_2026-12-11.log` and follows `spool/ladders.txt`. Next free log id 0mx. User OK still needed: MS1 retrain recipe (0mr), default flips, commits, freeze.

**Now (19:15):** queues 1-3 done; only `run_bag_spool.sh` runs (FD `_fd1`, then C2 `_c2c`, B4 `_b4c`, variants per `spool/ladders.txt`, stops on `spool/STOP` or 2 h idle). Read `data/kit/rebuild/queue_bag_2026-12-11.log` tail, log new verdicts (next free id 0mx), act per README_Q3 §3/§3b. Waiting for user OK: MS1 retrain recipe (0mr), default flips, commits, freeze (Questionstoasklater.md).

Keep at most 2 heavy jobs and one Mode F eval at a time. Fill CPU gaps with the light items.

1. [DONE 0mb-0me] **Log the finished work** (light, first):
   - §7 rows, REBUILD sections and To-do lines for AUD-112, AUD-060, AUD-105 (measurement + decision) and coherence step 1 (code).
   - Suggested ids: 0mb-0me, after checking the last id in MASTER_PLAN §7.
2. [0mf FAIL -> variant 2 PASS, ported 0mn] **Coherence step 1 score** (CPU, Plan B): `fr13_coh_wire.py`, with the rule set before the run.
3. [0mg running] **AUD-105 retrain** (GPU, Plan A next steps 1-6):
   - write `tropo_clim_v2.npz` to a new path;
   - rebuild the `_tp2` tables (≤ 2021);
   - train `gx22k_tp2_s100` / `_s200`;
   - DEV bench against `gx22k_tfade3`.
   - Start it **in parallel** with item 2 once RAM ≥ 4 GB and GPU < 80 C.
4. [DONE 0mh] **Doc fixes D3** (light; between runs).
5. [CLOSED 0mi] **Coherence step 2** (Mode F lag table): read-only check first, then build, then score (one Mode F eval at a time).
6. [DONE 0ml FAIL] **Coherence step 4** (vertical check, bench, 2 seeds). After that, step 3 only if a gap remains.
7. [waiting on extract] **FR judges** when the BUFR extract ends (Plan C0).
8. [DONE 0mj] **AUD-060 follow-up:** gap handling in `tempest_weather/sources/indices.py`, with parity kept.
9. [DONE 0mk] **0m9 opt-in build** (T′ below 10 km in `tempest_arknet/subgrid.py`; the flip stays queued).
10. [DONE 0mm] **Audit triage table** (Plan D4), then fix the open items it finds.
11. **Keep experimenting** (MEMORY): after every couple of results, add the next test or variant from Plans A-D or from MODEF_IDEAS. Never stop at the last one.

## 5. Decisions already taken (do not re-ask)

- AUD-105: retrain on the opt-in route (step 6 applies). v1 stays the default until the bench decides and the user OKs a flip.
- AUD-112: hard limit 2021; `--allow-dev-years` allows ≤ 2023; 2024+ never.
- AUD-060: calendar reindex; drop only incomplete origins.
- Coherence: the fine law applies to u and v only. T and RH keep the instant re-draw unless a variant shows otherwise.
- Default flips, commits, the freeze and the Mode F retrain go to `Questionstoasklater.md` with a recommended default.

## 6. Logging format reminder

Every experiment is logged in four places:
- a §7 row in `docs/plans/MASTER_PLAN.md` (id | what | rule set before | result | files | status);
- a section in `docs/results/REBUILD_LOCAL_EXPERIMENTS.md` with the same id;
- one line in `To-do-Concise.md`;
- a FINISHING_PLAN mark if it is a FINISHING item.

Write the pass rule into the script header **before** the run. Always use new log tags; never overwrite.

## 7. Autonomous start prompt

The prompt to paste into a new session is in `docs/agent/handovers/AUTONOMOUS_PROMPT_2026-12-11.md`.
- 0ms C2: _c2a FAIL (RH +5.10 %), _c2b FAIL (1/16, RH +0.60 %); spool ladder _c2c-_c2e (HRES init) continues C2. Golden-hash tests must run with default thread env (not OMP_NUM_THREADS=8). `q3/K2_error.log` is stale (fixed), ignore.
