# proactive_047: 0-GPU fix real fp16 NaN/inf bugs in s25_losses._norm & b101_loss.fes1 (V4 B1-01) + opt-in wd_no_decay & full-opt grad_clip

written 2026-12-25 18:30; check it before use

# Blueprint Dossier: `energy-score-and-adamw-hygiene` v2 (Pass 93 -> Repaired Pass 94 per Crucible #16 — `SQ-10 A2`, 0-GPU `fp16` `NaN`/`inf` Fix!)

> **Provenance:** Zero-compute conceptual research loop (`SQC-10 A2`), **retargeted after Crucible #16 (`7d39deae`, Pass 94)** caught that PyTorch 2.11's `model.py:553,555` `.norm()` already has `0` `NaN`s (and changing it unconditionally **breaks `golden_train.json` / `test_s25.py`!**), while **discovering the REAL unpatched `fp16` `NaN`/`inf` bug right beside it in `tempest/generator/s25_losses.py:23-24` (`_norm`) AND `tempest/generator/b101_loss.py:22` (`fes1`)!** **0.00 h GPU**, preserves **`golden_train.json` & `test_s25.py` 100% byte-identical**, zero overlap with `mr.18/44/45/47`, `0x81–0x94`, `task_030–035`, `B5-01`, or `D-25`.

## 1. `id_and_title`
- id: energy-score-and-adamw-hygiene
- title: Fix real fp16 NaN/inf bugs in s25_losses._norm() and b101_loss.fes1() (float32 cast) plus opt-in wd_no_decay and full-opt grad_clip flags

## 2. `target_bottleneck`
- target: iss.03
- gap: Crucible #16 (`7d39deae`, PyTorch `2.11.0+cu128`) proved **`model.py:550-556` `energy_score()` is NOT broken** (`nan_g=0, inf_g=0` in `fp32/bf16/fp16`; touching it breaks `golden_train.json`!), **but verified a REAL unpatched `fp16` `NaN`/`inf` bug** in two sibling loss modules: (1) **`tempest/generator/s25_losses.py:23-24`** (`_norm(x) = torch.sqrt(x.pow(2).sum(-1) + 1e-12)`, NO `.float()` cast!) — in `float16`, `1e-12` underflows to **`0.0`** (exact tie -> **`nan_g=64`!**) and `|x|=300.0` overflows `65504` (**`loss=inf, nan_g=64`!**), affecting `energy_score_beta`, `shear_vec_es`, `twes`, `sig`, and `energy_distance`! (2) **`tempest/generator/b101_loss.py:22`** (`fes1`: `norm = lambda a: torch.sqrt((a * a).sum(-1) + eps)`, NO `.float()` cast!) — **identical `fp16` underflow/overflow bug!** Plus two low-urgency opt-in hygiene gaps (saved logs across `2,299` files / `14,781` `grad` values show **`0` `NaN`/`inf`s, `p50=0.120, p99=2.968, max=9.376`**): (3) `train.py:1688,1692,1710` decay `LayerNorm`/biases/2-D positional embeddings (`model.py:206,495`), unlike `logsig`/`site` (`:1694,1705`); (4) `train.py:2019` calls `clip_grad_norm_(model.parameters(), float("inf"))` (`model`-only, missing `logsig`, `site`, `aux`!).

## 3. `thinking_move`
- move: ASSUMPTION_DELETER — Leaves `model.py:550-556` untouched (preserving `golden_train.json` and `test_s25.py` byte-identity!), promotes **only** the `sqrt(sum(x^2) + eps)` norms in `s25_losses.py:24` and `b101_loss.py:22` to `float32` (casting back to `x.dtype`), and adds strictly default-OFF opt-in `wd_no_decay=False` (incl. `conv_pos`/`height` embeddings!) and `grad_clip=0.0` (clipping **all `M["opt"].param_groups`!**).

## 4. `exact_math_and_mechanism`
- equation:
  1. **REAL `fp16` `NaN`/`inf` fix (`s25_losses.py:23-24`, `b101_loss.py:22`):**
     - `s25_losses.py:23-24`: `def _norm(x): return torch.sqrt(x.float().pow(2).sum(-1) + 1e-12).to(x.dtype)` *(Note: in `fp16`, `sqrt(179)*300 = 4013.7 <= 65504` fits cleanly, though `|x|=6000` would still overflow `.to(fp16)` to `inf` — keep `x.float()` callers in `fp32` when unbounded! Zero `1e-12` underflow, zero `300^2` overflow, exact return dtype `x.dtype` preserved!)*
     - `b101_loss.py:22`: `norm = lambda a: torch.sqrt((a.float() * a.float()).sum(-1) + eps).to(a.dtype)` (identical fix for direct `fes1` callers, preserving `eps=1e-12` and return dtype `a.dtype`; note `make_b101` at `:155-156` already wraps `fes1` in `autocast(enabled=False)` + `.float()`!).
     - **`tempest/generator/model.py:550-556`:** **UNCHANGED** (`test_flags_off_matches_golden` and `test_s25_keys_at_defaults_are_byte_identical_to_golden` stay 100% byte-identical!).
  2. **`wd_no_decay=False` (`train.py:43, 1683-1710`):** when `True`, partition every trainable parameter `(n_, p_)` (across plain `:1692`, `lr_mult` `:1683-1688`, and **`aux.named_parameters()`** at `:1710`!) with **`wd = 0.0` iff `p_.ndim < 2 or n_.endswith(".bias") or n_ in ("height", "conv_pos")`** (exempting `TokenGenerator.height` at `model.py:495`, `Generator.conv_pos` at `model.py:206`, plus all `LayerNorm` weights/biases and linear/conv biases!), and `wd = cfg["weight_decay"]` otherwise. *(Note: `ashl.py:108` `w` and `film_sa07.py:26-27,58` `ws/wm/w` remain decayed unless explicitly excluded by caller.)*
  3. **`grad_clip=0.0` (`train.py:43, 2019`):** when `cfg["grad_clip"] > 0`, clip **`[p for g in M["opt"].param_groups for p in g["params"]]`** (NOT `model.parameters()` alone, which Crucible #16 proved leaves `logsig=173.2`, `site=316.2`, `aux=7727.2` completely unclipped!), plus `M["log_tau"]` if `pair_ab is not None`. When `grad_clip == 0.0`, keep shipped `clip_grad_norm_(model.parameters(), float("inf"))` bit-identical!
- shapes: Zero tensor shape or return-dtype changes anywhere (`_norm` and `fes1` cast `.to(x.dtype)` cleanly).
- fixes: FIXES the verified `fp16` `NaN`/`inf` bugs in `tempest/generator/s25_losses.py:23-24` (`_norm`) and `tempest/generator/b101_loss.py:22` (`fes1`), and adds airtight opt-in `wd_no_decay` (`train.py:1683-1710`, incl. `height`/`conv_pos` positional embeddings!) and full-optimizer `grad_clip` (`train.py:2019`).

## 5. `code_insertion_point_and_shipping`
- insertion: tempest/generator/s25_losses.py:23-24 (add `.float()` inside `_norm` + `.to(x.dtype)` return); tempest/generator/b101_loss.py:22 (add `.float()` inside `fes1` `norm` + `.to(a.dtype)` return); tempest/generator/train.py:43 (add `wd_no_decay=False, grad_clip=0.0` to `DEFAULTS`); tempest/generator/train.py:1683-1710 (split AdamW groups when `wd_no_decay=True`, exempting `ndim < 2`, `.bias`, `height`, `conv_pos`, incl. `aux` at `:1710`); tempest/generator/train.py:2019 (clip all `M["opt"].param_groups` params when `grad_clip > 0`). **ZERO edit to `tempest/generator/model.py:550-556`.**
- flag: `wd_no_decay=False` and `grad_clip=0.0` in `tempest/generator/train.py:43` (`s25_losses.py:24` / `b101_loss.py:22` fix is byte-identical in `float32`!).
- onnx: Zero model/export/runtime change (`0` ops added; training loss and optimizer only!).
- bundle_mb: 72.38 MB vs 75.0 MB cap (unchanged — zero bundle or checkpoint schema change!; `docs/results/REBUILD_LOCAL_EXPERIMENTS.md:13186`).
- latency_ms: 158 ms vs 250 ms cap (`data/kit/v3/tier0/mr15_latency_v1.json` P95 `157.9 ms`, zero inference change!).
- parity: **`tests/golden_train.json`, `tests/test_flags_off.py`, and `tests/test_s25.py` stay 100% byte-identical!**

## 6. `graveyard_clearance`
- nearest: `energy-score-and-adamw-hygiene` v1 (`Crucible #16`, Pass 94 `REPAIR` — mis-targeted `model.py:550-556` instead of `s25_losses.py:24` / `b101_loss.py:22`, missed `logsig/site/aux` in `grad_clip`, missed `height`/`conv_pos` in `wd_no_decay`); `train.py:1694, 1705` (exempted `logsig` and `site` only).
- difference: Targets the **actual empirically-broken `fp16` `NaN`/`inf` sites** (`s25_losses.py:24`, `b101_loss.py:22`), preserves `golden_train.json` 100%, and closes both `wd_no_decay` (`height`/`conv_pos`) and `grad_clip` (`opt.param_groups`) gaps. Zero overlap with `mr.18/44/45/47`, `0x81–0x94`, `task_030–035`, `B5-01`, or `D-25`.

## 7. `falsifiable_prediction`
- metric: (1) **`s25_losses.energy_score_beta` & `b101_loss.fes1` in `float16` (CPU, `< 1 s`):** exact tie (`s[:,0]==y`, `s[:,0]==s[:,1]`) AND large `|x|=300.0` reproduce **`nan_g=64` / `loss=inf`** on shipped code, and drop to **`nan_g=0, inf_g=0, finite loss, dtype=float16`** with `.float()` promotion! (2) **Byte-identity:** `tests/test_flags_off.py` and `tests/test_s25.py` (`test_s25_keys_at_defaults_are_byte_identical_to_golden` + `test_cfg_default_keys_match_train_defaults`) stay **100% green**! (3) **`wd_no_decay=True`:** `100%` of `LayerNorm`, `.bias`, `TokenGenerator.height` (`model.py:495`), and `Generator.conv_pos` (`model.py:206`) have `wd=0.0`, while `2-D` `Linear.weight` keeps `1e-4`! (4) **`grad_clip=1.0`:** model, `logsig`, `site`, AND `aux` combined gradient norm clips to **`<= 1.0001`** (vs `173/316/7727` unclipped when clipping `model.parameters()` only!).
- flight: Eliminates silent `fp16` `NaN`/`inf` training failures in `s25_losses` / `b101_loss` (note: `B1-01` flight term is queued in V4 `0x87`!) without altering any existing checkpoint or golden test.
- why: `float16` underflows `1e-12 -> 0.0` and overflows `300^2 > 65504` inside `sqrt(sum(x^2) + 1e-12)`; promoting only the norm accumulation to `float32` fixes both cleanly while preserving `x.dtype`!

## 8. `discriminating_screen_2019_21`
- data: Pure **CPU unit tests** on synthetic tensors + existing `tests/test_flags_off.py` & `tests/test_s25.py` (strictly zero `2020+` data, zero downloads, zero GPU!).
- hours: 0.00 h GPU (`< 5 s` CPU total!).
- pass: (i) Shipped `s25_losses.energy_score_beta` & `b101_loss.fes1` reproduce `fp16` `nan_g > 0` (exact tie) and `loss = inf` (`|x|=300`), while patched `.float()` versions give **`nan_g == 0, inf_g == 0, finite loss, dtype == x.dtype`** in `fp32/bf16/fp16` AND byte-identical `fp32` values (`0.0` diff!); (ii) `tests/test_flags_off.py` & `tests/test_s25.py` pass **byte-identical** to `golden_train.json`; (iii) `wd_no_decay=True` places `LayerNorm`, `.bias`, `height`, `conv_pos`, `logsig`, `site` at `wd=0.0` and `2-D` `Linear.weight` at `1e-4` (incl. `lr_mult` & `aux` `:1710`); (iv) `grad_clip=1.0` clips combined `opt.param_groups` norm to `<= 1.0001`.
- fail: If `float32` `energy_score_beta` / `fes1` changes any `float32` unit test output (`max|diff| > 0.0`), OR breaks `tests/test_flags_off.py` / `tests/test_s25.py`, OR leaves `logsig`/`site`/`aux` unclipped at `grad_clip=1.0`, reject immediately!
