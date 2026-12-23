# innov_math: which mathematical tool could give a jump?

CPU only, no training, no gate. DEV = 2022-23 (1056 cases, 44 stations; looked at, never fitted). b5 = 2019-21 (1538 cases, same 44 stations; inside the fine-tune years). Gains are % of fair CRPS or of the named score, minus = better; [ ] = 95 % station bootstrap. a, b, c = the three seed-swap stacks. Scripts and logs: `scripts_innov_math/`.

## 1. Bottom line

- **I found no tool that gives a jump in level CRPS.** For wind at 1-12 km, what the net still misses that repeats at a station and season is about 0-2 % of the error variance, worth at most about 0.5-1 % CRPS.
- **One small gain passed its rule:** at places with their own balloon record, a 30 % quantile blend with the station's climatology gives T 0-1 km **-1.7 to -1.8 %** on DEV and -1.9 % on 2021. It does nothing for new places.
- **The main net has only a weak form of the dr.28 fault.** The larger T fault is the level: members correlate about .33 at 5 km lag, truth about .10, in every state.
- **Four repairs failed their rules:** state-dependent re-ordering, station x season correction, driver shrinkage, and the same shrinkage as a linear pool.
- A jump needs new information about the day, or a target that scores joint structure. More mathematics on the same inputs and level CRPS will not do it [inferred].

## 2. Findings

**F1. Little repeatable signal is left in the mean** (`headroom.py`, `headroom2.py`). Tool: Haseman-Elston regression from genetics. Take standardised errors of pairs of cases that share something (station, season, date). The mean product estimates the share of error variance the shared thing explains, without building a predictor. Rule set first: a jump is possible only if the share is >= 4 % with the CI above 2 %. **No cell passes.**

| Mean error, share in % | same station, b5 x DEV (36,912 pairs) | same station + season, b5 x DEV (12,540 pairs) |
| --- | --- | --- |
| u 0-1 / 1-5 / 5-12 km | +1.3 [.5, 2.5] / -0.3 [-1.4, .6] / -0.1 [-.9, .7] | about 0-1.5, upper CI <= 4.1 |
| u 12-18 km | +1.7 [.7, 2.7] | +2.9 [.3, 5.3] |
| v 0-1 / 1-5 / 5-12 / 12-18 km | +.7 / +.1 / -.2 / -.1, upper CI <= 1.7 | 0-1 km: +2.1 [.1, 3.9]; others about 0-1.5 |
| T 0-1 km | +2.9 [1.3, 5.0] | +5.0 [1.1, 9.1] |
| T 1-5 / 5-12 km | +1.1 [.4, 1.8] / +1.1 [.2, 1.9] | about 0-1.5 |
| T 12-18 km | +3.0 [1.8, 4.2] | +3.8 [1.8, 6.1] |

- Size rule: explaining a share s more of the variance gives about s/2 CRPS.
- Check of the method: a planted 5 % station signal came back as 5.6 [3.8, 7.1], a planted 0 as 0.2. Cases < 1500 km and <= 1 day apart share +54.6 [16, 106] at T 12-18 km, so it sees real weather.
- **Daily index signal is not settled.** Pairs in the same zone, > 3000 km and <= 4 days apart (4,246 pairs) give -2.3 to +2.2, but with CIs of about +-5 to 8. A shared daily signal up to that size is not excluded. The <= 2 day version failed to find a planted signal (0.6 [-6.3, 6.7]) and says nothing.
- Spread errors repeat a little by station + season: u 0-1 +4.2 [2.2, 6.3], T 0-1 +3.8 [1.2, 6.5], T 12-18 +2.8 [1.3, 4.3], u 1-5 +2.7 [1.3, 4.1], v 0-1 +2.5 [.5, 4.3], v 5-12 +2.4; the rest <= 1.7.
- Limits: known stations only. b5 is in the fine-tune years, so its shares may be too low.

**F2. Does the main net use one correlation for all weather?** (`state_corr.py`). Cases split into thirds by the net's own spread. FAULT rule: gap between truth and members in (top third - bottom third) correlation >= .10, CI off 0. Seeds a and b agree.

| | gap at 2 / 5 / 8 km lag | with latitude removed |
| --- | --- | --- |
| u | .03 to .05: no fault | - |
| v | only 8 km: +.10 [.03, .18], borderline | .04 to .07 |
| T | +.13 [.08, .18] / +.24 [.15, .32] / +.13 [.03, .23]: fault | 2 km .08-.09, 5 km .11-.13 |

- T at 5 km lag by third: truth -.02 / .10 / .18, members .35 / .31 / .31. Most of the state part is latitude, which the dr.02 kernel already uses.
- Repair test (one re-order map per third against one pooled map; rule >= 1 % on the variogram or layer score, a and b): **FAIL.** p18/p1 -0.33 / -0.34, and +0.03 once latitude is removed; v variogram slightly worse (+.11 to +.18, CI > 0).
- The pooled map alone gives p18/p1 -4.6 [-6.1, -2.9]. That is the gain dr.02 already takes.
- Limit: a 4-band map cannot repair 2 km lags; tested on the stack before dr.26 / dr.01.

**F3. Is year noise learned as signal?** (`driver_shrink.py`; 538 DEV cases with >= 3 other-year cases at the same place and season). Slope of truth on the net's own year/day deviation; 1 = right, < 1 = over-learned.
- DEV: u .99-1.05, T .84-1.07, **v .62 / .52 / .48 / .52** (0-1 / 1-5 / 5-12 / 12-18 km; CI below 1 at 1-5 and 5-12). b5: v 1-5 .53 [.13, .97], u 5-12 .67 [.46, .88].
- So it holds for v, and not clearly for u or T. The signal is only 2-3 % of v variance, so repairing it is worth little: 30 % shrink gives v -0.13 to -0.28 (all ties), u +.04 to +.65, T 0 to +.7. Rule (>= 0.7 % in two cells): **FAIL.**

**F4. Station x season empirical Bayes** (`eb_station_scale.py`, fitted on b5). Scale: u 0-1 -.07, v 0-1 -.02 to -.05, T 0-1 +.23. Mean: u 12-18 -.10 to -.14, T 0-1 +.1 to +.2. All ties; rule (>= 1 % in a 0-1 km cell): **FAIL.** The 0-1 km signal in F1 is real but three years per station are too few to learn it. The first run had a centring bug; its log is kept and named so.

**F5. The station's own 1991-2020 climatology does carry it** (`clim_blend.py`, `clim_blend_2021.py`). See idea 1.

## 3. Ideas, ranked

### 1. Quantile blend of near-ground T with the station's own climatology. TESTED: PASS, known places only
- **Change:** a post step after the lapse map. `T' = T + 0.3 w(z) (C_sorted[rank(T)] - T)`; C = the station's 1991-2020 balloon draws (same count as the members), w = 1 up to 1 km, falling to 0 at 2 km. Member order is kept, so the joint shape changes little. No climatology at a place: leave T alone. Code to copy: `clim_blend.py`.
- **Mechanism:** the net gives grid-scale T. The balloon record holds the site's own inversion and valley effects, which F1 sees as a 3-5 % share.
- **Evidence (measured).** Rule set before this run: T 0-1 >= 1 % better with CI < 0 on a, b, c; same sign in both years; nothing else > 0.5 % worse with CI > 0.

| | a | b | c |
| --- | --- | --- | --- |
| T 0-1 km, DEV | -1.79 [-2.65, -.96] | -1.73 [-2.63, -.88] | -1.73 [-2.58, -.91] |
| T 0-1 km, 2022 / 2023 | -2.49 / -1.07 | -2.44 / -1.01 | -2.44 / -1.00 |
| hot tail T > q90, 0-1 km | -5.2 [-8.9, -2.2] | -5.2 [-8.8, -2.2] | -5.3 [-8.9, -2.3] |
| T 1-5 km | -.31 [-.50, -.12] | -.30 [-.49, -.12] | -.29 [-.50, -.10] |
| T 0-1 km, 2021 only (raw swap, 524 cases) | -1.88 [-3.05, -.82] | -1.89 [-3.06, -.85] | -1.89 [-3.07, -.85] |

- No scored T cell got worse. T variogram -.4 (CI < 0); surface-to-5 km layer score a tie.
- Placebo (climatology of the station nearest in latitude): T 0-1 **+10 %**. The gain is local; a wrong station does real harm.
- **Caveats.** The 30 % weight was not blind: an earlier pool test and my own F3 run had already shown a gain at 30 % on DEV. 2021 is the check on that, but it is a fine-tune year and used members without the lapse map. 853 of 1056 DEV cases have a full climatology; the others stay unchanged and count as zero.
- **Literature:** a linear pool of calibrated forecasts is itself not calibrated (Gneiting and Ranjan 2013, arXiv 1106.1638; Ranjan and Gneiting 2010; **search summary only**). I blend quantiles instead, which does not add spread through differences in the mean.
- **Closest ideas:** dr.21 shrinks only the u, v mean; this is T and the whole distribution. The 50/50 pool in `ceiling_analysis.md` covered all heights; this stops at 2 km. Closed 0r9 blended boundary-layer *height*. I8b aimed at new places.
- **Size and confidence:** T 0-1 -1.5 to -2 % at known places, 80 %. New places: 0.
- **Cost / risk / when:** CPU minutes. Cell most at risk: T 0-1 at sites whose balloon site moved or warmed. Before Grace. Like dr.21 it uses the test stations' own past, so report it beside the version without it.
- **Next killing test:** the same rule on top of dr.26 -> dr.01 -> dr.02 -> dr.11, not tested here.

### 2. Score joint T structure in training, not only in post. NOT TESTED
- **Change:** this supports an existing proposal and is not a new one (`breakthrough_lit.md`, sums and differences in the base loss; `lit_scoring_generative.md` idea 1; dr.08). Add fair CRPS on layer-mean T for 1-5, 5-10 and 12.5-17 km and on their differences.
- **Mechanism:** level CRPS does not see correlation across heights. F2 adds that the fault is nearly the same in every state, so one global term should be enough and a state-dependent noise matrix is not needed first [inferred].
- **Size:** T layer scores a few per cent beyond dr.02, level cells about 0 [guess], 35 %.
- **Rule:** p18/p1 >= 2 % better than the dr.02 stack with CI < 0 on two seeds, no level cell > 0.5 % worse.
- **Killing test:** a short fine-tune on one seed: T correlation at 5 km lag must fall from .33 to below .22. Needs the GPU. Cell most at risk: T 12-18.

### 3. Use the pair test as a gate before any new input
- **Change:** a procedure, not a model change. Before building an input or a mean correction, run `headroom.py` on the pairs that would share it. Go on only if the share is >= 4 % with the CI above 2 %.
- **Why:** it needs far fewer cases than learning the predictor. Golan et al., PMC4267399 (**read**, except the last part) gives the conditions; Kong and Valiant 2018, arXiv 1805.01626 (**abstract only**) shows explained variance can be estimated with too few samples to learn the predictor.
- **Best next use:** the daily-index question F1 leaves open. More same-date station pairs from existing balloons <= 2021 would narrow the +-5 to 8 %. CPU, about an hour [guess]. Kill: upper CI below 2 % closes daily hemisphere indices for that cell.

### 4. Shrink the v driver slopes. Low priority
- `v' = v - 0.3 (net mean - net mean averaged over other years)`. Measured -0.13 to -0.28 %, all ties; it failed the rule. Worth keeping only as a stronger penalty on the v linear slopes if the net is retrained anyway.

## 4. Killed

**By a test here**
- State-dependent noise or re-order matrices for the main net (F2).
- Station x season empirical Bayes for mean and scale (F4).
- Partial pooling of drivers for u and T, and pooling the net with its own other years (F3; the pool is mostly +.5 to +1.2 % on u and T).

**By earlier results in this folder**
- Reweighting members with a classifier, the same step as particle-physics unfolding: +1.8 to +2.1 %.
- Stacking with ERA5 analogs: u and v 5-12 about -.5 %, T +.7 to +3.0 %.

**By argument only, not tested**
- Optimal transport, Schrodinger bridges, diffusion: they change how the distribution is reached, not what the inputs know. Level CRPS is bounded by F1; joint structure is idea 2.
- Vine or parametric copulas: the re-order step already takes measured ranks. Lerch et al. 2020, NPG 27:349 (**search summary only**) found the Schaake shuffle hard to beat.
- Extreme value theory: heavier tails are already closed.
- Conformal: it repairs coverage, and the global spread fixes are already near 0.
- Random matrix cleaning, volatility models: they aim at the correlation estimate or a scale per case; the neighbours (low-rank noise, dr.13, dr.16) are closed.
- Data assimilation: needs an observation of the day; see `innov_logs.md` for sounding updates.

## 5. Open questions

- Does idea 1 keep its gain on the full new stack, and by how much does it fall with a short station record?
- How large is the shared daily signal really? F1 cannot exclude 5-8 %.
- New stations: every number here is for stations in the balloon record.
- The too-rough / too-smooth member spread (within-case sd of log step size .93-1.16 against .61-.73 in truth, from `cross_domain.md`) was not attacked here.
