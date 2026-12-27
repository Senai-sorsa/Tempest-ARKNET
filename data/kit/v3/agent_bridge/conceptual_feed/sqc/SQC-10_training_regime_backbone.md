# SQC-10: Training Regime Backbone (`SQ-10` — Steelman → Attack → Alternatives → Falsifier)

- **Pass:** 63 (`2026-12-25`) | **Target:** `tempest/generator/train.py:42-210, 1474-1520, 1892-1960`, `configs/rebuild/i5e_base.toml`, `mr16_base.toml` | **Status:** `cracked` (**completes `10/10` initial Status Quo Challenger waves!**)
- **Donor:** `INFO_STATS` / `STRUCT_NUMERICS` | **Prior Art Checked:** `LEDGER_REPORT.md` §7/§9 (`steps` 500–16k, `batch` `{4096, 8192}`, `ema_decay` `{0.999, 0.9995}`, `antithetic` closed, `mr.42` queued), `REBUILD_LOCAL_EXPERIMENTS.md` (`D1-004`, `0t4`, `0tt`, `F-29`), `train.py:1940-1960`.
- **Non-overlap:** Zero collision with `task_020`, `proactive_029–032`, `pc2-integration` (`ema_lag_steps` belongs to `pc2_b1`), `mr.33`, `mr.84`, or `D-24`/`iss.48`.

---

## 1. Steelman (Why the Current Training Regime Exists)
- `[VERIFIED_REPO]` `batch=4096`, `m=4`, `steps=8000` (base) / `4000` (fine-tune), `lr=1e-3`, `weight_decay=1e-4`, `store_dtype="float16"`, `amp=True` (`bf16`), `ema_decay=0.999`, `keep_last=True` is fast (~28 min for `mr16_base` `width=512`), fits the whole normalized dataset on GPU (~2 B × 192 cols/row), and matches ECMWF AIFS-CRPS (`m=4`).
- `keep_last=True` avoids selecting checkpoints on clean-ERA5 validation loss (which penalizes balloon-scale spread).

## 2. Attack — 5 Verified Structural Defects (`[VERIFIED_REPO]`)

| # | Defect | Exact Location | Mechanism / Impact |
|---|---|---|---|
| **S10-1** | **ZERO gradient clipping with heavy-tailed Student-t `nu=4, clip=8` draws** | `train.py:1940`, `i5e_base.toml:40-42` | `gnorm = torch.nn.utils.clip_grad_norm_(model.parameters(), float("inf"))` is **measure-only**. Rare `|t| ≈ 8` outliers on `noise_t_head` pass unclipped spikes into AdamW second moments & `bf16` matmuls, distorting effective step size across all parameters (`mr.65` / `SQC-3` saw noisy tail sensitivity!). |
| **S10-2** | **Hardcoded `store_dtype="float16"` + `bf16` forward autocast vs `κ = 136/169/689`** | `train.py:1474-1482`, `i5e_base.toml` (`amp=True`) | FP16 stores only 10 mantissa bits (`spacing 0.004–0.016` at `|z| ∈ [4, 16]`), and `bf16` autocast cuts matmuls to 7 bits (`eps ≈ 7.8e-3`). Combined with **`proactive_018`'s real-unit finding (`T` steps up to `39×` finer than levels)**, small calm-night inversions and `10–18 km` difference targets lose fine precision before the loss even runs (`vario_eps` needed `1e-4` in `s1.17`!). |
| **S10-3** | **Low `m=4` pairwise count (`C(4,2) = 6` pairs) while `m_final` sits UNUSED** | `train.py:58, 1892-1895`, `i5e_base.toml:15` | At `m = 4`, each row gets only **`6` pairwise differences** for `afcrps(alpha=1.0)`, `es_weight=0.1`, `spec_weight=0.1`, and `shear_tail_weight=1.0`. Spread/covariance gradients have high variance — compounding `task_020`'s weak loss curvature (`.03–.48%` excess). Meanwhile `m_final` / `final_steps` is **already coded in `train.py:1892`** and completely unused (`0`)! |
| **S10-4** | **Constant `ema_decay=0.999` (`ema_warmup=False`) retains early under-spread weights** | `i5e_base.toml:34`, `train.py:50, 1952-1960` | Constant `0.999` leaves `0.999^4000 ≈ 1.8%` step-0 weight in 4k fine-tunes (`13.5%` at step 2k, `36.8%` at step 1k; `D1-004`). `ema_lag_steps` (`pc2-integration`, `b1`) patches this by subtracting `d^K E_{T-K}` and dividing by `1 − d^K`, which amplifies late-step noise if `d^K` is sizable. |
| **S10-5** | **Unmapped regime corners: `batch` `{4096, 8192}`, `lr_mult`, uniform `wd=1e-4`** | `LEDGER_REPORT.md:765`, `i5e_base.toml:19-21` | `batch` has never been tested past `8192` (`mr.42` pending `16k`). `lr` decays via plain cosine with zero warmup (`lr_warmup_frac=0`), and `weight_decay=1e-4` applies equally to `linear` / `noise_t` / `LayerNorm` / biases (note: verify whether `optimizer` splits biases/LN out of `weight_decay` in `train.py`!). |

## 3. Alternatives (Non-Overlapping, Ranked)

| Option | Design | Compute | Pros / Cons |
|---|---|---|---|
| **`A1` (Zero-code existing flag!)** | **`m_final = 16, final_steps = 800`** (last `10%` of base `8,000` steps — **already implemented at `train.py:58, 1892`!**): `C(4,2) = 6 → C(16,2) = 120` pairwise samples (`20×`!) right where the cosine LR lands in the spread/tail minimum. Zero inference/ONNX/bundle/latency change! | `~+1.1×` base time (`~+0.3 h` per 4-net seed on `mr16_base`!) | Zero code changes, directly sharpens `afcrps(alpha=1)` + `es` + `shear_tail` + `layer_cross` spread gradients! Needs `D-01` 3-seed check (paired against `m_final=0`). |
| **`A2` (1-line precision/clip audit)** | **Paired `store_dtype="float32"` + `amp=False` check (existing flags!)** AND optional `grad_clip` (`max_norm = 10.0` measured against `gnorm` distribution in logs first!) — check `F-29` log first to confirm whether `fp16 -> fp32` was already falsified on `i5e`-class recipes! | `0.00 h GPU` log audit → optional 1-seed check | Immediately tests whether `S10-1`/`S10-2` contribute to `iss.51` excess wind tail or calm-night BL variance loss. |
| **`A3` (Horizon B)** | **Noise-free gradient accumulation + Karras power-law EMA (`σ(t) = t^γ`) + per-group `wd=0` on norms/biases/`linear`** + `m=4 → 16` curriculum (`batch=16384`, aligned with `mr.42`!). | Horizon B | Clean modern generative-training recipe; zero inference cost. |

## 4. Falsifiers & Next Verification
- **Zero-GPU Pre-checks (before any Horizon A dossier):**
  1. Check `train.py` optimizer setup for `weight_decay` on `LayerNorm`/biases/linear terms (`S10-5`), and `train.py` `gnorm` values in recent logs (`S10-1`).
  2. Check `REBUILD_LOCAL_EXPERIMENTS.md` for `F-29` (`store_dtype="float32"`) and `F-15` (`m_final`) prior verdicts!
- **`A1` (`m_final=16, final_steps=800`) Pass Rule (`D-01` aligned):** raw `mr16_base` `2019–21`, `3` seeds vs `m_final=0`: paired improvement on `vario u/v/T` or `tw spd>q90` / `shear 0–1 km` with 3-seed mean clear of 0 and `<= 1` seed clearly worse; zero step/level regression `> +1%`.
- **Fail:** If `F-15` (`m_final`) already tested `16` and tied noise, keep `m=4`!
