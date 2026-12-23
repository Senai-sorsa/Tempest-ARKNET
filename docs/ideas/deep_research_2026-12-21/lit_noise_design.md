# lit_noise_design: what comes after Student-t noise

Stopped early on request; unfinished checks are in section 5. Labels: **measured**, **read in code**, **inferred**, **guess**.
All measurements use 2019-21 balloons (<= 2021 rows for D3), which are inside the fine-tune's training span. They are diagnostics, not gate results. No DEV or locked data was read.

## 1. Bottom line
- The Student-t output head carries over 90 % of the member variance in the fine vertical modes, and it runs on **four numbers per member** (measured).
- So one large draw makes the whole profile rough at once. In real balloons large steps are local in height: given one big step, truth has 1.4-1.9 others in u and v, members have 6.3-7.6 (measured, two seeds).
- The t shape itself helps: Gaussian noise at sampling time makes step, shear and variogram scores worse (measured). Keep nu = 4; do not add heavier tails, skew or a shared volatility.
- Best successor: keep the t shape at each height but let its scale vary with height (idea 1). Untested. The nearest thing I did test, splitting by vertical mode, made scores worse.

## 2. Findings

**F1. What the noise does (read in code, `tempest/generator/model.py`, about l.290-322).** 32 numbers per member. The first 8 are Student-t (nu 4, unit variance, clip 8), each with its own chi draw per dimension and member. All 32 feed the trunk; the first 4 also multiply `tail(hn)`, a zero-init map to K x 179 outputs. Each of the 4 is constant over all heights and variables.

**F2. The tail head makes the fine structure (measured, `d3_paths.py`, net 0 of s100 and s200, 200 cases x 512 draws).** Member variance by vertical DCT mode, as trained -> tail head off:

| modes | u s100 | u s200 | T s100 | T s200 |
|---|---|---|---|---|
| 0 | 19.05 -> 9.75 | 18.21 -> 9.43 | 14.35 -> 8.45 | 14.62 -> 9.01 |
| 4-7 | .77 -> .20 | .77 -> .24 | .93 -> .52 | .94 -> .55 |
| 8-15 | .21 -> .01 | .22 -> .01 | .25 -> .03 | .25 -> .03 |
| 16-37 | .03 -> .00 | .03 -> .00 | .04 -> .00 | .05 -> .00 |

- Zeroing t dims 4-7 changes almost nothing: half of the t dims are nearly idle.
- The clip acts on 0.04 % of draws per dim, so it is not a lever for the bulk scores.

**F3. Large steps are profile-wide in members, local in truth (measured, `d5_local_b5.py`, s100 / s200, 628 cases).** Correlation of |standardised step| between two heights:

| | truth lag 4 | members lag 4 | truth lag 16 | members lag 16 |
|---|---|---|---|---|
| u | .06 / .07 | .26 / .26 | .01 / .01 | .24 / .25 |
| v | .09 / .09 | .31 / .30 | .04 / .04 | .27 / .28 |
| T | .03 / .03 | .23 / .24 | .02 / .02 | .19 / .20 |

Truth is outside the range of 20 member draws in every one of these. The sign correlation of steps is close to truth, so the average shape is about right and the burst structure is not.
**Known faults in this script, not yet fixed:** (a) it draws a different member index for u, v and T, so its three cross-variable rows are invalid for members; ignore them. (b) The T step variance (11743) shows some cases have almost no member spread at some step; |z| is capped at 4 in the correlations, but the T counts of big steps may be affected. (c) Only 628 of 1538 cases survive the finite filter, cause not checked. The within-variable rows use one member per case and are not touched by (a).

**F4. The same thing seen in modes (measured, `d2_modes_b5.py`, 1040 cases, s100; s200 agrees).** Excess kurtosis in modes 16-37, truth / members: u .86 / 5.0, v 1.0 / 6.5, T 1.7 / 7.8. Correlation of whole-profile roughness between variables: uv .13 / .34, uT .12 / .27, vT .11 / .28.

**F5. Variance sits at the wrong vertical scale (measured, D2, s100 / s200).** Truth over member variance:
- T: whole-column mode 0.63 / 0.65 (members too spread); modes 2-7 about 1.29-1.40 (members too narrow); modes 8-37 1.11-1.19.
- u, v: modes 8-15 0.76-0.82 (members too rough); mode 1 1.11-1.17.
- Caveat: the T part may come from the departure bank (T x1.7) or the anchor above 11 km. Not separated.

**F6. The t shape helps (measured, `d4_swap.py`, s100, 1000 cases, 100 members, day bootstrap).** Gaussian for t at sampling time, same variance: step CRPS u, v +0.4 to +0.8 %, T +1.3 to +4.4 %; shear CRPS +1.7 to +3.4 %; variogram lag 1 u +2.3, v +2.5, T +4.8 %. Level CRPS mostly within +-0.25 %. The model was trained with t, so any swap is handicapped; this is not a trained ablation. The ledger has no clean one (nu 3 and 8 against 4: two TIEs; dims, head and clip never varied on V3).

**F7. Earlier statistic (measured, `d1_shape_b5.py`).** Pooled skew of truth is within or near the member range; truth tails are equal or lighter than members above 1 km; profile-wide volatility varies less in truth.

## 3. Ideas, ranked

### Idea 1. Height-local scale in the tail head (test before Grace)
**Change.** Keep the 4 Gaussian numbers shared over height, so shapes and signs stay coherent. Make only the chi scale vary with height. For nu = 4, chi is a sum of 4 squared normals, so no quantile function is needed:

    g_kj(z) = sqrt(rho) * g0_kj + sqrt(1 - rho) * a_kj(z)       j = 1..4; a = unit-variance AR(1) in level index, length about 2 levels
    chi_k(z) = sum_j g_kj(z)^2                                  still Chi2(4) at every z
    t_k(z)  = clip(eps_k * sqrt(2 / chi_k(z)), +-8)             (sqrt((nu-2)/nu) * sqrt(nu/chi) at nu = 4)
    out    += sum_k t_k(z) * tail_k(hn)(z)                      on the difference columns; trunk and surface columns use g0

- rho = 1 gives today's model exactly in distribution. Fix rho in the recipe (try 0.5 and 0); the gradient of sqrt(1 - rho) is infinite at rho = 1.
- `model.py` about 15 lines, no new weights. The `chi` override for ONNX/QMC must gain a height axis.
**Mechanism.** The step distribution at each height keeps its t form for a given tail output; only the dependence of burst size between heights falls. This aims at F3 while keeping F6.
**Evidence.** Ours: F2, F3, F6. Literature: a mixing variable that is constant in space overstates long-range dependence (arXiv 2105.05314, read); Matern fields driven by local type-G noise are the standard cure (Bolin; Wallin and Bolin; arXiv 1606.08298, search extract only).
**Target.** Shear, vario and energy cells. Size: guess, 0.5-2 %. Confidence: medium on the fault, low to medium on the gain. |eps_k| stays shared, so part of the coupling remains.
**Cheapest kill test.** Add it to `d4_swap.py` as a sampling-time swap, no training (minutes). Drop it if step or vario scores get worse by more than 0.5 % at every rho AND the lag-16 |z| correlation does not fall by half. Then a 2-seed fine-tune through the normal gate.
**Most at risk.** Level CRPS and twCRPS of T at 0-1 km, because sums over height change.
**Closest ideas.** `eof-t-copula` (grouped nu on EOFs, still profile-wide), `lowrank` (12 smooth cosine modes), `latent-ar1`. None makes the scale local in height.

### Idea 2. More numbers in the tail head (test before Grace)
**Change.** Raise K from 4 to 8, so the nearly idle t dims 4-7 also reach the output; new columns of `tail` start at zero, so the start is exact. `noise_t.head` is already a config value, but the wider `tail.weight` needs zero-padding when loading an old checkpoint. I did not check that `init_widen` covers it.
**Mechanism.** Four numbers drive all fine structure of about 170 outputs. More numbers let different heights and variables be rough independently.
**Gradient at zero (derived, not checked by a toy).** The first-order gradient of a new column is E[dL/dout * eps_k * hn]. For fresh symmetric noise it is zero on average: a saddle. Dims 4-7 already feed the trunk, so it need not be zero. Raise the learning rate of the new columns (`lr_mult`): the BR16 zero-init head stayed near 0 at lr 1e-4.
**Evidence.** F2, F3. Against: `both_hi` in D4 gave independent noise per variable and mode band and was worse (energy score of steps +1.4 %, shear 0-1 km +29 %), but there the tail maps were trained for shared noise. Retraining is needed, so there is no free test.
**Kill test.** One 2-seed fine-tune, K 4 against 8. Stop if the new columns stay under 5 % of the tail variance, or if vario and shear do not improve.
**Most at risk.** T tail cells (seed noise there is up to 2.4 %). Closed neighbours: noise_dim 64 FAIL, lowrank k16 FAIL; neither widened the multiplicative head.

### Idea 3. Find the source of the T variance misplacement (F5) before Grace
A check, not a design. Compute the D2 table for T with and without the departure bank and anchor, on existing checkpoints. If the bank's T x1.7 causes the extra whole-column spread, shape the perturbation by vertical mode instead of scaling it uniformly. Size: guess. It matters now because Grace would train on the same targets.

## 4. Killed ideas
- **Heavier tails, lower or input-dependent nu, tail transforms (TTF, Pareto GAN prior):** truth is not heavier-tailed (F4, F7); nu 3 and 8 were TIEs. TTF reports large gains only below nu 2 (2406.16971, read).
- **One shared chi (multivariate t, as in Heavy-Tailed Diffusion 2410.14171, read, first half):** strengthens the profile-wide burst that is already too strong.
- **Skewed noise (CAM, NIG, variance-gamma):** little missing pooled skew. CAM theory (1705.08233, read; Sardeshmukh and Sura 2009, partly read: K >= 1.5 S^2 for the 1-d linear case) describes the marginal flow, not our conditional residual.
- **Going back to Gaussian noise:** F6.
- **Independent noise per vertical mode band as a post-hoc swap:** worse (D4): shear 0-1 km +27 %, 99.9 % shear ratio 1.05 -> 1.26. Splitting by variable alone is milder but also worse there (+12.5 %).
- **Antithetic, QMC, regime switch, wider trunk noise:** already TIE or FAIL in our records.

## 5. Unfinished
1. Fix D5 (same member for u, v, T; mask near-zero spread; explain the 628 cases) and rerun; a few minutes. Until then there is no valid member figure for same-step u-v-T coupling.
2. Idea 1 sampling-time swap: not run. This is the next step.
3. No synthetic toys were run, so the zero-init gradient argument rests on derivation only.
4. D3 used one net per seed; D4 one seed. Nothing was checked on DEV.
5. Literature not covered: noise-dimension theory (engression error analysis 2607.27723 and generalized engression 2610.01823 found but not read), gravity-wave spectra (search extracts only), SPPT/SPP/SKEB, discrete latents, tail-weighted score theory.
6. Reads of 2410.14171, 2506.10772 (FGN, no noise ablation), 2512.18815, 2307.00835 and 2105.05314 went through a page extractor and may miss later sections.

Scripts: `scripts_lit_noise_design/` d1_shape_b5.py, d2_modes_b5.py, d3_paths.py, d4_swap.py, d5_local_b5.py (d5 has the faults listed in F3).
