# Freeze checklist (DRAFT, 2026-12-10; executed 2026-12-12, see docs/results/FREEZE_RECORD_2026-12-12.md)

This is a draft only. Nothing here has been executed. The freeze (D12) waits on your OK, and so do the final test and the final Earth-GRAM 2026 comparison that follow it. Locks still apply: no TEMPEST_FINAL_GLOBAL=1, no --confirm-test, no 2024-26 scoring, no holdout stations.

## 0. Decisions needed before the freeze

- [x] D1: generator swap to GX22k seed 100 - decided 2026-12-10 (MASTER_PLAN 0l1-0l3): opt-in now, default at the freeze.
- [x] D1b: opt-in ship integration (FINISHING_PLAN item 4b) - decided "build" 2026-12-10; runtime check 0ky PASSED.
- [x] D2: v 0-1 km accepted at -0.9 % (bar -1.0), known limit A4 - decided 2026-12-10.
- [x] D5: Mode F 3-arm mix, opt-in (`modeF_global.mix_draw`) - decided 2026-12-10; weights refit on <= 2021 at the freeze.
- [x] D6: the Mode F REV reading kept as is - decided 2026-12-10 (Questionstoasklater). (Audit S3-09: D1/D2/D5 reconciled with FINAL_COMBINATION.)
- [x] C6 (2026-12-12: no; the trained default is unchanged, the generator switch is a runtime bundle): whether to regenerate tests/golden_train.json, and only if D1 changes the trained default.
- [ ] G1 / G2: commit everything since 79c8b29. First check the deleted tempest_g_bundle.tar.sha256.

## 0a. Changes since the draft (2026-12-12; read before the freeze)

- D1 is superseded by **GX22le** (row 0o6 PASS): gx22k_tfade3 retrained on the <= 2021 tropopause table (AUD-105 leak removal). It needs `ztrop_clim` from data/kit/rebuild/aud105/tropo_clim_v1_le2021.npz at run time, so its stack bundle sets the opt-in `"ztrop"` key (0oh). The old bundle_v3_gx22k stays as it is (GX22k, base tropo table).
- C8 (latitude-aware IGRA store, GX22c8p / GX22c8b): ~~FAIL (0ok)~~ **TIE** after the device re-audit (0on): the 0ok arms ran on CPU and the base on GPU. Device-matched (0ol): C8b ties everywhere, C8p a wash. GX22le stays; no C8 bundle; the IGRA item below is a documented limit. GX22le bundle GPU runtime check PASS, diff 0 (0oh).
- FR-4 state-conditional sub-grid amplitude: default in realism="flight" (0of).
- rh_spread factor 1.30 fit on <= 2021 (0oa): done.
- Mode F: shipped mf2r_rec_ens2 kept; random-half (MFO2) PASS and blocked-split (MFO3, 0og) LEAN, with the shipped pick robust in every block. MFO1 fresh seeds 2-5 PASS (0oi): the pick replicates.
- C6 golden_train.json: regenerate only if the trained default changes at the freeze.
- Risk (found in 0oh): the .pt generator draws its noise with torch.randn on its device, so StackAtmosphere output on CPU is a different (statistically equal) member draw than on CUDA. d1b_runtime_check must run on the device the bench ran on (GPU). A CPU run gives max diffs of about 100 m/s per member with equal means: that is not a bug. Release note: results are reproducible per device, not across devices. Measured 2026-12-12 (exp_dev_cpu_vs_gpu_devvs.log, DEV 2022-23, n = 1056): gx22le_s100 CPU vs GPU bench ties in 33 of 35 cells (1 better, 1 worse at 0.6-1.8 %), the same as the s100 vs s200 seed gap (33 ties, 1 better, 1 worse); miss rates within 0.004. So the device changes the draw, not the skill.

| New artefact (0o6 / 0oh) | sha256[:16] |
|---|---|
| models/rebuild/gx22le_s100.pt | 118f6ebb6b09ce65 |
| models/rebuild/gx22le_s200.pt | 6d95f004cdfa957c |
| data/kit/rebuild/aud105/tropo_clim_v1_le2021.npz | d37e00b18e355ac8 |
| models/global/bundle_v3_gx22le/stack.json (0oh) | c5b51aa9893c01ac |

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

- [ ] Full pytest: tests/ + tempest_arknet/tests + tempest_weather_v2/tests (all three are pyproject testpaths since audit S3-07, so a plain `pytest` runs them). The last run (0ky, after the D1b edits and the test-order fix) had 653 passed, 4 skipped, 0 failed.
- [ ] Default-path bit-for-bit check: `data/kit/rebuild/c4_default_bitcheck.py` (dump + compare against the previous commit). 0kw against 79c8b29 PASSED; the only additions were the 30 km default top and w_sd, which belong in the release notes as user-visible API changes. 0om (2026-12-12) against 24cd7c2 PASSED: all 4 outputs (denver/westtx x 2021/2022) bit-identical, no added columns. Pitfall: the editable install overrides PYTHONPATH, so the reference dump must run through a finder-filtering wrapper (data/kit/rebuild/refrun.py, asserting `__file__` is under the ref tree); the first 0om ref (c4bit_ref_24cd.npz) imported the working tree and is invalid, use c4bit_ref_24cd_r2.npz.
- [ ] If D1 ships: rerun `data/kit/rebuild/d1b_runtime_check.py` (0ky PASSED: max diff 0 on 20 DEV cases). Before that, move the scripts/global feature builders used by tempest/output/stack_atmosphere.py into the tempest package, and rerun the check after the move.
- [ ] ONNX gates: bundle_v3/gates.json was computed on 2024-25 gate rows (the export_onnx default --first-year 2024), and rerunning it would score locked years. So at freeze time, check it by hash only (table above); a rerun is only allowed on 2021 rows (`--first-year 2021 --last-year 2021`, as 0kj did).
- [ ] The secret check (0kx passed on 2026-12-10; 0om rescan of the 193 changed text files on 2026-12-12 found no email/NetID/allocation hits and the cookie not in the change list; keep the untracked docs/notes/Global work on supercomputer.md out of the commit): data/raw/gruan_cookie.txt is not staged, and no email, NetID, allocation or absolute Earth-GRAM numbers appear in tracked files.

- [x] IGRA store (0l0), closed 2026-12-12: the retrain on data/igra_heights_c8 was run (C8 / C8b) and ties device-matched (0ol / 0on), so the shipped base stays on data/igra_heights; documented limit. Was: data/igra_heights predates the 11-20/21 converter fixes. Retrain the base on data/igra_heights_c8 (WGS84, current code) or data/igra_heights_cur (g0), and record which one, before the freeze.

## 3. Freeze record (to write at freeze time)

Write the commit hash, the hash table above, the configuration (from FINAL_COMBINATION.md) and the test log. Only after that come the final test and then F2, the final Earth-GRAM 2026 ratio comparison, in that order.
