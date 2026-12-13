# Final variant test plan: feature inventory, cut list, combination test (added 2026-12-11 23:0x)

Source: user message of 2026-12-11 22:3x. Order before the freeze:

1. Finish the running queues/spool (C2 `_c2d`/`_c2e`, B4 `_b4d`/`_b4e`, FD `_fd2r`, I12b4r).
2. **Cut**: close every idea that has failed (section 2) so the combination test only carries live candidates.
3. **Mode F retrain** with the confirmed MS1 recipe (approved by the user 2026-12-11: conv 64 + HRES init; see section 4).
4. **Combination test, 7-8 h, very thorough** (section 5): start from the conceptually best stack, then leave-one-out, add-one, pairs, seeds.
5. Decide the final model: update `docs/results/FINAL_COMBINATION.md` §5 from the results (defaults are still flipped only at the freeze).
6. Final external audit + fixes.
7. Final investigation (anything left to patch, any genuine issues).
8. Freeze + final testing (needs the user's OK; commits need the user's OK).

All the locks still hold: DEV 2022-23 only, fit ≤ 2021, no 2024-26 scoring, no holdout stations, defaults bit-for-bit until the freeze, new tags, ≥ 2 seeds.

## 1. Feature inventory (every feature we are considering)

Status: **C** = confirmed (passed its gate, in the conceptual-best stack), **P** = pending candidate (opt-in built, evidence mixed or not yet stacked), **X** = cut (failed; section 2). Evidence ids are MASTER_PLAN §7 rows.

### 1a. Profile / climate path (sonde + global profiles)

| # | Feature | Switch | Evidence | Status |
|---|---|---|---|---|
| P1 | Generator GX22k seed 100 | `StackAtmosphere()` / `rebuild_bench.py model --pt gx22k_tfade3_s100.pt` | 0kk-0kv, 0mo | C (D1) |
| P2 | Generator seed 200 (instead of 100) | same, `_s200.pt` | 0kk | P (seed choice check) |
| P3 | RV1 V3 shrink toward station clim | `SC.with_cm1c(v3=True)` | 0k5, 0kr | C |
| P4 | CM1c balloon-clim member mix | `SC.with_cm1c` | 0k5, 0kr | C |
| P5 | rh_spread (B4) | `GlobalAtmosphere.sample(rh_spread=)` | 0l2, H5d | C (factor refit ≤ 2021) |
| P6 | C8 lat-aware IGRA heights | `igra_to_heights --lat-aware` | 0l0 | C (data rebuild) |
| P7 | Tropopause v2 next-level rule | `tropo next_level=True` | 0md, 0mt K6 | X (0/0 wins; keep v1) |
| P8 | ONNX export ≤ 2021 | `export_onnx --last-year 2021` | 0kj | C (flag only) |

### 1b. Mode F (forecast) path

| # | Feature | Switch | Evidence | Status |
|---|---|---|---|---|
| F1 | base net + rep_bias + rep_sd | shipped | 0if | C (default) |
| F2 | MS1 retrain recipe: conv 64 + HRES init | `modeF_global train` conv / init | 0mr (2 seeds) | C (approved) |
| F3 | GEFS source, leads to 384 h (D9) | retrain rows | D9, DP8d | C (part of the retrain) |
| F4 | fix_rh rows | `rows --fix-rh` | blueprint A-1/A-4 | C (part of the retrain) |
| F5 | s150 spread scale | stack layer | 0if LOO | C |
| F6 | T10e T-only refit | stack layer | 0if LOO | C |
| F7 | GX1 router r8-14 (top 750 m variant 0ig) | GX_A / GX_TOP | 0if, 0ig | C (D6) |
| F8 | 3-arm P/S/Q mix with clim arm (D5) | `mix_draw` | 0l1, 0l4, I9-I19 | C (weights refit ≤ 2021) |
| F9 | Student-t mix tails | I12 nu table | 0lg, 0mv/I12b4r | P (pending I12b4r) |
| F10 | D1 coupled draws (one uniform per member) | mix_draw form | 0lm | P (default-flip question) |
| F11 | Mix weights per lead band / per lat | I8 / I7 | 0l9, 0l8 | P (info said pooled is enough → expected cut) |
| F12 | Lead basis inputs (A1) | `--lead-basis` | 0lo | X |
| F13 | Lead gate (DP10c) | `--lead-gate` | 0hb | X |
| F14 | Clim-drop (DP10d/e) | - | 0hd, 0hh | X |
| F15 | Column / tail weights (F2), SWA (B5) | `--col-weight`, `--swa` | 0lr | X |
| F16 | RH fc-drop above a height (C2) | `--fc-drop` | 0ms | X unless `_c2d`/`_c2e` pass |
| F17 | Bounded RH head (B4 idea) | `--rh-bounded` | 0mu | X unless `_b4d`/`_b4e` pass |
| F18 | Explicit shear / lapse inputs (CON-24) | `--fc-derived` | 0mp, 0mw | X unless `_fd2r` passes |
| F19 | Engression sampler (FC5a) | `--engression` | FC5a-c | X for the freeze (no API/ONNX sampler) |
| F20 | Lag members / lag delta (BR13) | `--lag-members` / `--lag-delta` | BR13 | X (earlier FAIL) |

### 1c. Realism / flight path (sequences, flight-sim output)

| # | Feature | Switch | Evidence | Status |
|---|---|---|---|---|
| R1 | coherence_fine_retie | `OPTIONS["coherence_fine_retie"]` | 0mf, 0mn | P (recommended on inside realism="flight") |
| R2 | coherence_fine_law | `OPTIONS["coherence_fine_law"]` | 0me, 0mf | X (0mf FAIL; R1 replaces it) |
| R3 | realism="flight" (subgrid raw + Dryden high-pass 20 m) | `tempest_arknet` kw | 0lt, 0lu | P |
| R4 | subgrid_t shear-sheet T' < 10 km | `subgrid_t=True` | 0m9, 0mk | P (0-10 km pass; 10-18 km FAIL so it stops at 10 km) |
| R5 | convective adjustment of member T (0m8) | card `--adjust` | 0m8 | P (PARTIAL: best a1 + cap 9 K/km 1-12 km) |
| R6 | Dryden length-scale blend | `l_blend="pbl"` | 0lv | P (PASS) |
| R7 | Gaussian-copula balloon map | card `--tmpl gauss` | 0ls | P (borderline PASS on the light set) |
| R8 | Balloon-rank reorder | card `--reorder-w` | 0lq | X (all 13 variants FAIL) |
| R9 | strat_ext above 18 km | arm B | 0m1 | X (dead end after 11 variants) |
| R10 | gust_speed_switch, ur5_sequence, permute_blocks, single_shift, grid_elevation, fill_top, unbiased_blend | `OPTIONS` (on) | audit fixes | C (defaults; not re-tested except in the final full check) |

## 2. Cut list (applied before the combination test)

These ideas are closed as known limits. The reason is the failed gate in the evidence row. None of them enters section 5:

- P7 tropo v2 (no wins, K6). F12 lead basis. F13 lead gate. F14 clim-drop. F15 column/tail weights and SWA. F19 engression (no sampler). F20 lag members. R2 coherence_fine_law (R1 supersedes it). R8 balloon-rank reorder. R9 strat_ext.
- F16 C2, F17 B4 head and F18 FD close if their last spool steps fail. Their variants stay in REBUILD_LOCAL_EXPERIMENTS. No more variants are added after the spool drains.
- F11 per-lead / per-lat weights stay cut unless the combination test's mix block shows a > 0.2 pt gain.

## 3. Conceptually best stack (the starting point)

- **Profile:** GX22k s100 + V3 + CM1c + rh_spread (factor ≤ 2021) on C8 lat-aware data, tropo v1.
- **Mode F:** retrained MS1 net (GEFS, 384 h, fix_rh, conv 64 + HRES init) + rep_bias + rep_sd + s150 + T10e + GX1 r8-14 + the 3-arm mix (weights ≤ 2021).
- **Flight:** realism="flight" + coherence_fine_retie + subgrid_t (0-10 km).

Why this stack: each layer passed its own gate. Section 5 has to show the layers also add up together. That means no layer costs anything in the stack, and the stack beats the current defaults.

## 4. Mode F retrain (MS1 recipe, approved 2026-12-11)

- Rows: `modeF_global rows --fix-rh` on the GEFS source (D26 store), 2016-2021 (fit), with DEV 2022-23 rows for scoring only. Leads up to 384 h where GEFS has them.
- Net: first the HRES-init checkpoint (plain net on HRES rows, same width/depth), then `train --conv 64 --init <hres.pt>` on GEFS rows at lr 3e-4, seeds 0 and 1 (the S arm = seed 1).
- Clim arm Q retrained on the same rows. Mix weights refit on 2021. rep_sd and the lead gate re-checked on the new net (the lead gate stays off unless it now passes).
- Gate (set before): new net vs the same-rows plain net on DEV 2022 rows (the HRES store ends 2022), house rule (≥ 8/16 cells at 8-10 d better with CI < 0, 0 cells > 0.5 % worse, RH 12-18 km 0-2 d ≤ +0.3 %), both seeds.
- Machine: CPU heavy; run only under the guards (GPU < 80 C, the session rule; RAM ≥ 4 GB). The spool was stopped at 22:5x to free the slot (section 2 cuts).

**What is on disk decides the stages (checked 2026-12-11 22:5x):**
- HRES store: 2016-2022. ERA5 store: to 2025; the 2025-11/12 files are locked and never read.
- GEFS store (D26): 2016-2019 only, leads to 240 h.
- So the GEFS 2020-23 stage and leads to 384 h need a new GEFS pull. Until then, days 11-16 stay on the GX1 router toward clim.

The stages:
- **Stage 1 (gate), running:** `data/kit/rebuild/run_mf_retrain.sh`.
  - Rows: fix_rh p100 2016-22 (`data/train/mfg_rows_p100_fixrh.npz`).
  - Nets: plain vs conv 64, ref_p100 recipe, seed 0, plus the twin seed 1 on a PASS.
  - Judge: `mfr_judge.py`, DEV 2022.
  - Fallback variant on a FAIL: conv 64 initialised from the plain net, lr 3e-4.
- **Stage 2 (ship net), if stage 1 is confirmed:**
  - The shipped hyper-parameters (w1024, cosine, dropout 0.1), on fix_rh p300 rows, plus conv 64.
  - Compared with v4p300_do01 on u, v and T.
  - Followed by the clim arm Q and the mix weights refit on 2021.
- **Stage 3 (GEFS source, D9):**
  - Fine-tune from the stage-2 net on GEFS rows (MS1 form, lr 3e-4): train 2016-18, val 2019.
  - The DP6 gate (MS1, 0mr) already covers the recipe.
  - Leads past 240 h only after the GEFS pull (data item, C: budget OK).

## 5. Combination test (7-8 h, very thorough)

Driver: one queue script `data/kit/rebuild/run_final_combo.sh` (self-chaining under the guards, new log tag `fc_*`). It reuses the stack tools so the scoring is identical to the gates: `stack_cm1c.py` (profile), `stack_modef.py` (Mode F) and `scripts/flight_realism_card.py` (flight). Every block uses seeds 0 and 1 (generator seeds s100 and s200), DEV 2022-23, nothing fitted on DEV.

| Block | What | Arms | Est. time |
|---|---|---|---|
| A | Profile full stack vs current default (bundle_v3) and vs base | full, base, default | 0.5 h |
| B | Profile leave-one-out | -V3, -CM1c, -rh_spread, -C8, swap s100 ↔ s200 | 1 h |
| C | Mode F full stack (retrained net) vs the shipped Mode F | full, shipped | 0.5 h |
| D | Mode F leave-one-out | -s150, -T10e, -GX1, -mix, -rep_sd, -conv, -init, old net + new layers | 1.5 h |
| E | Mode F add-one from pending | +Student-t (F9), +coupled draws (F10), +per-lead weights (F11) | 1 h |
| F | Flight full vs tables | flight+retie+subgrid_t vs tables | 0.5 h |
| G | Flight leave-one-out / add-one | -retie, -subgrid_t, +adjust (R5), +l_blend (R6), +gauss (R7) | 1.5 h |
| H | Pairs among the P features that survive E and G (interaction check) | ≤ 6 pairs | 1 h |
| I | Final chosen combination, 3 seeds, end-to-end through `tempest_weather` / `tempest_arknet` on DEV cases + pytest | 1 | 0.5 h |

Rules (set before, the same as the existing gates):

- **Full vs default:** no reported cell worse with CI > 0, and the path's headline cells better (profile 0h2 rule; Mode F house rule; flight card in-band count not lower, and the target metric improved).
- **Leave-one-out:** a layer is kept only if removing it costs ≥ 0.2 pt of base in some cell on both seeds. A layer that costs nothing is cut (simpler model).
- **Add-one:** a P feature joins only if it passes its own path rule on both seeds and makes no cell worse with CI > 0.
- **Pairs:** a pair that is worse than its better single member in any headline cell drops the weaker member.
- **Seed agreement:** a decision stands only if both seeds agree. Otherwise the default (off) wins.

Output: `data/kit/rebuild/final_combo/REPORT.md`, plus one §7 row per block (next ids), and the decided table copied into FINAL_COMBINATION.md §5.

## 6. After the decision

1. Final external audit + fixes (another AI reads the code paths of the chosen stack and the REPORT; fixes are opt-in and keep defaults until the freeze).
2. Final investigation: rerun Q3 K1-K7, the golden tests (default thread env), and a scan for open kinks. Nothing ships with a known open bug that has not been written up as a limit.
3. Freeze + final test: needs the user's OK.
