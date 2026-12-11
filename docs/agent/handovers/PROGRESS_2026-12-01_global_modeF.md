# Progress 2026-12-01: global mode F (handover `HANDOVER_2026-12-01_global_modeF.md`)

Append-only. A fresh agent resumes from the last block. Rhythm: 30-min improvement loop (`/loop`, ScheduleWakeup ~1800 s),
2-hour backup (session cron job `8c7a7295`, at :13 every 2 h: `sh results/MF_global/snapshot.sh` + restore-point line here).

## Iteration 1 — 2026-12-01 00:20 CST — housekeeping and baseline

**State of the machine (matters for sizing):**
- The GPU is almost full: a user `llama-server.exe` (not ours, left alone) holds 11.4 of 12.2 GB VRAM. About 0.8 GB is free.
  So training must stream batches from host RAM (or run on CPU). The current `train()` puts all rows on the device.
- RAM: 5.3 GB available of 33.6 GB (floor 2 GB). Rows must be sized so fc+obs (+ concat copy) fit: at most ~1 M rows.
- Disk: 115 GB free.
- The site-elevation agent runs **at the same time** (its log: `PROGRESS_2026-12-01_site_elevation.md`). It edits
  `global_atmosphere.py`, `tempest_arknet/api.py`, `__main__.py`, README, `earthgram_global.py`. I stay in new modules until step 12
  and re-read those files and its log before any shared edit (§10).

**Tests before any change (all pass):**

| File | Result |
|---|---|
| tempest_arknet/tests/test_tempest_arknet.py | 20 passed |
| tests/test_global_stages.py | 21 passed (19 in the handover; the site-elevation agent added 2) |
| tests/test_nearterm.py | 3 passed |
| tests/test_review_fixes.py | 7 passed |
| tests/test_tool_forecast.py | 1 passed, 1 skipped |
| tests/test_ur_kit.py | 7 passed |
| tests/test_tool_forecast_mode.py | 9 passed |
| tests/test_gemini_fixes.py | 22 passed |
| tests/test_au9_rh_shift.py | 1 passed |
| tests/test_lapse_map.py | 4 passed |
| **total** | **95 passed, 1 skipped** |

**Climate default reference:** `results/MF_global/ref_climate_default.npz` (script `results/MF_global/make_ref.py`, run with
`PYTHONPATH=.`): 3 runtime queries + 1 API query. It equals the site-elevation agent's `data/kit/site_elev/ref_default_iter1.npz`
exactly (all 4 arrays), so both agents check against the same baseline.

**Facts:** the clim_global table G3 used was not packed (only `clim_fit.log` in pack_home); `clim_2deg.npz` in the bundle is the
blend's quantile table, a different thing. Variant 2 (clim prior) needs a refit on ≤ 2020 (cost: one pass over 30 years of store).

**Snapshot 1** at `C:/Users/Senai/Tempest-ARKNET_backups/modeF_global_20261201_0026/`; state: nothing changed yet.

**Running:** `modeF_global rows --points 30` → `data/train/mfg_rows_p30.npz`, log `results/MF_global/rows_p30.log` (background).

**Plan (from §8):** measure (p30 rows + 2 epochs) → full rows at the size RAM allows → B2/B3/B4 + scoring script
(`tempest/forecast/modeF_global_eval.py`) → reference training (streamed batches) → R7 consistency → 2021 scoring → variants →
copula/coherence → spatial hold-out → gate on 2021 → 2022 once → export → runtime/API/CLI → routing → smoke → docs.

## Iteration 2 — 2026-12-01 00:45 CST — measurements, eval module

- **GPU freed:** the user asked to end their llama-server (Ultron); it is stopped, so 12 GB VRAM is free and the existing
  all-on-device `train()` is fine. (The user's Ultron function now stops the server when its shells close; not ours.)
- **Measured (p30):** rows 239,826 (2016-01-02 .. 2022-12-26, ~34k/yr) in ~18 min, I/O bound (point count barely matters).
  2 epochs: 17.9 s, peak VRAM 0.65 GB, val CRPS 0.4304 -> 0.4205 (`results/MF_global/measure_p30.log`).
- **Rows p100** (~800k rows, ~1.1 GB fc+obs, fits the RAM floor) building -> `data/train/mfg_rows_p100.npz`, log `rows_p100.log`;
  reference training (default 512x3, 30 epochs) queued to start when it is written -> `results/MF_global/ref_p100.pt`,
  log `train_ref_p100.log`.
- **New:** `tempest/forecast/modeF_global_eval.py` (B1-B4, Gaussian/ensemble CRPS, groups lead x var x zone/land/band,
  15-deg cell-block bootstrap, cov90/PIT, copula + shear CRPS, sector hold-out filter, 2022 guard needing `--confirm-test`
  and logging to `results/MF_global/test_scorings.log`, refuses 2026, refuses to overwrite an `--out`).
  `tests/test_modeF_global.py`: 4 passed (synthetic rows; B3 learns a zone bias, ensemble CRPS == closed form, copula
  correlation, end-to-end eval, guards). No shared file edited.

## Iteration 3 — 2026-12-01 00:48 CST — reference, first variants, R7 refactor

- **Reference** `results/MF_global/ref_p100.pt` (512x3, 30 ep, constant lr): best val CRPS (standardised) **0.4012** at
  epoch 10, then overfits (0.4063 at epoch 29). Saved state = best epoch.
- **Dry run of the eval** on p30 rows / 2-epoch model (`results/MF_global/eval_measure_p30/`): already beats B3 at lead days
  1-10 for u, v, T with the bootstrap CI below 0; RH skill vs B3 ~15-23 %. Copula < independent < B2-correlated for shear
  CRPS at almost every lead bin / layer (0-1 km and 1-5 km) -> Q6 favours the copula.
- **Variant 1** (additive opt-in `train(cosine=True)`, CLI `--cosine`, plus `--depth`; defaults unchanged):
  cosine decay, 15 epochs -> `v1_cos15.pt`, val **0.3995** (better than ref, still falling at the end).
- **Variant 2** running: cosine, 15 ep, width 1024 -> `v2_cos15_w1024.pt`.
- **Running:** full 2021 eval of ref (B4 on 2,000 rows, copula) -> `results/MF_global/eval_ref_p100_2021/`.
- **R7 refactor:** `hres_month` now calls the new `levels_to_store(level, u, v, t, r, z, sfc, oro)` (the live path will use
  the same function). Bit-identity checked on 2019-01: all 13 arrays + oro equal (`r7_hres_month_before.npz`).

## Iteration 4 (00:55)
- v3 cosine30 w1024: best val CRPS 0.4009 (overfits from ~epoch 12, val 0.415 at 29). Size sweep done (3 settings):
  ref 0.4012, v1 cos15 0.3995, **v2 cos15 w1024 0.3983 (chosen config)**, v3 0.4009. Next: v2 config retrained on p300 rows (more data; all variants overfit p100).
- R8 runtime written: `tempest/output/global_forecast.py` (GlobalForecast: Open-Meteo ecmwf_ifs025 fetch with grid-orography
  elevation, 6-h cache + newest-cache fallback flagged, run start from Open-Meteo metadata, training-row conversion,
  ONNX corrector, copula draws per lead bin, R5 surface rule, refuses gates status "fail" unless override=True).
- Export: `python -m tempest.forecast.modeF_global_eval export --model --copula --rows --out [--gates]` -> corrector.onnx,
  tables.npz (xm xs ys C), manifest.json (years, leads, vars, heights, input recipe, rows sha256, net), gates.json;
  ONNX-vs-torch parity on 1,000 rows (<= 1e-4, else status fail); never overwrites; refuses clim-prior models.
- R7 check: 3-4 HRES 2022-01 records sent through an Open-Meteo-shaped doc -> profile_from_doc equals the training-row
  profile, max |diff| 4.6e-5 (float rounding). Kept as a test (forecast fields only, nothing scored).
- tests/test_global_forecast.py (R7, export parity + no-overwrite, offline runtime via fetch= seam incl. cache hit,
  cache fallback flag, uncovered hour, failed gate refusal/override): 3 passed; tests/test_modeF_global.py 4 passed.

## Iteration 5 (01:10)
- p300 rows: data/train/mfg_rows_p300.npz, 2,399,138 rows, years 2016-2022, holdout.check ok (rows_p300_check.log).
- v2 config on p300 (`v2p300_cos15_w1024.pt`): val 0.3982 (p100: 0.3983), best epoch 6, then overfits. Three times more
  points per record adds almost nothing: rows from the same valid time are strongly correlated, so the limit is the number
  of distinct weather days, not points. Regularisation is the lever.
- Added (additive, defaults identical): `train(..., dropout=0.0, wd=1e-4)`, CLI `--dropout --wd`; predict/export rebuild
  the net with ck["dropout"] (old checkpoints load unchanged, checked). Test test_dropout_checkpoint_reloads.
  tests: test_modeF_global + test_global_forecast + test_global_stages = 29 passed.
- Running: v4p300_do01 (dropout 0.1), then v4p300_wd1e2 (weight decay 1e-2), both cosine 15 ep w1024 on p300.

## Iteration 5b (01:12)
- **v4p300_do01 (dropout 0.1, cosine 15 ep, w1024, p300): val 0.3966** (v2p300 0.3982). No overfitting: val falls
  every epoch to 0.3966 at epoch 14 -> next candidates: dropout 0.1 with 30 epochs, or dropout 0.2. Current best config.
- v4p300_wd1e2: killed by Claude Code's low-memory guard before epoch 0 (not a code failure; no result). The harness
  said not to restart it automatically, so it waits for the user. eval_ref_p100_2021 B4 at 1000/2000 at the time.

## Iteration 6 (01:45)
- eval_ref_p100_2021 done (ref model, 2021, B4 2000 rows, copula). Global "all" band: F beats B3 at every lead 0-10 for
  u, v, T, RH with the bootstrap CI below 0 everywhere; skill vs B3 u/v/T 4% (day 0) -> 13-18% (day 10), RH 19-32%.
  vs B4 (climate generator) mean CRPS F/B3/B4: u 2.25/2.50/4.36, v 2.19/2.53/4.00, T 0.78/0.88/1.76, RH 5.49/6.96/7.73;
  RH at day 9-10 only a tie with B4 (CI spans 0). Gate (e) shear: F_copula < B2_corr in all 0-1/1-5 km cells -> pass.
- RAM 15 of 32 GB free (/proc/meminfo) after the eval ended; the killed wd1e2 run is NOT restarted (harness guard).
- Running in sequence (one job): v5p300_do01_e30 (dropout 0.1, 30 ep) -> rows without sectors 1,4,7,10
  (data/train/mfg_rows_p300_ex1_4_7_10.npz, new file) -> q2_ex1_4_7_10_do01 (Q2 / gate (c), same config as do01 15 ep).
  Then: Q2 eval of do01 vs q2 model on sectors 1 4 7 10 (2021), full 2021 eval of the chosen model (per zone, B4, copula).
- 01:42: the chained job (v5p300_do01_e30 -> Q2 rows -> Q2 model) was killed by Claude Code's low-memory guard before
  epoch 0 (empty log, no Q2 rows file written). MemFree 4.9 GB at the time (15 GB three minutes earlier): another process
  took the memory. Not restarted (harness guard: restart only when the user asks). No new heavy jobs until RAM allows
  and the user OKs restarts. Pending: v5 do01 e30, wd1e2, Q2 hold-out model, candidate 2021 full eval.

## Iteration 7 (02:13)
- MemFree back to 15.5 GB (swings 5-15 GB: another process spikes). Killed jobs still not restarted (waiting for the user).
- Light job instead (p100 rows 1.1 GB, no B4): eval_do01_p100_2021 = v4p300_do01 on 2021 with copula -> gate (a) per
  zone for the current best, like-for-like vs eval_ref_p100_2021.
- eval_do01_p100_2021 also killed by the low-memory guard (third kill; even a ~3 GB job). Partial output folder may exist:
  a rerun needs a new --out. **All compute is paused** until the user restarts jobs or frees memory.
- eval_do01_p100_2021/scores.csv was written before the kill (shear/copula step missing). **Gate (a) on 2021 for
  v4p300_do01: PASS.** Global u/v/T leads 1-10: 30/30 cells with CI below 0. Every zone (tropics/mid/polar) x lead 0-10
  x u/v/T: skill vs B3 positive (4.7-21%) and CI below 0 too (stricter than required). vs ref model: mean CRPS_F
  ratio RH 0.982, T 0.986, u 0.988, v 0.990; day-0 skill vs B3 ~7-8% (ref 4%). do01 = candidate.
- Gate status so far: (a) pass (do01), (e) pass (ref; do01 shear step not finished), (b) B4 not yet run for do01
  (ref: F << B4 except RH day 9-10 tie), (c) Q2 hold-out not run (killed), (d) 2022 balloons not run.
- 02:43 restore point: snapshot 2 at C:/Users/Senai/Tempest-ARKNET_backups/modeF_global_20261201_0243; state: do01 is the
  candidate, gate (a) passed on 2021; (b)/(c)/(d) and the do01 (e) are not run; compute paused after 3 low-memory kills, waiting for the user's OK to restart (MemFree 15 GB now).
  Self-review: defaults changed? no (modeF_global train/CLI new args default to old behaviour, dropout 0 keeps state-dict keys; global_atmosphere/api not edited by me;
  the api.py diff is the site-elevation agent's). Looked at 2022? no (test_scorings.log not created). Read 2026 data or holdout stations? no.

## Iteration 8 (02:50): resuming (user's standing rule: restart memory-killed jobs without asking)
- eval_do01_p100_2021/shear.csv did finish: **gate (e) PASS for do01**: F_copula < B2_corr in 24/24 (lead bin x var x layer) cells.
- Started the do01 2021 eval with B4 (--b4 2000) -> results/MF_global/eval_do01_p100_2021_b4 (gate b), nohup, nice, 8 threads. MemFree 15 GB.
- 03:25 eval_do01_p100_2021_b4 done. **Gate (b) PASS for do01 on 2021**: vs B4 (climate generator, 2000 rows) no
  cell significantly worse (0 of 176 cells with lo_vs_B4 > 0), globally and per zone. Global: F < B4 with CI < 0 at every lead
  0-10 for u, v, T and RH, except RH day 9 (skill +2%, CI spans 0: a tie). Point-worse in 1 cell only: polar u day 10
  (n = 9, skill -8%, CI spans 0). No crossover inside 0-240 h -> served_lead_h = [0, 240].
- Started Q2 chain (nohup, nice, 8 threads): rows without sectors 1,4,7,10 (built one array at a time, ~4-5 GB peak)
  -> q2_ex1_4_7_10_do01 (same config as do01: w1024 d3 15 ep cosine dropout 0.1) -> eval do01 (in-sample) and q2
  (held-out) on sectors 1 4 7 10, 2021 -> gate (c). Log results/MF_global/q2_chain.log.
- 03:55 Q2 chain done (rows kept 1,608,057 of 2,399,138; q2 model val 0.3979 vs do01 0.3966). **Gate (c) PASS**: on
  sectors 1,4,7,10 (2021), held-out q2 skill vs B3 / in-sample do01 skill, u/v/T leads 1-10, every zone and band: min
  ratio 0.66, median 0.82-0.95 (need >= 0.5); held-out still beats B3 with CI < 0 in all 480 cells.
- Gates on 2021 for do01: (a) pass, (b) pass, (c) pass, (e) pass. (d) is 2022-only (balloons).
- Before freezing the candidate: 2021-val variants (choice on val CRPS only) v5p300_do01_e30 (30 epochs) then
  v6p300_do02 (dropout 0.2), nohup, sequential. (The old train_v5p300_do01_e30.log is kept; new log .log.2.)
- 04:05 Correction: v5p300_do01_e30 had already finished at 01:46 (the earlier "killed before epoch 0" note was wrong;
  variants.sh skipped it because the .pt existed, so no .log.2). v5 (30 epochs) best val 0.3991: worse than do01 (0.3966), overfits.
  v6p300_do02 (dropout 0.2, otherwise do01) best val 0.3965: a tie with do01.
- Gate (d) development run on 2021 (scripts/global/modeF_balloons.py, new; results/MF_global/balloons_do01_2021):
  23,940 cases at 44 IGRA stations. All leads together: do01 beats B3 in all 12 band x var cells with CI < 0
  (skill u 4-11 %, v 5-12 %, T 4-6 %). Per lead bin, 5 small cells significantly worse (1-2 %): day 0 1-5 km u/v/T,
  days 1-3 1-5 km T, days 1-3 5-12 km T. Gate (d) is read on the all-lead band x var cells (handover wording);
  the short-lead 1-5 km cells go in the report as a known weakness.
- 04:05 Started 2021 eval of v6p300_do02 (copula, no B4) -> results/MF_global/eval_do02_p100_2021, to choose do01 vs do02 on 2021 CRPS.
- 04:16 eval_do02_p100_2021 done. do02 vs do01 on 2021 (global CRPS, mean over cells): u -0.19 %, v -0.14 %, T -0.02 %,
  RH +0.15 %; do02 better in 184 of 396 cells. A tie. do02 also passes (a) (max lo_vs_B3 -0.020).

## GATE DECISION ON 2021 (handover step 9) — written 04:17, BEFORE any 2022 scoring (test_scorings.log not yet created)
- **Final candidate: results/MF_global/v4p300_do01.pt** (rows p300, w1024 d3, 15 epochs cosine, dropout 0.1, wd 1e-4,
  val 0.3966). do02 ties it; do01 is kept because every gate was run on it and it is the simpler setting. No runner-up
  will be scored on 2022.
- (a) PASS: beats B3 for u, v, T at every lead 1-10, globally with CI < 0 and per zone on the point estimate.
- (b) PASS: no lead/zone/var cell significantly worse than B4; no crossover inside 0-240 h -> served_lead_h [0, 240].
- (c) PASS: held-out sectors keep 66-100 % (median 82-95 %) of the in-sample skill (need >= 50 %).
- (d) dev run on 2021 PASS on band x var (all leads); the real check is on 2022 balloons.
- (e) PASS: copula shear CRPS < B2_corr in 24/24 cells.
- Decision: **FULL PASS on 2021, pending the one 2022 confirmation.** If 2022 confirms (a)-(e) -> gates.json status
  "pass", served_lead_h [0, 240], and launch-site routing outside NM/TX switches to global mode F per §8. If 2022 fails a
  gate -> status "partial" (opt-in only) or "fail", per §4, no re-choosing on 2022.
- Next: 2022 eval (--confirm-test --b4 2000 --copula), 2022 balloons, NM/TX side check (Q4), each once.
- Timestamp fix: the gate decision above was written at about 04:14 (the 04:16/04:17 labels were estimates); the 2022 eval started 04:14:41 after it (test_scorings.log first line). Chain: scratchpad confirm2022.sh -> results/MF_global/test2022_do01, then balloons_do01_2022; log results/MF_global/confirm2022.log.
- 04:20 Q4 NM/TX side check launched (for the record only; logged in test_scorings.log): rows for box 31-37N 109-101W, 2022 only -> data/train/mfg_rows_nmtx_2022.npz; score do01 -> results/MF_global/q4_nmtx_2022_do01.csv (same score() as G3's mf_nmtx_at_nmtx.csv / mf_na_at_nmtx.csv; the point draws differ because G3 drew 2016-2022 at once, so close but not identical rows). Log results/MF_global/q4.log.
- 04:37 **Q4 done** (results/MF_global/q4_nmtx_2022_do01.csv). The 2022 rows turned out identical to G3's (same n and
  raw CRPS at every lead), so the comparison with G3 is like-for-like. Skill vs the raw point forecast (1 - CRPS/MAE),
  NM/TX box, 2022:
  | lead d | u: do01 / G3-nmtx / G3-na | T: do01 / G3-nmtx / G3-na | RH: do01 / G3-nmtx |
  | 1 | 0.30 / 0.25 / 0.30 | 0.30 / 0.25 / 0.29 | 0.57 / 0.53 |
  | 3 | 0.32 / 0.28 / 0.32 | 0.31 / 0.27 / 0.30 | 0.50 / 0.47 |
  | 5 | 0.33 / 0.29 / 0.31 | 0.30 / 0.29 / 0.28 | 0.44 / 0.41 |
  | 7 | 0.36 / 0.34 / 0.34 | 0.33 / 0.30 / 0.30 | 0.42 / 0.40 |
  The global corrector matches or beats both G3 box-trained correctors inside NM/TX at every lead and variable. It is not
  like-for-like with the shipped regional F-V2 (+0.71 / +0.61 / +0.44 / +0.24 at 1/3/5/7 d, 17 h solar, a different
  target/baseline), so no claim against it; the regional path stays in charge in NM/TX as planned. NM/TX points are
  in do01's train area (spatially in-sample).

- **snapshot 3 at C:/Users/Senai/Tempest-ARKNET_backups/modeF_global_20261201_0443; state:** 2021 gate decision written
  (do01, full pass on 2021); 2022 confirmation running (ERA5 eval + B4 + copula, then balloons); Q4 NM/TX done (global ≥ G3
  box correctors); export/API/routing/docs not started.
  Self-review: defaults changed? no (no edits to global_atmosphere.py or tempest_arknet/api.py by me; the api.py diff is
  the site-elevation agent's). Looked at 2022? yes, as planned and only after the written 2021 decision: test_scorings.log
  holds the do01 eval (04:14:41) and Q4 NM/TX (04:20); balloons 2022 will add one line; no choice made on 2022.
  Read 2026 data or holdout stations? no.

## 2022 CONFIRMATION (one scoring of do01; 04:57) — results/MF_global/test2022_do01, balloons_do01_2022
- (a) PASS: global u/v/T leads 1-10, 30/30 cells CI < 0 (max upper bound -0.027); per zone 90/90 point estimates < 0.
  Global skill vs B3, 2022: u 7.6-15.5 %, v 6.9-18.8 %, T 8.8-14.8 %, RH 20-30 % (days 1-10); vs B2 at day 1/5/10:
  u 8.5/11.1/17.6 %, T 8.6/11.4/19.0 %.
- (b) PASS: 0 of 176 lead x var x zone cells significantly worse than B4. Point-worse only in 4 tiny cells (polar RH d8
  n=30, mid RH d9 n=65, polar u d9 n=18, polar RH d9 n=18), every interval spans 0. Global skill vs B4 2-83 %.
  No crossover inside 0-240 h -> served_lead_h [0, 240].
- (c) 2021 hold-out (spatial test, not repeated on 2022): PASS.
- (d) PASS: 23,660 cases at 44 stations; all-lead band x var: F beats B3 in 12/12 cells with CI < 0 (u 4-10 %, v 6-12 %,
  T 5-7 %). As in the 2021 dev run, 6 lead-bin cells are significantly worse by 1-2 % (day 0 1-5 km u/v/T, day 0 5-12 km v,
  days 1-3 1-5 km and 5-12 km T): a known short-lead weakness against balloons, reported, not a gate failure under the
  reading fixed at 04:05 before 2022.
- (e) PASS: F_copula < B2_corr in 24/24 cells.
- **Gate: FULL PASS (2021 decision confirmed on 2022).** -> gates.json status "pass", served_lead_h [0, 240];
  per §8/R9 the global forecast becomes the default only outside the regional area, at served leads.
- 2022 scorings used: eval (04:14), Q4 NM/TX (04:20), balloons (chain) — all one candidate, all in test_scorings.log.

## SHIP (§8 steps 11-14; 05:20)
- **Export (11):** `models/global/modeF_v1/` = corrector.onnx + tables.npz + manifest.json + gates.json (status "pass",
  served_lead_h [0, 240]; copula from eval_do01_p100_2021, scalers from mfg_rows_p300). ONNX vs torch max |diff| 2.4e-06.
- **API/CLI (12):** `tempest_arknet.global_atmosphere(..., mode="climate"|"forecast"|"auto", forecast_bundle=, now=)`;
  default "climate" = the old call (no forecast code touched). "forecast" refuses `elevation=`; "auto" falls back to the
  climate generator with `forecast-unavailable:<Err>:<why>` / `forecast-skipped:elevation-...` in quality, and uses the
  forecast only for gate "pass". CLI `global --mode forecast|auto` (naive `--when` = UTC); `global` without --mode unchanged.
- **ROUTING DECISION (R9), 2026-12-01:** the gate passed fully (2021 decision, 2022 confirmed), so in `_atmospheres` auto
  mode, for sites outside every regional asset area (`tw.region_assets(...) is None`) and leads -0.5..10.5 d, the global
  corrected forecast answers (moved to the site elevation with `_core.site_shift`, flags
  `global-corrector-outside-regional-area`, `site-shift-dz:<m>`); fallback the raw ensemble, flagged
  `global-forecast-unavailable:...`. Option `global_forecast=None|True|False` (None = on only while gates.json is "pass").
  Inside NM/TX: no change (the branch is never reached; test asserts it). Before this, outside sites at 0.75-7.5 d got a
  ValueError (regional mode F refuses them); now they get a forecast. Also in tempest_arknet/README.md.
- **Tests (13):** tempest_arknet runner 22 passed (new: test_global_forecast_mode_routing, test_r9_global_forecast_routing);
  tests/test_global_forecast.py + test_modeF_global.py + test_global_stages.py 29 passed. Full suite: see below.
- **Bit-identity:** `make_ref.py` re-run after all api.py edits: 9/9 arrays of ref_climate_default.npz identical.
- **Live smoke (14), plumbing only, not scored, nothing kept:** Kiruna, Woomera, Kourou, Andøya, McMurdo at +2 d (lead
  59 h): `global_atmosphere(mode="forecast")` (20, 179) finite; `profile()` routed to mode "forecast" with the R9 flags,
  finite T/p/rho/speed. Only coordinates and times went to Open-Meteo.
- **Full suite (16):** bit-identity re-check True 9/9, then `pytest` whole repo: **426 passed, 4 skipped** (11 min 25 s), 0 failed.
- **Docs (15):** new `docs/results/GLOBAL_MODEF.md` + `docs/results/global_modeF/` (CSV copies of every 2022/2021 table and gates.json).
  Every number in the doc was recomputed from those CSVs. Correction to the 03:55 Q2 line: from the published CSVs (u/v/T, leads
  1-10, all + zone + land/sea + band = 300 cells), held-out/in-sample skill ratio min 0.69, median 0.91, max 1.10, 300/300 cells
  CI < 0 vs B3; the 0.66 / 480-cell summary used a wider cell set. Gate (c) unchanged (PASS). Q6: copula < independent in 23/24
  (one tie, v 1-5 km d1-3), < B2_corr 24/24.
- **Docs (15), continued:** additive edits to GLOBAL_PROJECT_REPORT.md (summary bullet, stage row, limitation 4, next step 3; CRLF kept
  94 -> 97 lines), GLOBAL_PLAN.md (2026-12-01 decision row; CRLF kept), "Global work on supercomputer.md" (§18 + 2 open items; CRLF
  kept), docstrings of tempest/forecast/modeF_global.py and tempest_arknet/nearterm.py (R9 note). Targeted tests after the
  docstring edits: 51 passed.
- **R10 (days 10-15): not done, listed as next work.** The HRES archive stops at 240 h and there is no ENS archive locally, so
  there is nothing to train or score a 10-15 d correction on without new data; beyond 10.5 d routing is unchanged (raw ensemble).
- snapshot 4 at C:/Users/Senai/Tempest-ARKNET_backups/modeF_global_20261201_0523 (116 MB); state: SHIPPED (gate PASS), R9 routing
  on, full suite 426 passed / 4 skipped, docs done; only the final report remains.
  Self-review: defaults changed? `global_atmosphere()` default no (bit-identical 9/9); `profile`/`monte_carlo` auto mode outside
  NM/TX yes, by design (R9, gate PASS), NM/TX untouched (test). Looked at 2022? No new scoring since the one logged do01 run;
  this hour only re-read the already-written 2022 CSVs to check the doc's numbers. 2026 data or holdout stations? No.
- **DONE (§12):** all items checked; no commits, no SU, no 2026 data, no deletions, no bundle/asset changes.
- snapshot 5 at C:/Users/Senai/Tempest-ARKNET_backups/modeF_global_20261201_0643; state: unchanged since snapshot 4 (SHIPPED, gate PASS, R9 on, docs done, awaiting user commit).
  Self-review: defaults changed? No change since snapshot 4 (global_atmosphere default bit-identical; R9 as logged). Looked at 2022? No.
  2026 data or holdout stations? No.
- 07:15 improvement tick (2021 only): spread check of do01 on 2021 val (eval_do01_p100_2021/calibration.csv): cov90 u 0.889,
  v 0.888, T 0.884, RH 0.896 (min 0.878). Slightly narrow, the same as 2022, so a per-variable spread factor (~1.03-1.05 for T)
  would fix coverage, but the CRPS gain from 0.88 -> 0.90 coverage is well under 1 % and the change would alter the shipped,
  2022-tested bundle. **Not applied** (listed as a candidate for the next retrain: fit the spread factor on 2021 next to the copula).
  The short-lead balloon weakness (Q3) is the same story: a fix would need a fresh test year. Nothing else changed.
- 07:50 robustness tick (offline fake fetch with the shipped bundle, cache redirected to scratchpad, nothing fetched): poles,
  dateline (+-180, 360), Dead Sea, open ocean all finite. **Finding: high ground has no corrected forecast.** The IFS levels stop at
  50 hPa (~19-21 km) and the profile reaches 18 km above ground, so rows above ~2.6-3.2 km ground were dropped at training
  (p300 rows: max oro 3202 m, q99.9 2729 m, >2.5 km 0.6 %). South Pole, Tibet, Antarctic plateau raised a bare "missing values"
  ValueError. Not a crash path: R9 falls back to the raw ensemble, auto to the climate generator (both flagged). Fix: clearer
  message in tempest/output/global_forecast.py (same ValueError type), new assert in tests/test_global_forecast.py
  (Antarctic plateau -> ValueError "high ground"), limitation added to docs/results/GLOBAL_MODEF.md. Tests 25 passed;
  bit-identity 9/9. Next-retrain idea: pad the forecast above 50 hPa (or cut the profile at 50 hPa) to cover high sites.
- 08:35 full suite after the high-ground message change: **426 passed, 4 skipped** (11 min 18 s), 0 failed (the new check is an extra assert inside test_runtime_offline, so the count is unchanged).

- 2026-12-01 user decision: short-lead balloon weakness (Q3, 1-2 % worse than B3 at day 0 / T days 1-3, 1-12 km) left as is for now. Options noted: A short-lead blend toward B3 fitted on 2021 (as modeF_v1b), B fine-tune on IGRA truth; neither started.

- snapshot 6 at C:/Users/Senai/Tempest-ARKNET_backups/modeF_global_20261201_0843; state: modeF_v1 shipped (gate PASS), R9 default outside NM/TX, suite 426 passed / 4 skipped, short-lead balloon weakness left as is by user decision.
  Self-review: defaults unchanged since snapshot 5 (only a progress-log line added); 2022 not looked at or scored; no 2026 data and no holdout stations read.

- 2026-12-01 ~08:50: PAUSED by user. Improvement loop stopped and 2-hour backup cron cancelled; last restore point is snapshot 6 (modeF_global_20261201_0843). Nothing running.
