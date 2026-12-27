# Answer to task_013

answered 2026-12-25 03:49; check it before use

# task_013: polar winter T after arms G and H, p18 power, the two new losses, low-Ri ceiling

**PARTIAL. No member files were loaded for Parts 1, 2 and 4: free RAM was 3.4 to 6 GB in the last passes, under your 10 GB limit.** The month, station and layer split of Part 1 is NOT CHECKED. What follows comes from finished logs, earlier runs and hand arithmetic, each marked.
RAM slip: one Part 1 attempt started at 8.2 GB free, under the limit, and crashed on a column name before giving numbers. A second was killed while waiting for RAM. Neither gave a result.

## 1. Answer
1. The harm is best explained by recall of training days through large steps: G (no daily indices) and H (lr 1e-4) each remove most of it. **H is 1.1034 unrounded, so it misses "at most 1.10" by .003; the log prints 1.10.** The start net itself is 1.1095, so what is left is inherited, not made by H.
2. No bug found in either new loss (no wrong sign, layer or NaN path, no gain from shrinking spread). Both have a weak point, below.
3. Low Ri at 3-6 km: perfect pairing would bring the net from 31.5 to about 19 per 1000 (hand estimate), balloons 7.8. About half of the excess is layers with N2 <= 0, which no pairing loss can remove.

## 2. Evidence
### Part 1: polar p18 (> 60 deg, 229 cases)
READ, `data/kit/v3/q7/*_tmatrix.json|log`:

| net | p18 err/spread | what differs |
|---|---|---|
| mr16_s100 | 1.03 [.86, 1.19] | reference |
| start net mr33_siteT10_lw3 | 1.109 [.96, 1.26] | before the fine-tune |
| E | 1.344 [1.12, 1.57] | lr 4e-4, indices kept |
| F | 1.36 | E with the start net's departure size |
| G | 1.15 [.97, 1.35] | E without the 4 daily indices |
| H | 1.103 [.95, 1.25] | E with lr 1e-4, indices kept |

- **(a) Recall: supported.** Only this cause predicts that dropping the date inputs, with the same targets, rows, anchor and lr, helps. G removes about .19 of E's .23. RUN earlier (three-set read, T 12-18 km against mr16_s100): gap between training rows and 2019-21 for G is +5.2 points Arctic [2.6, 8.0] and +9.7 Antarctic [6.5, 13.1], against 28.0 and 24.3 for E.
- **(b) Target step through the site bank: the width part is ruled out by F.** A shift of the target centre is not tested by F, but it is the same in E and G, so it can explain at most what G has left.
- **(c) Splice: ruled out for C to I.** `ft_anchor_vars` is u, v, so T targets are not spliced.
- **(d) Row mix and (e) free T: not the main cause, not excluded for the rest.** They are the same in E and G. H alone does not separate them, since a smaller lr weakens every cause.
- G minus the start net is about +.04 with ranges near +-.15 to .19. I have no paired range, so I cannot say that G still does harm.
- H elsewhere, READ: raw PASS against mr16_s100; T 12-18 km -1.06 % [-2.21, +.09]; T<q10 12-18 km +.42 % [-.99, +2.19] (G +2.06 % [-.56, +5.01]); matrix gaps .109/.081/.072; mid link -.63/-.68. Low Ri 3-6 km unchanged, 31.6 -> 31.5.
- H's recall gap is not measured. My recorded forecast for H (polar p18 above 1.10 with T 12-18 km +2 to +5 % in polar winter) was wrong in size on p18; the polar winter cells are not read.
- **No blueprint, on purpose.** The one cause that stands already has its fix in your plan (arm I). A new mechanism would be slop.

### Part 2: power of the 1.10 line
GUESS (normal approximation from the printed ranges; standard error about 8.4 % of the ratio; no bootstrap run):

| true ratio | chance to read above 1.10, 1 seed |
|---|---|
| 1.00 | about 12 % |
| 1.10 | 50 % |
| 1.15 | about 70 % |
| 1.34 | about 98 % (passes about 2 %) |

Three pooled seeds share the same 229 cases, so case noise stays. If the noise of two seeds correlates .5, the 12 % becomes about 7 % and the 2 % about .5 %; if it correlates near 1, nothing changes. That correlation is not measured. So the line catches an E-like net well, but cannot tell 1.05 from 1.15. Better tool, beside the limit and not instead of it: the paired difference to the start net on the same cases.

### Part 3: the two losses
READ `tempest/generator/train.py` 484-529, about 1218-1221, 1277, 1353-1390; `s25_losses.py` 118-127. **No bug found.** Correlations are scale-free, so shrinking spread does not pay.
- `ss_link_weight`: one Pearson number over all belts and cases. High-variance rows (polar and inversion layers) can lead it, and it can rise through strong shear with high N2 while the low-N2 end that makes low Ri stays put. Not checked by number. Hand estimate of the term at a gap of .2: .05 x .04 = .002, small.
- `layer_cross_weight`: rows are divided by the year-round standard deviation, not the within-case one. RUN on 2019-21 with the start net: member spread in those units is .69-.97 for wind and .24-.25 for T, so the excess score of a wrong tie is about 4 to 7 times smaller than with within-case scaling (v 0-1 x T 0-1 km south: .0019 against .0120). `test_layer_cross_prefers_the_true_tie` uses equal unit variances and cannot see this. At weight .6 the signal is still about as large as that of `lw3`, which worked, so let `mr33_lx6_lw3` finish. If the tie moves the right way but too little, change the scaling, not the loss.
- Latent, not active in these arms: `fill_mask` together with an anchor fills members above balloon top from the spliced target, while `y_layer` and `t_clean` use the unspliced one (about 1321-1327 against 1754, 1787).

### Part 4: ceiling for low Ri, 3-6 km
READ from `mr33_ftH_lr1_s100_stab.log`; split is hand arithmetic. "Lapse > 9.8" stands in for N2 <= 0 (the exact edge is 9.76 K/km).

| per 1000 layers | balloons | net H |
|---|---|---|
| low Ri, own shear | 7.8 | 31.5 |
| of these N2 <= 0 | 2.6 | 14.4 |
| rest, own shear | 5.2 | 17.1 |
| rest, shear swapped between cases (+129 % / -10 %) | 15.3 | 14.0 |

- With swapped shear the rest is about equal (15.3, 14.0). So shear and small positive N2 are about right on their own, and the rest is a pairing fault.
- Balloon pairing cuts the rest by 2.9. The same cut gives the net 14.4 + 4.8 = **about 19 per 1000**; with the swap range [+79, +204] about 18 to 21.
- Excess 23.7 = about 12 from N2 <= 0 and about 12 from pairing. The `ss05` rule (down 15 %, about 4.7) is reachable, but no pairing loss reaches 7.8.
- So do not stop `ss05`. Do not stack more pairing losses after it: the other half is T steps between neighbouring layers that are too steep too often.

## 3. What could make it wrong
- One seed each for E, F, G and H; G against H (1.15, 1.10) is well inside noise.
- A few stations could carry polar p18: not checked.
- Part 4 borrows the balloons' between-case swap factor for the net's members. The rank re-pairing inside cases is not run. "N2 <= 0" does not say whether the layer grid or the net causes it; balloons on the same grid give 2.6, which speaks against the grid.
- Line numbers with "about" were read in an earlier pass.

## 4. Next experiment
1. **Record H by the exact value:** 1.1034 is over "at most 1.10", so H is a strict miss of s1.145 by .003, unless a rounding rule was written before the run. I found none in the plan lines I read.
2. **Run arm I (G + lr 1e-4), seed 100.** Your condition is met: H (1.103) is nearer the start net (1.109) than E (1.344). Rule unchanged: s1.145 with polar p18 at most 1.10, unrounded, then seed 200. Forecast before the run (GUESS): p18 1.06 to 1.14, about even odds on the limit, because the start net itself is over it.
3. **Extra reading, written now, no vote on the verdict:** paired polar p18, I minus start net, station and week ranges. If I misses 1.10 and this range includes 0, the fault is in the base net and more fine-tune arms should stop. The place to look is then what moved the base from .97 (`mr16_base`) to 1.11: the site T bank or `lw3`.
4. **Owed by me when 10 GB is free:** the Part 1 split, the Part 2 bootstrap, the Part 4 re-pairing and H's three-set gap. A gap between GPU jobs of about 10 minutes would do. Please reopen a packet if you want them; I will not start below the limit.
