# `SQC-5` — Status Quo Challenger Wave #5: Is `v3_e_score.py` Pointwise Gating Optimal?

Pass 35 (`INFO_STATS`) → Updated Pass 37 (`V3_SPRINT_PLAN.md:72-73,981` prior-art trim + Owen 2007 pigeonhole bootstrap). Date: 2026-12-25 | Zero compute, read-only repo checks.
Tags: `[VERIFIED_REPO]` | `[VERIFIED_LIT]` | `[DERIVED]` | `[CONCEPTUAL]`.

## 1. Steelman Case FOR the Status Quo (`scripts/global/v3_e_score.py:1-68`)
- Fast, transparent, reproducible station-block bootstrap with built-in `runinfo` logging, `E_RNG_PER_ARM=1` common random numbers, `SHADOW frozen` lines (`mr.01`), and `v3_shadow_card` (`mr.02`).
- Caught real regressions quickly and enforces pre-registered `E_TARGETS` + `0.5%` relative non-regression floor.

## 2. Attack — 5 Verified Mathematical Defects (`[VERIFIED_REPO][DERIVED][VERIFIED_LIT]`)
1. **Missing training-seed variance component (`iss.33`, `docs/results/LEDGER_REPORT.md:59-67`):** `EG.boot(sc[a][met] - sc[base][met], st[dev], rng)` (`scripts/global/v3_e_score.py:45`) resamples **stations ONLY**, treating weights as fixed. Pure seed swaps trigger **`2 PASS / 8 TIE / 5 FAIL` (`47%` false!)** on default targets and **`4 PASS / 6 TIE / 5 FAIL` (`60%` false!)** on `wide` targets (`4` actual GATE rows: `1 PASS / 0 TIE / 3 FAIL`).
2. **Unadjusted multiplicity across `24–35` cells (`scripts/global/v3_e_score.py:44-49`):** Checking `lo > 0 and rel > 0.005` on every cell simultaneously inflates family-wise false-FAIL rate above `5%` (`1 - 0.95^{24} ≈ 71%` under independence).
3. **One-way clustering misses synoptic cross-station dependence (`scripts/global/earthgram_global.py:181-190`):** `docs/plans/V3_SPRINT_PLAN.md:72` already specifies *"paired station-month block bootstrap"*, yet `EG.boot` in `v3_e_score.py:45`, `v3_verdicts.py:23`, and `v3_screen_score.py:347` passes **`st[dev]` / `st` ONLY** — treating different stations hit by the same cyclone/jet streak on the same day as independent!
4. **Chain-drift blindness (`iss.49`, `8e7d0d9e`):** Gating `arm_k` only against `arm_{k-1}` lets small regressions stack silently (`outside 5–95%` at `T 6–12 km`: `mr16_s100` `.131` → `siteT10_lw3` `.147` → `arm C` `.169` → `arm E` `.170`) while every step passes its own guard.
5. **Opt-in `E_TAIL_THR` + rocketry misalignment (`scripts/global/v3_e_score.py:24`, `Anomaly A1`, `iss.13`):** Truth-thresholded `tw` cells stay default unless `D-01` flips `mr.01`, while `tw spd>q90 5–12 km` opposes 7+ cells (`r = -0.29..-0.46`) and flight functionals stay advisory only.

## 3. Pass 37 Prior-Art Reconciliation (`[VERIFIED_REPO]` — DO NOT OVER-PROPOSE!)
Before drafting the Horizon A blueprint, Pass 37 verified explicit sprint-plan trims in `docs/plans/V3_SPRINT_PLAN.md:72-73, 981` and `docs/ideas/ideas.jsonl:137-138`:
- **EXPLICITLY DROPPED by project policy (do NOT propose!):** Holm–Bonferroni over gates, sup-t simultaneous bands, and James–Stein seed variance (*"dropped: they add weight without changing a decision at 2 seeds"*, `V3_SPRINT_PLAN.md:72-73, 981`).
- **ALREADY BUILT waiting on user ruling `D-01` (do NOT override!):** `mr.01` (`E_TAIL_THR=2019-21_v1`) and `mr.02` (`seed-mean-verdict` in `scripts/global/v3_verdicts.py`).
- **GENUINELY MISSING, UN-TRIMMED, ZERO-GPU, HIGH-LEVERAGE (`dossiers/two-way-boot-and-anchor-guard.md`):**
  1. **Opt-in `E_BOOT_2D=1` (`boot2d`):** Two-way **crossed** `(station, month_or_14d)` **pigeonhole bootstrap** (Owen 2007, *Ann. Appl. Stat.* 1(2):386–411 `[VERIFIED_LIT]`) in `scripts/global/earthgram_global.py`, wired opt-in into `v3_e_score.py`, `v3_verdicts.py`, and `v3_screen_score.py`. Actually implements the crossed time-blocking promised by `V3_SPRINT_PLAN.md:72` without conflating it with a nested `station_month` composite string (which would *break* across-month correlation at the same station!).
  2. **Opt-in `--anchor <era_ref>` / `E_ANCHOR=<era_ref>`:** Immutable era-anchor cumulative-drift advisory block (`ANCHOR` lines, never `DONE`/`RESULT`) comparing any arm directly to its frozen era anchor (e.g. `b5_mr16_s100`) on `outside 5–95%`, `outside 1–99%`, `p18/p1` (`error_over_spread`), and `vario u/v/T` — automating the manual `iss.49` (`8e7d0d9e`) check!

## 4. Horizon B Note (Post-V3 Ledger Only)
- **Anytime-Valid E-Value Ledger + 4-Functional Flight Scorecard (`A3`):** Ville-safe e-values under repeated re-peeking across `1,000+` ledger pairs + rocketry functionals (`ROCKETRY_SENSITIVITY.md`). Kept strictly Horizon B (does not conflict with V3's trimmed gating policy).

## 5. Status & Next Step
- **`SQ-05`** marked **`cracked`** (narrowed in Pass 37 to the un-trimmed gap: crossed 2-way bootstrap + immutable anchor guard).
- **Pass 37:** Drafted [dossiers/two-way-boot-and-anchor-guard.md](file:///<HOME>/.gemini/antigravity/brain/aa31cdb1-e3fc-4e20-ac5e-de5214b4535c/conceptual_research/dossiers/two-way-boot-and-anchor-guard.md). **Pass 38:** Fresh zero-context Crucible #5!
