# What worked, what failed, and what the history says to do next

Sources: `docs/results/ALL_EXPERIMENTS.md`, `docs/results/REBUILD_LOCAL_EXPERIMENTS.md` ("R:line"), `docs/plans/V3_SPRINT_PLAN.md` ("S:line"), `docs/results/evidence/ledger.jsonl` (1018 pairs), `docs/results/LEDGER_REPORT.md`, the code, existing benches.
Scripts: `scripts_forensics_what_worked/`. No training, no gate run. DEV = 2022-23, diagnostic only.
Labels: **M** measured, **I** inferred, **G** guess. No literature was read, so none is cited.
Percentages are relative score changes; negative is better.

## 1. Bottom line

1. Four changes made nearly all of the gain, all between 12-01 and 12-07: realistic target noise plus enough training, vortex and annular-mode inputs, balloon fine-tuning, and a low-level T noise zone. Each changed **what the model learns from**. None was a loss weight or a layer.
2. Across 158 ledger pairs with at most two changed settings, the median effect on mean CRPS is +0.01 % and **none is better than -0.5 %** (M). That kind of screen is exhausted.
3. Every current seed starts from **one** ERA5 base checkpoint, so seed averaging cannot remove base error. Averaging winds over the existing 8k and 16k bases gives u CRPS -0.4 to -0.6 % in every band and v about -0.35 % at 1-12 km, with T untouched if only winds are mixed (M, DEV diagnostic, not gated).
4. Many later levers repair damage from one step: above 11 km the fine-tune target is a base draw that knows nothing about the balloon below it. A conditional (kriged) draw fixes this in the target (M on the target; score effect G).
5. The fine-tune gain does **not** transfer to unseen stations (R:6119). None of the V3 levers has been checked that way.

## 2. Findings

### 2.1 Dated curve (CRPS, % vs `t1_base`; `curve.py`, `run_curve.py`)

Bands in each group: 0-1 / 1-5 / 5-12 / 12-18 km. One seed per row unless noted.

| Date | Model | u | v | T |
|---|---|---|---|---|
| 12-01 | departure bank, `t6a_p07` | +.18 +.07 -.09 -.03 | -.80 -.59 -.33 -.55 | +.71 +.27 +.85 -1.54 |
| 12-02 | + fair CRPS, 8k steps, `t19_comb_8k` | -.69 -.24 +.19 +.04 | -1.11 -.77 -.54 -.97 | -.99 -.98 -.49 -2.68 |
| 12-03 | + vortex, `t34_vortex` | -.14 +.06 +.13 -2.14 | -.90 -1.14 -.44 -1.21 | -.87 -1.22 -1.90 -9.13 |
| 12-03 | + daily AO/AAO, `t43_am_daily` | -.80 -.78 -.59 -3.29 | -1.25 -1.14 -.77 -1.38 | -1.28 -1.48 -2.46 -10.23 |
| 12-03 | + balloon fine-tune, `t59a_balloon_ft` | -3.90 -1.14 -1.18 -4.59 | -2.20 -.84 -.68 -1.42 | -1.97 +.27 +1.88 -8.63 |
| 12-05 | + T bank kept, RH, `t59p_uvrh` | -4.06 -.92 -.89 -4.08 | -2.42 -1.06 -.85 -1.38 | -3.52 -2.67 -2.43 -9.69 |
| 12-06 | + terrain, new base, `i5e_ft` | -4.17 -.68 -.74 -3.76 | -2.99 -1.20 -.83 -1.01 | -3.66 -2.95 -3.24 -10.18 |
| 12-07 | + T low bank zone, `ra78h_tz1k` | -4.08 -.62 -.75 -3.54 | -3.01 -1.17 -.87 -1.10 | -4.60 -2.66 -3.07 -10.16 |
| 12-10 | + cross_corr, `gx22k_s100` | -4.59 -1.30 -1.05 -3.68 | -3.12 -1.16 -.86 -1.01 | -4.55 -2.91 -3.52 -10.52 |
| 12-12 | `gx22le_s100` | -4.61 -1.33 -1.00 -3.64 | -3.13 -1.15 -.88 -1.02 | -4.48 -2.88 -3.48 -10.46 |

After that, change in the mean of the 12 CRPS cells: `gx22le` to `lr4nf` -0.31, to 4000 steps about 0 (-0.07 / +0.03 / 0.00), 3-seed mean-swap -0.13 / -0.03 / -0.15, lapse map -0.01, SimSchaake 0.00 (it targets structure).

**Yes, CRPS has flattened (M).** The mean of 12 cells moved several points from 12-01 to 12-04, about 0.2 pt from 12-06 to 12-12, and 0.4-0.5 pt from 12-12 to 12-21.
- Flat since 12-02/03: v 1-5, v 5-12, v 12-18, T 12-18.
- The hardest cells agree: v 5-12 was better in 2 of 405 pairs, v 1-5 in 7 of 405 (LEDGER_REPORT).
- Still moving: tails and structure. Speed tail 0-1 km is about -14 % vs `t43`; u shear went from -3.0 to -4.7 %.

### 2.2 Largest real gains and why they worked

| # | Change | Size | Class | Mechanism |
|---|---|---|---|---|
| 1 | Global multi-model ensemble inputs (Mode F) | 7-19 % vs bias-corrected HRES | information | flow-dependent forecast error |
| 2 | Departure bank (T6a, R:147-175) | vario -9 / -17 / -4 %, jet -8 %, minT -7 %; 5-95 miss .18-.22 to .15-.17 | target noise | ERA5 is smoother than a balloon; whole real departure profiles add true vertical structure |
| 3 | Vortex inputs (T34, R:1061) | T 12-18 -9.1 %, u 12-18 -2 %; Antarctic SON bias +4.4 to +0.9 K | information | the state of the vortex was invisible |
| 4 | Balloon fine-tune (T59, R:2137-2443) | u 0-1 -3 %, u shear, speed tail | target definition | trains on the truth being scored; mostly **station-specific** (2.4) |
| 5 | Half-dose bank near ground (T46, R:1571-1700) | speed tail 0-1 -10 %, false alarms .188 to .142 | target noise | the bank double-counted variance near the ground |
| 6 | Height-difference outputs | large in structure | structure | correct vertical covariance by construction |
| 7 | Terrain slopes at 8 and 25 km (I5d/e) | u/v -6.4 / -3.4 % on the roughest quarter | information | local flow blocking |
| 8 | 8000 base steps + fair CRPS (T19/T20, R:441-490) | about 1 % on T, coverage .18 to .13 | optimisation | the bank's "T cost" was under-training |
| 9 | Daily AO/AAO (T43) | u 12-18 -1.2, speed tail 12-18 -2.1 % | information | monthly means hid events |
| 10 | T low bank zone (RA78h) | T 0-1 about -0.9 % | target noise | inversions missing from the bank's coarse zone |
| 11 | cross_corr on unspliced data (GX22c-h) | vario u/v about -1 % | loss, repairing the target | 2.5 |
| 12 | lr 4e-4 without T fade | mean -0.31 % | optimisation | but T 12-18 worsened about 0.9 % vs stkC (gate_statistics.md) |
| 13 | SimSchaake 10-18 km | vario u/v -0.5 to -0.9 % | post-step | partly own-station templates (bugs_post_scoring.md P1) |

**Student-t noise.** The first FAILs came from a clipping bug (L3-26/30). The kept version was one Mode F result; there it was worse on CRPS but better on the 99 % envelope. On the current recipe nu 3, 4 and 8 all TIE (R:13298-13299). There is **no on/off test on the current recipe**, so its present value is unknown. The better model for a "next Student-t" is the departure bank: it put real, structured noise in the target.

### 2.3 Largest expensive failures

- **Bigger or different networks**: rectified flow, tokens, SH/SIREN, depth, width 768 (+0.11 %). Architecture: 0 PASS, 2 TIE, 4 FAIL in the ledger. The model is limited by information, not capacity (R:8042).
- **Tail losses and hard-example mining** (T45, T45b, OHEM +0.29 %): the bulk loss outweighs the tail gain.
- **QMC noise** (+0.5 to +0.7 %), low-rank noise (+1.09 %), 6000 steps at lr 4e-4 (+0.41 %).
- **Mode F side lines** limited by data length, not method.
- **Supercomputer spending before the noise target was right**; the final test missed 2 targets by a hair.

### 2.4 Patterns not written down before

**P1. Size follows the class of change (M, `rank_levers.py`).** 144 of 158 small-diff pairs moved mean CRPS by less than 0.3 %. Best: monthly to daily vortex input -0.45; learning rate -0.23 to -0.31; twice the steps -0.18 to -0.22.
- Over 1 %: new information or a new target. 0.2-0.5 %: optimisation and averaging. Under 0.2 %: loss weights, layers, noise shape.
- Exception: structure cells, where a loss term can move vario about 1 %.

**P2. All V3 seeds share one base draw (M, `base_noise.py`).** All use `init = i5e_base.pt` (seed 0). Near-identical ERA5 bases differ at u 12-18 from -.73 to +.51 % vs `t43`, and T 12-18 from -.23 to +.92. Fine-tunes copy their base aloft within 0.2 pt.
- Seed confidence intervals leave out this variance, so it looks like a fixed property of the recipe.
- The apparent "loss" of the u 12-18 gain between 12-03 and 12-06 is this scatter, not a lost lever. (I first read it the other way; corrected.)

**P3. Any seam between two sources inside one profile breaks structure (M, five times).** T59c/e vario v +13 %; SB11c +11.7 / +13.1 %; I5m +4.7 to +12.2; the 11 km anchor +0.5 to +1.0; GX22 v1/b, whose loss learned the spliced target. Taking increments or conditional draws is the way round it.

**P4. Repairs stack on one cause.** Anchor broke vario; taper partly fixed it; cross_corr fixed more; SimSchaake fixes the rest afterwards. The cause is the unconditional target (idea 2).

**P5. Under-training looks like a trade-off.** The bank's T cost vanished at 8k steps. Verdicts from 4k-step bases should not be trusted for T.

**P6. Station memory looks like skill (M, RA38, R:6119).** With DEV stations left out, vs `t43`: u 0-1 -0.4, v 0-1 **+1.0**, T 0-1 -0.2, T 1-5 **+0.8** %. Seen stations: -3.3, -1.8, -2.4, -1.4. lr 4e-4, 4000 steps and the post-steps were all picked on seen stations, which can reward memorising.

**P7. Slow losses pass loose gates.** Vario lost 0.5-1 % over several "PASS" steps because the limit was 2 pt and the reference moved. The T 12-18 loss from lr 4e-4 is the same thing again. Score each new base against one fixed anchor model.

**P8. Interactions that matter.** Fine-tune needs the T bank kept (without it T spread collapses, miss .174). Bank needs 8k steps. cross_corr needs unspliced data. lr 4e-4 needs a full T anchor. minT and speed tail 5-12 trade off (r -0.46).

### 2.5 The anchor target (M, `cond_anchor.py`, 689 complete DEV profiles)

| Target above 11 km | corr 5-11 vs 12-18 (u, v, T) | RMSE to balloon 12-18 (u, v m/s; T K) |
|---|---|---|
| balloon | .70 .72 -.52 | 0 |
| raw base draw | .03 -.02 -.01 | 13.0 12.8 4.52 |
| shipped taper | .35 .35 +.15 | 10.5 9.9 4.40 |
| **kriged** | .67 .74 -.07 | **9.1 8.3 4.08** |

The fine-tune is taught half the true wind coupling, and the wrong sign for T. cross_corr on u and v pulls the *members* back to about .70 / .75, but T pairs are not covered (R: GX22c).

## 3. Ideas, ranked

### Idea 1. Average the wind mean over two ERA5 bases, and give Grace seeds independent bases
- **Change now:** for u and v, use the ensemble mean over 3 seeds x 2 bases; keep T on the three 8k seeds; keep one seed's deviations. Add a per-variable name list to `meanswap` in `scripts/global/v3_pool_recal.py` (about 10 lines). No training.
- **Grace:** train one base per seed (config only). Three bases also make the seed spread honest.
- **Mechanism:** averaging removes only errors that differ between runs. The rms difference between ensemble means at 12-18 km is .9 / .7 / .35 within one base and 1.4 / 1.1 / .53 across bases (`base_mean.py`).
- **Evidence (M, `base_mix_crps.py`, fair CRPS vs the 3-seed mean-swap, station intervals, deviations from s100; s200 and s300 agree within .06):**

| Mean over | u | v | T if also mixed |
|---|---|---|---|
| all six | -.39 [-.66,-.10], -.41 [-.75,-.08], -.47 [-.80,-.15], -.57 [-.87,-.26] | -.04, -.36 [-.64,-.09], -.35 [-.62,-.05], -.08 | +.25, +.04, +.05, -.13 (all intervals span 0) |
| s100, s200, 16k s300 (still 3 models) | -.23, -.47, -.45, -.45 (all below 0) | -.06, -.28, -.30, -.15 | +.15, +.02, +.01, -.17 |
| three 16k seeds | -.48, -.42, -.54, -.65 | +.17, -.44, -.41, +.18 | **+1.00**, +.54, +.55, +.19 |

- Speed tail (`base_mix_tail.py`), all six: -.07 to -.14, -.32 to -.35, -.36, -.31. **Caution:** my threshold is a pooled DEV q90, not the gate's. The gate saw +0.6 to +1.2 % at 0-1 km for pure 16k (S:338); my version does not reproduce that loss, so the gate must decide.
- **Not separated:** the two bases differ in step count as well as draw. The mix nearly matches pure 16k on u, so much of the u gain may be the longer base. That supports the mix; it does not prove independent 8k bases give the same.
- **Expected:** u -0.4 to -0.6 %, v 1-12 -0.35 %. Confidence medium-high for the direction. The arms were looked at on DEV, so expect some shrinkage.
- **Killing test:** gate of the wind-only mix vs `lr4nf4k_msw3a/b/c` with `E_WORSE_ALL=1`. Minutes, CPU. Also check u-T and wind-shear cells, since u/v and T means then come from different model sets.
- **Cost:** three more models at runtime, or none with the 3-model mix. **Most at risk:** speed tail 0-1. **When:** before Grace.
- **Closest closed:** s1.101f swapped all three seeds to 16k and failed on T 0-1 and the speed tail; s1.101g (parked, S:339) splits by height with a seam. This splits by **variable**, with no seam. msw5 added seeds on the *same* base and gained only 0.1 %, as P2 predicts.

### Idea 2. Kriged anchor: make the target above 11 km fit the balloon below it
- **Change:** `tempest/generator/train.py`, near l.1396-1401 and `anchor_splice`. With base draw `a`, balloon `d`, and a fixed matrix G computed once from base-member anomalies on rows up to 2021:
  `up = a_up + (d_low - a_low) @ G.T`, `G = C_up,low (C_low,low + ridge)^-1`. Predictors: every other level 1-11 km plus the level under the seam. The shipped taper is the special case of one scalar weight. New opt-in key, about 25 lines and one test; default unchanged.
- **Mechanism:** standard conditional simulation. If base errors are near Gaussian, the result is a proper draw given the lower profile. One global G does as well as case-wise ones.
- **Evidence:** 2.5. Spread kept (1.00 / .98 / 1.01), seam step close to observed (1.05 / 1.24 / .94).
- **Limits (M):** T coupling stays short of the balloon because the base is short; G for T could come from balloon rows up to 2021. u bias at 12-18 km is +.05 sd (taper +.01), which could reopen part of the QBO-easterly tail loss.
- **Link:** theory_year_uncertainty.md finds the fine-tune under-spreads T at 12-18 km. This changes the same target but keeps its spread, so it will probably not fix that alone (G).
- **Expected (G):** vario u/v -0.3 to -0.8 %, better T coupling, CRPS flat. Confidence medium. cross_corr has already taken part of the gain in the members.
- **Killing test:** one local fine-tune (about 20 min) and bench (about 12 min) vs `gxs_lr4nf4k_s100`. Stop if vario u and v do not both improve.
- **Most at risk:** speed tail 12-18. **When:** before Grace if two seeds agree.
- **Closest closed:** SB11 fraction, taper, fade and mix; SimSchaake. Those blend or reorder; none conditions the draw.

### Idea 3. A leave-stations-out twin as a standing second score
- **Change:** train the current recipe once without the DEV stations and score it beside the normal one. Fold file exists: `data/kit/v3/folds/knndm_s1_36_offnet.npz`; the row exclusion list is missing (S:204, S:300). About 30 lines.
- **Mechanism:** P6. It does not improve a score; it shows whether lr 4e-4 and 4000 steps learn weather or stations.
- **Killing test:** twins of `gx22le` and `lr4nf4k`. If their order is the same off-network, the current choices stand and the twin is needed only for the final claim.
- **Cost:** two local fine-tunes and benches. **When:** before Grace, because it can change the frozen lr and steps.

### Idea 4 (lower). Seam-free fine-tune
Two versions were written down and never run: a per-height loss weight (T59g, R:2370), and mixed ERA5 and balloon batches with a source flag (R:2357). Both avoid P3. Only worth it if idea 2 fails. Confidence low.

## 4. Killed or corrected

- **Resampling anchor** (choose the best of 32 base draws): spread falls to .76-.84 and the seam jumps to 4x observed (M).
- **"The u 12-18 gain was lost by the base change"**: base scatter (P2).
- **More seeds on the same base**: msw5 only -0.1 %.
- **Replace 8k by 16k everywhere**: T 0-1 +1.0 % [+.17, +1.83] in my rebuild too, agreeing with s1.101f.

**Directions to go:** target construction, information the model cannot see, independent bases, off-network scoring.
**Directions to stop:** single loss-weight screens, wider or deeper nets, noise nu, tail losses, OHEM, QMC, location-bias heads (RA44 is worse off-network), more seeds per base.

### Owed or wrongly closed tests, ranked

| # | Test | Why the verdict does not hold today | Cost |
|---|---|---|---|
| 1 | 16k base, winds only | s1.101f failed on T 0-1 and speed tail 0-1; the wind gain was real on every seed | minutes |
| 2 | V3 levers off-network | never run; RA38 says the fine-tune gain vanished there | 2 trainings |
| 3 | QBO-phase inputs in the base with the 11 km anchor | `qbo1_base` had the best QBO-easterly tail (-1.8 %); fine-tune erased it (+7.7) before the right anchor existed; `qbo1c` stopped early (R:4984) | base + fine-tune |
| 4 | T pairs in cross_corr, with the kriged anchor | T coupling -.17 vs -.42 observed; earlier targets carried the wrong sign | 1 fine-tune |
| 5 | Student-t off, and all 32 dims | no on/off test on this recipe; first FAILs were a clipping bug | 2 fine-tunes |
| 6 | Deep supervision, cross_vario | GX17 closed on the spliced target | 1 each |
| 7 | `seed-pool-recal` | closed as confounded; shrink fitted by a different band rule than the score | minutes |
| 8 | `low-weight`, `wind-vec` alone | tested together only (S:288) | 1 each, low value by P1 |
| 9 | stkC levers (step weight 1.0, T departure 1.4, batch 8192) one by one on lr4nf4k | only tested as a bundle | 3, low value |

es_beta, twes, obs_op and tokens were tried only on old bases or never set in V3. P1 says low priority.

## 5. Open questions

1. How much of idea 1 is an independent draw and how much is 16k steps? One 8k base with seed 1 answers it, and gives the first true recipe-level seed variance.
2. Does idea 1 still help after SimSchaake and the stratospheric base blend of theory_year_uncertainty.md? Both act on 12-18 km, so gains may overlap.
3. The B1 suspicion (`t2m` handling in `tempest/profiles/to_heights.py` smearing inversions) is unverified and touches T 0-1.
4. `ALL_EXPERIMENTS.md`, Period E table, holds absolute Earth-GRAM scores in a public repo. This breaks the ratio-only rule; the owner should decide.

**Not checked:** archived plans (`archive/docs/plans/`) were not read; no gate run on any idea; the kriged target was tested only on complete profiles; items marked G are guesses.
