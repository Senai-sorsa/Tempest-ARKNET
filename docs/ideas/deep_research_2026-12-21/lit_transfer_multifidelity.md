# Transfer from ERA5 to balloons, and the 11 km splice

Status: wrapped up early. The measurements are complete. The literature part is NOT: no paper was read in full (section 5).
Scripts and logs: `scripts_lit_transfer_multifidelity/` (`base_vs_ft`, `splice_spread`, `spread_audit`, `spread_arms`). All CPU, no training, no gate.

## 1. Bottom line
1. T 12-18 km is under-dispersed because the anchored fine-tune makes it so. The base is not (err/spread 1.03 base, 1.12 fine-tuned), and T 17 km is as bad on the training years 2019-21 (1.22) as on DEV (1.21). It is not a year-shift effect.
2. The fine-tune makes crps T 12-18 km 1.2 % worse than its own base on all three seeds (CI above 0). Below 12 km it helps T and u.
3. The taper formula loses variance at 13-15 km and removes the link between levels above 15.5 km and the level under the seam. A regression coefficient in place of the taper weight fixes both.
4. A second loss remains above 15.5 km, where the target is a pure base draw: the fine-tuned T spread is about 12 % below its own target. None of the loss terms I tested asks for that. Cause not found.
5. Before Grace: conditional splice, a spread check against the base, and a bench of base T aloft.

## 2. Findings

### 2.1 What the fine-tune gives per cell (measured, DEV 2022-23, n = 1056, 100 members, seeds 100/200/300 vs `i5e_base`)
| cell | crps change, % | err/spread base -> ft | spread base -> ft |
|---|---|---|---|
| u 0-1 | -4.5 / -4.8 / -4.7 | 1.04 -> 1.00 | |
| u 1-5 | -2.1 / -1.9 / -1.8 | .97 -> 1.00 | 6.99 -> 6.77 |
| u 5-12 | -1.0 / -1.1 / -1.1 (CI touches 0) | 1.01 -> 1.03 | 11.6 -> 11.2 |
| u 12-18 | -0.3 / -0.4 / -0.2 (ns) | .99 -> 1.06 | 9.31 -> 8.56 |
| v 0-1 | -2.6 | | |
| v 1-5 | about 0 | | |
| v 5-12 | +0.4 / +0.7 / +0.5 (ns) | | |
| v 12-18 | +0.3 / +0.1 / +0.4 (ns) | .98 -> 1.07 | 9.25 -> 8.41 |
| T 0-1 | -4.9 / -5.2 / -5.2 | | |
| T 1-5 | -2.4 | | |
| T 5-12 | -1.8 / -1.2 / -1.4 | | |
| **T 12-18** | **+1.2 / +1.2 / +1.2, CI [+0.4,+2.0] [+0.5,+1.7] [+0.4,+1.9]** | **1.03 -> 1.12** | **3.39 -> 3.13 K** |

- Forgetting costs 1.2 % on T 12-18; v above 5 km gains nothing.
- By zone, T 12-18 err/spread, ft (base): north polar 1.28 (1.03), southern mid 1.17 (1.04). The tropics are over-dispersed (.72-.98).
- The slow part of the error (zone x season x year mean) is about 1 % of the T 12-18 MSE.

### 2.2 The targets above 11 km are never balloon T (read in code and table metadata)
- The table's `correction` field caps the balloon T departure at 1 km, fading out by 3 km. Above that, T targets are ERA5 plus a random-day departure. u, v and RH are balloon to full height.
- `anchor_splice` (`tempest/generator/train.py`, about l.387) then replaces u, v, T from 11 km up with one base draw.
- The earlier "open the T anchor" tests (fade, mix, SB4) therefore opened it to ERA5 + random departure, not to balloon T. BR1a had full-height balloon T but kept the anchor. In the records I searched, balloon T above the seam was never a target.
- u and v targets are already balloon, yet still get a random departure x0.7 on 70 % of rows (config). Whether that double-counts representativeness spread: guess, untested.

### 2.3 The taper loses variance and the cross-seam link (measured, 1,500 and 4,000 rows <= 2021)
Splice: lev(z) = la(z) + w(z)(ld_seam - la_seam), w falling linearly to 0 at 15.5 km. la is independent of ld given the inputs, so
Var = sz^2 + 2 w ss (w ss - rho sz), which is below sz^2 whenever w ss < rho sz.

| | base sd | spliced target rms about base mean [formula] | w | regression beta |
|---|---|---|---|---|
| u 13 km | 10.01 | 9.20 [9.63] | .56 | .60 |
| u 14 km | 9.56 | 9.11 [8.70] | .33 | .48 |
| v 14 km | 8.96 | 7.80 [7.71] | .33 | .51 |
| v 13 km | 10.25 | 9.18 [9.49] | .56 | .62 |

- In the larger sample the 14 km target residual is 8.5 (u) and 7.7 (v) against base spreads of 9.6 and 9.0, and the fine-tuned spread follows it (8.35 and 7.60).
- Correlation with the level under the seam at 16-18 km: base .32-.56 (u, v) and .15-.19 (T); spliced target 0.00. With beta it returns (u .32-.47, v .46-.55, T .15-.18).
- At 14 km beta gives rms 9.94 (u) and 8.94 (v), i.e. base-like. Beta was fitted on the same rows, pooled over zones.
- For T the taper is nearly variance-neutral (14 km: 3.19 against base 3.20). It does NOT explain the T loss.

### 2.4 T loses spread even where the target is a pure base draw (measured; cause open)
| height | base spread | target residual (fair) | ft spread, seed 100 / 200 | ft on the 16k-step base |
|---|---|---|---|---|
| T 14 | 3.22 | 3.30 | 2.90 / 2.90 | 2.94 |
| T 16 | 3.29 | 3.39 | 2.95 / 2.93 | 3.22 |
| T 17 | 3.26 | 3.43 | 2.85 / 2.86 | 3.17 |
| T 18 | 3.45 | 3.46 | 3.06 / 3.09 | 3.27 |

- u 16-18 km loses about 4-6 % the same way.
- Ruled out: a normalisation mismatch (`load_teacher` raises on one) and member averaging (the loss is within each member). A sd-only tail effect is unlikely: mean absolute member differences shrink about as much.
- Widening ft T anomalies above 14 km by 10 % lowers the audited loss by 5.5e-4 (level .886). Level CRPS, energy, step, spectral, cold-point and spread-skill terms each prefer wider. Not audited: shear-tail, cross-corr, the jet half of the derived term.
- So the fine-tune stops away from the optimum of the audited terms, and that costs only about 0.06 % of the loss, so the pull back is weak. Optimiser noise or drift through shared weights would fit; that is a guess.
- The same recipe on the 16k-step base keeps most of the spread (DEV T 12-18 err/spread 1.04, crps +0.5 % ns vs `i5e_base`). Why is unknown. That arm still failed its gate on T cells at single seeds.

### 2.5 Verdict on the splice
It protects against known harm (no anchor: QBO-E strong tail +10.8 %, polar cold tail +5.2 %), so do not just remove it. It does cap T 12-18: the best possible outcome there is the base, and in practice it ends 1.2 % below the base.

## 3. Ideas, ranked

### A. Conditional splice (before Grace)
- **Change:** in `anchor_splice`, replace w(z) by beta(z) = Cov(la(z), la_seam) / Var(la_seam), per variable, from base draws on <= 2021 rows about their conditional mean. About 15 lines plus an off-by-default switch; try per zone later.
- **Mechanism:** Gaussian conditioning. If the data and base agree at the seam, it keeps the base variance and cross-seam covariance; if they differ, the shift is the regression one.
- **Evidence:** 2.3 (measured on targets, not on a trained model). Conditioning by kriging is the likely literature parallel; not read.
- **Expected:** u, v 12-18 spread and vario u, v improve; crps u, v 12-18 perhaps 0.2-0.5 % (guess). Little for T.
- **Cheapest kill:** beta from odd years, checked on even years <= 2021, by zone. Kill if the rms at 13-15 km is more than 3 % off the base spread.
- **Later training test:** 1 fine-tune, then 3 seeds, standard gate; also require u, v 12-18 err/spread closer to 1.
- **Most at risk:** tw strong-wind tails 12-18 and QBO-E, since beta carries data anomalies above 15.5 km where w was 0.
- **Closest closed idea:** taper-length tests (SB11f). They tuned w; none set it by regression.

### B. Use the base for T aloft (bench test first)
- **Change:** post-hoc, T above the seam = T_base(z) + beta(z)(T_ft,seam - T_base,seam), base and ft drawn for the same case. No training.
- **Evidence:** the base beats the fine-tune there by 1.2 % on three seeds (2.1).
- **Expected:** recovers up to about 1.2 % crps T 12-18 and err/spread near 1.03 (inferred).
- **Kill:** standard gate on existing bench files; kill if vario T or tw T<q10 fails.
- **Cost:** two models at runtime. **Most at risk:** vario T and u/v-T coupling across the seam.
- **Closest closed idea:** SB10, a hard post-hoc splice at 12 km, hurt vario (+6.1 / +4.4). This one is regression-coupled, but the risk is real.

### C. Spread guard on the anchored levels (after a cause check)
- **Change:** on anchored columns, add lambda x mean (log var_ft - log var_base)^2, with var_base from several base draws. About 20 lines.
- **Mechanism:** the existing `ssr` term (0.1) already points the right way but is too weak. Raising its weight aloft only is the smaller variant; try that first.
- **Risk:** treats a symptom, since the cause in 2.4 is open. **Later pass rule:** standard gate, plus T 14-18 spread within 3 % of the base.

### D. Balloon T above the seam (later; its own arm)
- **Change:** full-height balloon T targets, T anchor off, no random T departure on those rows, ERA5 replay rows with a source flag, balloon = 1 at runtime.
- **Why:** the only listed scheme that could beat the base for T aloft; 2.2 says it is untested.
- **Most at risk:** polar cold tail and QBO-E, as in the no-anchor runs. Size unknown.

### Scheme for Grace
Current recipe (lr 4e-4, 4000 steps) + A, with B or C only if it passes locally. Log spread_ft / spread_base by height on fixed <= 2021 rows every 250 steps, and flag any anchored level below .95. Do not switch base length on this evidence. D is a separate arm.

## 4. Killed or weakened
- "T 12-18 is under-dispersed only on independent years": killed by 2.1.
- "The base hands down the under-dispersion": killed (base 1.03).
- "The taper causes the T loss": killed for T, holds for u and v at 13-15 km.
- Balloon rows mixed into the base: already closed. Those rows got no departure, so T above 1-3 km was plain ERA5 there; a likely, untested reason for the T loss.

## 5. Unfinished and open
- **Literature not done.** Seen only as search results or abstracts, so not evidence here: LP-FT (arXiv 2202.10054), Sim2Real for Environmental Neural Processes (2310.19932), station-level forecasting (2410.12938), FuXiWeather2 (2603.15358). Not reached: L2-SP, weight interpolation, PCGrad and critiques, LoRA, density-ratio weighting, domain-invariant learning, meta-learning, observation operators.
- Cause of the T loss in 2.4. Next check: spread by step from a short fine-tune with snapshots, then with shear-tail and cross-corr off, then a larger batch.
- Is the random-day departure conditional on the flow? The script was planned but not run.
- Base-to-fine-tune weight interpolation per height band: untested.
