# Freeze checklist (DRAFT, 2026-12-10)

This is a draft only. Nothing here has been executed. The freeze (D12) waits on your OK, and so do the final test and the final Earth-GRAM 2026 comparison that follow it. Locks still apply: no TEMPEST_FINAL_GLOBAL=1, no --confirm-test, no 2024-26 scoring, no holdout stations.

## 0. Decisions needed before the freeze

- [ ] D1: generator swap to GX22k, seed 100 or 200 (or keep the shipped generator).
- [ ] D1b: opt-in ship integration (FINISHING_PLAN item 4b). If you say no, the freeze ships bundle_v3, and GX22k + V3 + CM1c stay research-only.
- [ ] D2, D5, D6: the stack rule and the Mode F readings (see docs/results/FINAL_COMBINATION.md).
- [ ] C6: whether to regenerate tests/golden_train.json, and only if D1 changes the trained default.
- [ ] G1 / G2: commit everything since 79c8b29. First check the deleted tempest_g_bundle.tar.sha256.

## 1. Artefacts to freeze (sha256 prefixes recorded 2026-12-10)

| File | sha256[:16] |
|---|---|
| models/global/bundle_v3/aoa_v3.npz | 4a8572101f166888 |
| models/global/bundle_v3/balloon_cov.npz | 693deb950a9e96ec |
| models/global/bundle_v3/clim_2deg.npz | 816fe92a0e660d86 |
| models/global/bundle_v3/curve.npz | abbd052c2327f04f |
| models/global/bundle_v3/egpd.npz | e682f3a40889b167 |
| models/global/bundle_v3/gates.json | 38141b7c80d2fd34 |
| models/global/bundle_v3/generator_int8.onnx | 1193a096da1f5d78 |
| models/global/bundle_v3/koppen.npz | c211d2074d95eb86 |
| models/global/bundle_v3/pool_generator_global_v3_s0.calib2021.npz | a66c11fa1e2d1cde |
| models/global/bundle_v3/tropo_clim.npz | 79f93243227ff2e5 |
| models/global/modeF_v1/corrector.onnx | d7798d325aaa2595 |
| models/global/modeF_v1/gates.json | 0992bce7c892da06 |
| models/global/modeF_v1/manifest.json | fc0e55c2559105ea |
| models/global/modeF_v1/tables.npz | 19fce7b4596dbc69 |
| models/rebuild/gx22k_tfade3_s100.pt (if D1) | 5abefcd1a35a18a3 |
| models/rebuild/gx22k_tfade3_s200.pt (if D1) | 26153a136de4d8cb |
| models/rebuild/gx22h_ssruv.pt (fallback) | 93ae9f69521e84a1 |
| models/global/bundle_v3_gx22k/stack.json (if D1; 0ky) | 23611b2c6860bc18 |

At freeze time, re-hash everything. Any mismatch with this table must be explained before going on.

## 2. Checks to run at freeze time (all read-only)

- [ ] Full pytest: tests/ + tempest_arknet/tests. The last run (0ky, after the D1b edits and the test-order fix) had 653 passed, 4 skipped, 0 failed.
- [ ] Default-path bit-for-bit check: `data/kit/rebuild/c4_default_bitcheck.py` (dump + compare against the previous commit). 0kw against 79c8b29 PASSED; the only additions were the 30 km default top and w_sd, which belong in the release notes as user-visible API changes.
- [ ] If D1 ships: rerun `data/kit/rebuild/d1b_runtime_check.py` (0ky PASSED: max diff 0 on 20 DEV cases). Before that, move the scripts/global feature builders used by tempest/output/stack_atmosphere.py into the tempest package, and rerun the check after the move.
- [ ] ONNX gates: bundle_v3/gates.json was computed on 2024-25 gate rows (the export_onnx default --first-year 2024), and rerunning it would score locked years. So at freeze time, check it by hash only (table above); a rerun is only allowed on 2021 rows (`--first-year 2021 --last-year 2021`, as 0kj did).
- [ ] The secret check (0kx passed on 2026-12-10; keep the untracked docs/notes/Global work on supercomputer.md out of the commit): data/raw/gruan_cookie.txt is not staged, and no email, NetID, allocation or absolute Earth-GRAM numbers appear in tracked files.

- [ ] IGRA store (0l0): data/igra_heights predates the 11-20/21 converter fixes. Retrain the base on data/igra_heights_c8 (WGS84, current code) or data/igra_heights_cur (g0), and record which one, before the freeze.

## 3. Freeze record (to write at freeze time)

Write the commit hash, the hash table above, the configuration (from FINAL_COMBINATION.md) and the test log. Only after that come the final test and then F2, the final Earth-GRAM 2026 ratio comparison, in that order.
