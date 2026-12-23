# Why improving one score cell damages another (theory_tradeoffs)

Labels: **measured** = number from existing files; **code** = read in the source; **guess** = inference, not tested. Wrapped up early: see "Unfinished".

## 1. Bottom line
- There is no hard global trade-off front. Low cells and high cells move almost independently across arms (correlation -.08 training, -.07 post; measured). The damage is lever-specific, mainly **fine-tune dose**: each band and variable has a different best dose, but one trunk and one step count serve all of them.
- The fine-tune's validation gain is mostly **RH** (-9.4 %, against -0.3 to -0.9 % for u, v, T; measured). No gate cell scores RH. In a 6k-step run u/v/T get worse while RH still improves.
- So the decouplers to try are per-variable dose (RH off the trunk) and per-band dose (same-noise splice), not more loss weights.

## 2. Findings

### 2.1 Map of directions
Measured with `scripts_theory_tradeoffs/factors.py` and `dose.py` on paired rows of `docs/results/evidence/ledger.jsonl` with 35 cells: 163 training (106 lever clusters), 169 post (125 clusters), 14 seed pairs. Training has 5 components above a permutation null (21/14/12/9/7 %); post has 2 (34/20 %). Varimax axes, training (6 factors, 60 %):

| Axis | Cells | Helped by | Hurt by | Likely mechanism (guess unless marked) |
|---|---|---|---|---|
| V1 14 % near-surface fit | T 0-1, T 1-5, v 0-1, vshear, tw spd 5-12, vario T | higher lr, T departure scale 1.4, batch 8k | lr 5e-5, shear_tail 2, EMA .9995 | dose |
| V2 11 % u column mean | u 1-12, bwind u high, jetmax | init_widen, lr4 without T fade | spec_pow, patch_es, 2k steps | bwind and jetmax are column functionals of the same levels (code) |
| V3 10 % T tails aloft | T tails 5-18 | T departure scale 1.4 | T scale 2.0 | `depart_bank` spread: 30-degree zone x month, not flow-dependent (code) |
| V4 9 % vertical dependence | vario u/v, u 12-18 vs T 1-12 | vario_weight | cross_corr 1.0, depart zmin 2000 | dependence and spread come from the same noise path (code) |
| V5 8 % v column / T 12-18 | v 1-18, bwind v, T 12-18, minT | long base, T fade 3000 | lowrank heads | base quality, splice above 11 km |
| V6 8 % stratospheric T overfit | T 12-18, T<q10 12-18, minT | batch 8k, no fade, T scale 1.4 | 8k/12k steps | dose too high for this band |

- Post changes move on nearly the same axes as training (top-3 subspace cosines .98/.92/.86; random .61/.44/.32).
- Training vs seed-noise cosines are .78/.68/.35 (random .60/.45/.31), only a little above chance, so the levers are not just seed noise.
- Caveat: the axes depend on row scaling, were named by hand, and use DEV scores.

### 2.2 Cells that do not move independently (measured)
- Co-movers, training: v 5-12 ~ bwind v high .79; u 1-5 ~ bwind u high .78; T 12-18 ~ minT .71; u 0-1 ~ bwind u low .70; T 1-5 ~ T 5-12 .67; vario u ~ vario v .62. Several gate cells are therefore repeats of one effect.
- Most independent: tw spd 0-1 (R2 from the others .41), tw spd 12-18 (.43), T tails 12-18 (~.47).
- All anticorrelations are weak (strongest: v 0-1 against T 12-18, -.36).

### 2.3 Dose (measured, lr/steps-only pairs)
- More dose from lr 1e-4/3k steps improves v 0-1 (to -1.1 %), T 0-1 (-1.4), tw spd 5-12 (-1.8), vshear (-1.1).
- The same change worsens T 12-18 (+.3 at lr 2e-4, +1.4 at 4e-4, +2.0 at 12k steps), minT (to +2.1), T<q10 12-18 (to +3.2).
- Removing the T fade eased this only partly at 3k steps (T 12-18 +1.0 instead of +1.4 vs gx22le). At 6k steps lr4nf worsens nearly everything (u 1-12 +.8, v 5-12 +1.0, T 5-12 +.7).

### 2.4 RH takes most of the learning (measured, `valcurve.py`, block validation <= 2021)
- gxs_lr4nf4k_s100, step 250 to 4000: u -.77 %, v -.29 %, T -.89 %, surface -1.10 %, **RH -9.41 %**. Seed 200: u -.67, v -.10, T +.25, RH -9.04.
- lr4nf6k, step 3250 to 6000: u .3809 to .3840, v .4947 to .4970, T .1785 to .1797 (worse); RH .4219 to .4207 (better).
- RH is 44 of the 176 profile columns, with equal weight in the main CRPS, step and ES terms; every variable shares trunk, final layer and tail scalars (code: `tempest/generator/model.py`, `score()` in `tempest/generator/train.py`).
- **Not** a checkpoint-selection bug: `keep_last = true`, so the last step is saved (code: train.py:1497).
- That RH gradients harm u/v/T through the trunk is a **guess**. The direct test was not run.

### 2.5 Other shared parameters (code)
- One summed loss, one backward pass; gradient norm is only logged, not clipped.
- Profiles are bottom-up cumulative sums (`physical()`), so a low-level step error shifts every level above.
- The same 4 Student-t scalars drive the tails of all variables and heights.
- `hybrid` in `scripts/global/v3_zero_train.py` blends unrelated draws at 11-14 km, which shrinks spread there; hybrids lost .3-.5 % on vario u/v (measured), probably for this reason.

### 2.6 Off-front arms worth repeating (measured)
1. **Batch 8192** (gxs_b8k): PASS on s100 and s200, 0 cells worse, on the old gx22le base. I saw no pair on lr4nf4k. Best repeat.
2. **Altitude hybrid hybL** (lr4 below 11 km, GX23 above 14 km): PASS on both seeds. hybN only tied lr4nf, so a hybrid helps only where the lower model loses aloft.
3. **T departure scale 1.4 + step_weight 1.0** (stkC): PASS.
4. **3-seed mean swap + Schaake + uv** post stack: PASS on all seeds; moves the mean without the spread.
5. Weaker: lowrank_k 8 + vario (PASS on e0_mini only); m = 8 (TIE); low_weight 2.5 + wind_vec (FAIL on tw spd 5-12, confounded).

## 3. Ideas, ranked (all untested; sizes are guesses)

### 3.1 RH off the shared trunk (before Grace)
- **Design:** in `Generator.forward`, compute RH columns from a private branch: `h_rh = block_rh(hn.detach(), z.detach())`, `out[RH] = head_rh(h_rh) + tail_rh(h_rh)`; other columns unchanged. Start `block_rh` as identity and copy the RH rows of `head.1` and `tail`, so step 0 equals the init. Detach the slope network's RH outputs from `slope.0` too. Joint draws survive because eps is shared. About 40 lines in `model.py`, a config key in `train.py`.
- **Killing test first:** set the RH columns' weight to 0 in the main CRPS, step and ES terms, one seed against lr4nf4k. If u/v/T do not improve, drop the idea. I found no existing switch for this; `rh_loss_weight` only adds an extra RH term.
- **Expected:** .3-.8 % on u/v/T 1-12 km, and more steps become usable. Confidence medium-low. **Likely loser:** RH; T-RH coupling. Closest tried: rh-censor, lr-mult (neither separates RH).

### 3.2 Same-noise dose splice by height (before Grace, no training)
- **Design:** run the init (or low-dose) model and the high-dose model with the **same eps and chi**. In level space, `x = (1-w) x_high_dose + w x_low_dose`, w from 0 at 11 km to 1 at 14 km. About 20 lines in the `hybrid` path, plus passing eps/chi at sampling.
- **Why it could break the trade-off:** each band keeps its own dose, and matched members should avoid the blend's spread loss.
- **Killing test:** member correlation between the two models at 11-14 km under shared noise (script written, not run). Below about .7, use rank-matched members instead.
- **Expected:** T 12-18, minT, T<q10 12-18 about 1 % better than the high-dose model alone; vario loss mostly gone. Confidence medium. Cost: two models at runtime. **Likely loser:** vario u/v across the seam.

### 3.3 Batch 8192 on lr4nf4k (before Grace)
- One config line, two seeds. Larger batches cut gradient noise at the same step count. Confidence medium: it passed twice on an older base.

### 3.4 Mean path separated from spread path (later)
- `x = mu(c) + r(c, eps)`, with r centred over members; tail, shear and ssr terms see `mu.detach()`. Evidence: mean swap passes on all seeds; Stirn et al. get mean accuracy equal to a mean-only model this way. Risk: threshold losses lose their legitimate pull on the mean. Confidence low-medium.

### 3.5 Student-t scalars by group (later)
- Separate scalars for wind and T, or below and above 11 km, so one draw does not set all tails. Weak evidence: T tails 12-18 already move fairly independently. Check against the open idea studt-dims first.

## 4. Killed or down-ranked
- **Gradient surgery (PCGrad, MGDA and similar):** two studies found no consistent gain over plain weighted sums.
- **More loss reweighting between scored cells:** many such arms are already closed.
- **Weight soup:** closed here already.
- **"RH biases checkpoint selection":** false, see 2.4.

## 5. Literature
Read through a page-extraction tool that answered from the HTML, often only the first ~100k characters; not read line by line. Check exact numbers before quoting.
- [Kurin 2022](https://arxiv.org/abs/2201.04122): no specialised multi-task optimiser consistently beat the plain sum (Multi-MNIST, CelebA, Cityscapes, Meta-World).
- [Xin 2022](https://arxiv.org/abs/2209.11379): such methods land on the weighted-sum frontier, not beyond it (translation, vision).
- [Standley 2020](https://arxiv.org/abs/1905.07553): at equal compute, a good split of tasks into networks beat the baselines tested (Taskonomy).
- [Harutyunyan](https://arxiv.org/abs/1703.07771): clinical tasks overfit at very different rates; loss weights helped only partly; they pick a stopping epoch per task.
- [mSFT 2026](https://arxiv.org/abs/2603.21606): stopping per sub-dataset gave +1.8 points on average (language models).
- [Asynchronous convergence, NAACL 2022](https://aclanthology.org/2022.naacl-industry.18/) (**abstract only**): converged tasks switch to distillation; +0.9 and +1.5 % over the best baseline.
- [FGN](https://arxiv.org/abs/2506.10772): halved the geopotential loss weight to tame overfitting; one 32-number global noise vector.
- [AIFS-CRPS](https://arxiv.org/abs/2412.15832): stratospheric skill is highly sensitive to vertical loss scaling.
- [Stirn 2023](https://arxiv.org/abs/2212.09184), [Seitzer 2022](https://arxiv.org/abs/2203.09168): stop-gradients that protect the mean from the variance loss (Gaussian NLL, not CRPS).
- [WiSE-FT](https://arxiv.org/abs/2109.01903), [Kumar 2022](https://arxiv.org/abs/2202.10054): fine-tuning trades robustness for fit; mixing with the start model recovers it (image classification).

## 6. Unfinished
- `scripts_theory_tradeoffs/trunkgrad.py` is written but **never run** (the RAM lock was busy). It would measure each variable's and band's gradient share on the trunk (tests 3.1) and same-noise member correlation (tests 3.2). Usage: `trunkgrad.py gxs_lr4nf4k_s100`, CPU, with the lock.
- Mean-drift vs spread split of the T 12-18 loss: not done.
- Pareto hypernetwork papers: not read.
- Ideas were checked against the closed list by grep only, not against the other agents' reports.
- A hook blocks `rmdir`, the charter's way to release `.ramlock`. The hook suggests `trash`; agents may leave the lock stuck.
