# Breakthrough search: noise design, scoring rules, transfer (agent `breakthrough_lit`, 2026-12-21)

Labels: **measured** = I ran it (script named); **reported** = another report or ledger, not re-run; **inferred**; **guess**.
All scripts and logs: `scripts_breakthrough_lit/`. CPU only, no gate run, no training of the real model, fits none, data <= 2021.

## 1. Bottom line

1. I found no idea with an expected Student-t-sized gain in the **per-level gate**. The large gap left is joint: the vertical structure of T. Our gate hardly sees it (reported: `lit_scoring_generative.md`).
2. The base stage already gets that structure wrong, for **two different reasons**. In 25-55 deg the training target has the troposphere/stratosphere T see-saw (corr -.57) and the net learns only -.23. In the tropics the random-day departure itself turns it from -.41 to +.11, and the net learns the wrong sign (+.10). Real soundings show -.59 there.
3. Both are base-stage choices, so they belong **before Grace**: a layer-functional score (idea 2) and a cleaned T departure (idea 1).
4. About half (53 %) of the tropical column-mean variance of the departure bank is fixed station offsets, and 29 % sits in 1 % of the rows. Cleaning fixes the sign but does **not** pass my full pre-set rule. Longer training closes part of the mid-latitude gap, never the tropical one.
5. The independent anchor draw damages the target badly, but the real fine-tuned net follows it only partly. Pairing the anchor (idea 3) is sound, with a small expected gain alone.

## 2. Findings

"See-saw" = correlation between the 5-10 km and 12.5-17 km layer-mean T, over members around their ensemble mean, or over truth around the same mean. "col" = mean of all 44 heights.

**F1. Where the see-saw is lost (measured, `base_target_dipole.log`, 6,144 training rows, K = 16, base `i5e_base`).**

| Zone | ERA5 target | target + departure | departure alone | base members | col variance, target + departure / members |
|---|---|---|---|---|---|
| all | -.467 | -.335 | +.403 | -.110 | .79 |
| 0-25 deg | -.415 | **+.106** | +.599 | +.099 | .99 |
| 25-55 deg | -.663 | **-.566** | +.255 | **-.226** | .70 |
| 55-90 deg | -.128 | -.078 | +.295 | +.026 | .85 |

**F2. Soundings agree with ERA5, not with the members (measured, `sonde_dipole_by_zone_run2.log`; 1,011 soundings 2019-21, 44 stations, one served seed).** Sounding / members: tropics -.609 (se .068, only 8 stations) / +.180; 25-55 deg -.738 (.030) / -.106; 55-90 deg -.196 (.102) / -.035. Column-mean variance, truth / member: .33, .48, .89.

**F3. What the departure's column-mean part is (measured, `depart_colmean_source.log`; reading rule set first).** Tropics: column variance .858 K2 in total, .399 within station, so 53 % is a fixed offset per station. That passes the rule "at least half means mostly station offset". The largest 1 % of rows carry 29 % of it. In 25-55 deg the offset share is 26 %, in 55-90 deg 15 %. On top of this the config scales the anomaly by 1.4 (tropics from 4 km up). The bank has no year or station id; I used unique latitude as the station.

**F4. No simple edit of the departure passes (measured).** Rule set first: in the tropics and in 25-55 deg the see-saw moves at least half way to the sounding value, and level variance stays within 15 % of the sounding value at 5-12 and 12-18 km.

| Tropics | see-saw | col var | level var 5-12 | level var 12-18 | verdict |
|---|---|---|---|---|---|
| soundings | -.59 | .47 | 3.52 | 5.99 | |
| current | +.11 | 1.07 | 3.84 | 7.21 | |
| station offset removed | -.08 | .74 | 3.05 | 6.69 | fail |
| + top 1 % trimmed | -.15 | .65 | 2.93 | 6.33 | fail (needs -.24; variance -17 %) |
| + factor 1.0 instead of 1.4 | -.25 | .56 | 2.43 | 5.15 | fail (variance -31 %) |
| half of DCT mode 0 removed (exploratory) | -.19 | .53 | 3.10 | 6.65 | fail (just) |
| all of DCT mode 0 removed (exploratory) | -.40 | .36 | 2.72 | 6.47 | fail (variance -23 %) |
| offset removed, trimmed, half of mode 0 removed | -.32 | .43 | 2.70 | 6.05 | fail (variance -23 % at 5-12 km only) |

(`depart_station_clean.log`, `depart_highpass_lowmodes.log`, `depart_highpass.log`.) In 25-55 deg every edit moves the see-saw by only .03-.09, and the current target is already 23-36 % too wide per level. I tried about 20 variants in all, so the best rows are partly selection.

**F5. The anchor splice (measured, `same_noise_real_run2.log`, 1,536 training rows).** See-saw of T: base -.191, fine-tuned -.157. A fine-tuned lower part plus an *independent* base top, which is what the spliced target contains, gives -.056. The same mix cuts the 5-10 / 12.5-17 km correlation of u from +.62 to +.20 and of v from +.70 to +.24. The real net keeps most of its structure, so the splice is **not** the main cause of the weak see-saw. With the *same* noise in both nets the mix gives -.269.

**F6. Post-hoc same-noise splice is dead for T.** Its own kill line (`theory_tradeoffs.md` 3.2) asks for a same-noise correlation of at least .7 at 11-14 km. Measured: T .54 (u .59, v .77).

**F7. Synthetic toy (`toy_transfer.py`; 44 heights, one variable, known truth with a see-saw of -.63, Student-t mixture, ERA5-to-sounding shift).** Rule set first: on **both** seeds an arm closes at least half of the gap to the truth and its level CRPS excess is at most .3 points above its control.

| Arm | seed 0: see-saw / level CRPS excess % | seed 1 | Rule |
|---|---|---|---|
| base (control) | -.41 / +.17 | **-.68** / +.11 | seed 1 has no gap to close |
| base, layer functionals (idea 2) | -.59 / +.32 | -.58 / +.14 | seed 0 pass; seed 1 cannot pass: **not passed** |
| base, smooth-mode head (idea 4) | -.58 / +.11 | -.57 / +.25 | same: **not passed** |
| base, 16 members (about 5 x the time) | -.57 / +.25 | -.61 / +.21 | same: **not passed** |
| base, then splice (control) | +.13 / +.23 | -.26 / +.25 | column variance 2.31 and 1.94 x the truth |
| base, then rank-matched draw | -.14 / +1.37 | -.48 / +1.20 | fail, CRPS |
| base, then paired anchor (idea 3) | -.32 / +.16 | -.65 / +.05 | **pass on both** (59 % and all of the gap) |
| functional base, then splice | +.07 / +.45 | -.23 / +.34 | control |
| functional base, then paired anchor | -.53 / +.32 | -.57 / +.12 | **pass on both** |

What the toy base learns varies as much between seeds (-.41, -.68) as the arms differ. So the toy shows that the paired anchor works. For ideas 2 and 4 it shows only that they reach about -.58 on both seeds, not that they beat a plain base.

**F8. Longer training learns part of the see-saw by itself (measured, `base_length_dipole.log`; reading rule set first).** 25-55 deg, target -.57: 8k steps -.230, 12k -.303, 16k -.330; width 768 at 8k -.242. The rule's middle case applies: more steps help and the objective is slow, too. Doubling the steps closed 30 % of the gap. The tropics stay positive at every length (+.06 to +.14), as F1 predicts, because there the *target* is wrong. All are single runs.

**F9. Choosing departures that continue the row's own contrast fails too (measured, `depart_contrast_pick.log`; same rule as F4, N fixed first).** Best of 2 / 4 / 8 draws: tropical see-saw -.19 / -.18 / -.17 (needs -.24), and at N = 8 the 12-18 km level variance rises to 8.62 (soundings 5.99).

## 3. Ideas, ranked by gain x probability / cost

No idea here has more than about a 5 % chance of a Student-t-sized gate gain (guess). The probabilities below are for the stated pass rule.

### Idea 1. Clean the smooth part of the T departure (`depart_station_demean`, `depart_lowmode_gain`) - before Grace

**Mechanism.** The bank adds balloon minus ERA5 from a random day and station to an ERA5 row. The sum has the right fine-scale variance, but its smooth part is (i) half a fixed station offset and (ii) independent of the row's own anomaly. A same-signed column shift, added independently, cancels the see-saw (F1, F3).
**Evidence, papers.** Sim2Real neural processes, [2310.19932](https://arxiv.org/abs/2310.19932) (**read**): pre-training on reanalysis then fine-tuning on stations works, but dependence after transfer is not measured. No paper I read tests our random-day step; the support here is our own data.
**Closest ideas.** `depart-cond` (dr.14) chooses the departure by state and targets tropical wind spread. Closed `depart_smooth` only smoothed the 1.4 extra. `depart_demean` removes the zone-month mean, not the station offsets.

**Spec.** Key `depart_station_demean = ["T"]`, `depart_col_trim = 0.99`, `depart_lowmode_gain = {T = [g_trop, g_mid, g_polar]}` with one DCT mode. Code: `depart_tables` (`train.py` l.438), first two right after the bank is loaded, the gain after the `scale_anom` block and before the demeaning.

```
x_T  = bank T profile;  x_T += zone_mean - station_mean(x_T)      # keeps the zone mean
x_T  = zone_mean where |mean_z(x_T - zone_mean)| > zone q99
a    = x_T - cell_mean;  a -= (1 - g_zone) * mean_z(a)            # mode 0 only
```
Better: store the station id in the bank; latitude is a stand-in.

**Ladder.** (a) station + trim, no gain change; (b) a + g = [.5, 1, 1]; (c) b with idea 2; (d) join dr.14. Picking the departure by its contrast is already dead (F9).
**CPU test of (b), run (`depart_clean_mode0.log`, g = .5 fixed first).** Tropics: see-saw -.32 (passes, needs -.24), column variance .43 (soundings .47), level variance 12-18 km 6.05 (soundings 5.99), but 5-12 km 2.70 against 3.52, 23 % too low: **fails** the rule. The present *members* have 2.74 there, so the spread may hardly fall from today's (inferred). The test shrank mode 0 of the whole departure, cell mean included; the code above keeps the cell mean. Train (a) first, (b) second.
**Pass rule.** Base, two seeds: tropical member see-saw at or below 0 for (a) and -.15 for (b) (now +.10; their targets are -.15 and -.32), tropical T level CRPS on DEV not worse by more than .3 % in any band, T miss share 5-95 % not up by more than .5 points.
**Kill.** Tropical T too narrow (miss share up) in both (a) and (b).
**Size and probability.** Sign corrected in the tropics: 65 %. Whole pass rule: 35 %. Tropical T gate cell better by .3 % or more: 15 %. **Cost:** about 20 lines, two base runs, shared with idea 2. **Most at risk:** T spread cells at 5-12 km in the tropics, because the bank is what supplies the spread.
**Caveat.** Station offsets are partly real uncertainty at an unseen station. That is why the rule checks the miss share.

### Idea 2. Layer-functional score in the base stage (`layer_weight`) - before Grace

**Mechanism (inferred, first principles).** At fixed marginals, level CRPS does not depend on cross-height correlation at all. In our loss only the energy term (weight .1, over 179 columns), the step CRPS and the DCT CRPS (.1, averaged over 176 coefficients) carry it. The see-saw is a *difference of two layer means*. It mixes several DCT coefficients, and CRPS of one coefficient at a time does not see the sign of their covariance. For two layer means a, b with fixed variances, Var(a - b) = Va + Vb - 2 Cov(a, b): the CRPS of a - b and a + b gives a direct first-order gradient on that covariance.

**Evidence, ours.** F1, 25-55 deg: target -.57, learned -.23, target column variance only .70 of the members'. F8: twice the steps closes 30 % of the gap, so this direction is learned slowly; the term is meant to speed it up. The toy (F7) does not settle it.
**Evidence, papers.**
- Pic et al. 2024, [2407.00650](https://arxiv.org/abs/2407.00650) (**partly read**: sections 3, 5, parts of 4 and 6). A CRPS of any fixed transform is proper, and weighted sums stay proper. On 20 x 20 Gaussian fields (500 observations, 100 members, 10 repeats) targeted transforms separate dependence errors where the variogram score is weak. Mismatch: verification, not training. It also shows that a sum over a patch *alone* can be blind to dependence errors, so the differences are needed.
- Generalized Engression, [2610.01823](https://arxiv.org/abs/2610.01823) (**partly read**, most of the main text): models trained on marginals match on marginals and lose clearly on joint metrics. Mismatch: other data, two draws per row.

**Closest ideas.** dr.08 / `layer-mean-loss` is a fine-tune-only, T-only, layer-*mean* CRPS, and it is conditional on dr.04. This one is in the base, adds sums and differences, and does not wait. If accepted it replaces dr.08. Closed `spec-weight` raised single coefficients; closed `patch-es` used local windows, which cannot see 5-10 against 12.5-17 km.

**Spec.** Keys `layer_weight = 0.3`, `layer_vars = ["T"]`. Build beside `spec_loss` (`tempest/generator/train.py` l.903-914), add in `score` after l.1064.

```
bands = 1-5, 5-10, 12.5-17 km; A = rows of band means (3), column mean (1), top+low, top-low, top+mid, top-mid (4)  -> (8, 44)
sd_f  = std of (standardised training T) @ A.T            # as spec_sd
layer_loss(s, y) = afcrps((s_T @ A.T)/sd_f, (y_T @ A.T)/sd_f, crps_alpha)
loss += cfg.layer_weight * layer_loss(s, y)
```
In the fine-tune the term must see the target *before* the splice (`x_data["y"]`, l.1401, as `cross_on_data` does), or it will teach the broken correlation.

**Ladder.** (a) T, .3; (b) weight .1 and 1.0; (c) T, u, v; (d) add T x u band pairs (thermal wind); (e) a + idea 1; (f) a in the fine-tune as well.
**Pass rule (two base seeds against a base of equal length, DEV as diagnostic).** In 25-55 deg the member see-saw closes at least half of the gap to the target that the equal-length control leaves (at 8k steps: -.40 or below), T column variance ratio is at least .85, and no level-CRPS band is worse by more than .3 %. Then the normal gate: no cell FAIL.
**Kill.** The control reaches -.45 by itself at the planned Grace length; or below half of the gap at weight 1.0; or level T worse by more than .3 % at every weight that moves the see-saw.
**Size and probability.** Pass rule: 45 %. Any gate cell better: 10 %. Expected gate change: about 0, with a small risk of -.1 to -.3 %. Expected effect on layer-mean, thickness and pressure-type scores: a few per cent (guess).
**Cost.** About 25 lines, two base runs. **Most at risk:** T level cells at 1-5 km.

### Idea 3. Paired anchor in the fine-tune (`ft_anchor_pair`) - can be decided later, the code is needed before the fine-tunes

**Mechanism.** Today each row's target above 11 km is one *independent* base draw. The fine-tuned net is therefore asked for a top that is independent of its own lower part, and the target is noisy. Instead, give the frozen base the **same noise** as the student and pull each student member's top to its own base twin. The data then score only the levels below the seam.
**Evidence, ours.** F5; toy F7, `ft_pair` against `ft_splice`. Reported: the fine-tune costs T 12-18 km +1.2 % on DEV; a frozen top should remove most of that.
**Evidence, papers.** DMD, [2311.18828](https://arxiv.org/abs/2311.18828) (**partly read**, methods and ablations): regression to the teacher's output for the same noise takes FID from about 5.6 to 2.6 and prevents mode collapse. Mismatch: images, same domain, one-step distillation. LP-FT, [2202.10054](https://arxiv.org/abs/2202.10054) (**partly read**): full fine-tuning distorts features and loses 7 points out of distribution over 10 shifts. Mismatch: classification.
**Closest ideas.** The post-hoc same-noise splice mixes two finished nets (killed, F6). `matheron-splice-obs-t`, the conditional and the multi-draw anchor keep a *drawn* target. The rank-matched anchor failed my toy (`ft_match`).

**Spec.** `train.py` l.1399-1406 (skip the splice), l.1430 (model call), l.1448 (score).

```
eps = randn(B, m, noise_dim); chi = Chi2(4).sample((B, m, 8))
s   = model(c, m, eps=eps, chi=chi)
with no_grad: b = anchor.models[0](c[:, :n_anc], m, eps=eps, chi=chi)
loss = score(s, t, top=seam_mask)                 # existing `top` path: masked heights carry no error and no gradient
loss += w_pair * mean(|lev(s) - lev(b)| * ramp(z)) # standardised levels; ramp 0 at 11 km to 1 at 15.5 km (= taper 4500 m)
```
`top` masks whole heights, so RH aloft is held too; set its pair weight to 0 if RH drifts. With several anchor members, use the one the student was initialised from. The initial pair loss must be 0: that is the unit test.
**Ladder.** `w_pair` .3 / 1 / 3; T only; u, v, T; seam 11 against 14 km; + idea 2 below the seam.
**Pass rule (two fine-tune seeds against the splice).** T 12-18 km CRPS on DEV at least .5 % better with the interval below 0, see-saw not weaker than the base's, no cell below 11 km worse by more than .3 %.
**Kill.** Kinks at the seam (step CRPS 10-13 km worse by more than .5 %), or T 12-18 gains less than .2 %.
**Size and probability.** T 12-18: -.3 to -1.0 % (upper end = back to the base). Pass 40 %. It overlaps with dr.01 (blend, reported -.9 to -1.0 %), so the gain **after** dr.01 is about 0 to .3 %. **Cost:** about 40 lines, fine-tunes only. **Most at risk:** u, v at 12-18 km, where the fine-tune may help today.

### Idea 4. Smooth-mode noise head, tested on the right metric (`lowrank_k`) - before Grace, only beside idea 2

**Mechanism.** Reported: over 90 % of the Student-t head's member variance is in fine vertical modes. The net has no cheap path for a few state-dependent, smooth, Gaussian modes. The code already has one: `lowrank` (`model.py` `_lowrank`, l.401).
**Evidence, ours.** Toy F7, `base_modal`. Ledger (AUD-E4): with the scaling bug fixed, `lowrank8` only **ties** per level (1 better, 17 tie, 1 worse of 19). Its see-saw was, as far as I found, never measured. Low-rank k16 is closed.
**Evidence, papers.** Type-G Matern fields, [1606.08298](https://arxiv.org/abs/1606.08298) (**partly read**: introduction, sections 2, 3.1, 6, 7): one *global* random scale brings no predictive gain in the limit, local scales do. Median CRPS on 157 temperature sites .512 against .576-.580 for Gaussian models. Mismatch: spatial interpolation, small data, median score. It argues for scale-local noise, not for this head as such.
**Spec.** No new code: `lowrank_k = 6, lowrank_l = 6, lowrank_inv_ts = true` in the base. Two known limits: xi is drawn inside the head, so idea 3 and the ONNX export need an override argument for it; the head also acts on RH.
**Ladder.** L 6 / 12; with and without idea 2; one Student-t factor per mode group.
**Pass rule.** Idea 2's rule, **and** better than idea 2 alone by at least .05 in see-saw or .1 % in T level CRPS. **Kill:** a tie with idea 2 alone.
**Size and probability.** Adds to idea 2: 20 %. Gate gain: 7 %. **Cost:** config only, two base runs.

### Order

1. One 2 x 2 at base stage, two seeds: {idea 2 off/on} x {idea 1 off/on}. Idea 4 only as a fifth arm.
2. On the winner, fine-tune with the splice and with idea 3.
3. Report see-saw, column variance ratio and layer CRPS per latitude zone beside the gate. Pooled over zones the tropical sign error is hidden.

## 4. Considered and rejected

| Idea | Why |
|---|---|
| Post-hoc same-noise splice, T | F6: .54 against its own .7 line |
| Rank-matched anchor draw | Toy: upper CRPS excess +3.5 / +3.0 % against +.3 / +.4 % for the splice |
| Heavier, lighter or learned tails | nu 3 / 4 / 8 tie (ledger); the variance is at the wrong *scale*, not the wrong tail |
| One global random scale per profile | Type-G paper: no predictive gain in the limit; the t dims already do it |
| Additive output noise after the net (as in Generalized Engression) | Per-height white noise is closed; step variance is already near the target |
| Mean / residual split | CorrDiff [2309.15214](https://arxiv.org/abs/2309.15214) (**partly read**) has no split-against-no-split CRPS; our inputs explain only 0-12 % (reported) |
| FiLM-only or LoRA fine-tune | 2310.19932: full fine-tune beat FiLM on real data. LoRA is an open idea of others |
| More members per row (m = 16) | Toy: helps the see-saw on seed 0, not the level CRPS (+.25 against +.17 %), at 5 x the time; m = 8 already ties in the ledger |
| Spectrum-scaled noise inputs | Any atomless noise can represent any law (2610.01823); only the objective or the target can fix F1 |
| Departure picked by contrast (best of N) | F9: fails, and widens the top |
| Removing smooth modes of the departure outright | F4: tropical variance 23 % too low |

The Student-t premise itself needs care (reported): the kept version rests on one Mode F result, nu ties, and there is no on/off test on the current recipe. The departure bank and the vortex inputs were the larger steps. That supports looking at targets first, as in idea 1.

## 5. Not checked, open questions

- No real training of any idea. The toy is one variable with a see-saw I built in, so it shows that a mechanism can work, not how large it is here.
- Every trained base I looked at is one run; the see-saw may vary between seeds as it does in the toy. Four trainings (8k, 12k, 16k steps, width 768) gave -.23 to -.33 in 25-55 deg, all far from -.57.
- F1's truth residual contains the net's own mean error; that can move the target correlation, though not by the size of the gap in 25-55 deg (inferred).
- The tropical sounding value rests on 8 stations and one served seed.
- Is the station offset old-radiosonde bias? The bank has no year, so I could not split it.
- Does the departure also damage u, v layer structure? Not tested.
- F8 stops at 16k steps. A much longer Grace run may reach the target by itself, so idea 2 must be compared with a base of **equal length**, never with the 8k base.
- Papers also opened: Portilla et al. 2003, scale mixtures for image denoising (**partly read**, sections I-II): the random scale is shared by neighbouring coefficients only.
