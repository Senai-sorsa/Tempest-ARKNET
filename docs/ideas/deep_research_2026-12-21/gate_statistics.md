# Gate statistics: how often the V3 decision rule is wrong, and a better one

Sources: `docs/results/evidence/ledger.jsonl` only (no bench rescored, no GPU, nothing fitted on DEV data). Scripts: `scripts_gate_statistics/` (`varcomp.py`, `simulate.py`, `replay.py`, `checks.py`, `replay_sens.py`; run from the repo root with `PYTHONPATH=.`, about 1 min each). Labels: measured / simulated / inferred.

## 1. Bottom line

1. A single "PASS or FAIL" run is less noisy than feared when arm and base share a seed, but the "no seed may be worse" veto makes more seeds *raise* the false-FAIL rate: 8 % (1 seed), 15 % (2), 22 % (3) on the lr4nf bases (simulated).
2. Most past training rejections survive a seed-aware replay. The likely-wrong ones are few: `kwu`, `z125`, and to a lesser degree `lr4nfz95`, `csht2`, `stkCnf` vs `stkC`.
3. The larger risk is on the PASS side: `lr4nf` vs `stkC` lost crps T 12-18 by 0.92 % and 0.97 % on two seeds and passed both times because the CI just touched zero. That loss is still in the recipe.
4. Proposal (user decides): judge the seed mean with seed noise in the error bar, drop the per-seed veto, run seeds in sequence, and check every new base against a fixed anchor.

## 2. Findings

**F1. The CI omits training-seed noise.** `scripts/global/earthgram_global.py:181` resamples stations; `scripts/global/v3_e_score.py` gates one trained pair on that CI. Sampling noise is already common across arms (`rebuild_bench.py`, `seed=i`), so common random numbers at scoring time are in place.

**F2. Same-seed pairing works.** Measured, median over 35 cells: sd of a same-seed arm-minus-base difference is 0.64 of the rms seed-swap difference (27 replicated families, 32 df; 11 seed-swap pairs, which share seeds and so are not independent). Caveat: families were mostly replicated because seed 100 passed, so they are a selected set.

| gated cells, median | seed sd of a paired difference | station bootstrap se |
|---|---|---|
| bases gx22le / stkC | 0.13 % | 0.23 % |
| bases lr4nf / lr4nf4k | 0.21 % | 0.28 % |
| unpaired seed swap | 0.24 % | 0.32 % |

Seed noise is larger on the lr4nf bases. The tw T cells are the noisiest (paired sd 0.25-0.44 %). Cells are correlated only moderately (mean absolute correlation 0.23 in the noise), so 24 gated cells act as many separate chances to fail.

**F3. Error rates of the current rule** (simulated, FAIL % / PASS %, 40,000 draws, cell correlation shrunk 40 % to identity, wide target list).

| true change, lr4nf bases | 1 seed | 2 seeds | 3 seeds | screen then confirm | proposed, up to 3 |
|---|---|---|---|---|---|
| none | 8 / 13 | 15 / 3 | 22 / 1 | 9 / 2 | 2 / 3 |
| one crps cell -0.3 % | 7 / 31 | 14 / 27 | 20 / 25 | 10 / 10 | 2 / 22 |
| one crps cell -0.5 % | 7 / 61 | 14 / 69 | 20 / 71 | 11 / 37 | 2 / 73 |
| one crps cell -1 % | 7 / 93 | 14 / 86 | 20 / 80 | 14 / 86 | 2 / 97 |
| all 12 crps -0.3 % | 5 / 94 | 10 / 90 | 15 / 85 | 10 / 88 | 1 / 98 |
| one tail cell +1 % | 53 / 7 | 82 / 1 | 92 / 0 | 57 / 1 | 78 / 1 |
| all crps -0.5 %, one tail +0.5 % | 14 / 86 | 26 / 74 | 36 / 64 | 25 / 75 | 8 / 79 |

- On the older bases the null gives 1.9 / 2.3 (1 seed) to 5.7 / 0.0 (3 seeds). For an unpaired comparison it is 37 / 24 with 1 seed: never gate arms against a base of another seed.
- Check against reality: the 11 real seed swaps gave 4 FAIL, 3 PASS, 4 TIE; the simulation says 37 / 24 / 39 %. This is a consistency check, not a validation, because the same pairs set that noise level.
- Without the per-seed veto, the null FAIL rate on the lr4nf bases drops to 1.0 % (2 seeds) and 0.2 % (3 seeds).
- A lone 0.3 % gain in one cell is not reliably detectable at 1-3 seeds under any rule tried. Broad small gains are.

**F4. A real loss got through.** `gxs_lr4nf` vs `gxs_stkC`, crps T 12-18: s100 +0.92 [-0.09, 2.04], s200 +0.97 [-0.02, 2.19] (measured). Against `gx22le_s100` the same arm is +1.05 [0.20, 1.93], a FAIL. `gx24b` repeats it (+0.97, +0.93). The seeds agree to 0.05, so seed luck is unlikely; what stays uncertain is whether it holds on other stations. The gate compares with the latest base only, so small losses can add up unseen (x2 +0.26 / +0.43, then lr4nf).

**F5. PASS has no minimum size.** `dsm10`, `dzs`, `mf8`, `rhc` passed twice on gains whose best target is 0.04-0.11 % (measured). They may be real, but they are too small to matter alone.

## 3. Ideas, ranked

### I1. Seed-aware sequential gate with an anchor check
For seeds 1..n with paired changes d_s in cell c:

```
m = mean(d_s);  sd = sqrt(S_c^2 / n + (se_boot / 2)^2);  z = m / sd
FAIL  if any gated cell has m > 0.5 and z > 2.6
HOLD  if any gated cell has m > 0.5 and z > 1.64          -> run the next seed (max 3)
PASS  if neither, and (any target z < -2.6, or the mean of the 12 crps cells z < -1.96)
else  run the next seed; TIE after the third
```

S_c is the seed sd table from `varcomp.py`. Add: every new base is also gated against one fixed anchor (for example gx22le).
- Files: `scripts/global/v3_e_score.py`, about 40 lines behind a new environment switch; default unchanged.
- Evidence: F2-F4. Literature: see §6.
- Weak points: the factor 1/2 on the station term is my assumption, and it matters. With the full bootstrap se the rule has almost no power on the lr4nf bases (17 % for a 0.5 % one-cell gain) and `lr4nf` passes again; with a quarter, null errors are 7 / 7 %. The simulated maximum over 24 cells has a 5 % point of 2.85, so 2.6 is a little loose.
- Kill test (minutes, CPU): compute per-station paired differences for two seeds of one lever from existing benches; the between-seed covariance of the station means gives the true station share and replaces the 1/2.
- Cost: no extra GPU. On the lr4nf bases it averages 2.9 seeds for a null change and 1.3 for a broad gain. A null change therefore costs more than today's 1-seed screen; cap at 2 seeds if GPU time is short.
- Most at risk: tail cells. A true +1 % tail loss is caught 78 % of the time, against 92 % for the current rule at 3 seeds.
- Before Grace. Confidence: high that the veto should go, medium on the constants.

### I2. Factorial screens instead of one lever at a time
Run 7 on/off levers in 8 arms (2^(7-4) design, all at seed 100). Each main effect is a mean of 4 runs minus a mean of 4, so its variance is S^2/4 against S^2 for one arm vs one base: half the noise sd for the same 8 trainings (derived, assumes equal noise in all arms).
- Limit: main effects are mixed with two-lever interactions. Use it for levers expected to act separately, never for learning rate x noise x anchor. Confirm the best combination against the base on seed 200.
- Files: configs only, plus about 30 lines to fit the effects. Cost: 8 runs at about 22 min each including scoring (chain.log, `kwu_s300`, `cj5_s100`, `kb16_s200`), about 3 h.
- Kill test: 3 levers with known 2-seed effects in a 2^3 design; stop if the effects do not reproduce. Confidence: medium. Target: all crps cells.

### I3. Pooled, shrunk effect table
Report for each lever the seed-mean effect shrunk by tau^2 / (tau^2 + S^2/n), with tau per cell estimated from the ledger. Then stack levers by expected total gain rather than by verdict.
- Files: a table in the ledger report builder, about 40 lines, CPU only. `replay_sens.py` already computes it.
- Limit: the normal prior shrinks true outliers too much (see the fat-tail paper in §6), and tau depends on which rows are used (crps T 12-18: 0.31 from replicated families, 0.66 from all rows).
- Kill test: predict seed 200 from seed 100 with and without shrinkage on the replicated families. Confidence: medium.

## 4. Past verdicts most likely to be wrong

P = probability that some single gated cell is truly more than 0.5 % worse, from the shrunk estimates (range: two choices of tau). Low P means the FAIL is doubtful. It is not corrected for taking the largest of 24 cells.

| arm vs base | seeds, verdicts | P | note |
|---|---|---|---|
| lr4nf4kwu vs lr4nf4k | P / P / F | 0.09-0.22 | gain is small: vario v -0.18 %, mean crps 0.00 |
| lr4nfz125 vs lr4nf | P / F / P | 0.21-0.44 | vario v -0.62 %; crps T 12-18 +0.10 / +0.55 / +0.26. **Best candidate to reopen** |
| lr4nfz95 vs lr4nf | F | 0.26-0.28 | FAIL on u 5-12 (+0.58 raw); little upside |
| csht2 vs stkC | F | 0.43-0.53 | tw spd>q90 5-12 +0.54; little upside |
| stkCnf vs stkC | F / T | 0.62-0.66 | warm T tail 12-18: mean +0.71; needs a third seed |

- **crps T 12-18 rejections:** `lr4`, `x2lr2`, `lr4f6`, `x4` look right (+1 to +2 %, P about 1.0). `stkA` vs `x2` (+0.56, P 0.43-0.63) and `lr6nf` (+0.75, P 0.58-0.84) are open, single-seed.
- **Warm T tail rejections:** `dT20` (two seeds, P 0.93), `dp85` (0.89-0.93) and `lr05` (0.96-0.98) look right. `ema` vs `gx22le` rests on one cell (T>q90 0-1 +1.46, CI [0.10, 3.24]) on one seed, while seven target or tail cells were better. My replay turns it into TIE, partly because it uses a symmetric CI. Worth a second seed.
- **Large-batch `kb16`:** rejection is real, but as a trade: u 12-18 -1.0 %, against T 0-1 +0.8 %.
- **PASSes to recheck:** `lr4nf` and `gx24b` vs `stkC` (crps T 12-18 +0.95), `x2` vs `gx22le` (tw T>q90 12-18 +1.02 on both seeds).

The replay rebuilds each CI as symmetric (estimate +- 1.96 se), so verdicts with a CI edge near zero can differ from the ledger.

Replay totals (91 same-seed lever/base families): 36 of 41 with a FAIL stay FAIL, 2 become PASS, 3 need more seeds; of 18 all-PASS, 3 stay PASS, 4 become FAIL, 11 lose the PASS. Several of those 11 are near-null tweaks whose own seed noise is below the pooled S, so the new rule is too strict for them.

## 5. Killed ideas

- *Common noise across arms at scoring:* already done (F1).
- *More nets per arm as a screen:* each arm is already 4 nets; 8 nets costs as much as a second seed and gives no estimate of seed noise.
- *Averaging scores over late checkpoints of one run:* they share one seed and EMA 0.999 is on, so it should cut little seed noise (inferred, not tested).
- *Benjamini-Hochberg over cells for FAIL:* it controls the share of false flags, but one flagged cell rejects the arm, so the family-wise rate is what matters.
- *Unpaired tests across seeds:* F3.

## 6. Literature

Read = relevant sections read in the PDF text.
- [Bouthillier et al. 2021](https://arxiv.org/pdf/2103.03098), **read (sections 4-5)**, five deep-learning tasks: single-run comparison has about 10 % false positives and 75 % false negatives; a test on P(A>B) with threshold 0.75 about 5 % and 30 %; 29 trainings for 5 % false negatives. They recommend pairing.
- [Sharma 2025](https://arxiv.org/pdf/2512.24145), **read (section 3)**, an economic simulator, 22 seeds: pairing cuts variance by 2 rho s1 s0 / n; seed correlations 0.68-0.99. Supports F2, in another domain.
- [Du 2025](https://arxiv.org/pdf/2511.19794), **read in part**, small image and text models: with 3 seeds a sign-flip test is too coarse to claim gains of 1-2 points.
- [Geer 2016, ECMWF memo 766](https://www.ecmwf.int/sites/default/files/elibrary/2015/15287-significance-changes-medium-range-forecast-scores.pdf), **read in part**: a typical 0.5 % forecast gain needs about 424 forecasts; error bars need about 25 % inflation for time correlation; three experiments against one control give about a 1 in 2 chance of a false result; advises a Sidak correction.
- [Azevedo et al. 2019](https://eduardomazevedo.github.io/papers/azevedo-et-al-ab-pnp.pdf), **read in part**: with fat-tailed effects, shrink small t-values hard and large ones little.
- Hering and Genton 2011 (spatial Diebold-Mariano), Wilks 2016 (false discovery rate), irace (racing with blocking): **search summaries only**. Not used for any number here.

## 7. Open questions

1. What share of the bootstrap se is real station-to-station effect? This sets the 1/2 in I1 (kill test above).
2. The bootstrap resamples stations, not dates. Is the CI too narrow because cases on nearby dates are correlated? Geer suggests checking.
3. Which later steps (z125, lapse map, post stack) won back the crps T 12-18 loss from lr4nf, measured against gx22le?
4. Post-processing verdicts (124 gated pairs) were not replayed: they reuse the same nets, so their noise differs.
