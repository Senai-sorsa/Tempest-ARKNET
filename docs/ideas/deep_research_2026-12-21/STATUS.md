# Deep research session: status

Window: 2026-12-21 15:03 to 2026-12-22 03:03 local. Conceptual analysis first; only minutes-long tests.
Updated at each 20-minute checkup. A report counts as done only when its file exists and has been read.

## Running (wave 1, started 15:03)

bugs_training, forensics_what_worked, error_anatomy,
lit_scoring_generative, lit_noise_design, lit_architecture, lit_physics_structure, features_derived,
lit_transfer_multifidelity, lit_calibration_post, lit_training_grace, cross_domain, ceiling_analysis

## Running (wave 2, started 15:07)

theory_year_uncertainty, symmetry_frames, theory_tradeoffs, vertical_generator, frontier_scan

## Reports read

- bugs_post_scoring (15:12). Checked by the main session against the code: G2 (a third seed would reuse the second config),
  G3 (a missing init file is skipped), G4 (code archive has no stored hash). Not independently re-measured: P1 (18.6 % own-station
  templates; wind gain loses significance with the station left out), P2 (u and v get different templates), P3, P4.
  Grace items need the user (s1.86).
- gate_statistics (15:14). Checked by the main session in the score logs: crps T 12-18 loss of lr4nf vs stkC is +0.9 / +1.0 / +1.0 %
  on seeds 100 / 200 / 300 (lapse-mapped files) and +0.8 % on the 3-seed pool; lr4nf4k does not win it back (+0.1 / 0.0 / -0.3 % vs lr4nf).
  Each CI just touches 0, so every row reads tie. The altitude hybrid hybN (GX23 above 14 km) recovers -0.9 % but costs vario u +0.5 %
  and a second model. Not checked: SimSchaake leaves T alone, so the shipped recipe should still carry it (inferred).
  Per-seed veto raises false FAILs with more seeds (simulated by the agent, 8 / 15 / 22 %). Gate change is the user's decision.
  Reopen candidate: lr4nfz125.
- bugs_data_features: stopped by the user (15:16) before it wrote a report. Do not restart. Data and feature code is only partly checked.

## Agent budget (user, 2026-12-21 15:10; replaces the "6-12 agents" target in the checkup prompt)

The 21 running agents may finish. Start a new one only when it has a specific job that the main session cannot
do well itself. Group checks (one agent per set of related claims, not one per claim).
Target once these finish: 3 to 5 agents at a time (user, same day).

## Next waves

1. As reports land: independent check of each claimed bug and of each top idea (try to refute it).
2. Exact pre-Grace specifications for the ideas that survive.
3. Fill gaps the reports expose.
4. Synthesis: ranked ideas, bug list, directions, plan rows, issues and ideas lists.

## Log

- 15:07: 21 agents running. All of wave 1 told to favour conceptual work.

### Early wrap-up (user request: session tokens nearly out)
- All 18 running agents told to stop testing and save their report from what they have. No new agents or waves. 20-minute checkup job cancelled.
- theory_year_uncertainty: finished. Top idea: 50/50 quantile blend with the frozen base above 11 km (post step, no training). Agent measured it on rotation a only (12-18 km CRPS T -0.91 %, u -0.42, v -0.38). Not reproduced independently, rotations b and c unchecked, gate not run.
- Left to do: read the short reports, write the synthesis, update issues.jsonl, ideas.jsonl and the plan, commit by name after the secret scan. No push.

## Final state of the agent wave (15:25; replaces the notes above where they differ)

All 19 reports are in (bugs_data_features was resumed by the user and finished). No agent runs. The main session works alone.

Checked by the main session on DEV 2022-23, seed orders a / b / c, CIs over stations, 2019-21 used for fitting (not the gate):
- 50/50 quantile blend with the frozen base above 11 km: CRPS T 12-18 km -0.99 / -0.99 / -0.88 % (all CIs below 0),
  v -0.41 / -0.37 / -0.32 % (all below 0), u -0.33 / -0.27 / -0.26 % (CI below 0 on a only). No cell clearly worse.
- Temperature see-saw: truth has correlation -0.47 between the 5-10 km and 12.5-17 km T errors; members have -0.02 to -0.07.
- Re-ordering T members with a band map (marginals unchanged; fitted on other years and other stations): members reach -0.41 / -0.42 / -0.42,
  p18/p1 CRPS -6.2 / -6.4 / -6.1 % (all CIs below 0), p18 error/spread 0.71-0.73 -> 0.96. Other cells unchanged. Stacks with the blend.
  Script and logs: `scripts_main/`.
- Band-map re-ordering of u and v, alone or joint with T: no gain (a and b). Closed as dr.09.
- `.resume` check in `train.py:1340` ignores learning rate, init, loss weights and anchor settings: confirmed in code.

Synthesis written: `docs/results/LOG_ANALYSIS_2026-12-21.md`; issues, ideas and plan rows dr.01-dr.09 filled.

- Wind mean over the 8k and 16k bases (six nets), on the full stack: confirmed on a / b / c, no cell worse, stacks with the other two (dr.10).
- T re-ordering by zone: gain at 0-50 deg only; all seasons.

Next checks for the main session (CPU, minutes): joint u/v SimSchaake template; does the T re-ordering add unstable layers (lapse map order).

- T re-ordering adds unstable layers; convective adjustment as last step removes all of them, scores unchanged on a / b (dr.11; earlier rows 0m8, 0sj).
- Gate tail cells favour too narrow ensembles (threshold from the scored truth): dr.12, LOG_ANALYSIS 2c. Spread per height / zone after the blend: closed (dr.13).
- Mean ridge (dr.15) and local t scale (dr.16): closed. Report density: real in the pool, but members already too rough, parked (dr.17). Conditional departure planned (dr.14). LOG_ANALYSIS 2d.

## Continued 2026-12-21 20:55 (new session, subagents allowed again)
- Five agents started 20:56: `verify_post_stack` (tries to break dr.01/02/10/11/12), `splice_resolution` (one spec for dr.04/05/08), `verify_bugs`, `open_checks`, `breakthrough_lit`. Reports land under those names.
- To settle: how much of dr.10 is member-mean sampling credit; whether the wind gain comes from the 16k base or from having two bases; cause of the T 14-18 km under-spread.
- New rows start at dr.18. 21:13: all five running, no report yet.
- User redirect 21:16: check the plan's issues, first the 18 km top's effect above 18 km, and work on the unsolved ones.
- Upper air (main session, `scripts_main/upper_top_attribution`, `upper_trend_qbo`): the 18 km cost is mostly day-to-day weather (dr.18, iss.15);
  s1.115 not fired; s1.118 closed; trend / QBO-lag correction closed (dr.19). Still open: joins, 36-80 km with the current top.
- `verify_post_stack` finished: T re-ordering holds (0-50 deg), blend holds for T and v, u weak; dr.10 weakened (clean u -0.30 to -0.42 %,
  v not significant); dr.11 holds above 1 km only; dr.12 holds (11 of 26 tail-only FAILs remain with independent thresholds).
- `verify_bugs` finished: resume check and payload check gaps confirmed (Grace kit, user decision); joint u/v template gain refuted; station/grid
  skew no problem; tropical departures anticorrelate with the ERA5 anomaly at 18 km (u -0.41, v -0.53), so ERA5 plus a random departure is too wide there.
- Next agents: u / v 1-12 km (iss.01, .02, .04, .06), then T 5-12 km (iss.05): the hard cells without a strong solution.
- `splice_resolution` finished: one spec replaces dr.04 and dr.05 (dr.20); dr.08 only as fallback. T 14-18 km spread shortage: early narrowing plus
  EMA lag, not the splice; removing the lag alone makes 10 of 12 tail cells worse, so no fix adopted (seed 100 only).
- Started: `wind_hard_cells` (u / v 1-12 km), `temp_hard_cells` (T 5-12 km, unstable layers 500-1000 m), `upper_air`. `.ramlock` in the research
  folder belongs to one of the running agents: leave it.
- 21:45 checkup: rows dr.01, 02, 10, 11, 12 corrected to the verified specs; dr.10 as written fails its own rule. dr.21 added (known-station u, v shrink,
  passed long ago as 0i2 and never carried into V3; v -0.5 % from 1 to 18 km, only where a station has its own history).
  Waiting for the final text of `open_checks` and `breakthrough_lit`; base-stage rows (layer score, cleaned T departure) come after that.
  Still running: those two, `upper_air`, `wind_hard_cells`, `temp_hard_cells`.
- 21:50 `breakthrough_lit` final and its main claim re-checked with own code (`scripts_main/depart_dipole_check.py`): in the tropics the T departure
  has one sign over the whole column (+.59), 54 % of its column variance is a fixed station offset. So the tropical see-saw is lost in the training
  target, and at 25-55 deg in what the base learns. Rows dr.22 (clean departure), dr.23 (layer score, replaces dr.08), dr.24 (paired anchor) added.
  Bank years: MASTER_PLAN row T6a and the build default both say <= 2021 (the file itself has no year field).
- 22:05 `temp_hard_cells` final. T 5-12 km: nothing left for post corrections (at most 0.16 %, CIs reach 0); iss.05 stays open for training arms only.
  Unstable layers at 300-1000 m come from the random T departure (iss.16). Own check `joint_lapse_cap.py`: one cap (10.5 K/km from 300 m, 9.8 above
  1 km) passes on a, b, c and replaces the old dr.11, which alone made the 500-1000 m difference worse. dr.25 = fix at the target.
  If the tropical low-level scale (verify_bugs fix D) is ever run, stop it at 23.5 deg: 23.5-30 deg is not over-spread (7 stations only).
- 22:20 `open_checks` final: dr.06 closed, dr.07 parked, cross-fit slopes, grid shrink and conditional splice closed, harmonics parked (rule failed).
  Own check `base16_aloft.py`: the 16k base used only above 9-12 km adds to dr.01 on a, b, c (u 12-18 -0.6 to -0.9 %, nothing worse) -> dr.26.
  dr.27 (hemisphere sign) and harmonics wait for the user's lat / lon ruling. Still running: `upper_air`, `wind_hard_cells`.
- 21:56 (real clock; the 21:50, 22:05 and 22:20 stamps above were written ahead of it, all three were done by 21:53). All post steps together,
  `scripts_main/full_post_stack.py`, rule set first: 16k aloft (dr.26) -> base blend (dr.01) -> T re-order (dr.02) -> one lapse cap (dr.11) passes on a, b, c.
  Against today's stack: u 12-18 -0.9 to -1.2 %, v -0.4 to -0.55 %, T -1.15 to -1.3 %, p18/p1 about -6.8 %, nothing worse. The steps do not undo each other.
  Limits: DEV was looked at many times this session, so the gate must confirm it; dr.21 and the 6-net wind mean were not in this stack (the latter
  uses the same 16k nets). Still running: `upper_air`, `wind_hard_cells`.
- 21:59 `upper_air` final. The 18 km join passes. The real fault above it: `strat_ext` draws too jagged profiles at 24-34 km, because one noise matrix serves all weather.
  Three matrices repair it (dr.28, iss.18). Own check `scripts_main/strat_sd3_other_years.py` on 2015 and 2019, years that played no part in finding it: confirmed for u, v, T.
  No other post step helps the per-height scores at 19-34 km (join smoothing, spread factors, top structure all closed); the rest of the 18 km error is the 0-18 km model's own.
  s1.120 not re-run: the recipe is not wired into the api. New agent `pregrace_code_spec` started (dr.14, 20, 22-25 as a tested patch, not applied). `wind_hard_cells` still running.
- 2026-12-22 01:55: both running agents had stopped at a usage limit at about 22:10; work resumed now. New user direction: keep solving, then shift to innovation from outside fields; goal 1 is a breakthrough.
  Resumed: `wind_hard_cells`, `pregrace_code_spec` (nothing of it was on disk). Started: `innov_environment`, `innov_math`, `innov_logs`.
- 02:01 `wind_hard_cells` final. Its best proposal (shrink known stations toward climatology plus their own index response) re-tested on a second ensemble mean,
  `scripts_main/wind_shrink_16k.py`: v 1-5 -0.6, v 5-12 -0.56 %, CIs across 0, so it misses its rule; plain dr.21 stays, now with at least 30 soundings per level.
  With the indices of 7 years earlier the 8k gain mostly goes away, so the index part is real, only small. Rows dr.29 (index-year swap), dr.30 (local index response, parked) added.
  Running: `pregrace_code_spec`, `innov_environment`, `innov_math`, `innov_logs`.
- 02:11 `innov_logs`, `innov_environment`, `innov_math` final. Own checks: `scripts_main/neighbour_balloon.py` (a balloon helps up to about 1000 km, also from another station)
  and `scripts_main/flow_shift_check.py` (flow shift holds on the 16k-base mean). Rows dr.31-dr.36, iss.19 and six ideas added; findings section 8 extended.
  Running: `pregrace_code_spec`, a spec agent for dr.31, a review agent for dr.33 and dr.34, and `scripts_main/many_balloons.py`.
- 02:13 `scripts_main/many_balloons.py`: several balloons at places without a station. Rule narrowly missed (12+24 h: -19.6 % against -20), 24+48 h met (-12.6 against -12). dr.31 updated.
- 02:19 `pregrace_code_spec` final: tested patch for dr.14, 20, 22-25, not applied; tests re-run here, 16 passed; patch read. Six plan rows corrected (dr.22 also in the fine-tune, dr.23 sums and differences, dr.24 not a splice, dr.14 needs new files).
  `scripts_main/flow_on_stack.py`: lagged flow patterns on the full post stack FAIL the preset rule on a, b, c (tw T>q90 5-12 km +1.9 %), although the three target cells still gain. dr.33 stays parked.
  Running: a spec agent for dr.31, a review agent for dr.33 and dr.34.
- 02:24-05:01 paused (usage limit); all agents resumed at 05:02, checkup job removed.
- 05:08 `flow_shift_review` final: dr.33 no leak, 80 patterns meet the rule weakly, next arm u and v only; dr.34 holds, weight 0.5, before the cap, steep layers near the ground open. Rows, ideas and findings corrected.
  Running: spec agent for dr.31, flow and spread, ideas from outside fields.
- 05:14 outside fields and flow spread final: no breakthrough. New dr.37 (wind-temperature tie; own check: targets have it, base members do not), dr.38 (lagged local values, parked), iss.20.
  First run of `tie_in_targets.py` mixed wind levels; log kept and marked wrong. Running: spec agent for dr.31.
- 05:25 `observe_profile_spec` final: Mode F wins when a forecast exists, draft patch misses cover90, dr.31 updated, dr.39 added. Tie patch for dr.37 written: 4 own tests and the 5 existing loss test files (82 tests) pass in a patched copy
  (golden test in `tests/test_s25.py` matches only at 16 threads, also without the patch). All agents finished; nothing running.
- 08:16 (2026-12-22) Fixes and tests moved to the main plan as §2.10 (s1.132-s1.152) for another session. Forecast research on hold.
