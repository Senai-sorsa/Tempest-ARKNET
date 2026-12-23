# V3 bug ledger: the kit's bug list checked against `earthgram-comparison` (2026-12-17)

The handoff kit was built from the `gemini-research` branch. Each entry below was checked against this branch.

Status words:
- **verified**: the code was read and shows the defect.
- **partly**: some of the claim holds.
- **unverified**: not checked yet; the check is named.
- **wrong**: the claim does not hold here.
- **intentional**: the behaviour is deliberate and documented in the code.

The sprint row that handles each item is in `V3_SPRINT_PLAN.md`.

## Lock vectors (T-B1 and more)

| kit id | real anchor | status | note | row |
| --- | --- | --- | --- | --- |
| T-B1 / R-B8 | `scripts/global/g5.sh:20` `--first-year 2024` | verified | overrides the export_onnx default (2021, "audit S3-02") and calibrates the ONNX export on locked years | s1.01 |
| T-B1 | `scripts/global/g4.sh:48` balloon pairs `--last-year 2025`; `:57` scoring 2024-25 | verified | old G4 pipeline, retired, still runnable | s1.02 |
| T-B1 | `scripts/global/rebuild_bench.py:16` `YEARS = (2022, 2023, 2024)` | verified | dev_cases.csv also holds 2024 rows (0ke filtered them) | s1.03 |
| T-B1 / S-B6 | `tempest/generator/train.py:1388` `max_year or 9999` | verified | no default cap | s1.04 |
| T-B1 | `tempest/scoring/score.py:242` `held` = last val year | partly | a risk only if the data file carries 2024+ val years | s1.05 |
| T-B1 | `scripts/global/g_common.sh:15-19` | wrong (not a leak) | it already refuses `TEMPEST_FINAL_GLOBAL` and locked 2026 data unless `ALLOW_LOCAL=1` | none |
| S-B6 | `holdout.py` (kit: `holdout.py:17,49-60`) | fixed | `tempest/geo/holdout.py` `check(max_year=)`; split untouched | s1.06 |
| G-B4 (kit Grace spec) | 15 tracked `scripts/global/*.slurm` with `#SBATCH --account=<number>` | verified | breaks the "no allocation numbers in files" rule; history keeps the old lines | s1.08 |
| T-B7 | 2024 bench npz | partly | follows from rebuild_bench YEARS; old files stay (no deletion), new builds skip 2024 | s1.03 |
| s1.07 scan | all `scripts/`, `tempest*/`, `*.sh`, `*.slurm` | done | every 2024-26 hit classified in `docs/plans/V3_YEAR_SCAN.md`; score/sonde/train/holdout refuse centrally, so retired V2 scripts cannot score locked years | s1.07 |
| T-B8 | `scripts/final_test_global.sh` | wrong (missing) | does not exist; the kit's plan to write it for a 2024-25 test is dropped (locks) | none |

## Training and infrastructure (B, H, T)

| kit id | real anchor | status | note | row |
| --- | --- | --- | --- | --- |
| B1 | kit: `tempest/data/to_heights.py`; real: `tempest/profiles/to_heights.py` | unverified (path wrong) | check whether t2m smears 10-200 m inversions when profiles are put on heights | s1.40 (diagnostic first) |
| B2 | `tempest_arknet/gram_output.py:224-239` night BLH | unverified | read `boundary_layer()`; the 0s6 clim table already covers part of this | s1.18 / s2 |
| B3 | `tempest_arknet/gram_output.py:413` passes `hypot(mean u, mean v)`; `mean["speed"]` at line 311 | verified | vector-mean speed is lower than mean speed when directions spread, so BLH comes out too low | s1.18 |
| B4 | `train.py` `depart_scale_smooth` | wrong (not live) | the default is `{}` (off); the ramp idea is an opt-in row | s1.42 |
| B5 | `scripts/global/rebuild_user_score.py:26-29` WMO tropopause | unverified | read and compare with the 2 K/km WMO rule | s1.43 (diagnostic) |
| B6 | `tempest/generator/s25_losses.py:51,82` `1e-8` | verified (fp16 / bf16 only) | harmless in fp32; s25 uses bf16 autocast on CUDA (`s25_models.py:32`) | s1.17 |
| H1 | `train.py:1052-1069` `if train_only … elif init_widen` | verified (logic) | with both set the widen is skipped and the strict-false load still fails on shape | s1.19 |
| H2a | `add_solar_feature.py:32-33` | verified | polar night: `H0 = 0`, so `night = mod(H, 2pi)` jumps from about 24 h to 0 at local noon | s1.15 |
| H2b | `add_cloud_clim_feature.py:78-79` refuses overlay sources | intentional | refusing is deliberate; chaining is a feature request | s1.16 |
| H3 | `tempest/generator/model.py:287` `torch.randn`, `:322` `torch.einsum` | verified | random draws inside the graph block a deterministic static-INT8 export; the fix is to pass noise in | s1.44 / s2.03 |
| T-B2 | `train.py:1356` save only at the end | verified | no resume | s1.12, s1.13 |
| T-B3 | 15M-row training locally | true | plan sends it to Grace | g.04 |
| T-B4 / T-B5 | `--amp` flag, RNG isolation | unverified | check what train.py does on CUDA today | s1.63 |
| T-B6a | `MemFree` | verified | only in `scripts/cpu_x2_ftnest_members.sh` | s1.10 |
| T-B6b | BLAS caps | partly | `scripts/cap_cpu.sh` sets OMP only | s1.11 |
| T-B6c | `scripts/global/f1a_train.py` CPU only | verified | no cuda use in the file | s1.46 / g.05 |
| H-B1 | `--partition=cpu` in 9 slurm files | true on Grace only | Grace CPU partitions are `short` / `medium` / `long` | s1.60 |

## Upper air (U-B)

| kit id | real anchor | status | note | row |
| --- | --- | --- | --- | --- |
| U-B1 | `tempest_arknet/api.py` high-elevation splice overwrite | unverified | read api.py near the 18 km splice; test a site above 183 m | s1.46 |
| U-B2 / U-B5 | gravity and Earth radius | partly | `thermo.gravity_wgs84` exists (`tempest/profiles/thermo.py:44`); `R_KM = 6371.0` in `tempest/geo/statics.py:18` and `RE = 6371008.8` in `tempest/ingest/era5_ml.py:20` are both mean radii, which is right for geopotential height and great-circle distance. Only a real third radius would be a bug | s1.14 |
| U-B3 | `upper_f1a.py` ridge drops pre-2005 u, v | unverified | `tempest/output/upper_f1a.py` exists; read the mask logic | s1.46 |
| U-B4 | O3 06/18 UTC step | unverified | read `upper_f1a.py:81-87` | s1.46 |
| U-B6 | f32 cache size | unverified | measure the cache size from `scripts/global/f1a_cache.py` | s1.31 |

## Statics (S-B)

| kit id | real anchor | status | note | row |
| --- | --- | --- | --- | --- |
| S-B1 | missing z0, coast normal | unverified | check `fetch_statics.py` / `tempest/geo/statics.py` | s1.45 |
| S-B2 | 15 km grid vs station offset | unverified | | s1.45 |
| S-B3 | non-recursive `base_npz` | unverified | | s1.20 |
| S-B4 | static clim wind in oro flow | unverified | | s1.45 |
| S-B5 | station-shape zero fallback cliff | unverified | I8b is the replacement | s1.33 |

## Day-of-launch and Mode F (D-B)

| kit id | real anchor | status | note | row |
| --- | --- | --- | --- | --- |
| D-B1 / D-B2 | `tempest/calibrate/engmf.py` (M=1, `inv()`, hybrid update) | unverified | `engmf.py:48` uses `einsum` with `Si`; check how `Si` is formed | s2.09 |
| D-B3 | "stale observe_pad" | wrong for this branch | 0sab (10-14 km taper) PASSED and is the default; 0sa (Gaspari-Cohn) FAILED. Check only whether P, rho, a, RH are recomputed after the update | s2.09 |
| D-B4 | `tempest_arknet/nearterm.py:138` `apply_latest_metar` taper | unverified | check the taper for a hard-coded region | s2.09 |
| D-B5 / D-B6 | Mode F observe hook, high-elevation 50 hPa crash, constant sp | unverified | | s2.12 |
| D-B7 | optional RA77i | n/a | | parked |
| D-B8 | `tempest/output/global_atmosphere.py:35` `CHAIN_STEP_SEED = False` | intentional | opt-in by design (audit S2-001); a default flip needs a DEV row | s2.12 |

## Rocketry and runtime (R-B)

| kit id | real anchor | status | note | row |
| --- | --- | --- | --- | --- |
| R-B1 | torch imports in the runtime path | unverified | `sys.modules['torch'] = None` test will show it | s2.02 |
| R-B2 | `export.py` altitude in m MSL | verified (the code says so) | the file itself asks "check whether the importer expects AGL"; check against OpenRocket's format | s2.06 |
| R-B3 | no RASAero II exporter | true | new feature | s2.07 |
| R-B4 | dry hydrostatic in `tempest_arknet/certify.py` | unverified | | s2.10 |
| R-B5 | no e-process upper bound | true | new feature; the Wilks bound comes first | s2.11 |
| R-B6 | US76 tail / Dryden | partly | 0s5 already made Dryden exact Nyquist (default) | s2 |
| R-B7 | `tempest/export_onnx.py:97-99` `quantize_dynamic` | verified | static INT8 is an opt-in addition, not a removal | s2.03 |
| R-B8 | `tempest/output/atmosphere.py:36` `M_CAL = 199` padding | verified (exists) | whether it is a defect depends on the P-06 result | s2.04 |

## Kit paths that do not exist on this branch

`docs/WEAKNESSES.md` (real: `docs/results/WEAKNESSES.md`), `scripts/final_test_global.sh`, `scripts/global/score.py`
(real: `tempest/scoring/score.py`), `tempest/upper*` (real: `tempest/output/upper_f1a.py`), `tempest/data/to_heights.py`
(real: `tempest/profiles/to_heights.py`). New kit scripts named in the plan (`stream_v3_era5_l137_cache.py`,
`eval_d24_iagos.py`, `eval_igra_blh.py`, `add_i8b_loo_clim.py`, `build_knndm_folds.py`, `eval_upper_truth_ak.py`) do not
exist yet. They will be written fresh as repo scripts with self-tests.
