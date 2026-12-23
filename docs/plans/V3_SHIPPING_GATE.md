# V3 shipping gate: bundle manifest and CI checks (targets, 2026-12-17)

These checks run in Sprint 2, rows s2.02-s2.11 in `V3_SPRINT_PLAN.md`. Every size and time below is a **target** from the
kit. The real number is measured and written into the result column. A bundle ships only if all hard checks pass, and only
after the user approves. Nothing here touches 2024-26 data.

## 1. Bundle manifest (targets)

| component | target size | rule |
| --- | --- | --- |
| 0-18 km generator ONNX (static INT8 MatMul / Gemm, listed layers kept FP32) | about 24-38 MB | exported from the DEV-promoted checkpoint; calibration rows from 2022 or earlier only, never 2024+ (s1.01) |
| `clim_2deg.npz`, compacted | about 19-21 MB | the uncompacted file would bust the cap |
| Mode F tables | about 3.5 MB | as shipped today unless a row changes them |
| BLH table: P-08 SVD instead of `d22_clim_v1` | under 1 MB | only if s1.32 passes; otherwise the 0s6 table stays opt-in and outside the bundle |
| 18-80 km ONNX (P-05 v2 or the current F1a) | under 1 MB | |
| DI-Cal v2 table plus metadata | under 0.1 MB | |
| **Total** (`du -sb`) | **under 75,000,000 bytes** | strict decimal bytes, not 75 MiB |

## 2. CI checks

| # | check | hard / soft | how |
| --- | --- | --- | --- |
| 1 | No torch at runtime | hard | a test sets `sys.modules['torch'] = None`, then builds a 0-80 km profile, runs DoL v2 and all exporters |
| 2 | Latency | hard: 250 ms; target: about 50 ms | 4 threads (OMP, MKL, OPENBLAS and NUMEXPR set to 4), warm, M = 100, P95 over 50 runs; `eigh` scoped to 1 thread |
| 3 | Bundle size | hard | `du -sb` on the bundle folder, under 75,000,000 |
| 4 | M = 1 vs M = 100 | hard | member 0 of an M = 100 draw equals the M = 1 draw within 1e-6 with the same seed |
| 5 | Profile physics | hard | no superadiabatic layer that is not in the input; no dpd below 0; no step above 0.5 K at 18 km or 76 km; hydrostatic fixed point converged within 1e-6 in ln P |
| 6 | Exporters | hard | OpenRocket height axis matches its documented format (s2.06); RASAero II imperial round-trip within 1e-9 (s2.07); `flight_sim` CSV round-trip |
| 7 | Max-Q bound | hard | M below 299 reports insufficient for 99 % / 90 %; 95 % / 95 % at r = 2 needs M of 100 or more; unit test on the binomial values in the physics review |
| 8 | DoL order and QC | hard | DI-Cal runs before DoL; posterior sd below obs sd; one bad obs is rejected by per-component QC without collapsing the mixture weights |
| 9 | Locks | hard | the bundle metadata lists data years; max year 2023; grep for allocation numbers and personal ids finds nothing |
| 10 | Default parity | hard | with every new flag off, the full pytest golden tests pass bit-for-bit (run in the normal thread env; capped runs can differ, see 19f46b7) |
| 11 | Runtime RAM | soft | peak RSS logged (kit target 185-310 MB) |

## 3. Release steps (after all hard checks pass)

1. Write the manifest json: file list, sizes, hashes, git commit, the data years used.
2. Write the sprint report with DEV results, Earth-GRAM as ratios or W/T/L only.
3. Stop and ask the user. No freeze, no final test, no push until the user says so.
