# `SQC-6` — Status Quo Challenger Wave #6: Multi-Piece `0–80+ km` Column Stitching & Daily-Mean `clim_2deg` Blend

Pass 43 (`STOCHASTIC_GEOM` / `ATMOS_DYNAMICS`) | Date: 2026-12-25 | Zero compute, read-only repo checks.
Tags: `[VERIFIED_REPO]` | `[VERIFIED_LIT]` | `[DERIVED]` | `[CONCEPTUAL]`.

## 1. Steelman Case FOR the Status Quo
- **Why multi-piece `0–18 / 18–34 / 34–80+` exists (`one-net-0-80` graveyard):** Lower levels (`0–18 km`) explain **`<= 3.1%`** of upper-level variance (`docs/ideas/slop_graveyard.jsonl`, `one_model.md`, `iss.22`), so splitting by physical regime prevents wasting capacity on a near-block-diagonal covariance matrix.
- **Why `clim_blend.py` exists:** A `2°` ERA5 climatology anchor beats raw neural nets on aloft winds in out-of-distribution regions (`clim_blend.py:5-8`), and `AOA` `r = DI / thr` safely fades predictions back to climatology far from training data.
- **Exact hydrostatic helpers already exist:** `tempest/output/global_atmosphere.py:167-189` implements `hydrostatic_lnp` and `hydrostatic_at` (`mr.06`).

## 2. Attack — 5 Verified Structural Defects (`[VERIFIED_REPO][DERIVED]`)
1. **Per-column independent rank blending breaks vertical/cross-variable coherence (`tempest/scoring/clim_blend.py:92-95`):** `r = np.argsort(np.argsort(x, 1), 1); (1-w)*x + w*take_along_axis(q, r, 1)` runs **`179` separate `argsort`s**! Whenever `w` jumps between height bands (`0–1`, `1–5`, `5–12`, `12–18 km`) or differs across `u, v, T, RH`, independent rank matching breaks smoothness and joint `(u, v, T)` balance.
2. **Diurnal-cycle erasure AND `8×` latency trap in `BLEND_DAY_MEAN` (`iss.29`, `tempest/output/global_atmosphere.py:282-302`):** `.7/.8` blending against the `2°` table strips the raw model's `.43/.25` 10 m wind diurnal cycle down to `.02–.08` (`iss.29`). Worse, the built-in opt-in fix `day_mean_q()` runs **8 full extra ONNX forward passes (`hours = t + 3k, k = -4..3`)** per query — multiplying the `157.9 ms` (`mr15_latency_v1.json`) budget by **`~8×` (`~1.26 s`, `> 5×` over the `250 ms` cap!)** if turned on at serving time!
3. **Discrete month-step `drivers()` & `iss.37` / `iss.27` seam leaks (`tempest/output/global_atmosphere.py:251-258`, `tempest/geo/clim_global.py:42-43`):**
   - `drivers()` snaps `(oni, wwv, qbo30, qbo50)` to `t.to_period("M")`, injecting a **step discontinuity at `00:00 UTC` on day 1 of every month** even inside a continuous `chain=` rollout (same defect class that caused `4.2–7.1×` month-end jumps above 18 km in `s1.193`, `iss.37`!).
   - `clim_global.py:42-43` allows `last=2023` (`iss.24`: `DEV 2022–23` overlap inside served table, locked EOF coordinates via `on_coords` at `clim_global.py:72-80`), and `strat_v1` was trained through `2022` (`iss.27`).
4. **Hardcoded global lapse rate in `table_quantiles` (`tempest/scoring/clim_blend.py:29,51`):** `LAPSE = -0.0065 K/m` adjusts `t2m` and `T < 10 km` identically for every latitude, season, and inversion — distorting high-latitude winter inversions and steep mountain pads.
5. **Unbounded piecewise seam variance loss (`SEAM-3`, `SEAM-5`, `hide-seam-variance`):** Post-splicing separate `0–18 / 19–34 / 34–80+` models with linear blend weight `w` loses variance by $1 - \sqrt{(1-w)^2 + w^2 + 2w(1-w)\rho}$ (`hide-seam-variance` salvage formula!), while `sp` is excluded from `day_mean_weight()` (`global_atmosphere.py:194-198`) and blended on its own `col_band` rather than derived from one unified `hydrostatic_lnp` pass.

## 3. Three Genuinely Different Alternatives

| Alternative | Exact Mechanism | Horizon / Cost | Defects Killed |
|---|---|---|---|
| **`A1`. Zero-Extra-ONNX Analytical Diurnal Delta (`mr.46` synergy)** | Replace `day_mean_q`'s **`8` extra ONNX passes** with a tiny `<= 20 KB` pre-fitted `2`-harmonic diurnal delta table `Δ_diurnal(lat, lon, month, solar_hr, z)` on `0–3 km` `u, v, T` (from ERA5 `<=2021` or airport-corrected `mr.44`/`s1.217` cycle!), leaving serving latency at **`1×` (`~158 ms`)**! | Horizon A (needs `mr.44`/`s1.217` check first), `< 0.05 ms` CPU | **#2** (`iss.29` + `8×` latency cliff!) |
| **`A2`. Continuous-Time `drivers()` + `C¹` Band Taper + Seasonal `LAPSE(lat, month)`** | Linearly interpolate `(oni, wwv, qbo30, qbo50)` between adjacent month centers (day 15 → day 15) in `global_atmosphere.py:251-258` (exact analogue of `s1.193` `iss.37`, extended to `0–18 km`!). Smooth `w(z)` across band edges with a `C¹` taper and replace hardcoded `-0.0065 K/m` with latitude×season `LAPSE` (`<= 2021` fit). | Horizon A, **0 GPU**, `< 0.1 ms` CPU | **#3, #4** (day-1 step jump + `LAPSE` bias!) |
| **`A3`. Block-Sparse Conditional Column + Single Hydrostatic Manifold** | Factorize $p(x_{0-80} \mid c) = p(z_{\text{slow}} \mid c)\, p(x_{0-18} \mid c, z_{\text{slow}})\, p(x_{18-34} \mid c, z_{\text{slow}}, \Pi_{14-18} x_{0-18})\, p(x_{34-80} \mid c, z_{\text{slow}}, \Pi_{30-34} x_{18-34})$ with damped Schur transition `Σ₂₂ = A Σ₁₁ Aᵀ + D_ε` (`PUZZLES.md` `0x5d`, `λ_min > 0` across every join!), followed by **one** `hydrostatic_lnp` integration. Avoids `one-net-0-80`'s `<=3.1%` waste *and* seam variance loss! | Horizon B / V4 (`mr.24`, `s1.182` synergy) | **#1, #5** (`iss.15/18/22/30/43`!) |

## 4. Cheapest Zero-GPU Falsifiers
1. **For `A2` (Month-boundary jump in `0–18 km`):** Measure `|x(day 1 00:00) − x(last day 23:00)| / median |1-hr diff|` across `12` month ends inside `GlobalAtmosphere.sample(..., chain={})` with discrete `t.to_period("M")` vs midpoint-interpolated `drivers()`! *(Same `s1.193` metric that caught `4.2–7.1×` above 18 km!)*
2. **For `A1` (`BLEND_DAY_MEAN` latency check):** Time `day_mean_q()` vs baseline `sample()` (confirm `~8×` ONNX cost breaches `250 ms`), and compare `1×` harmonic `Δ_diurnal` residual vs `8×` `day_mean_q` on `2019–21` `<= 3 km` hours.
3. **For `A3` (`mr.24` synergy):** Compute seam variance loss $1 - \sqrt{(1-w)^2 + w^2 + 2w(1-w)\rho}$ (`hide-seam-variance` diagnostic) at `18 km` and `34 km` across current served bundle vs conditional Schur bridge!

## 5. Status & Next Step
- **`SQ-06`** marked **`cracked`** in `STATUS_QUO_LEDGER.md`.
- **Next:** Pass 44 (`ATMOS_DYNAMICS`) — Deep-dive **`A2` (`drivers()` continuous-time interpolation + `C¹` `w(z)` taper + `LAPSE(lat, month)`)** checking `tempest/ingest/indices.py`, `tempest/geo/clim.py`, `s1.193` exact code/metrics, and `global_atmosphere.py:251-258` — ready to draft our next **0-GPU Horizon A blueprint** in Pass 45 (zero overlap with `mr.84`, `arm J`, or `iss.51` source-count!).
