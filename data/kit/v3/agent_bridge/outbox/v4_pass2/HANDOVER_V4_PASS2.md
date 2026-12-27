# V4 pass 2: handover to Main

Branch `v4v5-pass2`, HEAD dd97c902, 4 commits on 972cf7b0. **Merge target: `earthgram-comparison`, not `main`.** Not pushed. 31 files; every option is off by default. The rows here are staged, NOT queued.

## Read first
1. **Stacks A, B and C are blocked by your own ruling.** They start from the Haar U-Net base, and record 0x87 closed B2-01 (39 network calls, 5.2 s against the 250 ms limit) and B6-01. Run them only if that ruling changes, or redefine the stacks on the part order you use now.
2. **B3-01 full is blocked by data.** There is no radio occultation, Aura MLS or ISD/SYNOP token input through 2018 on disk. COSMIC-2 was launched in June 2019, so it can never give data through 2018; COSMIC-1 or MetOp could. Phase 1 therefore holds neighbouring-sonde tokens only.
3. **B3-01 tokens act in training only.** A raw sample has no tokens, so the arm tests an auxiliary signal plus the removed splice, not observation conditioning.
4. **B5-01 roughness conflicts with 0x84:** land cover and `fsr` explained about 0 of the 10 m wind offset by site, ruling "no training arm". The brief asks for it, so the rows are staged; you decide.

## Steps for Main
1. After the user's go, while no job runs: merge `v4v5-pass2` into `earthgram-comparison`. It edits `scripts/global/{add_solar_feature,v3_mr18_lowlevel_judge}.py`, `tempest/generator/{cno_haart,model,train}.py`, `tempest/geo/{holdout,sh,statics}.py`, `tempest/ingest/igra_to_heights.py`, `tempest/output/site_shift.py`, `tempest_arknet/gram_output.py`. Merge test with 0f25acd0: clean. The uncommitted `depart_pick` edit of `train.py` seen on 12-25 also merges without conflict (checked for conflicts and compile only, not tested).
2. Full pytest in the main tree with the normal thread setting. Do not pin OMP_NUM_THREADS: the golden values hold at 10 to 12 threads and fail at 2, 4 and 8, on the unmodified base as well.
3. Copy `scripts/queue/queue.jsonl` to `scripts/queue/queue.jsonl.bak_pre_v4p2`. Append `ideas_v4_pass2.jsonl` (4 rows) to `docs/ideas/ideas.jsonl`.
4. The rows need these pass 1 rows, none of which is in the live queue: `v4_b0_hygiene_gate`, `v4_ref_mr16_s200_m1000_bench`, `v4_ref_mr16_s300_m1000_bench`, `v4_ref_sd_cell` (`outbox/v4/jobs_v4.jsonl`). Add them first.
5. `.venv/Scripts/python scripts/queue/dispatch.py add --json - < data/kit/v3/agent_bridge/outbox/v4_pass2/jobs_v4_pass2.jsonl` (38 rows, 0_NOW, orders 501-538). Leave `jobs_v4_pass2_blocked.jsonl` (38 rows, orders 540-577) alone.
6. `.venv/Scripts/python scripts/queue/validate_queue.py`, then `start` only on the user's go.

## Rows (raw model, rule S2, fit through 2018, scored on 2019-21, 1000 members)
Seed 101 runs first; its gate must pass before 202 and 303 start. Reference: mr16 seeds 100/200/300, paired by position only.

| Verdict row | Primary | Waits for | Data needed |
|---|---|---|---|
| `v4_b5_01_raw1_l24_s2` | crps T 0-1 km | gate, mr.18 scores (done), `mr14_clim18_v2` (done) | LC100 grid and 2018 climatology columns, built by rows 502-503 (source map on disk) |
| `v4_b5_01_raw0_l40_s2` | crps T 0-1 km | raw1 seed 101 bench | all on disk |
| `v4_b3_01_obs_tok_p1_s2` | ES 132 | gate, row 504 | token store built by row 504 from the Tdb18 file |
| `v4_b3_01_obs_tok_full_s2` (blocked) | ES 132 | p1 seed 101 bench | `data/kit/v4/obs_{gnss_ro,aura_mls,synop}_le2018.npz`: names are placeholders, do not exist |
| `v4_stack_{a,b,c}_s2` (blocked) | VS cross | stack core and the B5-01 / B3-01 verdicts | `v4_b2_01_base.pt`; full token store for B and C |

- S2 does not see 10-30 m wind. Each B5-01 arm also has `_s101_low` with two low-level judge scores against mr16 seed 100: `_low_score` and `_low_score_most` (surface-layer wind shape under 10 m for both nets). They are reports, not gates: read them before you accept a closed seed-1 gate.
- A closed gate exits 1 and shows FAILED. Intended, do not retry.
- If the LC100 build fails: set `roughness = "era5_fsr"` in `configs/v4/b5_01_raw1.toml` (on disk, no download).
- `v4_dev_2022_23_judge_once` is not staged. The three B5-02 ideas are not queued: claude3 Crucible after mr.18 and mr.44.
- Disk: 9 benches of about 0.72 GB, a 0.45 GB dataset and the tokens, about 8 GB, on top of pass 1 (about 15 GB). 27 GB were free on 12-25 and 15 GB must stay free, so both together do not fit.

## GPU smoke: run, all seven pass
The dispatcher was stopped and the GPU idle on 12-25. One full-batch step each, limit 10 GiB, merged code:

| Config | Allocated GiB | Reserved GiB | Brief's figure |
|---|---|---|---|
| b5_01_raw1 / raw0 | 1.41 / 1.42 | 1.66 / 1.68 | 4.20 |
| b3_01_p1, b3_01_full | 4.88 | 7.03 | encoder 0.45: **missed, it adds about 3.5** |
| stack_a | 5.65 | 7.77 | 8.54 |
| stack_b / stack_c | 6.52 / 6.54 | 8.64 / 8.66 | 8.54: about 0.1 over if reserved memory is meant |

Stand-ins: tokens cut from the row's own targets at the 48-token maximum, no LC100 grid, random start for the stacks. If B3-01 memory matters, lower `obs_max_tok`. Rerun: `.venv/Scripts/python scripts/global/v4p2_gpu_smoke.py`.

## Tests
- `test_v4v5_pass2_invariants` with `test_v3_mr18_lowlevel_judge`, final merged tree: 63 passed, 7 skipped (the GPU steps above, run by the script instead).
- Pass 2 and pass 1 invariants with `test_v3_s1_63`, merged on e207f18f: 82 passed, 7 skipped. Golden `test_flags_off`: 20 passed. On the branch alone, `test_flags_off` and `test_s25`: 83 passed.
- Existing suite on the branch, worktree without assets: 1403 passed, 54 failed, 9 errors. Causes: missing assets, thread pinning, a file I reverted during the run (2), and one real regression (2, `lso` always written into the config, fixed in 3ec23b62). The failing tests pass when rerun with assets, the fix and normal threads. **A single full run on the merged tree has not been done** (step 2).
- 1-step CPU training of all seven configs: finite losses. Bench of all seven nets (4 cases, 200 members): exit 0, no NaN. stack_c crashed once (exit 139) with three smokes at once and passed alone; memory pressure is likely, not proven.
- raw1 end to end with real files (LC100 grid, `mr14_le2018_v2` table, mr16 init, 2018 bank; subset of rows): column rewrite, training step, bench `--clim` and judge `draw --clim` all pass.
- Queue check on a temporary copy with the pass 1 rows: the runnable rows add no mismatch. The blocked file adds three, the missing token inputs. One mismatch belongs to the live queue in my tree only: `dr25_pick8.toml` is untracked.

## Rulings I made
- raw1: L=24, LC100, no SatCLIP. raw0: L=40, ERA5 `fsr`, no climatology anchor. The loader for SatCLIP exists, its grid does not. GLO-30 only if cached, else ERA5 height.
- raw1 uses the `mr14_clim18_v2` table, not `v4_b0_clim_refit`. The shipped climatology is a 1991-2023 fit, so the old columns are not split-clean. `ztrop_clim` moves by up to about 1.5 sd. The mr16 reference keeps the old climatology, which favours it slightly.
- Missing files stop a run; `--allow-missing-assets` is for smokes only. raw1 also refuses a dataset without a clean `clim_last`.
- Leave-station-out blocks (`--lso`) are off in the S2 configs, because the reference was trained on all stations.
- raw0 and raw1 start from mr16, so raw0 still carries weights learned with climatology inputs. raw1 keeps norms fitted on the old columns.
- The occultation and limb operators and the Frank tail routing are tested functions that no sampler or training step calls.
- With `BL_UNCAPPED = True` the separate 5000 m parcel limit in `gram_output` stays.

## Deviations from the brief
- Line numbers were wrong: optimizer near 1685 of `train.py`, not 822; splice calls near 1931, not 1555; `anchor_splice` at 436; `model.py` 387-445 and `site_shift.py` 47-70 are other functions.
- Frank: theta -38.281218 gives tau -0.90000002; exact -0.90 is -38.281210. The brief's value is kept as the clamp.
- The "+3.2117" bias is m/s at u* = 0.3, z0 = 1 m, L = 1 m. U2/U10 = 0.72295 holds only at z0 = 0.03 m.
- `alpha = 1e-4` appears in no formula, and the 3.5 km bound is not in the softplus formula. `--eval-m` does not exist; the rows use `--members 1000`.
- Targets end at 18 km, so 20-35 km tail routing and 35-80 km limb data cannot act on them.
- Targets are interpolated, so the ±0.05 dequantisation is approximate. Token positions are rounded to about 0.05-0.1 degrees, and sonde token pressure uses a 7.5 km scale height.

## New files
`configs/v4/{b3_01_full,b3_01_p1,b5_01_raw0,b5_01_raw1,stack_a,stack_b,stack_c}.toml`; `scripts/global/{build_lc100_z0,build_obs_token_store,refit_clim_columns,v4p2_gpu_smoke}.py`; `tempest/eval/{__init__,low_level_metrics}.py`; `tempest/generator/{loc_head,obs_tokens}.py`; `tempest/geo/solar.py`; `tempest/physics/{abl,censoring_frank_cg,obs_operators}.py`; `tests/test_v4v5_pass2_invariants.py`.
