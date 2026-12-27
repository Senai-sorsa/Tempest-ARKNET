# `tempest_arknet/api.py` Verified Flag Conflict & Seam Matrix (`iss.32` / `iss.36` — Passes 111–113)

All line numbers and quotes are `[VERIFIED_REPO]` from `tempest_arknet/api.py` (`HEAD = 3ab533df`, zero code edits, zero overlap with `task_032–038` / `iss.55` / `mr.49`).

## 1. Verified Concrete Bugs & Silent Interactions (`iss.32`)

| Location | Flags / Symbols | Exact Behavior | Risk / Fix Hint |
|---|---|---|---|
| `api.py:241` | `set_column_recipe` → `STRAT_TAILS` | Hardcodes `"docs/ideas/upper_levels_2026-12-22/scripts_extremes/tails.npz"` | Non-shipping `docs/` path! Move table into `data/kit/v3/` or bundle manifest. |
| `api.py:234-251` | `set_column_recipe` | Sets `STRAT_COLUMNS`, `STRAT_TAILS`, `UPPER_WIND_JOINT`, `UPPER_WIND_TIDE_V`, `GLOBAL_REORDER` without checking/clearing pre-existing `STRAT_LINKS`, `UPPER_WIND_SPREAD`, `UPPER_WIND_WAVES`, `UPPER_T_SHAPE`, `UPPER_T_CURVE` | Silent double-counting across `25+` mutable process-global flags. Add an explicit exclusivity check or clear conflicting flags inside `_RECIPE_WAS`. |
| `api.py:846-864` | `UPPER_T_CURVE` × `UPPER_T_SHAPE` | When both are set, `:857` **silently overwrites** `f1a["tcurve"]` from `:849` (dropping `UPPER_T_CURVE_SD`), while leaving **both** `s1177` and `s1179` flags in `info["quality"]`! | Provenance lie + silent drop of `UPPER_T_CURVE_SD`; add `elif` or `ValueError`. |
| `api.py:879` | `COLUMN_RECIPE` guard | Checks `"unavailable"` flags starting with `("upper-", "strat-", "balloon-")`; **omits `"f1a-"`** (note `:867` already catches `f1a-bundle-unavailable...` in `_site_columns`, so only post-`_upper_winds` flags hit `:879`, making the two prefix filters inconsistent). | Unify onto a single `("upper-", "strat-", "balloon-", "f1a-")` helper. |
| `api.py:1149-1164` | `UPPER_WIND_SPREAD` × `UPPER_WIND_WAVES` (× `UPPER_WIND_JOINT`) | `UPPER_WIND_SPREAD` (`:1152`) and `UPPER_WIND_WAVES` (`:1158`) stack additively with zero mutual-exclusion guard; `pre[c]` (`:1149`) stores the pre-spread mean wind for `UPPER_WIND_JOINT` (`:1165+`). | Confirm whether `UPPER_WIND_JOINT` replaces or adds on top of `SPREAD`/`WAVES`; guard `SPREAD` + `WAVES` double-counting. |
| `api.py:803` | `SUBGRID_PER_MEMBER` × `STRAT_DETAIL` | `not (per_member and STRAT_DETAIL is None)` — **cleanly guards `keyed-random-not-n-stable:subgrid`!** | Verified merged from `proactive_045` (`09e7dd80`). |

## 2. Verified Launch-Day & Member-Order Seam (`iss.36`)
- `_global_climate_set` (`api.py:665-682`) runs in a clean order: `ga.sample(..., keyed=KEYED_RANDOM)` → `PAD_WIND_SHIFT` → `GLOBAL_REORDER` → `_launch_day` → `thermo_column`.
- `_launch_day`'s `normal_at(tb)` (`api.py:710`) applies `PAD_WIND_SHIFT` consistently, and calls `ga.sample(..., LAUNCH_DAY_NORMAL_N, seed + 1200, elevation=site.elev_m)` **without** `keyed=KEYED_RANDOM` or `GLOBAL_REORDER` (note: dynamic `bundle_v3/generator_int8.onnx` gives batch-size-dependent quantization when `LAUNCH_DAY_NORMAL_N != n`, fixed automatically by `0sr` `generator_int8_static.onnx`!).

## 3. Recommended Minimal 0-GPU Hygiene Order (for `mr.21–.25`)
1. Replace `docs/ideas/.../tails.npz` hardcoded path (`api.py:241`) with `data/kit/v3/`.
2. Replace process-global flags inside `set_column_recipe` (`api.py:234-251`) with an explicit conflict/clear guard (`UPPER_T_CURVE` vs `UPPER_T_SHAPE` at `:846-864`, `UPPER_WIND_SPREAD` vs `UPPER_WIND_WAVES` at `:1152-1164`, and `STRAT_COLUMNS` vs `STRAT_LINKS`).
3. Ship `0sr` static INT8 (`data/kit/v3/s203_onnx/generator_int8_static.onnx`) so `normal_at(tb)`, `Corridor`, and `keyed=True` are immune to batch-size quantization drift (`0.000000` exact).
