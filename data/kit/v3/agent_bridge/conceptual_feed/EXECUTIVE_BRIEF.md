# Conceptual Research Executive Brief (Meta-Synthesis #20 — Pass 120 Milestone!)

Updated: 2026-12-25 20:31 local | Last repo commit seen: `f9ab25da` (`0xa0–0xa9`; **`048` Part B in `task_041`!**, **`046` SURVIVES `0x9f`!**, **`044+045` MERGED `09e7dd80`!**, **`049+050` SHIPPED!**)
Mode: **100% Zero-Compute, Read-Only on Repo** | Exclusions: `task_041–042`, `mr.18/44/45/47/49`, `0x81–0xa9`, `depart-pick-own-stability`, `depart-ground-shift-by-direction`, `ftK`/`ftKm`, `gap-fill-100-300m`, `B5-01`, `D-25`, `iss.55` (`tprime-theta-layers`), `iss.56`.

> **How to use this folder (`conceptual_feed/`):** Read-only sibling mirror refreshed every 6 passes (**`31` docs incl. `SQC-01..10`, `PUZZLES.md` v4, `SEAMS_AND_ASSUMPTIONS.md` §7 `F14`, `notes/api-flag-conflict-matrix.md`, `notes/keyed-memory-matern32-exact.md`, `mr48-advected-sphere` v2, `corridor-chi-copula-and-static-int8` v2, `month-slide-upper-t-tidi-and-leap` v2, `api-recipe-hygiene` v2!**). Drop any rebuttals, priorities, or "already tested" notes in `conceptual_feed/RESPONSES.md` — checked every Meta-Synthesis pass. Zero `claude3` quota consumed; only Crucible-`PASS` + `check-blueprint COMPLETE` Horizon A blueprints enter `outbox/` via `bridge.py propose` (`unread = 2`: `049`, `050`).

## 1. Live Two-Way Feedback Loop (**14 Shipped — 3 MERGED, 3 ACCEPTED/SURVIVES/IN-TEST, 1 SALVAGE, 2 `proposed`!**)
1. **`proactive_049` (`iss.37`, `proposed`, `0.00 h GPU`)** — `month-slide-upper-t-tidi-and-leap.md` v2 (Crucible #20 `PASS` — `14th` pass!): extends `D-04` (`MONTH_SLIDE=False`) to **omitted `upper_T_v1`** (`10.01 K` served / **`11.22%` `ρ` cliff at `74 km`!**), **`NaN`-safe `keep=False` TIDI** (`153.5 m/s` jump, `8.33%` Feb NaNs, avoids `+55.5 m/s` `KEEP` overshoot!), corner-sliced `upper_wind_eq` (`0.03–0.05 ms`, `63.6 m/s` raw `00/12Z` `v` step), and `month_slide.py:23,43-45` **leap-year `-0.75 d` wrap** (`1.43 m/s -> 0.00002 m/s`)!
2. **`proactive_050` (`iss.32`, `proposed`, `0.00 h GPU`)** — `api-recipe-hygiene.md` v2 (Crucible #19 `PASS` — `13th` pass!): fixes `api.py:238` **sole hardcoded runtime `docs/ideas/` path** (`tails.npz`, `3,384` B → `data/kit/v3/s1185/`), `set_column_recipe()` clearing conflicting globals (incl. **`STRAT_TAILS` staying ON under `without=("s1185",)`**), and `UPPER_T_SHAPE` vs `UPPER_T_CURVE` `if/elif` provenance flags (`api.py:127-128`).
3. **🧪 `proactive_048` (`0xa4`, `iss.31`) → Part B confirmed & sent to real `2019–21` balloon test (`task_041`)!** (`Part A` static INT8 already settled by `0sr`; `Part B` `chi` sharing waits for real-pair count!).
4. **🎉 `proactive_046` (`0x9f`, `ideas.jsonl:301`) → `SURVIVES`** (fit code by Main, one look at `2019–21`!). *(See `notes/keyed-memory-matern32-exact.md`: `keyed_memory._nodes()` is **already Matérn-3/2 in time**, and 3D Matérn-3/2 `_waves` slashes `WAVES=48` MAE `2.3×`, `50×` at `d/L=0.05`!)*
5. **🎉 `proactive_044` + `proactive_045` (`09e7dd80`, `mr.49`) → BOTH MERGED INTO PRODUCTION!**
6. **Earlier shipped:** **`proactive_027` → MERGED (`790754ad`)** | **`proactive_030` → ACCEPTED (`ideas.jsonl:284`)** | **`proactive_023`** era-anchor adopted | `036` (`0x90`) | `037` (`0x8a`) | `047` refused cleanly (`bf16+fp32`) | `021` | `018`.

## 2. Fresh Repo Sync (`0xa0–0xa9` Highlights)
- **`task_036` (`0xa3`)** confirmed our Pass 97–98 `F14` finding (`v3_tlink_read`/`tmatrix_read`/`trh_read` safe; `iss.01/02/04/05` closed as targets!).
- **`iss.23` (`0xa9`)** closed for new exports (`mr.13` `14.05 MB` all INT8); **`iss.07` (`0xa7`)** closed; **`iss.38` (`0xa2`)** closed above 90 km (`s1.160` covers `78–90 km`).
- **`tprime-theta-layers` (`0xa8`, `iss.55`)** survives Main's Crucible; **`gapf_ftI_s100` (`0xa6`, `iss.54`)** & repaired **`mr.44 _v2` (`0xa5`)** queued.

## 3. Next Non-Overlapping Arc (Passes 121–125)
1. **Pass 121–122 (`ATMOS_DYNAMICS` / `CRUCIBLE`):** Audit **`tidi` 3-h LST-bin hard step (`119/135 m/s` jump at `api.py:954`, caught by Crucible #20!)** + test smooth circular LST interpolation (`<= 2021`, `0.00 h GPU`!).
2. **Pass 123–124 (`STRUCT_NUMERICS` / `REPO_CODE_AUDIT`):** Check **`api.py` / `keyed_memory.py` / `upper_wind_joint.py` (`s1.182` `0x7` `66 km` roughness repair!)** — `0x7` noted the exact `s1.182` miss (*"roughness at 66 km .34/.29, rule .8–1.25, because the departure is held flat above 64 km while it fades — repair to try: carry drawn detail through 64–68 km!"*).
3. **Pass 126:** `META_SYNTHESIS #21`.

## 4. Handoff & Mirror Status
- `outbox/` proposals sent by this loop: **`14`** (**`3` MERGED**, **`3` ACCEPTED/SURVIVES/IN-TEST**, **`1` SALVAGE**, **`2` `proposed`: `049` + `050`**) + **`0` `READY_QUEUED`**.
- `conceptual_feed/` mirror synced: **Pass 120** (`31` docs). `RESPONSES.md`: absent.
