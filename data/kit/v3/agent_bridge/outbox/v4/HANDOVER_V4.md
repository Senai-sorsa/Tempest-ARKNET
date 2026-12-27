# V4 pass 1: handover to Main

Branch `v4v5-pass1`, HEAD 00861071 (contains f61ded45). 24 files, no live file touched. The 59 rows here are staged, NOT queued: their code is only on the branch.

## Steps for Main
1. After the user's go: merge the branch while no job runs (it edits `tempest/generator/{ashl,model,s25_losses,s25_models,train}.py`, `tempest/geo/{clim_global,tropo_clim}.py`, `tempest/output/upper_msis.py`, `tempest_arknet/api.py`).
2. Run the full pytest in the main tree.
3. Back up the queue: copy `scripts/queue/queue.jsonl` to `scripts/queue/queue.jsonl.bak_pre_v4`. Then append `ideas_v4.jsonl` (5 rows) to `docs/ideas/ideas.jsonl`: `add` refuses an unknown idea id.
4. `.venv/Scripts/python scripts/queue/dispatch.py add --json - < data/kit/v3/agent_bridge/outbox/v4/jobs_v4.jsonl` (all or none; 0_NOW, orders 401-459).
5. `.venv/Scripts/python scripts/queue/validate_queue.py`, then `start` only on the user's go.

## Chain (raw model, rule S2, fit through 2018, scored on 2019-21, 1000 members, seeds 101 202 303)
sd comes from `v4_ref_sd_cell` (3 mr16 seeds). Every arm must pass its rule on the primary, with no level more than 1 % worse. In each full arm, seed 101 not better than the reference closes seeds 202 and 303. The tie arm runs all 3 seeds.

| Verdict row | Primary | Waits for |
|---|---|---|
| `v4_b4_01_tie_gate` (chart weight 0) | tie on 12 CRPS cells | gate |
| `v4_b4_01_spine_ashl_s2` | N2<0 11-18 km | tie gate |
| `v4_b1_01_joint_loss_s2` | VS cross | gate |
| `v4_b6_01_coupled_kalman_s2` | VS cross | B4 verdict |
| `v4_b2_01_cno_haart_s2` | ES 132 | gate, then its own base training |
| `v4_stack_core_s2` | VS cross | all four verdicts |

## Know before you start them
- A closed gate exits 1 and writes no file: the dispatcher shows FAILED and blocks what depends on it. Intended, do not retry. If the B4 tie gate or its seed-1 gate closes, B6 and the stack stay blocked (the brief's order).
- The references reuse `pc2_a4_split_half_m1000_bench` (`b5_mr16_s100_m1000`); do not cancel that row. mr16 seeds 100/200/300 are paired with 101/202/303 by position only.
- Overlap: B1-01 and B4-01 are close to PC2 c1, c2, c3, which wait for a blueprint and a Crucible. Decide whether these rows need the same.
- B6-01 tests FiLM and the stability-aware wind steps. The Kalman update and the latitude-damped thermal wind are tested functions that the sampler does not call yet.
- AT-SM-CRPS needs targets to 80 km; these files end at 18 km, so its flag refuses and no row uses it.
- B2-01 has 6.11 M parameters (portfolio: 5.05 M) and needs one extra base training. Peak GPU memory in a 1-step run: 5.6 GiB allocated, 7.75 reserved.
- A B2 bench takes about 70 min per seed (extrapolated from 2.74 s per case on a few cases); other nets 3-5 min. Training times are estimates.
- About 15 GB of bench files in all; keep 15 GB free on the disk.
- `clim_2deg_fit2018.npz` is refitted but no job here reads it.
- The default `--last-year` of `clim_global` and `tropo_clim` is now 2018 (was 2023). The shipped g2/g3/g4 scripts name 2023 themselves.
- HOLD for pass 2: B3-01, B5-01 and the DEV 2022-23 judge.

## Tests (worktree without `data/` and assets)
- Full pytest before the last merge: 1403 passed, 144 skipped, 58 failed, 9 errors. The same 67 fail or error on the unmodified base.
- After the last merge: `test_v4v5_invariants`, `test_flags_off`, `test_s25`: 110 passed.
- 1-step training of all 7 configs and a 6-case bench of all 5 nets passed.
- Not covered: API and bundle tests that need data or assets (step 2).
