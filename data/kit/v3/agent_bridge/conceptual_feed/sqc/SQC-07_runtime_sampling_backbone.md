# `SQC-7` — Status Quo Challenger Wave #7: Runtime Sampling (`M=100`/`199` i.i.d. Draws + `M=1 == M=100[0]` Parity)

Pass 50 (`INFO_STATS` / `STRUCT_NUMERICS`) | Date: 2026-12-25 | Zero compute, read-only repo checks.
Tags: `[VERIFIED_REPO]` | `[VERIFIED_LIT]` | `[DERIVED]` | `[CONCEPTUAL]`.

## 1. Steelman Case FOR the Status Quo
- **Simplicity & unbiasedness:** `M=100` (bench) / `M_CAL=199` (serving, `global_atmosphere.py:31`) i.i.d. pseudo-random draws are trivially unbiased for every marginal/joint statistic and need zero pilot tuning.
- **Exact `90%` / `99%` integer order statistics at `M_CAL = 199`:** `score.py:87-91` shows `(1 - p)/2 * (m + 1)` lands on exact integers (`k=10` for `90%`, `k=1` for `99%`).
- **`mr.11` (`0x3e`) already built opt-in `KEYED_RANDOM`:** Passed `16/16` CRPS cells within seed spread (`REBUILD_LOCAL_EXPERIMENTS.md:13404`), and `corridor.py:82` already uses clean Cholesky correlation.

## 2. Attack — 5 Verified Structural Defects (`[VERIFIED_REPO][DERIVED]`)
1. **Default unkeyed RNG correlates members `0.98–1.00` across runs (`api.py:598-600`, `iss.31`, `global_atmosphere.py:396`):** With `KEYED_RANDOM = False` (default), running two dates 14 days apart reuses the identical RNG stream (`r = 0.98–1.00`!), and **`N = 200` is NOT a prefix of `N = 2000`** because `drivers(t, blocks * M_CAL, rng)` runs *before* `noise(len(cond), rng)`! Even with `KEYED_RANDOM = True`, `api.py:600` admits `subgrid=`, `few=`, `GLOBAL_REORDER`, and `s1.196` shrink remain **non-`n`-stable** (and `iss.44` / `F10a` `subgrid.py:208`).
2. **Hidden `199×` compute waste for `n = 1` under `keyed=True` (`global_atmosphere.py:392,424-443`):** `keyed` keys per **block of `M_CAL = 199` rows** (`krng(b, k)`), NOT per member `i`. Requesting `n = 1` runs `raw()`, `to_physical`, `spread.apply`, `aoa_di` median, `blend_block`, `scale_members`, and `rh_spread_members` across **all `199` hidden sibling members** just to slice `full[:1]`!
3. **`0ux` (`s1.100a`) closed Sobol QMC for the WRONG reason (`REBUILD_LOCAL_EXPERIMENTS.md:13265`):** `0ux` truncated a Sobol sequence at **`199` (NOT a power of 2!)** — destroying $(t,m,s)$-net balance! — AND scored it through an **i.i.d.-fitted spread calibrator** (*"likely the block-wise spread calibration, fit on iid noise, over-corrects the more even QMC blocks"*). Furthermore, unscrambled Sobol destroys `M=1 == M=M[0]` unbiasedness, whereas **Owen-scrambled Sobol (RQMC) at `M = 2^k` (`128` / `256`)** is marginally unbiased and keeps $(t,m,s)$-net balance `[VERIFIED_LIT]`!
4. **High tail-risk Monte Carlo jitter at `M = 199` & unused `0m4` (`PASS`!) importance sampling (`REBUILD_LOCAL_EXPERIMENTS.md:11610-11622`):** For rocket flight `p99` loads / `P(go)`, `M = 199` i.i.d. draws suffer large seed-to-seed variance ($\propto 1/\sqrt{199} \approx 7.1\%$!). Meanwhile **`0m4` (`FR-14 R10-S1`, `fr14_isamp.py`) ALREADY `PASS`ed** on 2022–23 (`sd ratio = 0.60–0.64`, **`~2.5×` fewer draws** for equal `p99` precision!) and sits completely unused outside the API!
5. **`M = 100` vs `M_CAL = 199` plotting-position bias (`score.py:87-91`, `rebuild_exp.py:130`):** Bench scoring uses `M = 100` with `np.percentile(..., [1, 99])`, where even a perfectly calibrated ensemble misses `~0.02–0.03` instead of `0.02` (`score.py:90`: *"scores `0.97` at `99%`"*), subtly inflating `miss1-99` reports.

## 3. Three Genuinely Different Alternatives

| Alternative | Exact Mechanism | Horizon / Cost | Defects Killed |
|---|---|---|---|
| **`A1`. Uncalibrated Power-of-2 Owen-Scrambled RQMC (`M = 256` / `128`)** | Test **Owen-scrambled Sobol** at true dyadic **`M = 256`** (`2^8`, NOT `199`!) on a **raw** (`cal=None`) `<= 2018` model (`mr16_base.pt`) vs i.i.d. `M = 256`, separating **QMC-net truncation (`199` vs `256`)** and **i.i.d. calibrator bias** from QMC itself! *(Remember `0ux` tested `199` + i.i.d. cal!)* | Horizon A, **0 GPU**, `< 3 min` CPU! | **#3, #4** (tests whether `0ux` was a false close!) |
| **`A2`. Opt-in Tail Importance-Sampling API Helper (`0m4` Productionization)** | Promote already-`PASS`ed `fr14_isamp.py` (`0m4`: `200`-pilot + `1,800` tilted `90/10` mixture in leading `k=6` latent modes, `a=1.5`, likelihood-ratio weights) to an opt-in flight-risk query method (`sample_tail_load(fn, q=0.99, ...)` — zero change to `sample()` or `M=1` parity!). | Horizon A, **0 GPU** (zero change to default `sample()`!) | **#4** (`2.5×` tighter `p99` Max-Q / landing ellipses!) |
| **`A3`. Per-Member Stateless Keying (`(seed, lat, lon, t, member_i)`)** | Replace block-keyed `krng(b, k)` (`M_CAL = 199` forced block) with true per-member keys + frozen/analytical per-column spread factor (`cal` stored once, no batch median/std!) so `n = 1` runs **`1` row** (not `199`!) and `N = 10` is literally the prefix of `N = 1000` (needs `F10a` `subgrid.py:208` fix!). | Horizon B / V4 (`iss.31`, `iss.44`, `mr.49` synergy) | **#1, #2** (`199×` `n=1` speedup + true prefix parity!) |

## 4. Cheapest Zero-GPU Falsifiers
1. **For `A1` (`0ux` false-close check — `< 3 min` CPU, 0 GPU, `2019–21` `b5_cases.csv`):** Compare `raw` (`cal=None`) **`mr16_base.pt`** CRPS & `p99` landing-dispersion seed-to-seed sd under: (a) i.i.d. `M = 256`, (b) Owen-scrambled Sobol `M = 256`, (c) unscrambled Sobol `M = 199`. **PASS** iff Owen-scrambled `M = 256` shows **zero CRPS regression** (`<= +0.1%`, CI includes `0`) AND cuts `p99` / CRPS seed-to-seed variance by **`>= 20%`**! *(Confirms `0ux` failed from truncation/calibrator, not QMC!)*
2. **For `A2` (`0m4` generalization):** Re-run `fr14_isamp.py` with **raw `mr16_base.pt`** on `2019–21` `b5` cases (check `sd ratio <= 0.70` and unbiased `p99` across `u/v` landing drift + Max-Q!).

## 5. Status & Next Step
- **`SQ-07`** marked **`cracked`** in `STATUS_QUO_LEDGER.md`.
- **Next:** Pass 51 (`INFO_STATS` / `STRUCT_NUMERICS`) — Inspect `data/kit/rebuild/fr14_isamp.py` + `tempest/generator/sample.py` + `scipy.stats.qmc.Sobol` behavior / `0ux` script (`gxs_*_qmc`) to verify exact details and draft **0-GPU Horizon A blueprint `dossiers/dyadic-rqmc-raw-test.md`** (or `A2` `tail-isamp-api.md`, whichever is sharper & cleaner — check `outbox/` unread `< 2` before Pass 52–53 Crucible #7!).
