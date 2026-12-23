# Progress log: site-elevation correction (handover HANDOVER_2026-12-01_site_elevation.md)

Append-only. One block per iteration. A fresh agent resumes from the last block.

## Iteration 1 — 2026-12-01 00:20 CST — baseline and housekeeping

**Test counts before any change** (`.venv/Scripts/python -W ignore -m pytest <file> -q`):

| File | Passed |
|---|---|
| tempest_arknet/tests/test_tempest_arknet.py | 20 |
| tests/test_global_stages.py | 19 |
| tests/test_au9_rh_shift.py | 1 |
| tests/test_gemini_fixes.py | 22 |
| tests/test_lapse_map.py | 4 |
| tests/test_review_fixes.py | 7 |
| tests/test_tool_forecast_mode.py | 9 |
| **total** | **82** |

**Baseline sha256** (must be unchanged at the end):

```
1ef3d5d5e1cb85e572d20d12369266ec732cd884639fc172aed31332191281ee  data/kit/global_model.npz
2038c5ed389e4877114ad448a3459131a8c958cc3ca4062ce5a93eb35304a105  data/kit/global_model_info.csv
ec98111e47e984a264f8883ab5afd89b0b25787b7abda614ebdc20b7db39af0a  docs/results/global_gram/cases.csv
78a2146182bec19bc97d3f6774daf59bafb1bc6ea12a99ae22c385f1e07058f3  docs/results/global_gram/paired.csv
c2ec26c45d5d824d58a24ec93b96f1e552f774f5a26b59e4e37deba3cb460830  docs/results/global_gram/scores.csv
77e3d92e198429709bfeaf079bdfdcf0c518cfe46b14ea9661325a4f0a3a9698  docs/results/global_gram/stations.csv
```

**Default-output reference:** `data/kit/site_elev/ref_default_iter1.npz` (made by `data/kit/site_elev/make_ref.py`):
3 runtime queries (Tenerife 2024-03-01 12Z n=199 seed 3; (40,-105) 2025-07-15 00Z n=250 seed 0; (-75,0) 2027-01-15 n=50 seed 7)
and one API query (Tenerife, tz=UTC, n=30 seed 5). Took 12 s including the model load, so per query ≪ 1 s.

**Facts found:** nothing under `tempest/` imports `tempest_weather` (only comments) → the global shift goes in `tempest/` (safe default, `_core` untouched).
`cmd_model` ignores `--limit` today. Truth npz has RH (and p), so RH can be scored.

**New work directory:** `data/kit/site_elev/` (all new large outputs go here).

Snapshot 1 at `C:/Users/Senai/Tempest-ARKNET_backups/site_elev_20261201_0015/`; state: baseline recorded, no code changed yet.
Snapshot script: `sh data/kit/site_elev/snapshot.sh` (from the repo root; prints the new directory).

## Iteration 2 — 2026-12-01 00:35 CST — diagnose + harness

**Diagnosis (baseline percase, all 704; `data/kit/site_elev/scores/baseline_all/percase.csv`), model T bias by band:**

| Station | dz_ground | T 0-1 | T 1-5 | T 5-12 | T 12-18 |
|---|---|---|---|---|---|
| Tenerife | +690 | -3.64 | -5.05 | -5.40 | -0.35 |
| Réunion | +478 | -3.35 | -2.82 | -3.26 | -0.96 |
| Durban | +296 | -1.05 | -2.49 | -2.57 | -0.21 |
| \|dz\|<150 group | | -0.82 | -0.99 | -0.45 | +0.54 |

The cold bias is **through the whole troposphere**, excess ≈ LAPSE·dz (Tenerife ≈ 4 K excess for 690 m → 4.5 K expected).
→ **V3 (re-index by altitude) is the main candidate**; V1 can only fix 0–1 km. GRAM/clim do not show this excess.
Also found: Rothera AYM00089062 has dz +336 m (4th largest); added to the per-station list.

**Harness changes** (`scripts/global/earthgram_global.py`, defaults unchanged):
- `model`: `--model-out NAME` (under data/kit), `--full` (all 179 cols, key `x` + `names`), `--limit` now honoured, `--site-elev` (+ `--site-shift`) passes the station elevation to the runtime.
- `score`: `--model-file`, `--outdir`, `--years`, `--percase` (writes percase.csv: CRPS and bias per case/var/band/source). Year filter applied after the clim bank, so the clim draws are the all-years draws.
- Check: plain `score --outdir data/kit/site_elev/scores/baseline_all` → scores/paired/stations/cases.csv **byte-identical** to docs/results/global_gram (cmp). Score takes 44 s.

**New code:** `tempest/output/site_shift.py` (`apply(phys, dz, method)`, `"fade1500"` = `sample.to_site` = V1; `"reindex"` = V3 with `t_below` std/own and `wind_below` hold/log).
Self-check: fade1500 vs `tempest_weather._core.site_shift` max |diff| = 0.0 (scalar and per-row dz); reindex finite, RH in [0,100], sp>0 for dz ∈ {±1500, ±700, 0}.
Offline driver: `scripts/global/site_elev_variants.py run <V> --years 2024` → `data/kit/site_elev/scores/<V>_2024/` + `<V>_2024_summary.md`.

**Running:** `earthgram_global.py model --full --model-out site_elev/global_model_full179` (background, log `data/kit/site_elev/full179_run.log`), ~2.5 min / 100 cases.

#### Iteration 2 — tests (00:25)
- `tests/test_global_stages.py` + `tempest_arknet/tests/test_tempest_arknet.py`: 41 passed (incl. new `test_site_shift_pure`, `test_global_atmosphere_elevation`).
- Waiting on full-179 run (bloab6jew) before the 2024 variant sweep.

#### Iteration 3 — 2024 variant sweep (tuning year only) (~00:50)
Full-179 run: u, v, T identical to `global_model.npz` (max diff 0.0). Summaries: `data/kit/site_elev/scores/<V>_2024_summary.md`.

| variant | T 0-1 | T 1-5 | T 5-12 | worse cells | Tenerife | Réunion | Durban | Rothera | dz corr | overall | >GRAM | >clim |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V0 | – | – | – | – | 3.224 | 3.279 | 4.062 | 3.600 | 0.58 | 3.6098 | 32 | 20 |
| V1 fade1500 | −0.127 | −0.042 | −0.002 | none | 3.042 | 3.078 | 3.992 | 3.557 | 0.45 | 3.5956 | 31 | 20 |
| V2c const | −0.132 | −0.080 | −0.005 | none | 2.978 | 3.032 | 3.952 | 3.564 | 0.40 | 3.5917 | 30 | 21 |
| V2p pbl | −0.132 | −0.053 | −0.003 | none | 3.032 | 3.051 | 3.978 | 3.557 | 0.43 | 3.5942 | 31 | 21 |
| V3 reindex_all | −0.119 | −0.119 | −0.146 | none (v 0-1 +0.028 [−0.002, +0.067]) | 2.553 | 2.730 | 3.903 | 3.646 | 0.03 | 3.5724 | 33 | 23 |
| V3own | −0.105 | −0.119 | −0.146 | none | 2.580 | 2.731 | 3.916 | 3.659 | 0.06 | 3.5736 | 32 | 23 |
| V3log | −0.119 | −0.119 | −0.146 | none | 2.551 | 2.741 | 3.908 | 3.661 | 0.04 | 3.5729 | 33 | 23 |
| **V4 reindex (T/RH only)** | −0.119 | −0.119 | −0.146 | none (winds bit-identical) | 2.600 | 2.729 | 3.907 | 3.599 | 0.05 | 3.5742 | 31 | 24 |

GRAM / clim station means: Tenerife 2.560 / 2.456, Réunion 2.875 / 2.874, Durban 3.833 / 3.739.

**Decision (2024 only): DEFAULT = "reindex" = V4.** Re-indexing removes the troposphere-deep cold bias (dz corr 0.58 → 0.05; T gains in every band through 12 km), which the fade / const / pbl rules cannot (they only move ≤ 1.5 km). Re-reading the winds (V3) adds only tie-level u gains, puts v 0-1 km at the edge of significantly worse, cuts u/v 0-1 cov90 by 0.02–0.03 and makes Rothera worse; V4 keeps the winds as the model gave them. "own" lapse and "log" winds add nothing. Runner-up for 2025: V3 (`reindex_all`). |dz|<150 group mean Δ −0.0045 (max single station 0.062, PSM00091408, dz −46 m, from T below-grid extrapolation).
`site_shift.METHODS` = fade1500, reindex, reindex_all; tests updated (V4 winds bit-identical, V3 = V4 on T/RH/surface).

#### Iteration 4 — closed loop stopped; paused (~01:15)
- Closed-loop run (`earthgram_global.py model --site-elev --model-out site_elev/global_model_elev`) was **killed by Claude Code at 200/704 because the machine was critically low on memory**. Not restarted (system notice: restart only when the user asks). A partial `data/kit/site_elev/elev_run.log` remains; no `global_model_elev.npz` was written.
- Done meanwhile: README explains the "reindex" / "reindex_all" / "fade1500" methods; all 84 tests pass; default output bit-identical to `ref_default_iter1.npz` (runtime ×3 + API: arrays equal, old info keys equal, only the 5 new keys added; new ref `ref_default_iter3.npz`); baseline sha256s unchanged.
- **2025 NOT yet scored** (the one-shot test is still unspent). Docs §7 (comparison, project report, plan, supercomputer notes) are not yet written; they need the 2025 and all-years numbers.
- Remaining, in order: (1) closed loop (or `--limit 16` as a lighter check vs `variants/V4.npz`), (2) one 2025 scoring of V4 (+ V3 runner-up) via `site_elev_variants.py run V4 --years 2025`, (3) all-704 scoring into `docs/results/global_gram_elev/`, (4) docs §7, (5) final report.

#### Iteration 5 — the 2025 test, scored once (2026-12-01 08:28–08:31 CST; log `data/kit/site_elev/scores/scoring_2025.log`)
User approved continuing (30-min loop, job 14e8661b); closed-loop run restarted in background.
Candidate V4 (default "reindex") and the single runner-up V3 ("reindex_all"), each scored once on 2025 (352 cases):

| | V4 (default) | V3 (runner-up) |
|---|---|---|
| T 0-1 / 1-5 / 5-12 / 12-18 km Δ CRPS | −0.112 [−0.253, +0.000] tie / −0.119 better / −0.100 better / −0.048 better | same |
| winds | bit-identical | all ties; u/v 0-1 km +0.012 / +0.019, cov90 −0.04 |
| significantly worse cells | none | none |
| Tenerife base→new (GRAM) | 3.437→2.865 (2.825) | 2.802 |
| Réunion | 3.195→2.776 (2.820) | 2.821 |
| Durban | 3.949→3.962 (3.898) — **slightly worse**; 2025 T 0-1 bias was already +0.91, re-index makes it +2.90 | 3.971 |
| Rothera | 4.019→3.902 | 3.874 |
| |dz|<150 mean Δ (max) | −0.0067 (0.050) | −0.0059 (0.045) |
| dz corr | 0.57→0.23 | 0.57→0.21 |
| overall | 3.6874→3.6557 (GRAM 3.7572, clim 3.7002) | 3.6561 |
| >GRAM / >clim | 32→33 / 26→27 | same |

2025 confirms the 2024 choice: V4 kept as default (equal T, winds untouched, V3's wind 0-1 km coverage drops again).
§5.4 vs 2025: no worse cell ✔; T 0-1 km improves (point −0.112; CI touches 0) ~✔; big-dz stations: Tenerife ✔, Réunion ✔, **Durban ✘ (+0.013)**; |dz|<150 group mean |Δ| 0.007 < 0.01 ✔; dz corr 0.23 < 0.3 ✔; T 0-1 cov90 0.788→0.822 ✔; Tenerife gap to GRAM 0.612→0.040 and Réunion now beats GRAM ✔ (halved).

#### Iteration 6 — closed loop, all-704, docs, final regression (08:28–09:05)
- Closed loop `model --site-elev` (all 704, runtime default): u, v, T identical to offline V4 (max diff 0.0); info site_shift = reindex for all 704.
- All-704 scoring → `docs/results/global_gram_elev/` (new dir). T CRPS 2.155 → 2.054 (GRAM 2.196, clim 2.099); model vs GRAM cells 4/8/0 → 7/5/0; vs clim 1/8/3 → 3/7/2 (still worse: u, v 0-1 km); dz corr 0.65 → 0.21; >GRAM 35 → 37 of 44.
- Docs: comparison §6 item 1 + new §7; project report summary, limitation 2, next step 1; GLOBAL_PLAN decision row (CRLF kept); supercomputer notes §16 item closed + §19 (§18 was already taken by mode F).
- Final regression: 86 passed; default bit-identical vs `ref_default_iter1.npz` (`ref_default_final.npz`); baseline sha256 unchanged (1ef3d5d5, 2038c5ed, ec98111e, 78a21461, c2ec26c4, 77e3d92e).

## FINAL REPORT
**User actions:** (1) read `Questionstoasklater.md` (Durban 2025, choice of default); (2) delete leftovers when no longer needed: `data/kit/site_elev/` (full-179 run, variants, scores, references), the snapshots `C:/Users/Senai/Tempest-ARKNET_backups/site_elev_*`; (3) commit when ready (nothing committed).

**Answer.** The global runtime now takes an opt-in site elevation. The default re-reads each sample's T and humidity at the site's true altitude, leaving winds alone. It removes most of the cold bias at high-dz stations through the whole troposphere: on all 704 cases T CRPS falls 4.7 % (now 6.5 % better than Earth-GRAM and 2.1 % better than station climatology), with no cell worse than before. 2025, scored once, confirmed it except at Durban (slightly worse).

| §5.4 criterion (2025 test) | result |
|---|---|
| no significantly worse cell | ✔ none |
| T 0-1 km improves | ~✔ −0.112, interval [−0.253, +0.000] |
| three big-dz stations improve | ✘ Tenerife ✔, Réunion ✔, Durban +0.013 |
| |dz|<150 group change < ~0.01 | ✔ mean −0.007 |
| tests pass / default bit-identical | ✔ 86 passed / ✔ |
| dz corr < 0.3 (should) | ✔ 0.23 |
| T 0-1 cov90 toward 0.90 (should) | ✔ 0.788 → 0.822 |
| Tenerife / Réunion gap to GRAM halves (should) | ✔ 0.61 → 0.04 / Réunion now beats GRAM |

**New:** `tempest/output/site_shift.py` (fade1500, reindex, reindex_all); `elevation=` / `site_shift=` in `GlobalAtmosphere.sample`, `--elevation` / `--site-shift` CLI; `elevation=` in `tempest_arknet.global_atmosphere` and its CLI; `scripts/global/site_elev_variants.py`; `earthgram_global.py` flags `--model-out --full --site-elev --site-shift` (model) and `--model-file --outdir --years --percase` (score), defaults unchanged.
**Files changed:** tempest/output/global_atmosphere.py, tempest/output/site_shift.py (new), tempest_arknet/api.py, tempest_arknet/__main__.py, tempest_arknet/README.md, tempest_arknet/tests/test_tempest_arknet.py, tests/test_global_stages.py, scripts/global/earthgram_global.py, scripts/global/site_elev_variants.py (new), docs (4 files above), docs/results/global_gram_elev/ (new), this log, Questionstoasklater.md.
**Risks:** winds are not shifted (0-1 km wind still loses to climatology); the shift is a fixed rule that can hurt where the model is already warm near the ground (Durban 2025); |dz| > 1000 m is extrapolation (flagged); `mode="forecast"` (parallel mode-F job) refuses `elevation=`, `"auto"` falls back to climate with a note.

## Follow-up 2026-12-01: site shift in global forecast mode
`tempest_arknet.global_atmosphere(mode="forecast"|"auto", elevation=...)` now applies the same `site_shift.DEFAULT` ("reindex")
to the corrected-forecast samples from the forecast's `ground_m` (api `_forecast_site_shift`), with the climate info keys
(elevation_m, grid_elevation_m, dz_m, heights_above, site_shift, site_shift_note) plus quality flag
"site-shift-unscored-on-forecast" when dz != 0. Elevation is range-checked before the fetch. "auto" no longer skips the
forecast when an elevation is given. No elevation: unchanged output. Not scored (no forecast + elevation cases).
The regional-launch R9 path (`_global_forecast_set`) still uses `_core.site_shift` (fade1500) as before; untouched.
