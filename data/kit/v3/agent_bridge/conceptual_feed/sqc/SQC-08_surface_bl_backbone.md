# `SQC-8` — Status Quo Challenger Wave #8: Surface Layer & Boundary Layer (`0–300 m`, Goal 3 `0–30 m`!)

Pass 57 (`ATMOS_DYNAMICS` / `AERO_FLIGHT`) | Date: 2026-12-25 | Zero compute, read-only repo checks.
Tags: `[VERIFIED_REPO]` | `[VERIFIED_LIT]` | `[DERIVED]` | `[CONCEPTUAL]`.

## 1. Steelman Case FOR the Status Quo
- **Fast, simple, zero-table fallbacks:** `gram_output.py:92-97,210-255` (Turner 1964 + Golder 1972 + Businger–Dyer `-5*min(ζ,1)`) is self-contained, zero-latency, and already tuned against ERA5 `blh` (`0r6`/`0r7`: `C_NEUTRAL=0.15`, `C_STABLE=0.8`, `BL_H_MAX_M=1500`, `BL_H_MIN_M=50`, `BL_SEA_NEUTRAL=True`, `BL_SCALAR_SPEED=True`).
- **`to_heights.py:165-177` avoids noisy surface pressure-level interpolation:** Anchoring wind `< 100 m` strictly on `(u10, u100)` (`wind_from=100`, `AU-18`) prevents fake `100–150 m` shear steps from pressure levels right above `100 m`.
- **`site_shift.py:29,57-79`:** Default `reindex` intentionally leaves `u, v` unshifted (avoided `0–1 km` borderline wind regression on `2024` tests), and `iss.48`'s `t_below="own"` waits cleanly on `D-24`.

## 2. Attack — 5 Verified Structural Defects (`[VERIFIED_REPO][VERIFIED_LIT][DERIVED]`)
1. **Verified `-40.4%` wind error at Goal 3's exact `20–40 m` band (`wind-law-below-50m`, `s1.210`, `0x47`, `iss.21`):** Default `0–50 m` holds wind flat below `10 m` and linearly interpolates `10 → 50 m`. On `0x47` tower diagnostic, stability-aware interpolation cut **`20–40 m` error by `-40.4% [-45.8, -34.7]`** (vs neutral log fill `-2.8% [-16.5, +10.7]`)!
2. **Discrete Turner/Golder step cliffs + hardcoded `z0 = 0.1` (`gram_output.py:92-97,225-232`):** Integer `TURNER_KT` (`[2,4,6,7,8,10,11,12]`) and `elev_deg` edges (`[0,15,35,60]`) jump `1/L` discontinuously on tiny wind/sun changes (`G` class arbitrarily extrapolated `F × 1.5`). Hardcoded `z0 = 0.1` fails across grass/forest/urban towers (explaining `mr.43`'s `0x47` cross-site failure: ARM `-2.2%`, Karlsruhe `+7.6%`, Lindenberg `+4.5%`!).
3. **Capped `-5.0 * min(ζ, 1.0)` over-mixes strongly stable nocturnal BLs (`gram_output.py:210-216`, `F13`, `iss.16/21/47`):** Imposes an unphysical kink/floor at `ζ = 1.0`, whereas **Cheng & Brutsaert (2005)** (`lit-cheng-brutsaert-2005`: $\Psi_m = \Psi_h = -a\ln[\zeta + (1+\zeta^b)^{1/b}]$, `a ≈ 6.1, b ≈ 2.5`) and **Beljaars & Holtslag (1991)** (`lit-beljaars-holtslag-1991`) stay smooth into very stable nights! *(Warning: changing `_psi_m` alone shifts `u*` and `h_n`, requiring matched `C_NEUTRAL`/`C_STABLE` check!)*
4. **Neutral `ln(z)` & linear `2 m → ~300 m` `T` baked into ERA5 training targets (`to_heights.py:165-177`, `F11`):** Every ERA5 training target interpolates wind `< 100 m` with neutral `ln(z)` (no stability curvature, no nocturnal veering) and `T, RH` linearly from `2 m` to lowest pressure level (`~300 m+`), blurring shallow radiation inversions (`iss.16`, `iss.21`, `iss.47`).
5. **Hardcoded `Z0_LOG = 0.1` & missing displacement height `d0` (`site_shift.py:29,76`, `gram_output.py:239,246`):** Neither `site_shift` (`wind_below="log"`) nor `gram_output` accounts for displacement height `(z − d0)` over forests/urban sites or actual sector `z0` (`mr.47`, `D-14`). *(Note: `iss.48` `t_below="own"` is already staged on PC2 / `D-24` — do NOT duplicate!)*

## 3. Three Genuinely Different Alternatives

| Alternative | Exact Mechanism | Horizon / Cost | Defects Killed |
|---|---|---|---|
| **`A1`. Endpoint-Anchored `CB05` / `BD` `0–50 m` MOST Interpolation (`s1.210` Form S!)** | Compute bulk Richardson number `Ri_b` directly from each **member's own** `(u_10, v_10, T_10)` & `(u_50, v_50, T_50)` → continuous `ζ = z/L` (Businger–Dyer unstable, **Cheng & Brutsaert 2005** stable — **zero Turner/Golder cliffs, zero `-5*min(ζ,1)` cap!**), interpolating wind speed between `10 m` and `50 m` anchored strictly at both endpoints (`z=10, 50 m`), plus matched log/stability profile down to `2 m` (and checking `z0` sensitivity `{0.01, 0.1, 0.5}` vs `ESA CCI/C3S 300 m`!). | **Horizon A, 0 GPU**, `< 0.05 ms` CPU, `0` ONNX ops! | **#1, #2, #3** (targets **`-40.4%` at `20–40 m`**, Goal 3!) |
| **`A2`. Continuous `Ri_b` → `L` Replacing Turner/Golder in `gram_output.boundary_layer()`** | Replace `TURNER`/`GOLDER` lookup tables with continuous `Ri_b(10, 50)` + `CB05` stable branch (refitting `C_NEUTRAL`, `C_STABLE` on `<= 2021` ERA5 `blh` so `0r6`/`0r7` skill doesn't regress!). | Horizon A/B, **0 GPU**, needs `<= 2021` `blh` refit | **#2, #3** |
| **`A3`. Multi-Climate Tower-Conditioned `0–300 m` Target + Sector `(z − d0, z0)`** | Combine `mr.18` masts (Cabauw, Lindenberg, NREL, ARM — **non-commercial judge only** where restricted; CC BY/open for training!) + `ESA CCI/C3S 300 m` `1992–2020` `z0` (`DATASETS.md` v3, `D-14`) + L2-shrunk `mr.31` site offset (`iss.42`) to replace neutral `ln(z)` ERA5 `0–100 m` targets. | Horizon B / V4 (`mr.47`, `mr.18`, `D-14`) | **#4, #5** (`iss.21/42/47`!) |

## 4. Cheapest Zero-GPU Falsifier (`A1` — `0x47` Follow-Up!)
- Run `A1` (**endpoint-anchored `CB05`/`BD` from each member's own `(10 m, 50 m)` `(u, v, T)`**) on the **exact same `mr.18` multi-site tower judge** used in `0x47` (`2019–21`, leave-site-out across Cabauw/Lindenberg/ARM/NREL — **0 GPU!**), comparing: (a) flat/linear baseline (`10–50 m`), (b) neutral log, (c) `s1.210` Businger–Dyer `-5*min(ζ,1)`, and (d) **`CB05` smooth stable** across `20–40 m` AND `2–10 m`, plus calm-night (`u10 < 2 m/s`, `Ri_b > 0.25`) stability!
- **PASS:** Beats linear AND `-5*min(ζ,1)` cap on **strongly stable nights (`ζ > 1`)** across **all** tower sites (no single-site overfit like `mr.43`!).

## 5. Status & Next Step
- **`SQ-08`** marked **`cracked`** in `STATUS_QUO_LEDGER.md`.
- **Next:** Pass 58 (`ATMOS_DYNAMICS`) — Inspect existing `s1.210` / `0x47` tower scripts (`scripts/global/v3_s210*` or `REBUILD_LOCAL_EXPERIMENTS.md` `0x47`!) + `tempest/output/near_ground*.py` (if present) so Pass 59 can draft a razor-sharp, zero-overlap **0-GPU Horizon A blueprint `dossiers/cb05-anchored-0-50m-most.md`**!
