# lit_training_grace: what the Grace training run should be
Scripts and logs: `scripts_lit_training_grace/` (`ess`, `curves`, `scores` ran; `seedvar` did not). Labels: **measured** (our logs or a script here), **inferred**, **guess**. No GPU, no training, no gate runs. All training comparisons below are later work with a pass rule.

## 1. Bottom line
1. The recipe is not short of compute. One full seed (8k-step base + 4k-step fine-tune) takes about 46 min on the laptop GPU. "More steps", "bigger batch", "wider" and "more samples m" have each been tried and closed.
2. The untested axis is the **base seed**. Every fine-tune seed starts from the same `i5e_base` (seed 0), so our seed averaging never touches base-stage noise, and 3-seed verdicts on base changes are one base pair counted three times.
3. Grace adds no data: g.04 uses the same table as the laptop (667,358 rows, 31 years). For temperature the effective sample is a few thousand, set by years, not rows.
4. Recommendation: g.04 = 3 chains, each with its own base seed and its own fine-tune, plus saved EMA tracks. Test it first on the laptop, where it costs no SU.

**Unfinished:** `seedvar.py`, which measures how large the base part is, was written but never ran (the RAM lock was busy, then the session was cut short). Point 2 is read in the code; its size is unmeasured. Run it before spending GPU time on I1.

## 2. Findings
### F1. How many independent samples does the model see? (measured, `ess.log`)
| count | value |
|---|---|
| rows, all 1991-2021 | 667,358 |
| station-days | 667,311 (about one row per station-day) |
| stations / distinct days / 14-day blocks / years | 854 / 9,693 / 811 / 31 |

Effective sample size of station x month anomalies, after allowing for correlation inside a cluster:

| variable | rows on one day correlated | rows in one year correlated |
|---|---|---|
| u | 118-127k (15 km: 74k) | 64-88k (15 km: 11k) |
| v | 118-189k | 95-215k |
| T | 30-53k | **5.7k (0.5 km), 5.2k (3 km), 2.4k (9 km), 3.1k (15 km)** |

Winds have a large sample; temperature is limited by years. Limits: the anomalies are not conditioned on the model's inputs (year, ENSO, QBO and so on explain part of the year effect), and a year correlation from 31 years is itself uncertain. Read the T figures as an order of magnitude.

One fine-tune member draws 4,000 x 4,096 = 16.4 M rows, about 28 passes over the data: 97 passes on the smallest balance group, 18 on the largest.

### F2. Underfit, overfit to years, or noise-limited? (measured, `curves.log`)
- The fine-tune lowers total validation loss by about 3 %, nearly all of it RH (-8 to -10 %). u gains 0.7-1.1 %, v 0.1-0.7 %, T 0 to 1.2 %.
- u, v and T are usually best at steps 1,500-3,250 of 4,000; RH is best at the last step. At 6,000 steps the u gain is gone.
- Base at 16k steps: v best at 8.5k, u at 12k, T at 12.5k, surface at 16k.
- Reading (inferred): u, v and T are limited by signal and sample, not underfit; RH is still learning. There is mild late over-training.
- Blind spot: validation is 14-day blocks inside the training years (`tempest/generator/train.py`, `split`). It cannot show overfitting to years. DEV 2022-23 is only two years. `holdout_fold` (held-out years at a fixed step count) already exists and answers this.

### F3. Base-stage noise is never averaged or tested (from the code)
- Member k loads `init_ck[k % len(init_ck)]` (`train.py:1180`, `1200`). Seeds 100 / 200 / 300 therefore all start member k from the same base member k. The 12 members of the 3-seed mean-swap hold 4 distinct bases, not 12.
- Above 11 km the anchor targets are drawn from that same base, which pulls every seed to it again (`train.py:1258` on).
- MASTER_PLAN line 1106 (R3S1-001) noted this and asked for `i5e_base_s100`. No such file is in `models/rebuild`, and I found no later record of it.
- This fits the averaging record (inferred): 3-seed mean-swap gains about 0.3 %, and going to 5 seeds adds only 0.1 %. More fine-tune seeds can only remove the fine-tune part.

### F4. The verdict on the 16k base rests on one base pair
s1.101f calls the 16k trade-off "real, not noise" because three fine-tune seeds agree (u 12-18 km better by 0.7-1.2 %, T 0-1 km worse by 0.8-1.0 %). All three share the same 8k base and the same 16k base. They show that these two *files* differ; they cannot separate step count from base-stage luck. Other base changes, each also a single base, move cells by as much (measured, `scores.log`): 12k T 0-1 +1.0 %; balloon-mixed base u 0-1 -0.9 %, T 5-12 +1.2 %. The same doubt applies to the width-768 base FAIL, though its tail loss (T<q10 0-1 km +3.6 %) is larger. Partial counterweight: each base file already averages 4 members. I do not claim these verdicts are wrong, only that they are untested against base noise.

### F5. What does the fuller data on Grace change?
Nothing for g.04: same table, same rows. Our learning curves (MASTER_PLAN 0qd, 0le, 0ld) come from other models: there, winds improved with more years, while upper T got worse when older years were added. More passes over the same 31 years is the 6k-step arm, which failed.

### F6. Problems in the run kit
| # | problem | where | effect |
|---|---|---|---|
| K1 | defaults are the old GX22le recipe and the `_ix` table, not `gxs_lr4nf4k` on `_tle` | `v3_grace_gx22le.slurm`, `v3_check_payload.py`, handoff §6 | pays for the wrong model |
| K2 | s1.86 names GX23 at 6,000 steps | sprint plan | 6k failed; the recipe is 4k |
| K3 | array has 2 tasks and task 2 would silently reuse the second config; mean-swap needs 3 seeds | slurm file (also found by bugs_post_scoring, G2) | no third seed |
| K4 | the resume fingerprint holds steps, seed, members, rows, n_cond and n_out only | `train.py:1340` | after a change of lr, loss weights, init, table content or code, a stale `.resume` continues silently |
| K5 | no base stage in the job | slurm file | a new base seed cannot be trained there |
| K6 | code ships from `git archive HEAD` | payload kit | uncommitted files are left out |

Exact parity with the laptop should not be a pass rule. PyTorch documents that fully reproducible results are not guaranteed across releases or platforms, even with equal seeds ([randomness notes](https://github.com/pytorch/pytorch/blob/main/docs/source/notes/randomness.md), via Context7). Use score parity within seed noise. The code asks for TF32 matmul on both machines (`train.py:642`), so nothing needs changing there. AdamW runs on the default betas (0.9, 0.999).

## 3. Ideas, ranked
### I1. One base per seed ("full-chain seeds")
- **Change.** For s in {100, 200, 300}: train `i5e_base_s{s}` (only `seed` changes), then `gxs_lr4nf4k` with `init = i5e_base_s{s}` and `seed = s`; then the existing mean-swap stack. Six small configs, no model code.
- **Mechanism.** With base variance B and fine-tune variance F per member, 4 members per seed:

```
now:       excess error of the 3-seed mean = B/4  + F/12
proposed:  excess error of the 3-seed mean = B/12 + F/12
```

- **Evidence, ours:** F3, F4. **Literature:** [StarSSE](https://ar5iv.labs.arxiv.org/html/2303.03374) (**read**, first 100k characters): 5-member ensembles from one pretrained checkpoint score below ensembles from separate checkpoints (CIFAR-100 85.65 vs 86.82 %, SUN-397 62.23 vs 64.65 %, CIFAR-10 97.52 vs 97.69 %), and longer or hotter fine-tuning does not close the gap. [Pretraining lottery](https://arxiv.org/html/2611.28777) (**read**, first 100k): over 278 pretraining seeds, transfer varied widely while pretraining loss stayed within 5 %, and fine-tune seeds mattered much less. Both are classification or synthetic tasks, so the direction carries over better than the size.
- **Target cells and size.** All crps cells, a guess of 0.1-0.4 %; unmeasured until `seedvar.py` runs. If the base share of the variance is near zero, drop this idea.
- **Cheapest killing test.** `seedvar.py` (minutes, CPU), then one laptop base seed plus fine-tune (46 min).
- **Pass rule (later work).** 3 new-base chains with mean-swap vs the current 3-seed mean-swap, `E_WORSE_ALL=1`, no cell worse by more than 0.5 % (CI > 0), at least one crps target better (CI < 0). Drop it if the mean of the 12 crps cells improves by less than 0.1 %.
- **Cost.** About 2.3 h of laptop GPU for all three. **Most likely to get worse:** T 0-1 km and its cold tail, if base seed 0 was a lucky draw there. **When:** before Grace.
- **Closest earlier idea.** Seed pools and soups (failed) and 5-seed mean-swap (+0.1 %): all shared one base.

### I2. Judge every base change on at least two base seeds
- **Change.** A protocol rule, no code: a base-level arm (steps, width, mix) is compared as the mean over at least 2 base seeds per arm, and fine-tune seeds on one base count as one replicate.
- **Mechanism / evidence.** F4. **Expected size.** No direct skill; it may reopen the 16k base, whose u 12-18 km gain is about 1 %. **Killing test.** The I1 chains: if the spread between base seeds in T 0-1 km and u 12-18 km is under about 0.3 %, the 16k verdict stands and this rule is not needed.
- **Cost.** One extra base plus fine-tune per arm. **When:** with I1. **Closest earlier idea.** s1.101f, which varied the fine-tune seed only.

### I3. Distil the multi-base ensemble into one file
- **Change.** Student with the same architecture, `distill_teacher` pointing at the pooled teacher, plus a data weight. The code has the loss (`train.py:1255`, `1427-1430`), but it takes one teacher path, so it probably needs (loader not checked) a multi-file teacher whose mean is the 3-seed mean (about 30 lines, estimate). All bases must share one normalisation.
- **Mechanism.** The recipe needs three networks at run time. One seed file is 54 MB in fp32, so three are 162 MB, or about 81 MB in fp16: over the 75 MB bundle cap before anything else is added. Three INT8 copies would be about 41 MB (arithmetic, not measured) against a planned 24-38 MB for the generator.
- **Literature.** [Pre-training under infinite compute](https://arxiv.org/html/2509.14786) (**read**, first 100k): an 8-model ensemble distilled into one same-size student kept 83 % of the gain (language models).
- **Expected size.** Keeps most of the roughly 0.3 % mean-swap gain at one third of the size and network time (guess). **Killing test.** Export three INT8 seeds: if size and latency pass, skip this. **Pass rule.** Student vs the 3-seed stack: no cell worse by more than 0.3 %.
- **Most likely to get worse:** tails, since students tend to smooth. **When:** after g.04. **Closest earlier idea.** The planned HA4 distillation; I found no result for it.

### I4. Save EMA tracks and snapshots; choose the length afterwards
- **Change.** Keep the 0.999 EMA as the shipped weights; also store two power-function EMAs with beta(t) = (1 - 1/t)^(gamma + 1), gamma 16.97 and 6.94, and 8-16 snapshots of each (about 25 lines in `train.py`, opt-in).
- **Literature.** [EDM2](https://ar5iv.labs.arxiv.org/html/2312.02696) (**read**): any EMA length can be rebuilt from such snapshots, and the best length depends on lr, training time and capacity.
- **Expected size.** 0-0.2 % (guess); EMA 0.9995 with warm-up already tied. Its value is information: one run gives the whole dose curve. **Killing test.** Rebuild lengths from one laptop run and score on held-out years; stop if the curve is flat within 0.1 %.
- **Most likely to get worse:** none, the shipped weights do not change. **When:** before Grace, only if cheap. **Closest earlier idea.** EMA 0.9995 and checkpoint soups, each one fixed length per training run.

### I5. Choose the dose on held-out years
- **Change.** Run `holdout_fold` 0-3 for the fine-tune at 4k steps with snapshots at 1k, 2k, 3k and 4k. `keep_last` and a fixed step count stay. No new model code.
- **Mechanism.** F1 and F2: T has few independent years and our validation cannot see year overfitting. **Literature.** [Temporal shift in tabular models](https://arxiv.org/html/2502.20260v2) (**read**, first 100k of 124k): validation design alone moved average scores by about 2 %. It also found random validation about as good on average as their best time split, but far less stable, so this is support for checking, not proof that our split is bad.
- **Expected size.** Mostly information. If T is best at 2k and RH at 4k on held-out years, a per-variable dose is worth a trial. **Pass rule.** Act only if at least 3 of 4 folds agree on the same best step for a variable.
- **Caveat.** The base has seen every year, so the folds test the fine-tune only. **Cost.** 4 runs x 20 min. **When:** laptop, before or beside Grace. **Closest earlier idea.** `cross-fit-members` (parked), which shipped fold members; this only measures.

## 4. The five questions
1. **Independent samples.** 667k rows but 9,693 days and 31 years; about 10^5 for winds and a few thousand for T (F1).
2. **Fuller data on Grace.** There is none in g.04 (F5).
3. **Decide before the run.** (a) one base per seed or the shared base; (b) three seeds, not two; (c) recipe `gxs_lr4nf4k` at 4k steps on `_tle`; (d) whether the base is trained in the job; (e) EMA tracks on or off; (f) score parity, not bit parity; (g) how three seeds fit the bundle. (a)-(c) change s1.86 and need the user.
4. **Run matrix by information per hour.** Laptop first:

| order | run | laptop GPU | decides |
|---|---|---|---|
| 0 | `seedvar.py` | none | whether base variance is worth removing |
| 1 | base s100 + fine-tune s100 | 46 min | base-seed spread against 0.6 % fine-tune noise |
| 2 | bases s200, s300 + fine-tunes | 92 min | I1 pass rule |
| 3 | fine-tune folds 0-3 with snapshots | 80 min | dose per variable on unseen years (I5) |
| 4 | 16k base s100 + fine-tune | 71 min | base length vs base luck, first replicate (I2) |

   Grace then runs only the winner: 3 tasks, one full chain each. If the A100 were no faster than the laptop, that is about 2.3 GPU hours, or 340 SU at the planned 146 SU per hour, plus the smoke run. A100 speed for this code is not measured; the smoke run must supply it. If the laptop already holds the three chains, **g.04 is only a reproducibility run and can be skipped**, as the plan itself allows.

5. **Mistakes that would waste it.** K1-K6; two seeds; a larger batch, width, m or step count to "use" the A100; judging a base change with fine-tune seeds; reading the table over the network file system instead of `TEMPEST_LOAD_RAM=1`; accepting exit code 0 without checking that the output file exists.

## 5. Killed ideas
- **Larger batch with scaled lr.** [Smith et al.](https://ar5iv.labs.arxiv.org/html/1711.00489) (**read**): gradient noise scale is about lr x N / batch, so raising both keeps the same regime and saves only wall time. Batch 8192 was a weak PASS alone and FAILed in the stack.
- **One larger network.** Width 768 FAILed here. [Scaling laws for weather models](https://arxiv.org/html/2602.22962v2) (**read**) favour spending compute on data over parameters, and g.04 has no more data. [Abe et al.](https://ar5iv.labs.arxiv.org/html/2202.06985) (**read**, first 100k) found one larger image network can match an ensemble; our result does not show that.
- **More samples m.** m = 8 for the last steps gave 0.1 % for 25 % more GPU time. [AIFS-CRPS](https://arxiv.org/html/2412.15832v1) (**read**) trains with 4, and with 2 at high resolution.
- **Longer training, warm-up, EMA 0.9995, checkpoint or seed soups.** All closed in our ledger; no variant here differs enough to reopen them.
- **Pooling members across seeds.** FAILed here (+0.5-0.6 %). [Schulz et al.](https://arxiv.org/html/2204.02291v2) (**read**, first 100k) explain it: a linear pool widens spread, quantile averaging keeps shape. Mean-swap is the right kind of average.
- **Warm restarts.** StarSSE shows longer or hotter cycles from one checkpoint do not reach separate-checkpoint ensembles. Not tried here.
- **Optimiser swap, dropout.** I found no evidence that either addresses the limits in F1-F2, and I did not study optimiser papers in depth.

## 6. Open questions for another agent
1. Can three INT8 seeds pass the 75 MB and latency gates? This decides I3.
2. How much of the T year effect in F1 is already explained by the model's inputs? Repeat `ess.py` on held-out-year residuals.
3. gate_statistics reports that `lr4nf` lost T 12-18 km by about 0.9 % on two seeds and still passed; `scores.log` agrees. Should that be fixed before the Grace recipe is frozen?
