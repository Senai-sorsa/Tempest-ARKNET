# scripts

Run by hand. Naming: `phase*.sh` / `p35_chain.sh` / `whead_chain.sh` queue GPU jobs one at a time (they wait for a free GPU and skip finished stages; never edit a running one).

| Script | Purpose |
|---|---|
| `compare_headline.py` | two headline CSVs -> per-cell table and the phase pass rule |
| `physics.py` | wind-shear and lapse-rate percentiles, samples vs truth |
| `coupling_check.py` | correlations between variables / heights, samples vs real cases |
| `gust_check.py`, `soak_check.py`, `whead.py`, `index_bakeoff.py` | Phase 3 item checks |
| `p4_probe.py`, `p4_modeP.py`, `p4_modeP_baseline.py` | Phase 4 API probe and past-date mode |
| `ridge_check.py` | offline choice of the balloon-correction smoothing (rejected) |
| `phase2.sh`, `phase2_variant*.sh` | build + train + calibrate + score one variant (`VAR=name`, config `configs/generator_<name>.toml`) |
| `cap_cpu.sh` | source before launching a job: pins the shell to 12 CPUs |
| `run_logger.cmd` | one pass of the forecast logger (for a scheduler) |

## Prefix index (added 2026-12-21, V3 0wl)

The table above covers the Phase 2-4 scripts only. Most of the ~700 files follow a prefix. Each script's first
docstring or comment line names its plan row; search MASTER_PLAN §7 for that id.

| Prefix | Count | What |
|---|---|---|
| `global/` | ~290 | V3 global work. `v3_*` = sprint rows (s1.xx), `rebuild_*` = bench, experiment runner and scoring, `fetch_*`/`build_*`/`add_*` = data build, `f1a_*`/`g3_*`/`g4_*`/`g5_*` = global stages |
| `queue/` | 2 | shared helpers for GPU queue scripts (`lib.sh`), with `selftest.sh` |
| `ap_*` | ~90 | "Downloads to do" / A-list jobs (downloads, builds, scoring passes) |
| `gpu_*` | ~70 | GPU job wrappers for New_Plan rows (one row per script; the row id follows the prefix, e.g. `gpu_au11_*`) |
| `cpu_*` | ~55 | CPU job wrappers, same naming as `gpu_*` |
| `il*_*` | ~25 | IL-row checks (issue list in New_Plan) |
| `s25_*` | ~12 | New_Plan §25 arm runner and its steps (configs in `configs/s25/`) |
| `gw_*`, `gust_*` | ~20 | ground wind and gust benchmarks (M5, W8) |
| `fetch_*` | 8 | small one-off downloads |
| `phase*.sh`, `p35_chain.sh`, `whead_chain.sh` | | V2 phase queues (see the table above) |
| `ledger_build.py`, `ledger_report.py` | 2 | paired-change ledger and the pattern report (`docs/results/LEDGER_REPORT.md`) |
| `ideas_refresh.sh`, `evidence_export.py` | 2 | one command that rebuilds ledger, plan rows, chat check and report; copies the evidence to `docs/results/evidence/` (Earth-GRAM text blanked); `evidence_export.py --scan FILE` checks a file before it is shared |
| `ideas_intake.py` | 2 | takes an outside idea list (JSON or a markdown table) into `docs/ideas/ideas.jsonl`: refuses ideas with no known issue id, holds duplicates, prints draft plan rows; dry run unless `--apply` |
