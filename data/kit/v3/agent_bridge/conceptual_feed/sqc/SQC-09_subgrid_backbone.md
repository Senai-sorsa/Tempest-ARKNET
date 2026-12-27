# SQC-9: Subgrid Turbulence Backbone (`SQ-09` — Steelman → Attack → Alternatives → Falsifier)

- **Pass:** 62 (`2026-12-25`) | **Target:** `tempest_arknet/subgrid.py` (full, lines `1-291`) | **Status:** `cracked`
- **Donor:** `STOCHASTIC_GEOM` / `ATMOS_DYNAMICS` | **Prior Art Checked:** `data/kit/rebuild/fr5_rotary.py:1-120`, `scripts/global/v3_mr49_subgrid.py:1-120`, `docs/ideas/ideas.jsonl` (`s1.201`, `subgrid-wind-turning`, `linked-gravity-waves`, `fixed-subgrid-scale`), `REBUILD_LOCAL_EXPERIMENTS.md` (`0lx`, `0m9`, `0mk`, `0s4`, `0x1`, `0x19`, `0x4f`).
- **Graveyard Guard:** Respects Pass 9 Crucible #1 (`igw-rotary-subgrid` `KILL_MATH_OR_LEAK`): zero Hilbert `T'`, zero ad-hoc `(2π)` scaling, reuses `fr5_rotary.py` directly where rotary polarization is discussed, uses fixed `rms_ref[b]` (never per-member RMS, per `mr.49`!).
- **Non-overlap:** Zero collision with `task_020`, `proactive_029–032`, `pc2-integration`, `mr.33`, `mr.84`, or `D-24`/`iss.48`.

---

## 1. Steelman (Why `subgrid.py` Exists)
- `[VERIFIED_REPO]` `subgrid.py` adds opt-in fine-scale (`10 m` grid) `(u', v', T')` fluctuations **strictly between the 44 model nodes** (`δ = w − node_interp(w)`), keeping every model-height value untouched (`_check():253`).
- `kind="raw"` (`PARAMS_RAW`, `FR-3`/`FR-6` `0ob` PASS 2019) fits a broken power-law spectrum to raw 1–2 s BUFR sondes (`2017–18`), and `0m9`/`FR-10` shear-sheet `T'` passed `0–2` and `2–10 km` on both seeds!
- `mr.49` (`member_detail()`, `0x4f` PASS 2019, 2 seeds!) already gives per-member deterministic streams (`[seed, 1249, member]`) matching sonde `100 m` peak ratios (`1.007–1.019`) and roughness spread (`0.94–1.00`).

## 2. Attack — 5 Verified Structural Defects (`[VERIFIED_REPO]`)

| # | Defect | Exact Location | Mechanism / Impact |
|---|---|---|---|
| **S9-1** | **Batch-wide RMS + batch RNG in `tprime()` / `add_t()` (`F10a`)** | `subgrid.py:208, 202-218, 224` | `rms = np.sqrt(np.mean(x[:, sel] ** 2))` averages across the **entire batch `n`**, and `add_t()` uses one batch `rng([seed, 109])` (same batch RNG in `add()`: `[seed, 21]`!). Calling `M=1` vs `M=100` alters member 0's `T'` and `(u', v')`, breaking **`M=1 == M=100[0]` parity (`iss.44`)**! |
| **S9-2** | **Hard un-tapered band splices & `T_TOP` cliff** | `subgrid.py:24, 42-48, 86, 218` | `BAND_OF_FINE` abruptly swaps independent FFT draws at `2 km` and `10 km` (zero taper, zero cross-band phase coherence). `T'` drops instantaneously from `0.268 K rms` at `9,990 m` to `0.0 K` at `10,000 m`. Wind detail stops abruptly at `18,000 m` while `s1.175` (`UPPER_WIND_WAVES`, `0x1`) is disconnected above! |
| **S9-3** | **Default `add(..., kind="raw")` retains `1.21–1.65×` wind-peak overshoot** | `subgrid.py:20, 44-48, 52-66` | Without `peak=True` / `member_detail()`, independent per-segment lognormal `s = 0.6` (`PARAMS_RAW`) inflates `2–10 km` largest `100 m` wind change (`mean 1.21–1.22×`, `p95 1.32–1.40×`, `p99 1.40–1.65×` vs raw sondes; `s1.201`, `ideas.jsonl:111`). Both `s1.201` (`0x19`) and `mr.49` (`0x4f`) already `PASS`ed! |
| **S9-4** | **Independent `u'`, `v'` FFT draws (forced rotary share `0.50`)** | `subgrid.py:63-65` | Calling `draw()` twice independently gives zero inertial-gravity-wave hodograph turning (`iss.40`), even though **`data/kit/rebuild/fr5_rotary.py`** already implements variance-preserving `complex_unit(bs, bl, lb, n, f, rng)` with calibrated `scale()`! |
| **S9-5** | **Untested hydrostatic branch + `add_t()` node re-sampling** | `subgrid.py:229-231, 240-245, 282` | `add_t()` re-interpolates `Tl = _node_interp(f(cols["temp"]))` from `zq` (losing exact nodes on coarse grids). `_check():282` omits `"p"` from `ct`, so the **`0s4` hydrostatic `_reintegrate_p` branch (`T_HYDROSTATIC=True`) is never executed by `_check()`!** Also `add_t` passes `zq` (AGL) rather than MSL `g(z)` (minor `<0.1%`). |

## 3. Alternatives (Non-Overlapping, Ranked)

| Option | Design | Compute | Pros / Cons |
|---|---|---|---|
| **`A1` (Top Horizon A)** | **Stateless per-member parity fix for `add_t()` / `tprime()` (`S9-1` + `S9-5`)**: replace batch-wide `rms` at `subgrid.py:208` with fixed **`<= 2018` `rms_ref[b]`** (two floats per band for `sh` & `inc` — preserving calm-vs-rough member variance per `mr.49`!), draw each member's `tprime` stream from `[seed, MEMBER_T_STREAM, m]`, and add a hydrostatic `_reintegrate_p` self-check to `_check()`. Default OFF flag (`per_member_t=False`) or opt-in helper beside `member_detail()`. | **0.00 h GPU** (`< 1 min` CPU on `2017–18` / `2019` `gx21_raw_t`) | Fixes exact `iss.44` parity bug (`M=1 == M=100[0]`) with **zero new weights, zero `bundle_mb`, `< 0.1 ms`**, zero Crucible #1 traps! Caveat: must check whether `0m9` `T_A` shifts slightly when batch RMS is replaced by fixed `rms_ref[b]`. |
| **`A2` (`mr.52` / `iss.40`)** | **Reuse `data/kit/rebuild/fr5_rotary.py` directly inside `member_detail()`**: replace two independent real `draw()` calls with `complex_unit(bs, bl, lb, n, f, rng)` + `scale()` (`f(band, hemisphere)` fit strictly on `2017–18` raw BUFR, judged on `2019`). | **0.00 h GPU** (`~2 min` CPU) | Eliminates ALL Pass 9 Crucible #1 bugs (`ifft` sign, `(2π)` scaling, DC `0/0`, Hilbert `T'`). Need to read `fr5_rotary.py:121-252` & `fr5_early17*.log` first to verify whether `FR-5` already passed or hit node-pinning distortion! |
| **`A3` (Horizon B V4)** | **Unified `0–80 km` continuous rotary wave field**: merge `mr.49` (`0–18 km`) and `mr.58`/`s1.175` (`18–80 km`) with `C¹` overlap tapers across `2/10/18 km`, removing the `T_TOP=10 km` cliff and adding stability-gated `w`. | Horizon B | Highest physical realism; requires `V4` stack + `2017–19` raw sondes + `s1.175` upper wave verification. |

## 4. Falsifiers
- **`A1` Pass:** (i) Bit-identical `M=1 == M=100[0]` parity in `add_t()` (and `member_detail()`), (ii) `T'` band RMS ratio on `2019` raw BUFR (`gx21_raw_t`, `2017–18` `rms_ref`) stays inside `[0.95, 1.05]` of `T_A`, (iii) member roughness spread ratio matches `0m9` (`[0.90, 1.10]`), (iv) `_check()` exercises and passes hydrostatic `_reintegrate_p` invariance (`dp/dz = -rho g`).
- **`A2` Pre-check:** Read `data/kit/rebuild/fr5_early17d.log` and `fr5_rotary.py:121-252` FIRST — if `FR-5` already failed `|share model - truth| <= 0.05` on `2019` due to `100–1000 m` node-pinning distortion, **kill `A2` before drafting!**
