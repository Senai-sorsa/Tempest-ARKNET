# Year memorisation, and why T at 12-18 km is under-spread

DEV = 2022-23, used only as a diagnostic. Nothing here was fitted to it. Scripts: `scripts_theory_year_uncertainty/`.

## 1. Bottom line
1. The year-memorisation hypothesis does not explain this symptom. The error/spread ratio at 17 km is the same on seen years (1.22) and unseen years (1.21).
2. The defect comes from the **balloon fine-tune**. The frozen ERA5 base is close to calibrated (1.06) and has the better 12-18 km T CRPS; the current fine-tune is 1.0-1.1 % worse.
3. **Best idea: blend quantiles 50/50 with the frozen base above 11-14 km, after sampling.** On top of the full current stack it gives T CRPS 12-18 km -0.91 % [-1.24, -0.59], u -0.42 %, v -0.38 %. Levels up to 11 km are bit-identical. No training is needed. It still needs the real gate.
4. Do not bring back the linear T anchor fade. Averaging two independent draws removes spread (predicted sd x0.84 at 13 km, x0.82 seen in trained arms).

## 2. Findings

**F1. The ratio is the same on seen and unseen years (measured, `ratio.py`).** sqrt(MSE / (member variance x (1+1/M))) at 14 / 17 / 18 km:

| Arm | b5 2019-21 (training years) | DEV 2022-23 |
|---|---|---|
| gxs_lr4nf4k_s100 | 1.13 / 1.22 / 1.15 | 1.14 / 1.21 / 1.11 |
| gxs_lr4nf_s100 | 1.17 / 1.29 / 1.21 | 1.19 / 1.26 / 1.14 |
| i5e_base | no file | 1.02 / 1.06 / 0.99 |

For lr4nf4k at 17 km: 1.24 / 1.29 / 1.15 in 2019-21, 1.19 / 1.23 in 2022-23, and 1.18-1.26 in every latitude band. Mean bias changes the ratio by at most 0.01. The "not in sample" part of the clue seems to come from the `v3_flow_refiner.py` build printout, which shows T at 10 m only. *Limit:* b5 is a set of cases from training years, not the literal training rows.

**F2. The network has little room to memorise a year (code reading).** year, oni, wwv, qbo30, qbo50, vf50 and eesc are `linear_cols`. `tempest/generator/model.py` removes them from the trunk (`keep_cols`) and adds them back through a slope shared by all members. They can shift the mean along a line; they cannot act as a lookup and cannot change the spread. What still varies by year in the trunk: `ad` (5-day AO/AAO) and, in the fine-tune, ixnao, ixpna, ixrmm1, ixrmm2. lat/lon are hidden.

**F3. The shared error is small (measured, `targets_and_blocks.py`).** The part of the 17 km T error shared by a latitude belt in one month, net of sampling noise, is 1.5 % of MSE for the base and 0.8 % for lr4nf4k (94 blocks). This does not see effects local to one station.

**F4. The loss of spread follows the fine-tune settings (measured, `arms.py`; one seed per arm unless stated).** DEV T sd at 17 km (ratio): base 3.42 (1.06). Without the fade, lr 3e-4 / 4e-4 / 5e-4 / 6e-4: 2.95 / 2.88 / 2.84 / 2.79. At lr 4e-4, 2k / 3k / 4k / 6k steps: 2.78 / 2.88 / 3.02 / 3.15. stkCnf (lr 1e-4, 6k steps): 3.35 (1.08). RMSE stays 3.60-3.70. *Inferred:* an incompletely converged copy of the one-draw anchor target (`train.py` l.1396-1398). The exact optimiser cause is not isolated.
- `kb12` and `kb16` are 12k- and 16k-step **bases**, not larger batches. There is no batch-size evidence here.

**F5. Spread is only about a third of the loss (measured, `crps_match.py`).** Giving lr4nf4k the base's per-case T spread recovers 0.32-0.40 % of a 1.04-1.09 % deficit. The rest is in the centre and shape. So inflation alone is the wrong fix, which agrees with "plain inflation hurts the tails".

**F6. The fade target is under-spread by construction (derived, checked numerically).** `anchor_fade` (l.411) sets level = (1-b) data + b anchor. For two independent draws of the same law the variance factor is b^2 + (1-b)^2, i.e. 0.5 at b = 0.5. Using two base members as data and anchor, the target sd factor (with the taper) is 0.92 at 12 km and 0.84 at 13 km. Trained fade arms have 2.71-2.75 against the base's 3.31 at 13 km, i.e. 0.82-0.83. A random per-row switch gives 1.04 / 1.02.
- The taper in `anchor_splice` (l.387) is harmless: factors 0.98-1.07. My earlier suspicion of it is rejected.
- The adopted lr4nf recipe has the fade off, so this bug is not in it. GX22k, GX23 and lr4f6 have it.

## 3. The theory asked for

**Optimal law with random year effects.** Let y = f(x) + b_year + e. For a new year the best forecast is p(y|x) = integral of p(y|x,b) p(b) db, with variance s_e^2 + s_b^2. A model that cannot identify the year already learns this marginal, because CRPS on rows pooled over years targets it. Failure needs the model to estimate b_year from the inputs. With p slow linear terms (p counts the intercept) and n years, the between-year part of the residual is about s_b^2 (1-p/n) in sample and s_b^2 (1+p/n) out of sample. For p = 8, n = 31 that is an RMSE ratio of 1.30, **on the between-year part only**. If that part were the 1.5 % of F3, total RMSE would move by about 0.5 %, far from 20 %.

**Should the noise carry a shared year effect?** Not for the present scores. CRPS, twCRPS and the variogram score one profile at a time, so only the marginal over b matters. A shared latent changes the joint law of *different* flights. It is worth building only if a product needs campaign or season statistics.

**The 14-day-block split** (`train.py` l.353-374):
- Validation blocks sit in training years, so validation loss cannot see a year-level gap. Roberts et al. make the general point.
- `keep_last = true` means validation does not choose the checkpoint. Early stopping is therefore unaffected.
- Choices of steps and lr made by the DEV gate did use unseen years. They stand on this point. Choices argued from logged validation loss alone do not test transfer to new years.
- The gate bootstrap resamples stations, not years, so its CIs leave out year-to-year sampling. With two DEV years a year bootstrap is meaningless. Print the sign for each year next to every PASS instead.

**Difference from cond-jitter.** It added white noise per row to *all* inputs (l.1378), and the anchor was sampled from the same jittered input. It did not remove year identity (averaging over a year's rows recovers it), and it could not restore spread relative to the anchor. Its closure says nothing about year effects or F4.

## 4. Ideas, ranked

### Idea 1. Quantile blend with the frozen base aloft (before Grace)
**Change.** After the existing post-processing, for v in T, u, v, per case and level:
```
w(z) = 0.5 * clip((z - 11000) / 3000, 0, 1)
r    = rank of each member of x (current stack)
x'   = x + w(z) * (sort(base)[r] - x)
```
The stack's member order is kept. Files: `tempest/output/v3_post.py` plus an opt-in bench script, about 25 lines. Pressure and density must be recomputed from the new T.

**Mechanism.** Below 11 km the balloons teach the fine-tune something. Above it, the target *is* the base, so the fine-tune is a noisy copy. Going back to the source removes copy error in centre, shape and spread.

**Evidence (`half_control.py`; station-block CI; I looked at weights 0.5 and 1, with a hard 12 km start and the ramp, on DEV on single arms before this run, so there is a small selection effect).** % change on the full stack `lr4nf4k_msw3a_lqm70s50_sshigh_uv`, 12-18 km:

| Blend partner | T | u | v |
|---|---|---|---|
| **frozen base** | **-0.91 [-1.24, -0.59]** | -0.42 [-0.75, -0.10] | -0.38 [-0.64, -0.12] |
| control: fine-tune s200 | -0.16 [-0.35, +0.02] | -0.23 [-0.39, -0.08] | -0.27 [-0.38, -0.16] |
| control: fine-tune s300 | -0.22 [-0.42, -0.04] | -0.18 [-0.32, -0.02] | -0.11 [-0.25, +0.03] |

- T improves in both years (2022 -0.78, 2023 -1.03, both CIs below 0). For T most of the gain is specific to the base; for u and v about half is ordinary pooling.
- u is not consistent by year: -0.73 in 2022, -0.15 [-0.65, +0.36] in 2023.
- The tail scores lean better but no CI excludes 0 (T <q10 -0.58, >q90 -0.56). My tail thresholds are DEV belt quantiles, not the gate's.
- Variogram: T -0.18, v -0.22, u +0.07 [-0.09, +0.23].
- On single raw arms T gains 0.90-1.05 % on lr4nf s100, lr4nf4k s100 and lr4nf4k s200. Full replacement (w = 1) gains about the same on T with wider CIs.

**Literature.** WiSE-FT: combining a pre-trained and a fine-tuned model beats either under shift, and higher fine-tune lr costs robustness that the reference score does not show; the setting is image classification, in weight space. Schulz and Lerch: quantile averaging keeps calibrated members calibrated, while a linear pool widens them.

**Confidence.** High that T 12-18 km improves on DEV; medium for u and v. **Cell most at risk:** vario u, and T tails 12-18 km. **Physics:** member layers above 10 km steeper than -9.8 K/km go from 1.93 % to 2.04 % (base 1.89 %, `blend_physics.py`).
**Kill test (minutes, CPU):** write the blended bench for the three rotations of the 3-seed stack and run the gate with `E_WORSE_ALL=1`. Drop it if any seed fails. **Cost:** one more base sampling pass at run time.
**Closest tried idea:** the altitude hybrid `gxs_hybL` (s1.90d) joined two *fine-tunes*; the soups averaged weights of two fine-tunes. The frozen base was not a partner in either. The plan row notes that hybL's 11-14 km blend shrank spread; here the blend is rank-matched, so it averages quantiles and does not (sd x1.04 for T, x1.03 for u and v).

### Idea 2. Train the student on more than one teacher draw (before Grace, only if Idea 1 is refused or an extra pass is too dear)
**Change** at `train.py` l.1396-1398: keep the K draws the anchor already produces instead of picking one, build K spliced targets, and average the loss over them: `loss = mean_k score(x, t_k)`. K = 4, about 15 lines, opt-in. K targets share one data row, so the data part is unchanged.
**Mechanism.** The expected gradient is identical; the anchored-level target noise falls by up to K. That directly tests the F4 inference. It cannot remove noise from the student's own m = 4 samples.
**Evidence.** Indirect only: spread recovers with lower lr and more steps (F4). Dohmatob et al. show, for linear regression on model-made labels, an added error term that grows with label noise and shrinks with sample size; this is an analogy.
**Expected.** T 12-18 km -0.3 to -0.8 %, low confidence. **Kill test:** one seed at the 4k recipe; stop if T sd at 17 km stays below 3.2. **Cell at risk:** T 0-1 km, through a changed loss balance. **Cost:** more loss evaluations; time not measured.
**Closest tried idea:** `ft_anchor_mix` (which *rows* are anchored), not the number of draws.

### Idea 3. Replace the fade by a random switch, if a fade is ever used again
**Change** in `anchor_fade`: draw one U ~ Uniform(0,1) per row and use the anchor at levels where U < b(z), else data. Each row then changes source at one random height; the marginal at each level is the right mixture. About 4 lines, opt-in.
**Evidence.** F6. **Cost to watch:** a jump at the switch height, which adds shear variance; the per-level sd check does not see it. **Kill test:** compare layer-shear variance of the targets on CPU. **Expected:** no effect on lr4nf, which has no fade.

## 5. Order of tests
1. Idea 1 through the real gate, three seed rotations, with per-year signs. CPU only.
2. If it passes, add it to `v3_post.py` and keep the base checkpoint in the Grace bundle.
3. Idea 2, one seed, only if step 1 fails or run-time cost matters.
4. Optional year check: two base folds with the existing `holdout_fold`; compare the ratio on held-out and kept years. Expect a gap under 2 %. A larger gap reopens the year hypothesis.

## 6. Killed ideas
- **Year dropout, slow-input jitter, Bayesian linear head, leave-year-out targets:** aimed at a gap that F1 does not show, with a ceiling near 0.5 % of RMSE (F3).
- **Shared year/season latent, group energy score on month blocks:** cannot improve per-profile scores.
- **Random-effects likelihood (LMMNN):** a Gaussian likelihood for seen clusters; new years have no estimated effect, so only the marginal is left.
- **Group DRO over years:** optimises the worst year; its reported gains come from known, persistent groups plus strong regularisation.
- **Signal-to-noise-paradox rescaling:** that literature is about ensemble means that are too *weak* against the spread. Here the spread is too small. Roberts and Vitart also show much of the effect goes away with more start dates.
- **Spread inflation aloft:** recovers a third of the loss at best (F5).

## 7. Sources
All were read through a page-reading tool that returned extracts, not line by line. "Partly read" = the tool covered only the first 100,000 characters.
- Wortsman et al., WiSE-FT, https://arxiv.org/abs/2109.01903, **partly read**. ImageNet plus shifts: average shift accuracy 76.9 % at alpha 0.5 against 68.6 % for standard fine-tuning.
- Schulz and Lerch, Aggregating distribution forecasts from deep ensembles, https://arxiv.org/abs/2204.02291, **partly read**. 12 data sets, CRPS.
- Dohmatob et al., Model collapse demystified, https://arxiv.org/abs/2402.07712, **partly read**. Theory, ridge regression.
- Simchoni and Rosset, LMMNN, https://arxiv.org/abs/2206.03314, **partly read** (simulations; real-data results not reached).
- Roberts and Vitart, ensemble reliability and the signal-to-noise paradox, https://arxiv.org/abs/2411.17694, **partly read**. 80 against 3,120 start dates.
- Sagawa et al., group DRO, https://arxiv.org/abs/1911.08731, **read** (tool extract). Waterbirds, CelebA, MultiNLI.
- Roberts et al. 2017, block cross-validation, https://doi.org/10.1111/ecog.02881, **abstract only** (the PDF link served another paper).

Not covered: cross-fitting papers and internal-variability papers. The hypothesis they would serve failed at F1.

## 8. Open questions
- Why does the student lose spread: target noise, m = 4, EMA lag, or the ssr / shear-tail terms? Idea 2 separates the first. The `ssr` term compares with the spliced target, so it cannot see the error against balloons above 11 km.
- After Grace, does a larger base widen the gap to its fine-tune aloft? If so, Idea 1 is worth more there.
- For the gate agent: should every PASS print per-year signs?
