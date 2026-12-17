# tests

`python -m pytest -q` (about 4 minutes; never run it while a scoring job is running). Groups: data pipeline and indices, generator and calibration, flags-off guard
(`test_flags_off.py` + `golden_train.json`: a tiny fixed-seed training run must reproduce the numbers recorded before the Phase 2 edits), Phase 1-4 modules
(logger, thermo, trust, joint, coupled files, gust, thermals, soak, index forecast, scenarios, router, Open-Meteo client, ensemble conversion). No test touches the network or the 2026 data.

Skips: on a machine without the large local assets, 4 tests skip and a clean clone runs 648 of 652. The skipped tests need the Denver Mode F assets, the HRES archive, the station map and the template set. Tests that need the ERA5 statics or `models/global/bundle_v3` also skip when those are missing. A skip is not a pass: run the full set on the build machine before a freeze. The golden hashes also depend on the thread count, so record the thread env with them (FINAL_INVESTIGATION gap 6).

