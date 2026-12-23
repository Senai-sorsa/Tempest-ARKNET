# Notes for code reviewers (read before reporting bugs)

Every item below has been reported before, checked against the code (and usually a test), and found to be a
**deliberate choice or a known, documented limit, not a bug**. Please do not report these again. Spend the review
on finding *other*, real bugs. If you think one of them is still wrong, give a concrete input that produces a
wrong output or a crash. Restating the general concern is not enough.

## Global mode (G stages, `scripts/global`, `tempest/geo`, `tempest/scoring/spatial.py`)
1. **Holdout lock.** `tempest.geo.holdout.check` refuses locked places and valid times >= 2026-07-01. It is
   switched off only when `TEMPEST_FINAL_GLOBAL=1`, which is for stage G6 alone. That switch is the design,
   not a bypass. An opt-in `max_year` makes the year limit stricter. Every G-stage reader runs `check` (`global_store.points/month/extra/hres`, `balloon_cov.pairs`).
2. **2024 and later are locked for the final test.** V3 work fits on years up to 2021 and judges on 2022-23. Older code
   still allows fits up to 2023: `tropo_clim.fit` refuses only `last > 2023`, on purpose.
   `tempest/scoring/score.py --first-test-year` overrides `val_years` on purpose (walk-forward windows).
3. **The global store is daily (one UTC hour per day).** This was measured. It is a broad prior and a RAM limit;
   the regional boxes stay hourly. It is not a sampling bug.
4. **`train.py` `store_dtype = "cpu" / "cpu_fp16"` does not pin memory.** Pinning a whole multi-GB host store
   doubles RAM or fails, so batches go host -> GPU per step on purpose.
5. **`scripts/concat_npz.py` drops `fill_top_idx`.** Only `fill_mask` reads it. That flag was tested and dropped
   (L3-43, neutral), and no global config turns it on.
6. **`spatial.subset` / `regroup` use `dict(np.load(...))`.** Their inputs are always full files, never overlay
   files. This is a known shortcut, not a live bug.
7. **`statics.py` uses the nearest 0.25 deg cell and has no Koppen class.** This is a documented shortcut in the
   docstring.
8. **`tropo_clim.tropopause_rows` falls back to the coldest level in 5-20 km** when no level meets the WMO 2 K/km rule.
   That fallback is intended.
9. **Launcher `DRY=1` runs print commands and write only done-files or seeded configs.** `g5.sh` uses G4's
   default model name in a dry run before G4 exists.

## Model and calibration
10. **`Sampler._activate` skips `set_active` for overlay / residual checkpoints.** Those networks have their own
    inputs. A mismatch crashes on shape at normalisation, which is the guard; it never fails silently.
11. **The w head runs before `to_site`.** It was trained on grid-elevation profiles, so it must see them.
12. **`clim_u_d5000` is the absolute wind at 5 km AGL.** `l3_overlay._cols` sums the steps.
13. **`l3_overlay` slope_ew has no cos(lat).** It is left that way so loop-3 results stay comparable. The global
    `statics.py` uses metric slopes.
14. **The calibration stack order is fixed and non-commutative.** Every map is fitted in that order.
15. **p, rho and a are recomputed from the final T, RH and surface pressure** (`api.atmosphere_set`, `engine.py`,
    `_core.thermo_column`). Post-hoc calibration does not break the gas law or hydrostatic balance in the tool.
16. **The default pool's joint structure comes from the Schaake shuffle, not a Gaussian copula.**
    `couple(method='gaussian_copula')` is opt-in and documents that it loses tail dependence. The low
    co-extreme rate is a known limit (plan item G3b), not a code bug.
17. **Zero surface-pressure spread is a known modelling limit.** It is not a code bug.
18. **Off-by-default flags are of two kinds.** V3 repairs that passed their test wait for adoption (see `TRIED.md`).
    The following are rejected experiments kept as opt-ins. Do not recommend turning them on:
    trust blend, PIT recal alone, shear patches / shear losses, seasonal widths beyond RH and surface, median
    shifts, 8-seed ensembles, token generator, driver interactions, Chronos-2 indices, Student-t noise, ctx_sep,
    SIREN w0 = 15, w768, terrain overlay, fill_mask, Sobol noise.

## Package layout and runtime
19. **Four packages on purpose:** `tempest` (training and output), `tempest_weather` (V1, numpy-only runtime),
    `tempest_weather_v2` (V2 site tool and the CLI) and `tempest_arknet` (the public API now). The copied numerics are parity-tested (`tests/test_tool_parity.py`), and the
    shared sites are guarded by `tests/test_sites_agree.py`.
20. **`tempest/output/atmosphere.py` is a scripts-only dev copy.** The V1 runtime path is `_cut` in
    `tempest_weather/api.py`.
21. **Python >= 3.12 is required** (`pyproject.toml`), so newer f-string syntax is valid.

## Geometry and flight
22. **Dryden turbulence is built on an altitude grid.** There is no airspeed division, altitude is clamped to
    >= 2 m, and the 10 m wind is floored at 0.5 m/s.
23. **Winds are handled as u, v everywhere.** No raw wind angle is interpolated across 360/0, and the roughness
    sector lookup is `((deg + 15) % 360) // 30`.
24. **METAR VRB keeps the speed out on purpose,** because a speed with no direction cannot condition a vector
    wind. dddVddd is parsed. Karman steps are speed only.
25. **These are all correct:** the terrain weight `cos(radians(90 - i*0.25))` is cos(lat); the store grid indices
    equal the point coordinates; `arccos` distances are fine at a 1 deg radius in float64; `gc_deg` is periodic
    in longitude; the int16 `sp` range covers every surface, and encoding raises when a value is out of range.
26. **The acoustic tracer is flat-Earth by default.** Curvature is the opt-in
    `AcousticRayTracer(earth_flattening=True)`.

## Versions and recent additions
27. **`tempest_arknet.MODEL_VERSION = "1.001"` is a model release label, not the pip version.** PEP 440 would
    normalise "1.001" to "1.1", so `pyproject.toml` keeps its own version.
28. **`train.py` `derived_weight` defaults to 0.** It is an opt-in loss term under test, so the default
    training is unchanged.
29. **`ROADMAP.md` is the plan this code is built towards.** Results and logs are in
    `docs/results/` and `bundles/`. Only locked years, held-out places, Earth-GRAM values, MERRA-2 data and large files are left out.

## From the 2026-12-01 blueprint review (reported as bugs; checked; not bugs, or only partly)
30. **`energy_score` `.norm()` NaN gradient on equal members** (`tempest/generator/model.py`). The gradient of a
    norm is NaN only when two members are exactly equal. With continuous noise inputs that has probability 0.
    Adding an eps inside the norm would change the training loss, so it is left as is. Not a bug in practice.
31. **"Double ice-to-liquid RH conversion" on the live forecast path** (`tempest/output/global_forecast.py`). The
    live path converts once, not twice. (The offline HRES path in `modeF_global.hres_month` did convert twice; that
    part was real; the main line now has an opt-in `fix_rh=True`.) Only the source model's RH convention is uncertain. Partly.
32. **"Unfair `crps_ens`" (1/M^2 sorted formula) in `modeF_global_eval`, `--tail` and `scoring/mc`.** That is the
    standard ensemble CRPS, not a bug. It is biased only when ensembles of *different* sizes are compared in one
    table; for that, use the fair CRPS. Partly.
33. **"Leap-year 31 Dec (doy 366) wraps to 1 Jan"** in `score.py`. The grouping key `year*1000 + round(angle*365.25)`
    can put 31 Dec and 1 Jan of the same year in one group. That is a low-impact grouping edge, not wrong scores.
    Partly; it will use the real date where one is available.
34. **"Edge-case crashes" listed together (`di_error_fit`, `pit_recal.fit`, split year <= 1970, drivers).** Only the
    `pit_recal` NaN case was real, and it was already known before the review. The others are unconfirmed. Partly.

## Added 2026-12-10 (by design; see docs/TESTING_AND_RESULTS_2026-12-10.md)
35. **`tempest/output/stack_atmosphere.py` adds `scripts/global` to `sys.path`** to reuse the bench code, so the
    runtime and the bench are the same code (checked: max difference 0.0). Moving it into the package is a freeze item.
    It needs `models/global/bundle_v3_gx22k`, which is not on this branch, so its test skips here.
36. **`StackAtmosphere` away from a balloon station returns the raw generator.** RV1 V3 and CM1c need a station
    climatology; there is none off-station. This is the documented behaviour, not a silent fallback.
37. **`features.FEATURES` is a module global.** One test changed it and leaked into later tests; that test now restores
    it. The global itself is the existing design.
38. **Tests that need `data/` or `models/` skip or fail on this branch**, because those files are not published here.
    The number was not counted again on 2026-12-23.
39. **Absolute Earth-GRAM numbers are withheld** (`[GRAM value withheld]`). Comparisons are ratios or differences only.
    Earth-GRAM itself is not on this branch.
40. **The scripts' year checks refuse 2024-2026 scoring and any 2026 read** unless a final-test flag is set. These are
    deliberate locks for an unbiased final test, not bugs.
41. **`docs/plans/MASTER_PLAN.md` §7 mixes a table (rows 0eq on) and bullets (older rows).** The format changed on 2026-12-08.

## Added 2026-12-12 (by design; see docs/TESTING_AND_RESULTS_2026-12-12.md)
42. **Two known examples of item 38** (`test_coherence_fine::test_fine_retie_api_off_by_default_and_exclusive`,
    `test_0m9_subgrid_t::test_subgrid_t_needs_raw_wind`): they load model assets that are not published here. Both passed
    in the full tree on 2026-12-12.
43. **Scores are pooled over all bench stations.** A pooled gain is not proof that a piece helps everywhere. The transfer
    tests by latitude band were run (rows 0o2, 0o3): a band with no fit stations loses .4-1.2 points in some cells.

## Added 2026-12-23 (known and listed; see docs/results/report-2026-12-23.md)
44. **The wind is constant below 10 m** and a straight line from 10 to 50 m. Known limit G1, row s1.210.
45. **The api loads an older model than the recipe described in the documents.** Known, P1.
46. **The default top is 30 km,** although the chain reaches 80 km and above. Known, P4.
47. **The V3 repairs are off by default** (for example `GLOBAL_REORDER`, `STRAT_TAILS`). That is a project rule: off means
    unchanged output, bit for bit. No single setting turns on all of them yet (P2).
48. **The 10 m wind has almost no daily cycle** in the served model. Known fault G0, row s1.217. A cause or a fix is welcome.

Full verdict tables: `docs/reviews/triage/*.md`, `archive/docs/GEMINI_BUGS_2026-11-09.md`,
and `archive/New_Plan.md` sections 28.12-28.13.
