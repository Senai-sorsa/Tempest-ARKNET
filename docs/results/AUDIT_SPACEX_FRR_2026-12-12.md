# Final external audit (SpaceX-FRR style), 2026-12-12: outcome per finding

Source: the external audit report (kept outside the repo). Each finding was checked against the code on branch earthgram-comparison before it was fixed. MASTER_PLAN §7 row 0ob.
Tests: `tests/test_audit_frr_2026_12_12.py` (one test per fix unless another file is named). Defaults stay as they were unless the row says it changes output.

| Finding | Verdict | Fix | Test / check |
|---|---|---|---|
| S2-04 scenarios NaN -> index 0 | accurate | ValueError on non-finite outcomes | s2_04 |
| S1-01 fine_retie wipes 3000 m | accurate | `lawed` mask: levels without a law keep their anomaly. **Changes default retie output at 3000 m** (bug fix) | s1_01 |
| S1-02 tprime /0 on calm wind | accurate | zero rms -> zeros | s1_02 |
| S1-03 nowcast tz / ISO | accurate | `as_utc` | s1_03 |
| S1-04 METAR "1/2 SM" | accurate | SM token parsed before T/Td | s1_04 |
| S1-07 launch_window DST | accurate | a skipped hour moves forward, a repeated hour takes the first (daylight) one | s1_07 |
| S2-05 aoa_flag(NaN) inside | accurate | NaN -> "outside" | s2_05 |
| S2-06 router NaN | accurate | `_finite` guard | s2_06 |
| S2-07 crps_cgauss +-inf | accurate | inf-bound guard | s2_07 |
| S2-08 health fails open | accurate | no sources / rejected > stored -> problem; stray .json.gz skipped | s2_08 |
| S3-01 pip install fails | accurate | `[build-system]` + `packages.find` (21 packages) | setuptools metadata build |
| S3-04 holdout CWD paths | accurate | `_ROOT`-relative; `fetch_global` imports them | s3_04 |
| S3-05 CLI window flags crash | accurate | `_split_variables(windowed=...)` | s3_05 |
| S1-09 0 m elevation offline | accurate | falls back to the pool's elevation | v2 tests (path needs a pool) |
| S1-10 -inf scale height | accurate | flat layer -> NaN | s1_10 |
| S2-10 gust scalar ws | accurate | `atleast_1d` | s2_10 |
| S2-11 all-null level crash | accurate | null level -> NaN column | s2_11 |
| S2-12 stress empty table | accurate | header-only file | s2_12 |
| S6-01 global MC ignores sos switch | accurate | `_core.thermo_column` path | s6_01 (source check) |
| S6-02 acoustics source below ground | accurate | raise | s6_02 |
| S1-11 avionics 1-level / -157 N/km | accurate | guards + trapping flag | s1_11 |
| S2-01 balloon_ranks bypasses holdout | accurate (the example is not: Boca Chica is not a holdout station) | locked stations dropped, empty folder handled | s2_01 |
| S2-02 clim last_year 2025 | accurate | default 2023, test years refused | s2_02 |
| S2-03 spread/score/sonde overlap | accurate | `--allow-cal-overlap` needed; test-year guard | s2_03_s3_02 |
| S3-02 export_onnx 2024-25 default | accurate | defaults 2021 + guard | s2_03_s3_02 |
| S3-08 README RV1 V3 | not applicable on this branch | - | - |
| S3-12 TRIED.md contradiction | not applicable on this branch | - | - |
| S3-09 freeze decision status | accurate | FREEZE_CHECKLIST D1/D2/D5/D6 marked decided (2026-12-10), as in FINAL_COMBINATION | doc |
| S3-10 pytest totals | accurate | counts labelled with their paths (643 = tests/ + tempest_arknet/tests, before S3-07). The test years are 2024-25 (2026 is never read); README examples marked FINAL TEST ONLY | doc |
| S3-14 links / paths | (2) paths correct on this branch (docs/plans, docs/results); (1)(3) not applicable | - | - |
| S1-05 save/load drops created | accurate | `created_utc` saved and restored | s1_05 |
| S2-09 loggers accept bad data | accurate | values after h72 range-checked; P4 per-variable ranges | s2_09 + `tests/test_ops.py` (fixture pressure 900 hPa) |
| S3-03 missing deps | accurate | onnxruntime, tzdata (win32); extras export / ingest; uv.lock updated to the installed versions | lock resolves |
| S1-06 forecast mode falls back | accurate | explicit mode="forecast" fails closed | `tests/test_tool_forecast_mode.py` |
| S1-08 reader thread races | accurate | `_si=True` calls, no shared-state mutation | s1_08 |
| S1-12 radar bypasses `_net` | accurate | `_net.fetch(service="nexrad")` | s1_12_radar |
| S1-13 Retry-After / global offline | accurate | cap 60 s; `_net.offline_here()` per thread | s1_13 x2 |
| S1-14 non-atomic cache writes | accurate (some line numbers stale) | unique mkstemp + replace in nearterm and global_forecast | s1_14 |
| S1-15 karman wastes Dryden loop | accurate (speed only) | **not changed**: skipping the loop changes the random draws of the opt-in karman path | - |
| S1-16 engine T clip / sobol N | accurate | check_outputs cap aligned with the 350 K clip; 1-D / empty Sobol matrix rejected up front | s1_16 |
| S1-17 Profile.at linear p/rho | accurate | p, rho interpolated in log space; dir_from from the interpolated u, v | s1_17 |
| S2-13 unclamped exp | accurate | clip at +-700 | s2_13 |
| S2-14 torch.load unsafe | accurate | `modeF_global.load_ck` (weights_only + numpy allow-list); same as before on all 221 local checkpoints | s2_14 |
| S2-15 openmeteo corrupt cache | accurate | refetch | s2_15 |
| S3-07 testpaths miss v2 tests | accurate | testpaths include tempest_weather_v2/tests; checklist updated | config |
| S3-11 no `tempest` script, CLI docs | accurate | `[project.scripts]`, `--format` doc, `--percentile` needs openrocket-csv, numpy floor 2.0 | s3_11 |
| S6-03 SystemExit / NaN AOA | accurate | `BundleError(RuntimeError, SystemExit)`, with-block, NaN -> outside | s6_03 |
| S1-18 declination fixed 2026.9 | accurate | the launch date's year (clipped 2020-30) | s1_18 |
| S3-13 MODEL_VERSION not stamped | partly fixed | `model_version` in Profile / CLI info; no bundle SHA and no CSV stamping yet | s3_13 |

Notes:
- The same session also flipped `PARAMS_RAW` (FR-3 final fit, `test_params_raw_fr3_final`). rh_spread is 1.30 (0oa).
- uv caveat: a plain `uv sync` would remove packages installed by hand; this was already true before the change. Sync was not run.
