# `SQC-3` — Status Quo Challenger Wave #3: Is the 4-Block MLP + 32-D Global FiLM Noise Backbone Optimal?

Pass 23 (`STOCHASTIC_GEOM` / `CROSS_ANALOGUES`) | Date: 2026-12-25 | Zero compute, read-only repo checks.
Tags: `[VERIFIED_REPO]` | `[VERIFIED_LIT]` | `[DERIVED]` | `[CONCEPTUAL]`.

## 1. Steelman Case FOR the Status Quo (`tempest/generator/model.py:165-225, 319-346`)
- **Current backbone:** 4 pre-norm residual MLP blocks (`width=512`), single `noise_dim=32` latent vector (`8` Student-t `nu=4` + `24` Gaussian; first `4` t-dims also bypass `LayerNorm` via zero-init `self.tail`), injected into `self.inp` and every block's `LayerNorm` FiLM (`elementwise_affine=False`).
- **Real empirical strengths `[VERIFIED_REPO]`:**
  1. **`width=512` is NOT capacity-starved:** `e0_mini` (`0po`, `width=192`, `~1/7` params) matched `i5e_base` within `0.6–0.7%` on every cell (`docs/results/REBUILD_LOCAL_EXPERIMENTS.md:12903-12912`).
  2. **Naive wider global noise HURTS:** `e2_k1z64` (`0pq`, `noise_dim=64`) degraded `u 1-5/5-12 +1.3/+1.4%`, `T 0-1 +2.0%`, `T tails +3.5..+5.0%` (`REBUILD_LOCAL_EXPERIMENTS.md:12914-12922`).
  3. **`K=4` independent seeded nets win:** Pooling 4 independent seeds beats 1 larger net by `~1%` (`0pq`).
  4. **Previous `lowrank_k` (`T3` / `AUD-E4`) did NOT beat `t1_base`:** Once bug `D1-001` (`inv_ts`) was fixed (`REBUILD_LOCAL_EXPERIMENTS.md:3558-3572`), `t3_lowrank8_invts` scored `1 better / 17 tie / 1 worse` (`vshear 0-1 km -1.1%`, `minT 5-18 +1.3%`). *(Crucial catch: `LEDGER_REPORT.md:168,171` 3 "PASS" counts were against buggy `t3_lowrank8`, NOT `t1_base`!)*
  5. **Graveyard check:** Generic pre-additive engression is `KILLED_ON_PAPER` (`panm-engression`, `slop_graveyard.jsonl:31`); raw-`lat` Coriolis sign (`hemisphere-sign`, `ideas.jsonl:93`) is `parked/blocked` on user `lat/lon` ruling.

## 2. Attack — 4 Structural Weaknesses (`F3` + Untested Ground)
1. **Global `LayerNorm`-FiLM modulation & heavy-tail gradient pathology `[VERIFIED_REPO][VERIFIED_LIT]`:** Every block rescales all 512 hidden units via a single global `(s, b) = film(embed(eps))` (`model.py:62-70`). Only `4` of the `32` noise dims bypass `LayerNorm` (`self.tail`, `model.py:320-322`). Literature on `AdaLN`/`FiLM` conditioning in implicit generative nets warns of two failure modes: (a) *noise collapse* when deterministic conditioning dominates `(s, b)`, and (b) *heavy-tailed per-example gradient norms* when extreme states spike `(s, b)` — exacerbated by `clip_grad_norm_(..., float("inf"))` (`train.py:1826`)!
2. **Inherited `depth = 4` — ZERO ablations across 114/114 V3 configs `[VERIFIED_REPO]`:** `docs/results/LEDGER_REPORT.md:184` lists `depth = 4` as **inherited and never compared**! Given `e0_mini` (`width=192`) matched `width=512`, `depth=4` could easily be *over-parameterized* (wasting ~`20 MB` bundle headroom that could hold `K=6` seeds or richer physics!) OR under-deep for multi-scale vertical composition.
3. **Zero post-`LayerNorm` state-dependent heteroscedastic noise `[VERIFIED_REPO]`:** `e2_k1z64` failed because `64` noise dims diluted `self.inp` and `self.embed` globally — NOT because conditional profile entropy is `<= 32`! Calm stable nights vs convective/jet shear sheets need *state-gated* stochasticity (`M9`, `mr.65`, `ideas.jsonl:182`, `+16 KB`), never tested.
4. **Disabled/un-run vertical locality `[VERIFIED_REPO]`:**
   - `t3_lowrank8_invts` (`AUD-E4`) ran **before** `t6a_depart10` (on smooth ERA5 targets, NOT balloon-departure targets!) and used only `L=12` smooth cosine modes — blind to sharp 100–500 m inversions/shear sheets (`iss.12`, `iss.18`).
   - `conv-head` (`s1.96`) closed with **`LEDGER_REPORT.md:538`:** *"Band-split and split-noise arms of s1.96 were skipped, never run."*
   - `TokenGenerator` (`arch="tokens"`, `model.py:457-501`) sits in-code, un-run on `mr16_base` (note: draws internal `eps` at `model.py:489`, needing external `eps` override for ONNX!).

## 3. Three Genuinely Different `< 1 MB` Alternatives (All Graveyard-Clear)

| Alternative | Mechanism (Exact Change) | Cost (Params / ONNX) | Key Risk / Prior-Art Boundary |
|---|---|---|---|
| **A1. Last-Block State-Gated Pre-Activation Noise (`M9` / `mr.65`)** | Inside `blocks[-1]` (`model.py:62-70`), add zero-init `g(W_1 x + s(x) * B eps_loc)` *before* `SiLU`, where `eps_loc` reuses a slice of existing `eps` (**0 new ONNX inputs!**) and `s(x)` gates variance by flow/shear regime. | **~16 KB/net** (`~0.19 MB` across 12 nets), `< 0.1 ms` | Unlike `e2_k1z64`, noise is gated by state *after* 3 `LayerNorm`s — no `self.inp`/`self.embed` dilution. Risk: check `gnorm` spikes & calm-day false alarms (`iss.13`). Distinct from `panm-engression` (`slop_graveyard:31`, which was global input noise). |
| **A2. Un-run `s1.96` Split-Noise 1-D Vertical Decoder** | Zero-init residual `Conv1d` (`k=3..5`) over `(4, 44)` heights **fed a dedicated height-local noise channel** `eps_z` (1 keyed scalar per height band or reshaped from `eps`, **no `MatMul` added after `head[1]`**, wait: verify `_last_products` because `Conv1d` ≠ `MatMul` — check `export_onnx.py`!). | **~100–150 KB/net**, `< 0.5 ms` | Directly attacks the *skipped* `s1.96` split-noise arm (`LEDGER_REPORT:538`). Risk: `21% fill leak` across interpolated gaps (`ideas.jsonl:184`) — must pair with `op_mask` (`mr.30`) or test on `mr16_base` clean ERA5 first! |
| **A3. Inherited `depth` Sweep (`depth=2` vs `4` vs `6`)** | **Zero code change!** Pure config test of the untouched `LEDGER_REPORT §6:184` constant on `mr16_base` (`width=512`, `<= 2018`, 1-member 3-seed paired screen). | `depth=2`: **`-50%` graph bytes** (~`21 MB` freed under `SHIP-3` cap -> room for `K=6` seeds!); `depth=6`: `+21 MB` (may hit `75 MB` unless `width=384`). | Purest, cheapest test of whether `depth=4` is bloated or starved. Zero risk of code bugs; immediate architectural insight into `arch` family (`0 adopted / 23 open`). |

## 4. Cheapest Decisive Falsifier & Sequencing
- **Primary Horizon A candidate (rank order):**
  1. **`A1` (`M9` / `mr.65` last-block state-gated pre-activation noise)** — `+16 KB`, zero new ONNX inputs, zero `fill leak`, directly tests post-`LayerNorm` heteroscedastic noise vs `e2_k1z64` and `AdaLN` noise collapse! Wait to sequence *after* `Main` responds to `proactive_018` (`SQ-02` `level-space-output`) so base-stage coordinate & noise levers stay cleanly unconfounded!
  2. **`A3` (`depth=2` vs `4`)** — zero-code `0.70 h` sanity screen (note: `depth=2` frees ~`21 MB` of bundle budget if parity holds!).
  3. **`A2` (split-noise `s1.96` `Conv1d`)** — hold behind `mr.30` `op_mask` so filled gaps don't confound vertical convolution.
- **Status update:** Mark **`SQ-03`** as **`cracked`** (specifically: `width` & naive global `noise_dim` are NOT the lever, **but** post-`LayerNorm` state-gated noise `M9`, `depth=4`, and skipped `s1.96` split-noise remain genuinely wide open!).
- **Next:** Pass 24 = **`META_SYNTHESIS #4`** (drift check, check `outbox/proactive_018` & `conceptual_feed/RESPONSES.md`, refresh `EXECUTIVE_BRIEF.md` v4, sync `conceptual_feed/` mirror!).
