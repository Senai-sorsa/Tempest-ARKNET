# tempest: the core package

One subfolder per pipeline stage. Each `__init__.py` starts with a one-line description; the list below repeats it.
The full repo map is `REPO_MAP.md` at the root.

| Subfolder | Stage | What it does |
|---|---|---|
| `ingest/` | Phase 1 | downloaders and parsers (ERA5, IGRA, indices). Raw files go to `data/raw/` and are never edited |
| `profiles/` | Phase 1 | raw ERA5 to above-ground profiles |
| `scoring/` | Phase 2 | CRPS, energy, variogram, PIT and coverage; data splits; the climatology baseline |
| `analogs/` | Phases 3-4 | analog engine (baseline and fallback) |
| `drivers/` | Phase 4 | ONI, QBO and driver draws |
| `forecast/` | Phase 4 | forecast and past-date correction |
| `nearterm/`, `past/` | Phase 5 | near-term model pool; exact past dates |
| `generator/` | Phase 6A, V3 | neural generator: model, loss, training loop (`train.py`, all levers and defaults in `DEFAULTS`), sampling |
| `calibrate/` | Phase 6 | station transfer, reorder, conformal scaling |
| `output/` | Phase 7, V3 | router, output files, `global_atmosphere.py` (shipped path), `v3_post.py` (recipe post-processing) |
| `runtime/` | V3 s2.02 | torch-free runtime pieces (onnxruntime + numpy) |
| `geo/` | global | location encodings and static fields |
| `gust/` | Phase 3 | peak-gust module |
| `ops/` | ops | daily forecast logger |
| `runinfo.py` | V3 0wl | run records for every script (`data/kit/runs.jsonl`); off with `TEMPEST_RUNINFO=0` |
