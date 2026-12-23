# V3 Additional Breakthrough Review (2026-12-20)

A second agent wrote this independent review while the main agent ran gemq48 (i5e_base_bmx5). Scope: a bug review of the scoring,
gate and post-hoc code; an audit of the recent logs and decisions (V3_SPRINT_PLAN §2.6-2.8, MASTER 0w0-0w9); worked vs failed
patterns; and the best moves left before Grace. All runs here are DEV 2022-23 on bench files that already existed, CPU only, with
new tags. Nothing was overwritten, no lock was touched, and no GPU was used.

## 0. TL;DR (read this first)

1. **The gate has a blind spot, and GX25 goes through it.** `v3_e_score.py` lets vario, derived and bwind cells count as "better"
   but never as "worse" (only `crps*`/`tw*` can FAIL). The GX25 full stack makes **vario T worse with CI > 0** vs the raw seed:
   s100 +0.8 %, s200 +0.9 %, s300 +0.5 % (tie). The plan's GX25 row says "nothing worse in any of the 6 scores". That is wrong.
   Rescored with the new opt-in `E_WORSE_ALL=1`, GX25 s100 is **FAIL** (`vario T +0.8%`).
2. **Breakthrough, cheap and already verified: SimSchaake on u/v only** (new opt-in `--vars u,v`). On 3/3 seeds it keeps every
   wind gain (vario u -0.6/-0.6/-0.5 %, vario v -0.7/-0.9/-0.8 %) and vario T goes from +0.8/+0.9/+0.5 % to +0.0 %. It PASSes
   vs raw on 3/3 under the stricter all-metric gate, and head-to-head vs the current GX25 stack it is PASS 3/3 (vario T
   -0.7/-0.8/-0.7 %, nothing worse). **Proposed GX25b = lr4nf4k + 3-seed mean-swap + lapse map + SimSchaake high `--vars u,v`.**
3. **With one seed, the gate is about a coin toss.** 11 null comparisons (the same recipe, different seed) gave **4 FAIL, 3 PASS,
   4 TIE**. The station-block CI covers case sampling only, not training-seed variance. Any idea closed on one 1-seed FAIL may be
   as good as the base. The 3-seed PASS rule stays sound (chance of passing by luck about (3/11)^3, roughly 2 %).
4. **Grace plan drift.** §3 g.04 still says "GX23 recipe, 2 seeds". The adopted recipe needs **3 seeds of lr4nf4k** (mean-swap
   uses 3), and the post-hoc stack (mean-swap, SimSchaake) **has no runtime implementation** in `tempest/` and was never checked
   against the s2.05 ship gate (bundle 72.4 / 75 MB, P95 < 250 ms). Fix both before the s1.86 re-freeze.

## 1. Bugs found and fixed (all opt-in or bit-for-bit, self-tests pass)

| # | file | bug | fix | check |
| --- | --- | --- | --- | --- |
| B1 | `scripts/global/v3_lapse_map.py` `fit()` | `if j >= 4 and n < MIN_N`: with `--lat`, thin **tropical** classes (0-3) were never pooled and got noisy quantiles from a few cases | condition is now `n < MIN_N` for every class. Plain mode (classes 0-3) pools a class only with itself, so the default stays bit-for-bit | new self-test case (thin class 1 pools with class 5); old and new `--test` both ok |
| B2 | `scripts/global/v3_e_score.py` | worse is checked only for `crps*`/`tw*`, though vario can count as better: asymmetric, so it hid GX25's vario T cost | opt-in `E_WORSE_ALL=1`: any metric > 0.5 % worse with CI > 0 FAILs. Default unchanged | rescored GX25 s100: default PASS, `E_WORSE_ALL=1` FAIL (vario T +0.8 %) |
| B3 | `scripts/global/v3_simschaake.py` | not a bug but a design gap: T is reordered by the same per-variable kNN templates and pays vario T | opt-in `--vars u,v` (default `u,v,T`, same output name, so bit-for-bit); non-default runs get a `_uv` suffix | `--test` ok; 3-seed results in §0 item 2 |

Already-known bug, still worth fixing at the root: `data/kit/v3/gxs/gemq*.sh` helper functions `score()`/`bench()` set globals
(`f n b o t`) without `local`. Only gemq26 was clobbered (vsraw2, redone as vsraw3), but any new queue copying the pattern can hit
it again. **Use `local` in every helper of new gemq files.**

Checked and found correct: `EG.crps` (NaN-aware, PWM form), `EG.boot` (percentile station-block bootstrap, nb 2000),
`rebuild_exp.vario/tails/ballistic/coverage/report`, `v3_pool_recal` fair CRPS and meanswap, the SimSchaake template bank
(b5 ≤ 2021, no leak), and the lapse-map classes. The `thermo.CP` 1004.0 vs `derived.CPD` 1004.68 difference is intentional
(s1.14, documented). Minor, not fixed: `v3_e_score` shares one rng across arms in order, so an arm's CI depends on arm order
(about the 3rd decimal).

Tests: `tests/test_flags_off.py` golden FAILs under `OMP_NUM_THREADS=4` (1e-6 float order at step 2) and passes with default
threads. That is not a regression, but **run pytest without `OMP_NUM_THREADS=4`**, or the golden test looks like a regression.
Full-suite log: `data/kit/v3/pytest_review1220b.log`.

## 2. Mistakes and lapses in judgment

1. **A false claim in the plan (GX25 row):** "nothing worse in any of the 6 scores". The logs say `vario T +0.8% worse`
   (msw3a) and `+0.9% worse` (msw3b). The RESULT line printed `worse []` because of B2, and the row copied the RESULT line, not the
   table. Rule: read the table, not just the verdict line.
2. **The gate asymmetry was exploited by design without anyone noticing:** E_TARGETS = vario u / vario v (can PASS), while vario T
   can't FAIL. Every SimSchaake row (s1.94e*) shows vario T +0.9 to +1.4 % (sshigh, ssfull, sslow_sshigh) and was adopted anyway.
   40 PASS/TIE logs hide a worse vario cell; the large ones are all SimSchaake.
3. **Ideas closed on single-seed noise.** The null test (§0 item 3) shows a 1-seed FAIL happens about 36 % of the time with no
   real change. Rows closed on one FAIL (handover: "don't close after one FAIL") include cond jitter (0w0), OHEM run 1, width 768,
   several 2.7 knobs, and lr4nf4k variants (`_b12`, `_ad`, `_pe`, `_pol`). They are not proven bad, only unproven.
4. **The 16k base was rejected against a consistent signal.** On 2 seeds the winds were about 0.8-1.1 % better and the spread was
   closer to calibrated, while T paid **a different cell each seed** (5-12 on one, 12-18 on the other). That is what seed noise looks
   like (null: `tw T<q10 0-1 +1.5 %` and `crps T 5-12 +0.6 %` FAILs from seed alone). A 3rd seed, or a 3-seed mean-swap of the 16k
   base, was the right test, not closure.
5. **Recipe moved, Grace plan didn't:** g.04 = "GX23, 2 seeds". The recipe is lr4nf + 4000 steps with 3-seed mean-swap. The handoff
   header still says "training recipe unchanged" (s1.48 era).
6. **Shipping blind spot:** GX25's gains are all post-hoc (mean-swap = 3x inference and 3 bundles, SimSchaake = template bank + kNN
   per case, lapse map). Only the lapse map has a runtime (`tempest/calibrate/lapse_map.py`). Nothing checks bundle size or P95
   latency for the stacked product.
7. **Earlier, already known and fixed (listed for completeness):** the vsraw2 clobber (s1.94 logs); Gemini's over-dispersion premise
   (s1.93a: the ensemble was not over-dispersed); the kit DATA path used a ztrop table that overlapped DEV (fixed by `_tle`); the
   default dev bench holds 2022-24 cases and only 2022-23 is scored (correct, but one filter away from scoring 2024: keep the
   `isin([2022, 2023])` guards).
8. **Edge-of-grid fit:** `v3_pool_recal` gamma fit landed on the grid edge 1.10. An edge optimum means the grid was too narrow, so
   the "pool gamma FAIL" closure is incomplete.

## 3. What worked vs what failed (patterns)

**Worked (repeatable, 3-seed confirmed):**
- *Optimizer schedule, not architecture:* lr 4e-4 with the T anchor never fading (lr4nf), and 4000 steps. lr4nf single seed at 1/6
  of the SU matched the GX23 3-seed soup.
- *Fixes for a measured error:* lapse map (inversion share 0.20 -> 0.266 = truth, BLH CRPS -4 %), DoL-Surface (-22 to -25 %
  0-3 km), s1.18, s1.40. Each targeted a named, measured deficit.
- *Ensemble-structure post-hoc:* 3-seed mean-swap (the ensemble mean is the noisy part; seed deviations carry the spread) and
  SimSchaake for the vertical copula of winds.

**Failed (repeatable pattern):**
- *Extra loss terms and regularizers with no new signal:* cond jitter, OHEM x2, noise_t_nu, shear ES, wind-tail loss,
  inversion loss on ERA5.
- *Weight averaging at a high lr:* lr4nf seed soups FAIL (the seeds leave the shared basin); member pooling FAIL (pooling raises
  CRPS through mean error).
- *Capacity:* width 768, conv heads/adapters, 12k/16k bases on T. Capacity buys winds and costs T.
- *Learned refiners on in-sample pairs:* the flow refiner overfits.
- *Sampling tricks:* QMC noise. CRPS with m = 4 training members is not sampling-limited.

**The pattern:** wins come from (a) **matching the training schedule to the T anchor** and (b) **post-hoc fixes that touch only
the quantity they target** (mean-swap = mean only, SimSchaake = ordering only, lapse map = 10-200 m only). Every failure changes
everything at once (a new loss or capacity) and the T cells pay. B3 follows the rule: SimSchaake touching T was a side effect,
and taking T out keeps the gain without the cost.

## 4. Best breakthroughs left before Grace (ranked by value / cost)

1. **Adopt GX25b (done here, bench-only, 3/3 seeds):** SimSchaake `--vars u,v`. No training. Files:
   `data/kit/rebuild/lr4nf4k_msw3{a,b,c}_lqm70s50_sshigh_uv.npz`; logs in `data/kit/v3/gxs/review1220/` (log a plan row for it). Make `E_WORSE_ALL=1` the rule for every new row from now on. This is a rule change, so state it
   before the next run.
2. **Noise-aware gate (no training, high value):** score with the per-seed paired difference averaged over 3 seeds (base s_k vs arm
   s_k), or simply score 3-seed mean-swap benches of base and arm. That removes most training-seed noise, so 0.3-0.5 % effects
   become decidable on one run of 3 seeds instead of 3 separate 1-seed coin tosses.
3. **16k base, re-decided with the noise-aware gate:** 3-seed mean-swap of the 16k fine-tunes vs the 3-seed mean-swap of 8k. The
   wind gain (about 1 %) is the largest untested-for-real effect in the log. One extra seed of training (about 1 h) if seed 300 is
   missing.
4. **Mean-swap K = 3 -> 5 (bench-only if 5 lr4nf4k seeds exist, else 2 trainings):** mean-swap's gain comes from averaging out the
   mean noise. K = 5 should cut the remaining mean noise by about sqrt(3/5). Cheap to test, and it also tells Grace how many seeds
   to train.
5. **SimSchaake low zone `--vars u,v`:** sslow failed through T (vario T +0.3-0.4 %, inversion structure). The u/v-only version
   may give boundary-layer wind gains with T left to the lapse map. Bench-only, about 10 min per seed.
6. **Widen the gamma grid in `v3_pool_recal`** (optimum at the 1.10 edge) and re-run: bench-only.
7. **Shipping check before the re-freeze:** decide whether the product is (a) one seed + lapse map (runtime exists) or (b) the
   GX25b stack, which needs a runtime mean-swap (3 bundles: about 3 x size, over the 75 MB cap unless shared or quantized) and a
   SimSchaake template bank. If (b), add s2 rows for its runtime and rerun the s2.05 gate. This decides what g.04 trains.
8. **Update §3 g.04** to "lr4nf4k, **3 seeds** (100/200/300), 4000 steps", and the handoff header, before the user's s1.86 gate.

## 5. Evidence

- GX25 vario T: `data/kit/v3/gxs/score_lr4nf4k_msw3{a,b,c}_lqm70s50_sshigh_vsraw.log` (table rows "vario T").
- E_WORSE_ALL rescore: scratchpad `worseall_msw3a.log` (`DONE ... FAIL`, `vario T +0.8%`).
- GX25b: scratchpad `score_lr4nf4k_msw3{a,b,c}_lqm70s50_sshigh_uv_vsraw_all.log` (PASS x3 vs raw, all-metric gate) and
  `score_lr4nf4k_msw3{a,b,c}_lqm70s50_uv_vs_sshigh.log` (PASS x3 vs the current stack, vario T -0.7/-0.8/-0.7 %).
- Null seed test: scratchpad `null_lr4nf_b100.log` (s100 vs s200-s500), `null_lr4nf_b200.log`, `null_4k.log`, `null_gx22le.log`,
  plus `data/kit/v3/gxs/score_noise_s200_vs_s100.log`: 4 FAIL / 3 PASS / 4 TIE out of 11.
- "scratchpad" above = `data/kit/v3/gxs/review1220/` (all logs copied there).

---

# Round 2 (2026-12-21): deeper audit

Everything below is opt-in or bit-for-bit. `python -m tempest.output.v3_post --test` still reports max diff 0 for u, v and T. Logs are in `data/kit/v3/gxs/review1221/`.

## R2.1 Bugs fixed

- **F1 `v3_lapse_map.py`: stale table, silent.** If `lqm_<name>.npz` already existed, main kept it without checking it, while the bench file used the new fit, so the bench and the runtime could drift apart. New `table_matches()` prints a WARNING on a mismatch and has a self-test. The live `lqm_lr4nf4k_msw3a.npz` matches a refit.
- **F2 `tempest/output/v3_post.py`: latent `--lat` table bug.** `apply()` called `LM.classes(cases)` without `by_lat`. With a latitude-split table (classes 0..6), classes 0..3 are tropics-only, so every case would have got the tropical map. It now uses `by_lat=max(table) > 3` and asserts every case class is in the table. New test: `tests/test_v3_post.py::test_lat_table_uses_lat_classes_and_missing_class_fails`. The adopted table is flat, so this changes no adopted output.
- **F3 `v3_post.py`, smaller fixes:**
  - the `np.load` in `load_bank` is now closed (`with` block);
  - SimSchaake skips a case whose feature has NaN, where before the NaN distance silently picked arbitrary neighbours;
  - the docstrings for `fit_bank` (not "complete profiles": every profile with ≥2 finite levels, burst tops filled constant) and the module header are corrected.
- **F4 `v3_07_tau_daci.py`, `v3_15_spread.py`, `v3_15b_spread_pooled.py`:** added `assert set(year[idx]) == {2023}`, the DEV-2023-only guard that `v3_06_dk_router` already has. The current idx files pass (234 rows, all 2023).
- **F5 `v3_pool_recal.py`, band edges:** `band_of` puts 1000/5000/12000 m in the lower band, while the score (`EG.BANDS`, `H >= lo & H < hi`) puts them in the upper one. The code is kept so the parked recal runs stay reproducible. The docstring now says so.
- **F6 `v3_simschaake.py --complete-zone` (opt-in):** only bank templates whose zone levels are raw-finite for every reordered var. Reason (N6): 528/1538 (34 %) of templates had filled 10-18 km levels. **Result: TIE ×3 seeds** (all-metric gate, vs the adopted stack). The filled tops are harmless for u/v. The default is unchanged.

## R2.2 Experiments

- **Upper-air spread inflation (`_hi12`): FAIL ×3.** At 12-18 km the spread is 4-12 % short (finite-M-corrected spread/skill, table below; mean bias at 12-18 km is ≤0.36 K for T, so this is not bias). Fitting one gamma per var on b5 (≤2021) gives u 1.12, v 1.08, T 1.14-1.16, stable across seeds. Gate vs the adopted stack:
  - crps T 12-18 is -0.3 % (better) on every seed;
  - the 12-18 km tails get +1.6 to +2.6 % worse on every seed (tw spd>q90, tw T>q90, tw T<q10).

  **Lesson:** the shortfall is in the core of the distribution, not the tails, so it is a shape problem, and plain inflation over-widens the tails. Any further fix should be a quantile-shape map (like the lapse map) for 12-18 km, not a scale factor.

  Spread/skill (sd / rmse, finite-M corrected; bands 0-1 / 1-5 / 5-12 / 12-18 km):

  | Set | u | v | T |
  |---|---|---|---|
  | DEV | 0.99/1.01/0.97/0.96 | 0.98/0.98/0.99/0.95 | 1.03/1.01/0.99/**0.89** |
  | b5 | 1.02/1.02/0.97/0.93 | 1.04/1.01/1.00/0.95 | 1.00/0.96/0.98/**0.88** |

- **Complete-zone SimSchaake: TIE ×3** (see F6).
- **Matched SimSchaake bank features (N5, `_fbmsw`): TIE ×3.** SimSchaake u/v high is saturated: template quality, bank filtering and feature space all leave it unchanged.

## R2.3 Smaller issues noted, not fixed (from most to least worth acting on)

- **N1:** the recal gamma for `lr4nf_prc3` hit the grid edge 1.10 at 12-18 km for u, v and T, so that fit was censored. Moot after hi12, which shows the gain is small and the tails pay for it.
- **N2:** `v3_pool_recal` fits gamma with the *fair* CRPS, while the gate scores the *standard* CRPS (`EG.crps`). This is a criterion mismatch, so any refit should use `EG.crps`.
- **N5:** the SimSchaake bank features are the single-seed raw b5 member mean, while the query features are the mean-swapped, lapse-mapped mean. That is a feature-space mismatch. **Tested: `--featbase lr4nf4k_msw3{a,b,c}` (`_fbmsw`) is a TIE ×3** vs the adopted stack, so the analog choice is insensitive to it. Closed.
- **N11:** the inversion share is 0.292 on b5 vs 0.264 on DEV, and the lapse-map weight w=0.7 was chosen on DEV. The map is fitted ≤2021, so this is fine, but recheck w if the bank changes.
- **N12:** the lqm table does not store w, split or the keep-mean offsets. The runtime hardcodes the defaults (0.7 / 0.5), so a non-default table would be applied wrongly. Store them in the npz on the next refit.
- **N3:** `v3_bl_score` counts the 1000 m level in both the bias cell (jb) and the crps cell (j15). Its inversion share treats NaN as False (1 of 1056 cases). RD=287.05 there, and 287.04 elsewhere.
- **N14:** `v3_e_score` shares one rng across arms, so when several arms are scored in one call, the CIs depend on arm order. The verdicts did not change, but score one arm per call when comparing close variants.
- **N4:** in `v3_seed_mix`, `worst` starts at 0.0, so a run where every cell is better prints "+0.00 %".
- **N7:** `neighbours` uses a non-stable argsort, so ties depend on the platform. This has no effect on the float data seen so far.
- **N8:** the 1e-9 knot tie-break in `LM.apply` gives offsets of about 5e-8 K (it is why the new test uses atol=1e-6).
- **N9:** gemq `bench()/train()` overwrite their logs on a retry (gemq50b used `_r2` by hand), and gemq51's header comment is a stale copy.
- **N10:** the `rebuild_bench` vtab exclusion list (13 `not in` clauses) is fragile, but it fails loudly.
- **N13:** the old `tempest/calibrate/lapse_map.py` has a discontinuity at the band median. It is superseded by `v3_lapse_map`, so do not revive it.

Checked and fine: the s1.105 2024 ohl1=0 handling; s1.104a (sonde type, closed); the EG heights equal the stack_atmosphere heights (44); the warmup λ, cond_jitter and row_weight validation in `train.py`; `v3_qmap`.

**Test-count note:** round 1 reported 944 passed against 1060 on Dec 17. That run was `pytest tests/` only, so it left out `tempest_arknet/` (39) and `tempest_weather_v2/` (150). No test was lost. Round-2 full suite (repo root, all dirs): **1136 passed, 4 skipped, 0 failed** (`data/kit/v3/pytest_review1221.log`); a collect-only run during it found 1143, the gap of 3 matches the 3 tests in the parallel session's new `tests/test_runinfo.py`, most likely written after the run started (not verified).

## R2.4 What this changes for the plan

Nothing in the adopted recipe changes. Two notes for the Grace runs:
- carry the F2 fix (already in `v3_post`) if a latitude-split lapse table is ever adopted;
- the only upper-air lead left is a 12-18 km shape map, not inflation.

N5 and the complete-zone test are closed (TIE), so do not spend Grace time on SimSchaake variants.
