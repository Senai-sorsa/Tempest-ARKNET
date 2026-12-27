# Open Physics Puzzles Deep-Dive (`PUZZLES.md` v4 — Pass 81)

Pass 26 -> Pass 77 -> Pass 80 -> **Pass 81 (`0x5d` `w25_top_refit.py` audit: proved `-0.0018` is in `hz < 56` base `pcov`, NOT the Markov step; `o2b0` already passes Rules 2,4,5,8,9!)** | Date: 2026-12-25 | Zero compute (read-only verification).
Tags: `[VERIFIED_REPO]` | `[VERIFIED_LIT]` | `[DERIVED]` | `[CONCEPTUAL]`.

---

## Puzzle 1: `stateless-memory` (`0x60` / `mr.48`) — **EMPIRICALLY SOLVED (`T 5–12`: `1.382 → 0.995`!)**

### What Crucible #12 Ruled OUT (`mr48-rank-tail-fix` KILLED `KILL_MATH_OR_LEAK`)
- **`Delta_trunc` (`columns=48 -> 396`) is NOT the cause:** `top 48` hold **`99.0–99.6%`** of `B[1..3]`'s variance (`Delta_trunc = 0.0032–0.0082`, only `2.0–4.5%` of `B_out[0]`); `full_396_mat60` drops `2018` ratios by only `0.02–0.04` (still `1.128/1.167/1.161` wind, `1.288/1.139/1.229` T).
- **`lagcov()` vs `test()` (`P1-B`) is NOT the cause:** exact match to 4 decimals (`0.1614/0.1614`, `0.8384/0.8386`).

### Exact Real Root Cause Proven on `<= 2018` Balloons (`[VERIFIED_REPO]`)
1. **Joint `132×132` Frobenius PSD distortion (`17,292` off-diagonals drowning `132` diagonals!) + slow BCD (`steps=300`):**
   - Exact **`1D-EXACT-NNLS`** on the **identical 4 fields & weights `W`** collapses `B_0` **2–3×** for temperature (`NA 0.136→0.044`, `EU 0.113→0.048`, `EA 0.137→0.062`) and **`17–30%`** for wind (`NA 0.127→0.098`, `EU 0.107→0.075`, `EA 0.168→0.140`)!
   - **`T 5–12` `100–300 km` ratios collapse straight to `1.00`:** **`1.382 → 0.995` (NA), `1.449 → 1.016` (EU), `1.195 → 0.974` (EA)** (all 6 lags within `[0.974, 1.024]`)!
   - **`wind 5–12` ratios drop to `1.063–1.081` (NA `1.144→1.063`, EU `1.183→1.078`, EA `1.075→1.081`)** — **already INSIDE `[0.90, 1.10]`!!**
2. **Wrong horizontal scale for `5–12 km` wind (`450/900 km` vs true `291–405 km`!):**
   - Even in `1D-EXACT-NNLS`, `wind 5–12` is `1.063–1.081` at `100–300 km` and `0.928–0.936` at `600–1200 km`, because pure Matérn-3/2 implies **`L ≈ 291–405 km` (`~300–350 km`)** for wind (vs `362–564 km` for T!).

### Clean Next-Step Follow-On (`mr48-bcd-and-diag-fit`, `0.00 h GPU`, `< 2 min` CPU)
1. Separate `steps=300` vs `3000` (BCD convergence) from off-diagonal dominance (diagonal-weighted / variable-block `fit()` separating `u,v` vs `T`).
2. Add a **`~300–350 km` field** (or separate wind vs T length scales) — predicted to bring **`wind 5–12` AND `T 5–12` inside `[0.95, 1.05]` across all 3 regions & all distance bins (`100–1200 km`)!**

---

## Puzzle 2: `joint-wind-top-chain` (`0x5d` / `s1.182` `w25_top_refit.py`) — **ROOT CAUSE AUDITED (Pass 81, Parked Per Stop Rule)**

### Verified Facts (`[VERIFIED_REPO]`)
- Audited `docs/ideas/upper_levels_2026-12-22/scripts_short_waves/w25_top_refit.py:1-140`, `w21_rough_source.log:1-9`, `data/kit/v3/upper/laneE/s1182_top_refit.log:1-14`, `scripts/global/v3_s1182_joint_wind_judge.py:1-264`, and `tempest/output/upper_wind_joint.py:1-168`.
- **Two subtle facts missed in v3:**
  1. **The `56–77 km` Markov recursion did NOT cause `λ_min = -0.0018`!** In `s1182_top_refit.log`, `o2b0` (`-0.0019139`) matches `o3b0` (`-0.0019148`) and `o2b3` (`-0.0017809`) matches `o3b3` (`-0.0017816`) to **4–5 digits** across `order=2` vs `order=3`!
  2. **`o2b0` (NO blanking!) ALREADY passes Rules 2, 4, 5, 8, AND 9:** `logscore_vs_old = -2.013 [-3.282, -0.499]` (`40x = -15.269`, `other = -1.922 [-3.181, -0.404]`), `62–72 km` roughness `u = 0.88..0.96`, `v = 0.87..0.99` (all inside `[0.80, 1.25]`!). Only `u` at `74 km` (`1.37`, vs `v = 0.99`), `Rule 6` (`-0.00191`), `Rule 7` (unblanked top noise, `u` bend `1.56..1.82`), and `Rule 3` (`-4.80%` / `-3.89%` vs `-5.0%` against `fade` — `steps_vs_five = -11.55% / -10.70%`!) missed!
  3. **Global 3 km blanking (`o2b3`) caused the regressions:** it censored clean `600`/`601`/`031` flights too, pulling `72 km` roughness to `0.78 / 0.76`, `70–76 step1` `range90` to `0.738–0.746`, and flipping unblanked `logscore_vs_old` to `+2.137 [-1.399, +7.975]` (`other +2.263` vs `40x -16.245` -> Rule 9 FAIL).
  4. **Sensor-noise fingerprint in `w21_rough_source.log`:** median 1 km bend (`38–60 km`) is `4.3 m/s` (`600`/`601`, n=7,007), `4.9 m/s` (`031`, n=7,252), vs **`7.8 / 7.6 m/s` (`400`/`401`, n=399 — `1.8×` rougher)**; `station+sensor` explains **`56%`** of `log(bend)` var at `dz=1 km`, dropping to `33%` (`dz=2`) and `19%` (`dz=3`) — the textbook additive white-noise signature! Same-station/day/sensor residual correlation *rises* with `dz` (`0.37` -> `0.43` -> `0.47`), confirming real geophysical wave climate mixes with radar noise (`71124 = 10.0 m/s` vs `78801 = 2.2 m/s`).

### Exact Mathematical Proof & Reopening Recipe (`[DERIVED]`, **PARKED**)
1. **Exact PSD Root Cause (Block Congruence Theorem):** In `w25_top_refit.py:72-74`, `p ⊆ L` and `S_r = (1/n) E^T E ⪰ 0`, so
   `[[C_LL, C_Lp A^T], [A C_pL, A C_pp A^T + S_r]] = [I; A P] C_LL [I, P^T A^T] + diag(0, S_r)`.
   Thus the Markov step is **algebraically guaranteed PSD** for ALL `order >= 1`, ALL ridges, ALL heights iff `C_{hz<56, hz<56}` is PSD! The `-0.0018` / `-0.0019` comes **100%** from `fit_new` (`w25_top_refit.py:66`) using unprojected pairwise-deletion `shrunk(pcov(...))` on `hz < 56` (`28–55 km`). Fix if reopened: a convex PSD base estimator (e.g. diagonal-ridge/Ledoit-Wolf or EM on `28–55 km`) — zero final eigenvalue clip!
2. **No-blanking 2-lag / difference-autocovariance noise model:** Estimate white noise `σ_{sen,st}^2` from `Δz`-invariance of `E[(d^2_Δz x)^2] = E[(d^2_Δz s)^2] + 6 σ^2` (for power-law gravity waves `E[(d^2_2 s)^2] ≈ 2^γ E[(d^2_1 s)^2]`) cross-checked by `E[δx_k δx_{k+1}] = E[δs_k δs_{k+1}] - σ^2` (separating radar tracking noise from real station wave climate!), then deconvolve `S_{r,true} = S_{r,obs} - diag(σ^2_{sen})` per sensor instead of global 3 km blanking.
- **STOP-RULE RESPECT:** Per `docs/plans/V3_SPRINT_PLAN.md:520` (*"no more variants on these rockets... Reopens with rockets not used here, or a measured noise model per sensor in place of blanking"*), **NO Horizon A blueprint emitted on the 1969–88 rockets!** Parked for `META_SYNTHESIS #14` mirror note / future fresh-rocket reopening.

---

## Next Step
- Sync `PUZZLES.md` v4 to `conceptual_feed/` on **Pass 84 `META_SYNTHESIS #14`**!
- **Pass 82–83 (Active High-EV):** Draft & Crucible **`dossiers/mr48-bcd-and-diag-fit.md`** (the real `0x60` salvage from Crucible #12 `6d3d5d48`!).
