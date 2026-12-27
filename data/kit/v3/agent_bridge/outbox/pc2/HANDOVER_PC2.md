# PC2 integration: handover to Main

Branch `pc2-integration` (HEAD is given in the message). It touches no live file. The 49 rows are staged, not queued.

## Steps for Main
1. Review the branch. It started from 39d6128b and edits `tempest/generator/{train,model}.py`, so merge only while no job runs (QUEUE_AGENT_NOTES, "Live code").
2. After the merge run the full pytest from the main tree.
3. Append `ideas_pc2.jsonl` (3 rows) to `docs/ideas/ideas.jsonl` FIRST: `add` refuses an unknown idea id.
4. `.venv/Scripts/python scripts/queue/dispatch.py add --json - < data/kit/v3/agent_bridge/outbox/pc2/jobs_pc2.jsonl`
   (all rows or none; priority 0_NOW, orders 301-349, after the present 0_NOW rows; change `order` for another place).
5. Before the first c1 or c3 training, watch GPU memory: only CPU smokes were run, so VRAM and speed of the joint loss and the chart are NOT measured.

## Rules (written before any run; raw model only)
S2 = screen 2019-21, J2 = DEV 2022-23. PASS needs the seed-mean gain on the primary >= 2.0 x sd / sqrt(n) under S2 (1.645 under J2), n = 3 seeds, and no variable x height level more than 1.0 % worse in CRPS. sd comes from `pc2_b2_sd_cell` (3 mr16 seeds; a CRPS cell is never below the pooled sd of its family). Seed 1 not better than base (d <= 0) closes seeds 2 and 3.

| Job line | Primary | Forecast | Wrong if |
|---|---|---|---|
| a1 member-lapse shift | own rule in `v3_m1_read.py`: T step 10-50 m out of range <= 10 %, CRPS ratio to climatology <= 1.02 | out of range .495 -> .06-.10; ratio 1.036 -> 1.005-1.02; identical gradient .345 -> < .01 | out of range > 15 % or ratio > 1.03 |
| a2 dr25dr20 re-score | SSR v 12-18 km, J2 | report-only | - |
| a3 drivers drawn, lead 6 months | crps u 12-18 km, S2 | report-only: cost of not knowing the drivers | - |
| a4 split half, 1000 members | none | report-only: noise from member count | - |
| b2 same-seed twins | none | report-only: noise at a fixed seed | - |
| b1 dr.20 without splice, EMA lag removed | crps v 12-18 km | u,v SSR 12.5-15 km .82-.87 -> >= .94; T link -.09 -> about -.47; CRPS 12-18 km -0.5 to -1 % | T link weaker than -.3 |
| c1 joint loss | VS cross | VS -5 to -15 %; v*-T link +.03 -> +.2-.3 | no VS gain |
| c2 ASH-L chart, weight 0 | tie on 12 CRPS cells (`v3_pc2_gate.py tie`) | tie | any cell worse by more than 2.638 x pooled sd / sqrt(3) |
| c3 chart + N-scaled shear | N2<0 11-18 km | 1.76 % -> < .4 % | no fall; c3 starts only if the c2 tie holds |

A closed gate exits 1 and writes no file. The dispatcher therefore shows it as FAILED and blocks its dependents: intended, do not retry it.

## Know before you start them
- **a2:** both arms were fitted through 2021, so 2019-21 is in-sample for them; hence J2 on the existing DEV benches. This arm was already judged on DEV (s1.145). No adoption from a2. DEV was read once more by my `--smoke` check of the reader (it said FAIL: SSR v 12-18 km .903 -> .932 is better, but six CRPS levels are 1.1-2.0 % worse).
- **b1:** your arm D (own balloon T) FAILED with a cold tail at 12-18 km and in polar winter. b1 uses the corrected grid-frame T and no splice, but shares that risk.
- **S2 guard:** 132 levels are checked, so one noisy level can fail an arm. It is read on the seed mean.
- **structure cells** still use a per-cell sd from 3 seeds (2 degrees of freedom): a surprise there needs a second look.
- **a1, a3, a4, b2 benches use the gpu lane**, because CPU and GPU draw different noise.
- **Queue:** 191 rows carry a `cancel` key (109 COLLISION, 82 PRUNE_LOW_CEILING; the reason is in each row). `pytest_end.depends_on` now names `q7_lso_c1c2_pool`. Undo: drop the `cancel` keys, or take the rows from `scripts/queue/queue.jsonl.bak_pre_pc2` (do not copy the whole file back: newer rows would be lost).
- **Not wired:** `oni_complete` (indices.py) and `ln_pressure` (ashl.py) are tested helpers that nothing calls yet.

## Tests (branch 718497c1, worktree without `data/` and assets, CPU, 3 threads)
- Full pytest in 3 parts: 1315 passed, 143 skipped, 47 failed, 9 errors. The same 56 fail or error on the untouched base commit 39d6128b, so no regression was found.
- Most of the 56 need `data/`, `models/` or the served assets. 17 are the trainer golden tests (`test_flags_off`, `test_s25`): their numbers depend on the CPU thread count. Checked directly: with all new options off, base and branch give byte-identical weights at 1, 4 and 8 threads.
- Not covered here: the API and bundle tests that need assets. They run only in the main tree, after the merge.
- CPU smokes, 6 steps on a 20k-row slice: b1, c1, c2, c3 configs all train, exit 0.
