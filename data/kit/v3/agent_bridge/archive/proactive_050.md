# proactive_050: 0-GPU fix sole docs/ideas runtime path (api.py:238 tails.npz), dual s1177+s1179 flags, and set_column_recipe global clearing (iss.32)

written 2026-12-25 20:30; check it before use

# Blueprint Dossier: `api-recipe-hygiene` v2 (Pass 116 — Repaired from Crucible #19 `d761b0aa`, `iss.32`, 0-GPU)

> **Provenance:** Zero-compute conceptual research loop (`REPO_CODE_AUDIT` Passes 111–116, `notes/api-flag-conflict-matrix.md`), repaired against all 5 findings from **Crucible #19 (`d761b0aa`)**. Fixes **3 verified real defects** in `tempest_arknet/api.py` (`iss.32`): (1) `UPPER_T_SHAPE` (`api.py:855-865`) overwrites `f1a["tcurve"]` (`:858`) from `UPPER_T_CURVE` (`:848-854`, SD at `:850,:852`) while still emitting **both** `s1177` and `s1179` flags (and running `_upper_t_curve()` wastefully); (2) `set_column_recipe()` (`api.py:238`) is the **sole** hardcoded runtime `docs/ideas/` path in `tempest/` + `tempest_arknet/` (`tails.npz`, `3,384` B, absent from `data/kit/v3/`); (3) `set_column_recipe()` (`api.py:234-246`) never clears pre-existing conflicting globals — including **`STRAT_TAILS` staying ON under `without=("s1185",)`** and `STRAT_LINKS` (silently bypassed inside `strat_ext.py:99-101` when `z is not None`!). *(Honest exclusions: `strat_ext.py:111-113` `tails` on `z` is intentional per `strat_columns.py:2-3`; `api.py:879` `"f1a-"` is unreachable defense-in-depth since `:866-868` already catches it; `UPPER_WIND_SPREAD`×`UPPER_WIND_WAVES` `:1153-1164` is untouched to honor `api.py:95-96`'s contract!)* **0.00 h GPU**, zero change on any valid configuration!

## 1. `id_and_title`
- id: api-recipe-hygiene
- title: Fix sole docs/ideas runtime path, dual T-shape/curve provenance flags, and set_column_recipe conflicting-global clearing in api.py (iss.32)

## 2. `target_bottleneck`
- target: iss.32
- gap: `tempest_arknet/api.py` exposes `37` process-global upper-atmosphere constants/flags (`:55-139`) with three verified real defects (`HEAD = d950aa98`): (a) when both `UPPER_T_CURVE` and `UPPER_T_SHAPE` are set, `:855-865` overwrites `f1a["tcurve"]` (`:858`, dropping `UPPER_T_CURVE_SD` from `:850,:852`) while still appending **both** `s1177` and `s1179` flags to `info["quality"]` (contrary to `api.py:127-128`'s documented precedence); (b) `set_column_recipe()` at `:238` is the **only** hardcoded runtime `docs/ideas/` path in `tempest/` and `tempest_arknet/` (`"docs/ideas/upper_levels_2026-12-22/scripts_extremes/tails.npz"`, `3,384` B; no `data/kit/v3/s1185/tails.npz` copy yet, unlike `s1192/{joint_wind_v4,tide_v}.npz` at `:236`); (c) `set_column_recipe()` (`:234-246`) fails to clear pre-existing `STRAT_LINKS` (silently bypassed at `strat_ext.py:99-101` whenever `STRAT_COLUMNS` sets `z`), `UPPER_WIND_SPREAD`, `UPPER_WIND_WAVES`, `UPPER_T_CURVE`, `UPPER_T_SHAPE`, and **`STRAT_TAILS` when `"s1185" in without or not kept["s1185"]`**!

## 3. `thinking_move`
- move: ASSUMPTION_DELETER — Deletes the silent assumption that `set_column_recipe()` isolates the `0–80 km` recipe from prior process-global state and that sequential `if` blocks emit truthful provenance flags; enforces truthful `if/elif` precedence matching `api.py:127-128`, moves the sole `docs/ideas/` runtime file to `data/kit/v3/s1185/`, and clears conflicting globals cleanly through `_RECIPE_WAS` with zero numerical change on valid configs!

## 4. `exact_math_and_mechanism`
- equation: Pure deterministic control-flow / configuration-invariant hygiene (zero numerical formula changes!):
  1. **`UPPER_T_SHAPE` vs `UPPER_T_CURVE` precedence (`tempest_arknet/api.py:848-865`):** Match `api.py:127-128`'s documented contract (*"takes precedence over UPPER_T_CURVE"*) using an explicit `shape_applied` flag: try `UPPER_T_SHAPE` first, and only run `UPPER_T_CURVE` when `not shape_applied` (emitting only the flag of the transform actually applied — never both `s1177` and `s1179`, and never wastefully loading `_upper_t_curve()` when `UPPER_T_SHAPE` succeeds!).
  2. **Copy `tails.npz` & fix `api.py:238`:** Mandatory precondition: copy existing `docs/ideas/upper_levels_2026-12-22/scripts_extremes/tails.npz` (`3,384` B) unchanged to `data/kit/v3/s1185/tails.npz` (matching `data/kit/v3/s1192/{joint_wind_v4,tide_v}.npz` at `:236`), then update `api.py:238` to `"data/kit/v3/s1185/tails.npz"`. *(Keep `strat_ext.py:111-113` untouched — verified intentional per `strat_columns.py:2-3`!)*
  3. **Clear conflicting globals inside `set_column_recipe()` (`tempest_arknet/api.py:234-246`):** Include `STRAT_LINKS=None, UPPER_WIND_SPREAD=None, UPPER_WIND_WAVES=None, UPPER_T_CURVE=None, UPPER_T_SHAPE=None` inside `new`, AND explicitly set `STRAT_TAILS=None` in the `else` branch whenever `"s1185" in without or not kept["s1185"]`! Because `:244-245` restores `_RECIPE_WAS` before snapshotting `new`, both repeated `set_column_recipe()` calls with different `without=` AND `set_column_recipe(None)` restore exact prior process state!
  4. **Defense-in-depth consistency (`tempest_arknet/api.py:879`):** Optionally append `"f1a-"` to `("upper-", "strat-", "balloon-")` (note: unreachable today because `:866-868` already catches `"f1a-bundle-unavailable-balloon-msis-temperature-used"` from `:920`!).
  5. **Explicit non-changes (honesty lock):** Do NOT touch `strat_ext.py:111-113` (`tails` on `z` is intentional) and do NOT add a `ValueError` on `UPPER_WIND_SPREAD`×`UPPER_WIND_WAVES` (`:1153-1164`), honoring `api.py:95-96`'s documented contract (*"`UPPER_WIND_WAVES` runs after any `UPPER_WIND_SPREAD` top-up"*).
- shapes: Zero array/tensor shape changes.
- fixes: FIXES dual `s1177`+`s1179` provenance flags and wasted `_upper_t_curve()` load (`tempest_arknet/api.py:848-865`), the sole hardcoded runtime `docs/ideas/` path (`tempest_arknet/api.py:238`), and unguarded conflicting globals (incl. `STRAT_TAILS` under `without=("s1185",)` and bypassed `STRAT_LINKS`) inside `set_column_recipe()` (`tempest_arknet/api.py:234-246`).

## 5. `code_insertion_point_and_shipping`
- insertion: tempest_arknet/api.py:234-246 (copy `3,384` B `tails.npz` -> `data/kit/v3/s1185/tails.npz` first; update `:238`; clear conflicting globals + `STRAT_TAILS=None` when `"s1185" in without or not kept["s1185"]`), tempest_arknet/api.py:848-865 (`UPPER_T_SHAPE` checked before `UPPER_T_CURVE` so only the applied flag is emitted), and optional `"f1a-"` defense-in-depth at tempest_arknet/api.py:879.
- flag: Always-on hygiene fixing only conflicting/stale global states and provenance flags; every valid existing single-flag or `set_column_recipe()` call stays **bit-for-bit identical**!
- onnx: Zero model/export/ONNX change (`0` ops added).
- bundle_mb: 72.38 MB vs 75.0 MB cap (unchanged — `tails.npz` `3,384` B lives in `data/kit/v3/s1185/`, not inside `bundle_v3/`).
- latency_ms: 131 ms vs 250 ms cap (`data/kit/v3/tier0/mr15_latency_v1.json` served 4-net `130.9 ms`, `s205.json` `131.2 ms`; removes one wasted `_upper_t_curve()` load when both T flags were set!).
- parity: Bit-for-bit identical on every valid configuration; `set_column_recipe(None)` and consecutive `set_column_recipe(...)` calls restore exact prior values including cleared conflicting flags via `_RECIPE_WAS` (`:244-245`).

## 6. `graveyard_clearance`
- nearest: None (`iss.32` architecture hygiene; zero overlap with `CONCEPT_GRAVEYARD.jsonl`).
- difference: Pure fail-clean provenance/path/state-isolation fix (0-GPU, zero numerical change on valid configs), NOT a statistical/model change. Explicitly preserves `strat_ext.py:111-113` (`strat_columns.py:2-3`) and `api.py:95-96` (`SPREAD`+`WAVES`). Zero overlap with `task_037..040`, `mr.18/44/45/47/49`, `0x81–0x9f`, `proactive_046/048`, `iss.55`, `iss.56`, `B5-01`, or `D-25`.

## 7. `falsifiable_prediction`
- metric: Deterministic unit tests (`pytest`): (1) setting both `UPPER_T_CURVE` and `UPPER_T_SHAPE` (valid file) emits `s1179` **only** (no `s1177` flag, no `_upper_t_curve()` call); (2) pre-setting `STRAT_LINKS`/`UPPER_WIND_SPREAD`/`UPPER_WIND_WAVES`/`UPPER_T_CURVE`/`UPPER_T_SHAPE` then calling `set_column_recipe(table)` sets all five to `None`, and `set_column_recipe(None)` restores every prior value verbatim; (3) pre-setting `STRAT_TAILS` then calling `set_column_recipe(table, without=("s1185",))` sets `STRAT_TAILS=None`, and `set_column_recipe(None)` restores it; (4) `set_column_recipe(table)` loads `tails.npz` strictly from `data/kit/v3/s1185/tails.npz` with zero reference to `docs/ideas/`; (5) full existing `tests/` suite passes bit-for-bit!
- flight: Guarantees clean recipe isolation (`mr.21–.25`, `iss.32`), truthful upper-atmosphere `info["quality"]` provenance, and no runtime crash when `docs/ideas/` is excluded from a deployment!
- why: `api.py:238` currently points into `docs/ideas/`, `:234-246` leaks stale process-global flags (including `STRAT_TAILS` under `without=("s1185",)`), and `:848-865` emits `s1177` even when `s1179` overwrote `f1a["tcurve"]`.

## 8. `discriminating_screen_2019_21`
- data: Existing unit test suite (`tests/` + `tempest_arknet/tests/`, synthetic/mock and `2019-21` unlocked fixtures only — zero later years or locked files read, zero downloads, zero training!).
- hours: 0.00 h GPU (`< 15 s` CPU pytest!).
- pass: All 5 deterministic unit-test assertions pass (`test_v3_s1211_column.py` extended to check the cleared conflicting flags), `data/kit/v3/s1185/tails.npz` (`3,384` B) matches source bit-for-bit, and existing `tests/` suite passes with zero regression!
- fail: If any existing repo test intentionally expects `set_column_recipe()` to preserve pre-existing `STRAT_LINKS`/`STRAT_TAILS`/`UPPER_*` globals (none found by Crucible #19), revert that key from `new`.
