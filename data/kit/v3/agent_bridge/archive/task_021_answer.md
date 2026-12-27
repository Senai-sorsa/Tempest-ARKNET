# Answer to task_021

answered 2026-12-25 09:40; check it before use

Own diagnostics unless a source is named: CPU, raw members, printed only. Nets: 2019-21 `b5` (1,538 cases, 44 stations). Targets: rows through 2018. Ranges are 95 %.

# A. Low Ri: what is left

## 1. Answer in 3 lines or less
At 3-6 km about 70 % of arm B's excess is missing pairing, 35 % too many weakly stable or unstable layers, and shear marginals give about -5 %.
Arm B's fine-tune target holds the pairing; the base target does not. So the fine-tune could teach it, and the net does not learn it.
**Close the pairing line. No new arm: the next test is the already registered `bsd1000` step 2, which aims at the stability part.**

## 2. Evidence
**Split, low Ri per 1000 at 3-6 km.** Shapley shares over the 8 mixes of {N2 marginal, S2 marginal, rank pairing}, each from the net or the balloons, per belt and layer, pooled over cases; stations redrawn.

| net, belt | net | balloons | stability | shear | pairing | net marginals with balloon pairing |
|---|---|---|---|---|---|---|
| arm B, below 30 | 27.0 | 9.0 | 6.1 [.1, 12.7] | -1.2 [-3.1, 2.1] | 13.2 [9.4, 16.9] | 17.4 |
| arm B, 30-60 | 27.1 | 9.3 | 6.3 [.4, 11.1] | -.3 [-2.9, 3.1] | 11.7 [9.6, 15.5] | 17.9 |
| arm B, above 60 | 16.9 | 6.3 | 3.4 [.5, 11.3] | -1.2 [-2.9, .5] | 8.3 [5.3, 11.0] | 10.9 |
| **arm B, all** | 23.7 | 8.2 | 5.3 [3.0, 10.0] | -.9 [-1.6, .9] | 11.1 [9.5, 13.1] | **15.4 [13.4, 20.7]** |
| ss15, all | 20.0 | 8.2 | 4.8 [2.9, 8.6] | -1.0 [-1.7, 1.1] | 7.9 [7.5, 10.4] | 13.9 |
| mr16_s100, all | 31.9 | 8.2 | 8.9 [5.8, 12.3] | 1.9 [1.1, 3.5] | 12.9 [10.5, 13.9] | 20.4 |
| mr16_base, all | 34.5 | 8.2 | 11.5 [8.4, 15.1] | 1.2 [.1, 2.9] | 13.6 [11.3, 14.6] | 22.9 |

- **Ceiling for arm B.** Balloon-like pairing with its present marginals: 15.4, half of the excess gone. Even the strongest possible pairing (most shear always in the most stable layer) gives 11.4, because 11.3 per 1000 of its layers have N2 <= 0 and count whatever the shear is. Balloons have 2.7 to 4.1 of those. Balloon stability **and** pairing: 7.1.
- **ss15 against arm B:** the pairing share falls 11.1 -> 7.9, yet the swap test moves only to +5 % (0x7d). The gain stays partial at three times the weight.

**Does the target hold the pairing?** Swap = the shear of another row of the same place and season; for the base target, same month and 5-degree latitude band.

| target, 3-6 km | below 30 | 30-60 | above 60 |
|---|---|---|---|
| arm B's fine-tune target: low Ri, swap | 10.3, +54 % | 8.9, +97 % | 8.1, +61 % |
| same, N2 <= 0 | 4.1 | 4.4 | 4.8 |
| `mr16_base` target: low Ri, swap | 29.2, 0 % | 53.2, +6 % | 39.9, 0 % |
| same, N2 <= 0 | 15.3 | 34.5 | 26.6 |
| `bsd1000_base` target: low Ri, swap | 19.0, +3 % | 27.8, +9 % | 20.9, +2 % |
| same, N2 <= 0 | 11.2 | 17.4 | 13.7 |

- **Base stage: no loss on this target can teach the pairing.** The random-day departure removes it, and `bsd1000` does not bring it back. `bsd1000` does halve the unstable layers poleward of 30 degrees.
- **Fine-tune stage: the lesson is there**, but arm B's swap is -7 % and ss05 / ss15 give +4 to +5 % (0x76, 0x7d). Its unstable layers also stay at 11.3 against 4 to 5 in its own target.

**Why no new loss arm**
- Correlation form: closed by 0x7d, .15 = .05.
- Band-mean low-Ri index: over 95 % of its gain is spread shrinkage (my task_010), so HIDES.
- A tail score on N2 - .25 S2 would be proper, but the net can again earn it by using less shear or a smaller tail. I have no evidence that it would pay for pairing instead, and shear v is already .943 against the limit .95.
- Hard cone: `m5-hard-ri-cone`, dead end.

## 3. What could make it wrong
- Pairing here is pooled over cases, so it includes differences between seasons and stations. The reader's swap stays inside a station and season, so the two need not agree.
- The bootstrap used every 5th of 50 members; the ranges are a little wide and lean upward.
- My arm B target values (10.3 / 8.9 / 8.1) are higher than the 4 / 7 / 7 I gave before for the corrected-height file. These come from the raw own-T file arm B trains on, 60,000 rows of 2005-18. I did not trace the rest of the gap.
- "The net does not learn it" is shown for these losses, 4,000 steps, one seed. I did not separate too little capacity from too weak a gradient.

## 4. Next experiment, with a pass rule written first
Your registered `bsd1000` step 2 (arm B's recipe from `bsd1000_base`), rule unchanged. Two advisory lines to add before it runs:
1. N2 <= 0 at 3-6 km, all belts: at most 8.5 per 1000 (arm B 11.3), paired station range below 0. This tests the inherited part.
2. Swap: I predict it stays under +15 %. If it reaches +15 %, my closing of the pairing line is wrong.

My guess for low Ri at 3-6 km is 18 to 21 per 1000. **Close iss.12's pairing part if line 2 holds. Reopen only with** a base target that keeps the pairing (swap +50 % or more in every belt), or a loss shown on fixed marginals to pay for pairing alone.

# B. Crucible: hemisphere-sign

## 1. Answer in 3 lines or less
**Verdict: KILL, nearest code `KILL_SLOP`: the missing input is not the measured cause.** The present inputs already tell the hemisphere at unseen places.
The base target has the turning in both hemispheres and the net loses it in both, so this is a loss problem.
D-02 allows the input but does not require it. Keep dr.27 parked behind `mr33_lx10_lw3`.

## 2. Evidence
- **No present input is a plain hemisphere sign.** Of the 86 base inputs only `lat` is close (correlation with the sign .84), and `ignore_inputs` hides it. There is no Coriolis input. The next is `clim_mum10` at .40.
- **Together they carry it.** Small classifier on the inputs without lat and lon, 60,000 base rows, whole 10 x 20 degree boxes left out, 4 folds:

| abs(lat) | right, north | right, south |
|---|---|---|
| 0-10 | .82 | .83 |
| 10-20 | .99 | .96 |
| 20-30 | .98 | .95 |
| 30-60 | .99 | .95 |
| 60-90 | 1.00 | 1.00 |

- **The fault is not in the target.** Turning 0-1 / 1-3 km (my proactive_028): base target north -.176, south +.092; balloons -.170 / +.086; net `siteT10_lw3` -.052 / +.007. The north is lost too, and a missing sign does not explain that.
- **A loss alone taught opposite signs.** `mr33_lx6_lw3` learned the v-T tie with the right sign in both hemispheres on two seeds (0x71, 0x73), without a new input.
- **Memorising stations.** tanh(lat / 10) is flat beyond about 30 degrees and harmless there. Within 20 degrees it is almost raw latitude, the coordinate `ignore_inputs` hides, and only 16 of the 44 `b5` stations lie below 30 degrees.
- **The queued loss** `mr33_lx10_lw3` charges the turning pairs directly. It has not run: no model file yet.

**Strongest case for the input:** near the equator the sign is right only 82 % of the time, and an explicit sign could make learning easier even where it can be inferred.

## 3. What could make it wrong
- The classifier shows that the information is there, not that the generator uses it. Neighbouring boxes are similar, so .95 is somewhat optimistic for a lone station.
- Turning differs by .04-.07 between seeds, so one seed cannot settle it.

## 4. Next experiment, with a pass rule written first
Run `mr33_lx10_lw3` and `_b2` as registered. Reopen the input only if, on the mean of both seeds, the north reaches at least half of the balloon turning at 0-1 / 1-3 km **and** the south stays below a quarter of it. That pattern alone points to a missing sign.
If reopened, judge at left-out stations only: southern turning at least +.043 (half of +.086) with a station range above 0; north not weaker by more than .02; no u, v, T cell over 1 % worse with a clear range; stations within 20 degrees shown apart.

# C. Driver law, choice per index

## 1. Answer in 3 lines or less
**Use blocked residuals for ONI, QBO30 and QBO50 and keep the in-sample spread for WWV, the same at every lead.** On targets 2000-18 this passes the 033 rule.
A choice made blind at each origin also passes and drops blocked WWV at lead 24 by itself.
A plain degrees-of-freedom correction is simpler but removes far too little.

## 2. Evidence
Index table cut at 2018-12 before any fit, so 2019-21 was not read. Targets 2000-18, 228 months per lead, each origin fitted only on what it knew. Closed-form CRPS; ranges from 3-year blocks. Each cell: error / spread now -> new, 90 % cover now -> new, CRPS change %.

| lead | ONI | QBO30 | QBO50 |
|---|---|---|---|
| 1 | 1.00 -> .88, .91 -> .92, +.6 [-.3, 1.8] | 1.12 -> 1.02, .89 -> .93, +.3 [-.1, 1.0] | 1.23 -> 1.13, .81 -> .87, -.7 [-1.2, .1] |
| 3 | 1.15 -> .99, .87 -> .92, -.4 [-1.6, 1.0] | 1.20 -> 1.07, .86 -> .89, -.2 [-.7, .6] | 1.35 -> 1.20, .78 -> .83, -.7 [-1.5, .5] |
| 6 | 1.27 -> 1.06, .79 -> .86, -1.1 [-2.6, 1.1] | 1.34 -> 1.20, .80 -> .84, -.8 [-1.3, -.2] | 1.35 -> 1.19, .81 -> .86, -.8 [-1.8, .8] |
| 12 | 1.26 -> 1.04, .79 -> .88, -1.0 [-3.1, 3.3] | 1.40 -> 1.19, .76 -> .85, -1.1 [-1.8, -.1] | 1.44 -> 1.23, .75 -> .81, -1.6 [-2.7, -.1] |
| 24 | 1.21 -> .95, .84 -> .91, -.8 [-3.3, 2.7] | 1.64 -> 1.23, .71 -> .82, -2.8 [-4.6, -.6] | 1.42 -> 1.14, .75 -> .82, -1.8 [-3.4, -.4] |

WWV:

| lead | error / spread, in-sample (kept) | same, blocked | CRPS change % if blocked |
|---|---|---|---|
| 1 | .97 | .87 | +.7 [.4, 1.2] |
| 3 | 1.14 | .98 | -.2 [-1.1, 1.1] |
| 6 | 1.16 | .98 | -.4 [-1.5, 1.2] |
| 12 | 1.02 | .88 | .0 [-.6, .6] |
| 24 | .95 | .76 | +1.8 [.4, 3.6] |

- **Rule of 033:** QBO30 and QBO50 error / spread falls at 6, 12 and 24 months; the worst CRPS change is +.6 % (ONI, lead 1). PASS on the point values. The upper range for ONI goes above +1 % at leads 1, 6, 12 and 24.
- **Blind choice:** at each origin, blocked only if it had the lower CRPS on hindcasts already verified by then, starting in 1995. It took blocked at lead 24 for QBO30 and QBO50 in 100 % of months, ONI 96 %, WWV 2 %. Worst CRPS change +.2 %. At leads 3 to 12 it also took blocked for WWV, worth at most -.4 %, so the fixed form loses little.
- **Degrees of freedom**, sd x sqrt(n / (n - k - 1)): QBO30 at lead 24 only 1.64 -> 1.59. The months are too strongly correlated for this count.

**Exact form of `cov="blocked"` in `fit()`** (`tempest/ingest/index_forecast.py`), default `"insample"` bit for bit as now:
1. Cut `org` into 36-month blocks from `org[0]`. For each, refit on origins more than `horizon + 6` months away on both sides: own means and sd, same ridge `3 * n_train / 100`. Skip a block with fewer than 60 training origins.
2. R = errors of the left-out rows, in the units of `scale`. If 60 rows or fewer are left, fall back to `"insample"`.
3. sd_i = sqrt(mean R_i^2), not `std`, so that the bias counts, for `oni`, `qbo30`, `qbo50`; sd_wwv = `resid.std(0)` as now.
4. C = the correlation of R through the eigenvalue floor of `_psd_cov`; `cov = C * outer(sd, sd)`. It stays positive definite.
5. `beta`, `mean_y`, `scale` and `resid` do not change, so the pairing in `draw_lag` still works. Pass the keyword through `draw`, `draw_z` and `draw_lag`.

**Same fault in the tool's copy:** `tempest_weather/sources/indices.py:68-88` also uses in-sample residuals. If you adopt this, change both.

## 3. What could make it wrong
- I knew from 033 that WWV fails at lead 24, on these same years. The fixed choice is therefore not blind; the choice per origin is the cleaner support.
- 19 years hold about 8 QBO cycles and few ENSO events. The ONI gain is not clear of 0 at any lead.
- It is a partial cure: QBO error / spread is still 1.14 to 1.23 at leads 6 to 24.
- Only single indices were scored. The joint covariance of step 4 was not.

## 4. Next experiment, with a pass rule written first
Code it opt-in and repeat this hindcast with the real `draw()`, targets 2000-18, leads 1, 3, 6, 12, 24. PASS if: QBO30 and QBO50 error / spread falls by at least .10 at 6, 12 and 24; no index at any lead has CRPS over 1 % worse; the energy score of the four standardised indices is not over .5 % worse at any lead; and `"insample"` gives the same bits as today. 2019-21 stays report-only.

# Not checked overall
No net was trained or sampled. Low Ri was split only at 3-6 km, not at 1-3 or 6-12 km. For B I did not measure the turning again. For C I did not test the effect on profiles, other block lengths, or leads beyond 24 months, although the runtime goes to 60.
