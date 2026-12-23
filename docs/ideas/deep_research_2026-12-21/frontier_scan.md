# Frontier scan: 2025 to December 2026

Wrapped up early on request. Labels: **measured** (by us or by the paper named), **read in code**, **guess** (inference, untested).
"Read" for a paper means a small-model extraction of the full HTML page, often cut at 100k characters, unless "text" is noted. Check a number in the paper before quoting it elsewhere.

## 1. Bottom line

1. No 2025-26 paper found offers a drop-in jump like Student-t noise. Most popular new methods do not fit a small conditional profile generator.
2. Best match to our main weakness (too little spread in unseen years): **cross-fit the driver slopes, then train the noise on out-of-year residuals** (T1). The mechanism follows from our code; the gain is a guess.
3. Second: **denoising rows from the start of training** (T2). BR2 tested it only as a short fine-tune, the setting where the source paper also sees little.
4. No own test finished. The toy script exists, was stopped, and gave no result.

## 2. Findings in our code

- **F1 (read in code).** The seven drivers (year, oni, wwv, qbo30, qbo50, vf50, eesc) enter as `out += sum x_k * slope_k(place)` with no noise (`model.py`, end of `Generator.forward`). All members share one slope, so slope error, which is a year-level error, never appears as spread.
- **F2 (derivation, assumes ordinary least squares and equal leverage).** With p year-level terms and n independent years, the year-level part of the variance is seen in-sample at (1 - p/n) and out of sample at (1 + p/n). For p = 8, n = 30 the error/spread ratio is sqrt(1.27/0.73) = 1.31 if all variance were year-level, and less otherwise. Our observed T ratio at 17 km is about 1.2-1.26 and about 1.0 at 10 m (measured, earlier project diagnostic). This is consistent, not proof: climate shift between periods would look the same.
- **F3 (read in code).** `ssr_loss` (`s25_losses.py:144`) pulls spread to the batch MSE of the same rows the network fits. It therefore enforces the in-sample spread and cannot see F2.
- **F4 (read in code).** `split()` uses 14-day blocks from every year, so validation shares years with training and cannot show F2 either. `holdout_fold` holds out whole years but covers only the last 16.
- **F5 (read in code).** In BR2 (`ddm_p`, `train.py` about 1420) denoising rows and plain rows go through the same `score`, including the batch-pooled ssr term. Denoising rows have small error and spread, so they distort that pooled target.
- **F6 (read in code).** BR2 was a 3000-step fine-tune at lr 1e-4 with `ddm_p` 0.5; the base never saw the task. It failed with warm members (+0.29 to +0.65 K at 10-1000 m) and spread +5 to +10 % (measured, project record).

## 3. Transferable tricks (six, ranked)

### T1. Cross-fitted driver slopes with out-of-year residual targets
- **Change.** Split all training years into K = 6 folds of 2-year blocks, spread over the whole record.
  ```
  for k: fit mean model f_k(place) + S_k(place)·d on years outside fold k      # squared error, small nets
  fit S_full on all years
  y'_i = y_i - S_{-k(i)}(place_i)·d_i + S_full(place_i)·d_i                    # new training target
  train the generator on y' with model.slope loaded from S_full and frozen
  ```
  The shape of the added spread comes from real out-of-year errors, by height, place and variable. It is not a scalar inflation.
- **Files.** New script about 80 lines; a `freeze_slope` switch in `train.py` about 6 lines. `depart_bank` and the anchor stay as they are. The slopes must stay frozen: if refitted, they absorb part of the added error.
- **Evidence.** Ours: F1-F3. Literature: 2612.20809 trains a variance net on out-of-fold squared residuals, but **its own ablation shows no clear benefit** (regret with/without folds: Sine .00041/.00036, Branin .0178/.0229, within one sd), on independent data without year groups. 2609.04082 reports that in-sample residuals understate error for flexible learners.
- **Target.** T 12-18 and 5-12 km, tw T tails. Size unknown; confidence medium-low.
- **Kill test (minutes, CPU).** Fit S_k and S_full on ERA5 rows <= 2021 and compare out-of-year with in-sample residual variance at 17 km. Stop if the ratio is under about 1.05.
- **Risk.** Interior folds understate error for years at the end of the record (trend term). Near-surface wind could become too wide.
- **Closest closed idea.** DI-Cal and spread inflation (post-hoc, one factor); cross-fitted members N1 (parked; changes members, not targets). Before Grace.

### T2. Denoising rows during base training
- **Change.** `ddm_p = 0.5` in `configs/rebuild/i5e_base.toml`, then the usual fine-tune with `ddm_p = 0`. In `train.py`, pass only rows with `sd_ == 1` to the ssr term (about 6 lines). Optional: feed random noise, not zeros, as the state at s = 1.
- **Evidence.** 2609.38632: 3-day nCRPS gain rises from -0.47 % (endpoint only) to -8.1 % (full noise range); gains are small or zero when only fine-tuned. The authors link it to less overfitting at low predictability. BR2 matches the "fine-tune only" case.
- **Confounds.** Their data are sequential forecasts, ours are a climatology with weak inputs. BR2 also differed in learning rate and recipe.
- **Target.** crps T/u/v 5-18 km. Confidence low-medium. **Kill test:** one base plus fine-tune at seed 100; stop if members are again warm below 1 km. **Most at risk:** T 0-1 km. Before Grace, because it changes the base.

### T3. Noise on the driver slopes
- **Change.** In `Generator.forward`: `out += einsum(x_k, slope_k + exp(ls_k) * (L_k z))`, with z a per-member normal draw and `ls` starting at -3. About 12 lines.
- **Limit.** Trained in-sample, the loss has no reason to make this noise large enough. It needs the T1 targets, or a noise size fixed from the spread of the K fold slopes. The second form is cheaper than T1: `slope_member = S_k` with k drawn per member, times sqrt(K-1) around the mean (delete-a-group jackknife scale).
- **Evidence.** Guess from F1; no paper found that does it. Target as T1. Risk: extreme driver years become too wide.

### T4. Learned quantile shape for the heavy-tailed noise
- **Change.** Replace the fixed nu = 4 draw in `noise_t` by a monotone spline of a uniform draw, one per t dimension, started at the current t quantiles; train it for the first 1500 steps, then freeze. Keep the clip and the 4-number tail head. About 40 lines.
- **Evidence.** 2510.12636, hourly precipitation, Gaussian / t(4) / learned: tail KS .207 / .101 / .039; extreme-magnitude error .246 / .148 / .063. Seeds not stated; image gain marginal. Against: 2605.13175 finds heavy-tailed diffusion often no better than Gaussian.
- **Target.** tw spd>q90, tw T<q10. Confidence low-medium. **Kill test:** the untried `noise_t_dims` 4 / 16 and clip switches first; if tails ignore them, a learned shape will not help. See `lit_noise_design`.

### T5. Bottleneck on the conditions before noise joins
- **Change.** `c -> tanh(Linear(n_in, 24))` beside the present input path, entering through a gate; test with the direct path removed. About 15 lines in `model.py`.
- **Evidence.** 2609.23789, n = 1000, p = 100: MSE 1.096 to .552, coverage .835 to .932; the gain persists at n = 10000 (.476 to .210). 2602.06287 uses a 2-dimensional condition bottleneck for climate ensembles.
- **Limit.** Those gains are in small samples; we have many rows but few years, and the drivers already bypass the trunk. Confidence low. Most at risk: 0-1 km terrain cells.

### T6. Zero-noise mean pass
- **Change.** Add `0.05 * smooth_l1(model(c, eps=0), y)`. About 5 lines.
- **Evidence.** 2608.06107 credits it with a large gain, metric unclear. For skewed targets the zero-noise output is not the mean, so it may bias tails. Lowest priority; confidence low.

## 4. Papers

| Paper | Status | Core trick and measured gain | Ablation / code | Transfers? |
|---|---|---|---|---|
| [2609.38632](https://arxiv.org/html/2609.38632) PSR diffusion | read | fair CRPS over all noise levels; 3 d -8 % | noise range matters most; no code seen | T2 |
| [2510.12636](https://arxiv.org/html/2510.12636) Adapting Noise | read | learned noise quantiles | [code](https://github.com/TUB-Angewandte-Mathematik/Adapting-Noise) | T4 |
| [2612.20809](https://arxiv.org/pdf/2612.20809) variance on out-of-fold residuals | text, parts | separate variance net | folds gave no clear gain; [code](https://github.com/JiaxiangYi96/ScaleBO) | T1, weak support |
| [2609.23789](https://arxiv.org/html/2609.23789) Belted Engression | read | bounded low-dimensional condition | no code seen | T5 |
| [2608.06107](https://arxiv.org/html/2608.06107) Kastor | read | zero-noise pass | no code seen | T6 |
| [2610.16851](https://arxiv.org/pdf/2610.16851) Radial Tail Repair | text, method part | rescale radius beyond a tail onset | results section not read | unconditional; not as is |
| [2505.16636](https://arxiv.org/html/2505.16636) latent recalibration | read | radial map in latent space; energy score mostly unchanged | [code](https://github.com/Vekteur/latent-recalibration) | needs an invertible model |
| [2606.27094](https://arxiv.org/html/2606.27094) ENSO, scarce data | read | pretraining helps short records | early stopping mattered most; dropout hurt | supports our base stage |
| [2602.15830](https://arxiv.org/html/2602.15830) fair scores, coupled members | read | coupled members become over-dispersed | - | warning |
| [2602.06287](https://arxiv.org/html/2602.06287) cVAE climate | read | condition bottleneck | [code](https://github.com/ParsaGooya/CCCma_boostENS_JGRMLComp) | partly T5 |
| [2612.02227](https://arxiv.org/html/2612.02227) Genevra | read | forced mean plus residual flow, LoRA | no ablation | idea already in use |
| [2601.18111](https://arxiv.org/html/2601.18111) ATLAS | read | three objectives perform alike | residual target helps | supports keeping CRPS |
| [2509.26258](https://arxiv.org/html/2509.26258) EnScale | read | energy score in steps | extra predictors gave nothing | no |
| [2506.10772](https://arxiv.org/html/2506.10772) FGN | read | 32-dim noise in layer norms, 4 seeds | no seed-count or noise-size numbers | already used |
| [2611.01614](https://arxiv.org/html/2611.01614) Sonny-ENS | read | MC dropout + fair CRPS | 3 models vs 1: 0.8 % | no |
| [2608.10277](https://arxiv.org/html/2608.10277) stochastic E3SM | read | CRPS + spectral energy score | variability still low in places | already used |
| [2611.13359](https://arxiv.org/html/2611.13359) balloon wind ML | read | three tabular models tie (1.58-1.62 m/s) | random split leaks | architecture is not the limit |
| [2603.26611](https://arxiv.org/html/2603.26611) density benchmark | read | tabular foundation models best at small n | [code](https://github.com/rizbicki/tabDensityComparisons) | diagnostic only |
| [2608.09348](https://arxiv.org/html/2608.09348) ICED | read | in-context density, unnormalised | [code](https://github.com/gmum/iced) | no sampler |
| [2410.24210](https://ar5iv.labs.arxiv.org/html/2410.24210) TabM | read | shared-weight ensemble | sharing beats separate nets; [code](https://github.com/yandex-research/tabm) | possible later |
| [2606.02663](https://arxiv.org/html/2606.02663v1) AdaWeather | read | online mixing, about 13.7 % vs best expert | needs truth after each step | no |

Also read, little transfer: [2607.27723](https://arxiv.org/html/2607.27723), [2606.01002](https://arxiv.org/html/2606.01002), [2610.32850](https://arxiv.org/html/2610.32850), [2603.08206](https://arxiv.org/html/2603.08206), [2605.13175](https://arxiv.org/html/2605.13175), [2610.24591](https://arxiv.org/html/2610.24591), [2609.04082](https://arxiv.org/html/2609.04082) (theory part only), [2608.07630](https://arxiv.org/html/2608.07630) (main text only).

## 5. Popular but would not help here

- **Multi-step diffusion or flow matching:** objectives tie in ATLAS, sampling costs more, and our flow refiner is closed.
- **Drifting models:** abstracts only; no small-sample conditional weather evidence found.
- **TabPFN / TabICL as the generator:** the versions tested predict one variable, with a context cap near 50k rows; no joint profile. Use only as an input-ceiling check.
- **Attention between members, or losses on the member mean:** breaks fair CRPS (2602.15830). Our pooled ssr term is a mild case.
- **New backbones:** tabular models tie on balloon wind; our attention and conv heads already failed.
- **Heavy-tailed diffusion:** harder to train, mixed results.
- **Radial tail repair, latent recalibration:** one unconditional radius, or an invertible model needed; neither fixes a year-level error.
- **Rank templates / copula reordering:** static dependence; ours must change with conditions.
- **Test-time adaptation, online conformal:** need truth after deployment. Conformal gives marginal intervals, not joint profiles.
- **Direct-from-observation models:** need far more data; their pages were not read in full.
- **MC dropout, more weight decay:** dropout hurt in the scarce-data ENSO study.

## 6. Unfinished

- Toy test `scripts_frontier_scan/toy_years.py` (synthetic; compares T1, T2, T3 and ssr variants on unseen years) was stopped before any output. It has never completed, so treat the script as unchecked.
- T1 kill test on ERA5 not run. F2 not checked against per-year data; `theory_year_uncertainty` covers the same question.
- Radial Tail Repair results, 2607.14196 (404) and station-downscaling papers not read. No radiosonde-specific generative model for full profiles was found in one search.
- Open question for the coordinator: does the spread deficit follow the year-level share of variance by height? If not, T1 and T3 lose their basis.
