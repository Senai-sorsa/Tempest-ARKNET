# results: committed result folders

Small result files from the global stages, committed so they survive outside this machine. Large outputs stay in
`data/kit/` (not in git). Append only: never overwrite a file here, write a new tag.

| Folder | What it is |
|---|---|
| `G1/` ... `G5/`, `G3_v2/`, `G4_v3/`, `G5_v3/` | global stages G1-G5 of `docs/plans/GLOBAL_PLAN.md`; `_v2`/`_v3` are reruns |
| `H9/` | H9 runs (see `docs/plans/MASTER_PLAN.md` §7) |
| `MF_global/` | global mode-F runs; `snapshot.sh` reads `docs/plans/GLOBAL_PLAN.md` |
| `STRAT_strat_v1/` | stratosphere model v1. Do not read (rulebook lock) |
| `realism/` | flight-realism cards and logs (FR-0 / FR-2, MASTER `0lq`, `0ls`) |
| `gates.json` | ONNX fp32 / int8 export check against torch (CRPS, shear, speed, size) |
