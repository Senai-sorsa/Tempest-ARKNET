# `SQC-2` — Status Quo Challenger Wave #2: Is Flat Difference-Space `cumsum` Optimal?

Pass 17 (`STRUCT_NUMERICS`) | Date: 2026-12-25 | Zero compute, read-only repo checks.
Tags: `[VERIFIED_REPO]` | `[VERIFIED_LIT]` | `[DERIVED]` | `[CONCEPTUAL]`.

## 1. Steelman Case FOR the Status Quo
- **Current backbone (`tempest/profiles/diff.py:1-12`):** `[surface value x_0, 43 neighbour differences d_k = x_k - x_{k-1}]`, inverted via `np.cumsum(d, axis=-1)` (`torch.cumsum` in `train.py:1135`).
- **Strengths `[VERIFIED_REPO]`:**
  1. Makes `step_weight` (`afcrps` on `d_k`) trivial — direct loss on 1-step height differences!
  2. Exact bijection (zero truncation loss; sharp inversions and thin jets preserved).
  3. Deeply woven into existing `depart_bank`, `ft_anchor_splice` (`train.py:456-475`), `obs_draw`, `terrain_head`, `lowrank`, and `jump`.

## 2. Attack — 4 Structural Weaknesses (`F2`)
1. **Severe ill-conditioning of `cumsum` (`[DERIVED]`):** The $44 \times 44$ lower-triangular matrix $L$ (`L_ij = 1` for `i >= j`) has $\sigma_{\max}(L) \approx 2N/\pi \approx 28.0$, $\sigma_{\min}(L) \approx 0.5 \implies \kappa(L) \approx 56$ and **Hessian conditioning $\kappa(L^\top L) \approx 3,136$** for any level-space loss!
2. **Surface-to-aloft error propagation (`F2`, `[VERIFIED_REPO]`):** `d_0` (10 m surface — noisy & mast-exposure biased `iss.42`!) multiplies the constant vector $(1, 1, \dots, 1)$ across ALL 44 heights. Unless the MLP emits an exact negative compensating error in `d_1` (50 m), every 10 m offset shifts the entire `0–18 km` column. *(Historically confirmed by `terrain_head` comment `model.py:294-296`!)*
3. **Asymmetric gradient load (`[DERIVED]`):** Under `afcrps(phys_std(d))`, `d_0` accumulates gradients from all 44 heights while `d_43` (18 km) sees only 1 height — forcing the flat 179-D output layer to maintain delicate $44^2$ anti-correlations to control upper-level variance (`iss.07`, `iss.19`, `iss.09`, `iss.12`).
4. **Non-uniform step normalization skew:** `ts` standardizes every `d_k` independently, conflating `40 m` near-ground steps (`10→50 m`) with `500 m` upper steps (`F6`, `12.5×` per-m weight gap).

## 3. Three Genuinely Different Alternatives (All Exact Bijections, Zero Truncation Loss!)

| Alternative | Transform `x = M z` | Condition # $\kappa(M)$ | Shipping Cost | Key Trade-off / Repo Clash Check |
|---|---|---|---|---|
| **A1. Direct Level Space (`M = I`)** | Predict `x_0..x_43` directly (standardized by `ps`, NOT `ts`); compute `d_k = x_k - x_{k-1}` *afterward* for `step_weight`. | **`1.000`** | **0 B, 0 ms** (reuses existing weights shape!) | Simplest possible baseline test! Completely decouples 10 m exposure (`x_0`) from 18 km (`x_43`). Risk: adjacent levels might lose slight smoothness (mitigated by `step_weight`). |
| **A2. Full Untruncated Orthonormal `DCT-II` / Haar Basis (`M = Q`)** | Output `44` spectral/wavelet coefficients per variable (NO truncation!), reconstruct `x = Q z` (`44×44` constant matmul!). | **`1.000`** | **~7.7 KB**, `<0.01 ms` ONNX, torch-free | Separates column mean (`k=0`), tropopause dipole (`k=1` → **`iss.07`/`iss.19`!**), jet modes (`k=2..4`), and fine layers (`k=20..43`) into orthogonal coordinates! Parameter-free (zero fit leakage!). Check overlap with unbuilt `mr.69` (`dct-vertical-operator`) — note `mr.69` is a *layer*, this replaces the *`cumsum` output basis*! |
| **A3. Full Untruncated Column-EOF / KL Basis (`M = U_EOF`, fit `<= 2018`)** | Exact PCA/KL eigenvectors of standardized `<= 2018` training profiles (keep ALL 44 modes; diagonalizes covariance!). | **`1.000`** (whitens variance too!) | **~31 KB** (`4×44×44` float32), `<0.01 ms` ONNX | Optimal energy compaction & covariance decoupling (verified literature `[VERIFIED_LIT]`), **zero** overfitting of truncated `wavelet-mf-lnp`! Risk: data-fitted basis must be fit strictly `<= 2018` (`mr.16`) and needs base-stage retrain (not drop-in fine-tune over `diff` init!). |

*(Note on `ilr-theta`: monotone $\theta$-increments force hard $N^2 \ge 0$ everywhere — violates real unstable BL / thin low-Ri layers, graveyard Law A!)*

## 4. Cheapest Decisive Falsifier (Base-Stage, `2019–21`, fit `<= 2018`)
- **Pure `HORIZON_A` (base-stage fresh train, NOT fine-tune!):** Compare `mr.16_base` (`diff + cumsum`, $\kappa \approx 56$) vs **A1 (`M = I` direct level space)** vs **A2 (`M = Q_DCT`, full untruncated orthonormal)** — keeping **exact same dataset, exact same `score()` loss, exact same `step_weight`, exact same seed/steps** (only replacing the parameterization `d -> cumsum(d)` with `z -> x` inside `Generator` output, returning `to_diff(x)` so downstream `train.py` / `depart_bank` / `ft_anchor` / `Sampler` stay 100% compatible!).
- **WAIT — check why that is SO clean:** Returning `to_diff(M z)` from a thin zero-overhead output wrapper lets us test **A1 (`M = I`)** and **A2 (`M = Q_DCT`)** *without* touching `depart_bank`, `ft_anchor_splice`, `obs_draw`, or `Sampler` — literally **1 matrix multiply + `torch.diff`**, **bit-for-bit opt-in** when off!
- **Next:** Pass 18 = Meta-Synthesis #3 (`conceptual_feed/` sync). Pass 19–20 = **Draft + Crucible #3** for **`dossiers/orthonormal-output-basis.md`** (base-stage `A1` vs `A2` — **NO loss-only tweak, pure `ASSUMPTION_DELETER` eliminating $\kappa = 56$ `cumsum`!**).
