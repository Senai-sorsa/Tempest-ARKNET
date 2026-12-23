# What the logs say, and what the scores do not see (`innov_logs`, 2026-12-22)

CPU only. Scripts and logs: `scripts_innov_logs/`. DEV = 1056 cases, 44 stations, 2022-23, looked at, never fitted. Fits use 2019-21 cases with the judged station left out.
Marks: [M] measured, [I] inferred, [G] guess. Negative % = better CRPS. Cell order everywhere: 0-1, 1-5, 5-12, 12-18 km.

## 1. Bottom line

1. All work so far is worth -3.7 % mean CRPS against station climatology. About 57 % of that came with input changes, 22 % with the first balloon fine-tune, and 20 % with everything tried since [M; steps not one-lever].
2. Loss, step and learning-rate tuning has run out: v 5-12 km has never improved by more than 0.7 % in 716 comparisons.
3. The large gap is not in the unconditional score. **Giving the trained net the station's last balloon, by a small matrix after sampling, cuts CRPS by 34 % at 12 h and 19 % at 24 h** [M].
   The global V3 tool cannot do this today. It is a new ability; it does not change the gate score.
4. About nine tenths of that gain comes from the balloon, not from the net: the same step on station climatology gives -32 % and -18 %.
5. The net's own link between the lower air and T 12-18 km is wrong, so it cannot pass low-level news upward by itself. No gate cell sees this.

## 2. Findings: the record

### 2.1 Where the gain came from [M, `timeline.log`]

Same 1056 cases, paired by case. Consecutive rows differ in **more than one setting**, so this dates the gain; it does not prove a cause.

| Milestone | Mean of 12 cells vs station climatology | Step | Cells that moved most in the step |
|---|---|---|---|
| `t1_base` | -0.05 | | |
| `t37_vortex_am` (vortex and daily inputs) | -1.48 | -1.48 | T 12-18 -7.3, T 5-12 -2.6, u 12-18 -1.8 |
| `t43_am_daily` | -2.13 | -0.66 | u 12-18 -1.5 |
| `i5f_ft` (balloon fine-tune) | -2.94 | -0.83 | u 0-1 -3.3, T 0-1 -2.4, v 0-1 -1.8 |
| `ra78h_tz1k` | -2.98 | -0.03 | T 0-1 -0.9 |
| `gx22le_s100` | -3.18 | -0.21 | u 0-1 -0.6, u 1-5 -0.7 |
| `gxs_stkC_s100` | -3.42 | -0.24 | T 0-1 -0.9, v 0-1 -0.5 |
| `gxs_lr4nf4k_s100` | -3.56 | -0.13 (two steps) | T 5-12 -0.6; T 12-18 +0.9 |
| 3-seed mean swap, then post stack | -3.66 | -0.09 (two steps) | none above 0.2 |

The post stack changes structure and tails, which this CRPS table does not show. dr.01, dr.02, dr.11, dr.26 are not in it.

### 2.2 Which kinds of change gave a jump over 2 %

- Scan of `results.jsonl`: 716 comparisons with all 12 cells [M, `ledger_jumps.log`]. Paired by case, often several settings apart.
- The 205 (u 0-1) and 177 (T 0-1) comparisons better than 2 % are nearly all **one jump counted again**: old base against every later fine-tuned model.
- What the real jumps share (this scan and `forensics_what_worked.md`): they changed **what the net is told or what it aims at** (inputs, balloon targets, departure bank), or imposed structure directly. None was a loss weight, width or optimiser change.

| Class (LEDGER_REPORT) | Pairs | Gated | PASS / TIE / FAIL | Ever over 2 % on a CRPS cell |
|---|---|---|---|---|
| training (loss, steps, lr) | 175 | 133 | 43 / 30 / 60 | none found; 158 small-difference pairs, none better than -0.5 % (`forensics_what_worked.md`) |
| post | 188 | 124 | 52 / 37 / 35 | not on CRPS; yes on structure |
| **data / inputs** | **34** | **0** | none | **yes** (vortex inputs, balloon targets) |
| arch | 8 | 6 | 0 / 2 / 4 | none found |

The input jumps came before the gate existed or were judged by earlier rules, so "0 gated" means no input change was put through the present gate, not that none was tested.

### 2.3 Effort against remaining error

Ceiling method: **no true ceiling is known.** "Room" is the gain from swapping half the members for the station's own past balloons (`ceiling_analysis.md`), a lower bound that holds at balloon sites only.
The last two columns are a different question: what is left once a recent balloon is known (section 3).

| Cell | Room at sites, % | One-lever pairs better, of 405 | Best ever, 716 scan | With 24 h old balloon | With 12 h old balloon |
|---|---|---|---|---|---|
| T 0-1 | **2.6** | 58 | over 2 | -25.8 | -33.4 |
| u 0-1 | **1.6** | 60 | over 2 | -9.4 | -22.4 |
| v 12-18 | 1.2 | 16 | -1.5 | -20.0 | -35.6 |
| v 5-12 | 1.0 | **2** | **-0.7** | -13.9 | -30.8 |
| v 1-5 | 0.8 | 7 | -1.2 | -12.6 | -25.9 |
| u 1-5 | 0.8 (CI touches 0) | 33 | -1.8 | -16.4 | -33.7 |
| v 0-1 | 0.7 (CI touches 0) | 73 | over 2 | -6.3 | -15.5 |
| u 5-12, u 12-18 | about 0 | 13, 16 | over 2 | -22.9, -27.1 | -40.6, -42.9 |
| T 1-5, 5-12, 12-18 | none shown | 18, 15, 19 | over 2 | -25.4, -23.6, -27.0 | -43.8, -42.0, -40.8 |

- "Over 2" for v 0-1, u 5-12, u 12-18 and T 1-5, 5-12 has a climatology file as the base of the best case, so it is not a gain between two nets. T 12-18 also reached it through the vortex inputs.
- Most-pulled levers (steps, lr, departure scales) mainly trade T against speed tails. T 12-18 got worse in 72 of 405 pairs and better in 19.
- v aloft has room only through **local climatology**, which no loss setting supplies. More loss tuning there is wasted.

### 2.4 Hardly tried, or dropped for a weak reason

- 97 code switches were never set in 114 V3 configs; 14 keys never moved (depth, balance_groups, crps_alpha and others). `weight_decay` only moved with other keys.
- Confounded closes, by the ledger's own note: seed-pool-recal, low-weight, wind-vec. Each still owes a run alone. ensemble-features was parked untested; the conv-head band-split arms never ran.
- **Never together in one config** [M, `lever_pairs.log`, 161 gx/gxs configs]: 97 of 136 lever pairs. The useful ones:
  - `cross_corr_weight` and `ssr_weight` were tuned at the old lr and step count; the present lr 4e-4 / 4000 steps never saw another dose of either.
  - `patch_es` with any other dose of `step_weight`, `cross_corr_weight` or the variogram weights.
  - T was taken out of the cross-band loss (`cross_vars = [u, v]`) because T tails got worse at the old settings (MASTER_PLAN 0jl, 0js).
- I would not run these as a grid. The record says such changes give well under 1 %.

## 3. Findings: what the scores do not see

| User need | In the code now | Scored? |
|---|---|---|
| Correlated profiles in time and along a track | yes: `GlobalAtmosphere.sample(chain=, noise=)`, `tempest_arknet/corridor.py` | not in the gate |
| Joint density, ballistic wind, landing spread | yes: `rocketry.py` | ballistic-wind score is an open idea with no pairs |
| Gusts and small-scale turbulence | yes: `tempest/gust/turbulence.py`, `subgrid.py`, a gust law in `api.py` | gust law on its own data |
| Rare-event probability | yes: `certify.py` (tail_prob, subspace_ce, subspace_is) | not in the gate |
| Update on a surface report | yes: `observe_pad` (one 10 m reading), METAR in `nearterm.py`, fades by 300 m | DEV inversion cases |
| **Update on an earlier or partial sounding** | **not in the global V3 tool.** Old plan item (F5 / R2, archive), never built for it | no |
| Is a draw right **given** its lower part? | no | **no** |

### 3.1 Test 1: the station's own earlier balloon [M, `sounding_update.log`, `sounding_followup.log`]

Rule set before the run: mean of the 9 cells above 1 km at most -10 %, each at most -5 % with CI < 0, no cell worse, 90 % range covering 0.86-0.94 in every cell.

| Age of balloon | Cases | u | v | T | Mean |
|---|---|---|---|---|---|
| 12 h | 886 | -22 -34 -41 -43 | -16 -26 -31 -36 | -33 -44 -42 -41 | **-34.0** |
| 24 h | 991 | -9 -16 -23 -27 | -6 -13 -14 -20 | -26 -25 -24 -27 | **-19.2** |
| 48 h | 977 | -1 -5 -8 -12 | -1 -2 -3 -4 | -10 -7 -10 -15 | -6.5 |
| 72 / 120 / 240 h | | | | | -2.7 / -1.0 / 0.0 |

- All CIs are below 0 at 12 and 24 h. **12 h: PASS. 24 h: strict FAIL on one cell** (u 12-18 covers 0.85, limit 0.86).
- Cause: the spread factor assumed unit variance. Using the residual size from the 2019-21 fit gives 0.87-0.91 in all cells, and no cell moves by more than 0.2 %. This repair was chosen **after** seeing DEV.
- **Check of the repaired form on other cases** (`sounding_check_2021.log`; same rule, set first; fit 2019-20, judge 2021, station left out): **PASS at both ages.** 12 h -32.5 % (413 cases), 24 h -17.4 % (487), 48 h -6.0 %; coverage 0.87-0.91. At 24 h v 0-1 only ties (-0.8). Limit: the net itself was trained on years up to 2021.
- Same gains on the final post stack members: -33.9 % and -19.2 %. Speed above the station's q90 (twCRPS): 12 h -11, -16, -23, -32 %; 24 h -5, -8, -10, -17 %.
- Shape of the profile improves too: variogram misfit at 24 h u -17, v -3, T -29 %.
- What the net adds over station climatology with the same update (paired): 12 h -3.2 %, 24 h -2.0 %; T 12-18 -10.3 and -7.7 %. Near the ground it adds nothing (CIs cross 0).
- Using only the chain's present 57 h memory, nothing fitted: -28.7 and -16.2 %, but coverage falls to 0.70 near the ground.

### 3.2 Test 2: only the lowest part of the same balloon, judged 5-18 km [M]

| Seen | Gain matrix from | u 5-12, 12-18 | v 5-12, 12-18 | T 5-12, 12-18 | Coverage |
|---|---|---|---|---|---|
| below 3 km | balloons | -18.5 -5.9 | -16.4 -5.6 | -11.5 -4.6 | 0.85-0.88 |
| below 3 km | the net's own members | -16.8 -4.2 | -14.0 -2.3 | -7.5 -0.2 | 0.80-0.85 |
| below 5 km | balloons | -33.5 -10.2 | -31.5 -10.9 | -23.9 -6.5 | 0.85-0.89 |
| below 5 km | the net's own members | -30.1 -8.0 | -28.5 -4.4 | -19.6 **+1.7** | 0.78-0.85 |

- Rule (the net's own members reach 70 % of the balloon-fitted gain, no cell worse): **FAIL**, on v 12-18 and T 12-18.
- First run let the judged band include the seen 5 km level, which flattered it. The table is the corrected second run (`H < top`); the verdict is the same.
- Cause: T 1-5 km against T 12-18 km correlates -0.44 [-0.52, -0.37] in balloons and -0.07 in members; T 5-12 against 12-18 is -0.32 against +0.13 (`cross_coupling.log`).
- This confirms, by another route, the missing see-saw in `breakthrough_lit.md` and `lit_scoring_generative.md`. New here: it was weaker before the fine-tune too (`t1_base` -0.28), it fell from -0.20 to -0.06 between `i5e_base` and `i5f_ft`, and it **costs conditional skill** (`coupling_history.log`; its `dev_clim` line is invalid because of missing values, ignore it).

## 4. Ideas, strongest first

### 1. `observe_profile`: update the draws on a recent sounding (new ability)
- **Change.** z = (old balloon - m) / s, with m, s the member mean and spread; x' = m + s (z K + r e), e = the member's own standardised deviation, r = residual size from the fit. K = one ridge matrix (132 x 132) per lag of 12, 24, 48 h. New opt-in next to `observe_pad` in `tempest/output/stack_atmosphere.py`, about 60-100 lines plus a small file; default off.
- **Mechanism.** Weather persists for a day or two; the net now ignores it.
- **Evidence.** Section 3.1 [M]. **Size.** -34 % at 12 h, -19 % at 24 h, -6 % at 48 h, nothing after 5 days; high confidence at balloon sites, unknown away from them.
- **Rule for the real build.** As 3.1, with the repaired spread, through the real api code with the net run at both times, on seeds b and c. **Kill** if any cell leaves 0.86-0.94 or the mean of the cells above 1 km at 24 h is weaker than -10 %. The offline form has already passed (3.1).
- **Most likely to get worse.** 0-1 km at 12 h (day against night: I compared the old balloon with the net at the new time; the product should run the net at both times).
- **Limits.** For dates with a live forecast, Mode F is the rival and was not compared. The clear uses are climate mode, past dates and sites without a feed.
- Before Grace: yes, no training. Closest existing item: `observe_pad`, one reading at 10 m.

### 2. The same update from a partial profile (lowest 3-5 km)
- **Change.** As idea 1 with K fitted on balloons for a few top heights. For a sounding still rising, or a wind profiler or tower.
- **Evidence.** Section 3.2, balloon-fitted rows [M]: 5-12 km -12 to -34 %, 12-18 km -5 to -11 %. No rule was set for this arm, so call it promising, not passed. Its coverage is 0.85 in the worst cell; the idea 1 spread repair was not tried here.
- **Kill test.** Fit 2019-20, judge 2021, as in the 3.1 check; coverage 0.86-0.94 and every cell above better with CI < 0. The ridge strength sat at the lowest value tried (0.03), so widen that grid first.

### 3. Score the draws given their lower part
- **Change.** Add test 2 (net's own members, 5 km seen) as a reported diagnostic beside the gate: share of the balloon-fitted gain reached, per cell. About 80 lines, half a minute on CPU.
- **Mechanism.** The gate scores levels and near-by differences, so a wrong 0-5 to 12-18 km link passes unseen. Anyone integrating over the whole column pays for it.
- **Evidence.** Share for T 12-18 is negative, v 12-18 0.40 [M]. **Size.** No direct CRPS gain; it shows which training change repairs the link.
- **Kill test.** Run it on the dr.02 temperature re-order. If the T 12-18 share does not rise above 0.5 although the plain correlation is repaired, the diagnostic is not measuring what I claim. Not run.

### 4. Move the training budget from loss settings to inputs and targets
- **Change.** No more one-lever loss, step or lr runs aimed at v 1-18 km. Next training slots go to (a) the T target above 11 km, where the splice breaks the see-saw, and (b) local climatology as an input or pool at balloon sites. No new data.
- **Evidence.** Sections 2.1-2.3 [M for the record, I for the advice]. **Size [G].** 1-2.6 % in T 0-1, u 0-1 and v aloft at balloon sites; likely nothing at new places.
- **Kill test.** One gated input pair on two seeds; stop if no cell gains 0.5 % with CI < 0.

## 5. Killed

- **Weighting or picking noise vectors to match a sounding**, at 100 draws: the median number of draws that still count is 1.0 [M]. A search with many more draws was not tried.
- **A fitted 132 x 132 memory for wind change over a launch window.** Rule set first: at least 3 % better than the present 57 h chain. Result -0.5 % (12 h) and -0.1 % (24 h), three to four T cells slightly worse [M, `pair_change.log`]. FAIL. It does repair coverage of the change (0.69-0.88 to 0.86-0.92 at 12 h), so the present chain is somewhat too narrow for launch-window changes near the ground.
- **Relying on the net's own covariance** for test 2: fails for T and v at 12-18 km.

## 6. Open questions

- Does the update add anything to Mode F? Forecast centres already use these balloons, so the gain should be far smaller [G].
- How fast does the gain fall with distance from the balloon? All tests used the same site.
- Does the dr.02 re-order raise the T 12-18 share (idea 3)?
- Not checked: final-stack seeds b and c, LEDGER sections 15-17, T tails under the update, anything above 18 km, literature (no web search made).
