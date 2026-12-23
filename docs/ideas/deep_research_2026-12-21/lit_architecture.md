# lit_architecture: what is structurally missing in the generator

Stopped early on request (session tokens). Labels: **measured** (I ran it), **code** (read in code), **lit** (paper), **guess**.

## 1. Bottom line

- No architecture found that I would call a breakthrough. No swap here is worth holding the Grace run for.
- One real structural restriction exists in the code: year, ONI, WWV, QBO30/50, vf50 and EESC can move the mean only, never the spread. I expected this to be the big find. **Measured: fixing it is worth about nothing** (0 to +0.1 % CRPS), except tropical T at about -0.15 %.
- Best remaining direction: cut the noise in the conditional mean (shared-weight ensemble), not add capacity. Untested here.
- My screen of 10 input/network structures was **stopped before it printed any arm**. It supports nothing either way.

## 2. Findings

**F1. Linear drivers are mean-only (code).** `tempest/generator/model.py:340-341`: `s = slope(slope_in)`, then `out += einsum(x, s).unsqueeze(1)`: the same shift for every member. `slope_in` leaves the drivers out unless `interactions` is on. `ad` and the `ix*` indices do enter the trunk, so they can change spread.

**F2. That restriction costs almost nothing (measured).** Script: `scripts_lit_architecture/driver_spread.py`.
- Setup: 151,200 ERA5 base rows, 1991-2021. Fit <= 2012, test 2013-2021. Ridge mean containing the drivers in both arms; Gaussian CRPS; log-spread from place and season (A) versus the same plus oni, wwv, qbo30, qbo50, vf50 and their seasonal products (B). Year bootstrap. EESC and year were not tested as spread drivers.
- CRPS change of B versus A (negative = drivers help):

| Zone | T 0-1 | T 1-5 | T 5-12 | T 12-18 | u, v (all bands) |
|---|---|---|---|---|---|
| Tropics | -0.14 [-0.26, -0.03] | -0.16 [-0.37, +0.01] | -0.17 [-0.40, +0.02] | 0.00 | -0.01 to +0.04 |
| NH > 55 | +0.10 | +0.09 | +0.07 | +0.09 [-0.07, +0.22] | +0.03 to +0.23 |
| NH 25-55 | 0.00 | 0.00 | 0.00 | +0.01 | +0.01 to +0.10 |
| SH 25-55 | +0.01 | +0.04 | +0.06 | 0.00 | +0.03 to +0.10 |
| SH < -55 | +0.05 | 0.00 | +0.13 | +0.27 [-0.49, +1.14] | +0.02 to +0.10 |

- One of 60 cells is better with a CI below 0, so that cell could be chance.
- So the T 12-18 km spread shortfall (spread/skill about 0.88-0.89) is **not** explained by vortex or QBO dependence of spread, at least in log-linear form on ERA5.
- Limits: log-linear spread, ERA5 not balloons, 3.9k-18.6k test rows per zone. A nonlinear effect is not excluded.

**F3. Conditioning enters once (code).** The conditions enter only through `inp`; block FiLM sees noise only. `context_cols` / `ctx_sep` already add context FiLM. L3-23 (ctx_sep) failed, but on the regional pilot box, so that is weak evidence for the global model.

**F4. Embedding coverage (code).** Only the 5 terrain inputs have piecewise-linear encoding. Season and hour have the first harmonic only; the 48 climatology columns are plain scalars.

**F5. Optimizer (code).** AdamW runs with default betas (`train.py:1217, 1221` pass none), so beta2 = 0.999.

**F6. Last-layer norm (code).** The head sits behind a LayerNorm. The adopted Student-t tail head multiplies raw noise after it, which is one way around the amplitude limit (inference).

## 3. Ideas, ranked (none tested on the real model)

**I1. Shared-weight ensemble (TabM style) to cut noise in the mean.** Confidence low to medium; small gain (guess).
- Change, per linear layer and submodel k: `y = s_k * W(r_k * x) + b_k`. W from the init checkpoint; s = 1, b = existing bias, r = 1 except the first layer, r ~ N(1, 0.1). TabM itself uses random +-1 or N(0,1) there, which would break our init.
- Loss: score each submodel's m = 4 members on its own and average the losses. Do not pool members across submodels in the loss.
- Size: k = 8 adds roughly 0.1 M parameters. Splitting the batch over k keeps step cost about equal; full batch per k costs up to k times.
- Why: the project's 3-seed mean-swap already helped, so the mean is the noisy part.
- Lit: california RMSE 0.495 MLP, 0.488 five-MLP ensemble, 0.441 TabM; house 3.112 / 3.071 / 3.004.
- Main doubt: we already ship 4 independent members, so part of this gain is already taken. TabM did not test normalised backbones.
- Kill test: 1 seed. Pass if CRPS u, v 5-12 km improves >= 0.5 % against the present 4 members at equal compute. Most likely to worsen: tails.
- Before Grace only if that screen passes.

**I2. beta2 = 0.95.** One config value plus one line in both AdamW calls. Confidence low.
- Lit: in RealMLP, beta2 0.999 instead of 0.95 raised regression error 22.8 % [21.3, 24.4]. That was at lr 0.2, batch 256 and its own parametrisation; our batch of 4096 and lr 4e-4 to 1e-3 make a much smaller effect likely.
- Kill test: base plus fine-tune, 1 seed, same 0.5 % rule. Cheapest real test here.

**I3. PLE for climatology columns, extra harmonics for season and hour.** Confidence low.
- Change: append 8-bin PLE of the `clim_*` columns and harmonics 2-3 of season and hour as zero-weight inputs through `init_widen` with `init_widen_lr` 10. 8 bins x 51 columns x 512 = about 0.2 M weights.
- Lit: PLE lowers MLP RMSE on california from 0.495 to 0.447-0.464, but on MI it is slightly worse. RealMLP without numerical embeddings: +20.6 % error.
- Ours: terrain PLE16 was adopted, but climatology columns are already smooth summaries of the target.
- Kill test: same rule. Most likely to worsen: T 5-12 km.

**I4. Low-rank adapters for the balloon fine-tune.** Confidence low. `W + BA`, B = 0, r = 8-16, base frozen.
- Lit: LoRA beats full fine-tuning at 100 examples (63.8 vs 60.2) and ties at 1k-10k. Full fine-tuning lost about 7 points out of distribution against a linear probe (59.3 vs 66.2).
- Closest tried: the frozen-base conv adapter (TIE, tails slightly worse). Judge it on out-of-station cells or not at all.

**I5. Weight rows by 1 / local climatological sd.** Guess, not derived or tested.
- The loss standardises each level by one global sd, so high-variance places dominate the gradient. The gate also pools raw CRPS, so any gain must come from less noisy shared weights, not from a better-matched target. It could easily make u, v worse.

## 4. Killed or not worth running

| Idea | Why |
|---|---|
| Driver-dependent spread head | F2: no gain outside tropical T |
| Mixture of experts by regime | Lit: best rank for the Gumbel version, but the author cannot claim a significant gain over MLP + embeddings; the clear benefit is fewer parameters. Our moe arm sits in the failed S25 line |
| Location encoders (SH, SirenNet, SatCLIP) | Raw location is closed by rule; L3-2/3/4/24 failed or were mixed. The SH paper's ERA5 test is interpolation at a single timestamp, not unseen regions |
| DeepONet, height as a query | Our heights are fixed. Fixed POD bases often match or beat a learned trunk net in the operator paper, so a learned height query adds little here |
| EOF, spline or wavelet outputs | S25 eof arm did not pay; splines were already scored low |
| Full hypernetwork | Lit (turbulence fields): full weight modulation fits better in range (0.36 vs 1.64 %) but extrapolates worse than FiLM (3.61 vs 3.10 %). Our test is out of sample |
| Retrieval (ModernNCA, TabR) | H3a: a kNN analog only matched the generator on v above 1 km and u 1-5 km; the paper names distribution shift as a weakness |
| Separate mean and residual networks | CorrDiff gives a variance argument but no single-stage ablation, and its ensemble is under-dispersive. Spread is already our T 12-18 km problem |
| Height tokens | Already built; slow (about 5.6 h per 6000 steps) with worse early validation |

## 5. Unfinished

- `scripts_lit_architecture/mean_arch.py` (base, PLE climatology, harmonics, beta2 0.95, no LayerNorm, context FiLM, ridge skip, rank-24 output, width 384, TabM k = 8; 3 seeds, held-out years): **stopped before any arm finished; no results.** It would screen I1-I3 on CPU. Run time unknown: over 3 minutes without finishing the first arm on the busy machine.
- LayerNorm amplitude loss: search snippets only; no paper read, no toy run.
- I5 was not checked against the closed list or the ideas list (that lookup was cut off).
- Balloon rows were not used in F2.

**Open question for other agents:** if T 12-18 km under-spread is not driver-dependent, is it uniform, or tied to tropopause height or season?

## 6. Sources

Read through page extracts (long papers in part, not every appendix): TabM 2410.24210; RealMLP 2407.04491; numerical embeddings 2203.05556; ModernNCA 2407.03257; MoE vs MLP 2502.03608; SH + SirenNet 2310.06743; CorrDiff 2309.15214; LoRA 2106.09685; LP-FT 2202.10054; conditional neural fields 2510.25135. Also read, not used above: FGN 2506.10772, AIFS-CRPS 2412.15832, engression 2307.00835, faithful heteroscedastic 2212.09184, beta-NLL 2203.09168. Matching lines only: DeepONet comparison 2111.05512. Abstract only: SatCLIP 2311.17179. All at `https://arxiv.org/abs/<id>`.
