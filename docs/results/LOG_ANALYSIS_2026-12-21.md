# Log and research analysis, 2026-12-21

Analysis only: no training, no gate, no GPU. Sources: 19 reports in `docs/ideas/deep_research_2026-12-21/` plus checks by the main session
(`scripts_main/` there). **Checked** = re-run or read in code by the main session. **Report** = from one report, not re-checked.
Numbers are CRPS change on DEV 2022-23 for seed orders a / b / c, CI over stations. They are not gate results.

## 1. Main result: members miss the temperature see-saw

When the troposphere is warmer than expected, the lower stratosphere is usually colder. The truth shows this (correlation -0.47 between
the 5-10 km and 12.5-17 km T errors). Members show -0.03 / -0.02 / -0.07. **Checked.**

- No gate cell sees it, because each cell scores T one height at a time or over small steps.
- The product does see it: `tempest_arknet/api.py` gets pressure and density from each member's own T column. Member spread of
  p(18 km)/p(1 km) is too wide (error/spread 0.71-0.73). **Checked.**
- Likely cause (inferred): the anchor splice above 11 km adds a stratosphere drawn independently of the troposphere below it. The frozen
  base has only part of the link (-0.14), so a gain fitted on the base cannot restore it. It must be fitted on balloons up to 2021.

**Fix without training (checked).** Re-order T members at each height with a 4-band map per latitude zone. Values at each height do not change.
Fitted on 2019-21, scored on 2022-23 at stations left out of the fit:

| cell | a | b | c |
|---|---|---|---|
| p18/p1 CRPS | -6.20 [-8.63, -4.20] | -6.41 [-8.94, -4.33] | -6.08 [-8.56, -4.04] |
| p12/p1 CRPS | -0.29 [-0.50, -0.09] | -0.23 [-0.40, -0.07] | -0.24 [-0.43, -0.08] |
| p18/p1 error/spread | 0.71 -> 0.96 | 0.71 -> 0.96 | 0.73 -> 0.96 |

Member correlation becomes -0.41 / -0.42 / -0.42. Column-mean T improves 2.5-2.7 % (a and b, on top of the blend in section 2). Single-height
CRPS is unchanged by design; vario T, minT and density at 12 and 18 km show no clear change. The gain is in pressure and layer-mean T.
The same map on u and v, alone or joint with T, gains nothing (joint energy +0.02 to +0.03 %): closed.

**Fix in training (not run).** Regression splice with the gain from balloons: spec in `vertical_generator.md` section 3A.

## 1b. Side effect: unstable layers, and the fix

Share of member layers steeper than 9.8 K/km (order a, DEV 2022-23):

| | 1-5 km | 5-12 km | 12-18 km |
|---|---|---|---|
| sondes | 0.38 % | 0.21 % | 0.07 % |
| current stack | 2.6 % | 2.9 % | 1.4 % |
| stack + T re-ordering | 3.1 % | 3.8 % | 1.8 % |
| stack, or blend + T re-ordering, then convective adjustment | 0 | 0 | 0 |

The adjustment (isotonic regression of dry static energy per member, above 1 km) changes 45 % of the members and moves
no score by more than 0.06 % (orders a and b). It overshoots: sondes do hold a few such layers. The idea is not new: rows
0m8 and 0sj tested opt-in versions. What is new is that it must run after the T re-ordering. Plan row dr.11.

## 2. Second result: blend with the frozen base above 11 km

Half-and-half quantile blend of the 3-seed stack with `i5e_base`, ramping in over 11-14 km. **Checked**; the 50 % weight was not tuned here.

| cell (12-18 km) | a | b | c |
|---|---|---|---|
| T | -0.99 [-1.28, -0.68] | -0.99 [-1.23, -0.73] | -0.88 [-1.15, -0.61] |
| v | -0.41 [-0.66, -0.15] | -0.37 [-0.61, -0.12] | -0.32 [-0.54, -0.08] |
| u | -0.33 [-0.63, -0.04] | -0.27 [-0.58, +0.02] | -0.26 [-0.55, +0.03] |

minT -0.71 / -0.78 / -0.57 % and vario v about -0.14 %, all clear of 0. No cell is clearly worse. It stacks with the re-ordering.
It probably recovers a T loss that the fine-tune causes: about +0.9 % per seed, reported as "tie" because each CI just touches 0 (**checked** in the logs).
Cost: the base must ship as one more net.

## 2b. Third result: average the wind mean over two base nets

Every fine-tune seed starts from the same 8k-step base, so the 3-seed average cannot remove that base's own error. Using the mean wind of six
existing nets (three on the 8k base, three on the 16k base), with T left alone, on the full stack. **Checked.**

| cell | a | b | c |
|---|---|---|---|
| v 1-5 km | -0.36 [-0.63, -0.08] | -0.36 [-0.62, -0.08] | -0.35 [-0.61, -0.07] |
| v 5-12 km | -0.35 [-0.62, -0.06] | -0.35 [-0.61, -0.07] | -0.34 [-0.62, -0.06] |
| u 5-12 km | -0.47 [-0.78, -0.15] | -0.46 [-0.78, -0.13] | -0.44 [-0.77, -0.11] |
| u 12-18 km | -0.56 [-0.87, -0.26] | -0.55 [-0.86, -0.24] | -0.55 [-0.86, -0.25] |

u 0-5 km, vario u, jet maximum and layer-mean u also improve, about -0.3 to -0.5 %. No cell is worse, and the speed tail is not worse at any
height. These include the v cells that small training levers almost never moved (iss.01, iss.02).
The three columns use the same six-net mean, so they are close to one test, not three. The two bases also differ in length (8k and 16k steps),
so this does not yet show whether a second 8k base gives the same gain.

**Correction, 2026-12-22.** This mix fails its own rule: on 2019-21 the v gain is +0.02 / -0.01 %. On DEV, corrected for the credit that a larger
pool gets, u keeps -0.30 to -0.42 % and v is not significant. It is parked (dr.10). What holds up is the 16k base used only aloft (dr.26). One base per
seed would gain at most about 0.06 % (dr.06, closed).

**All three together** (superseded by the table in section 3) against today's stack (a / b / c): u 12-18 km -0.84 / -0.77 / -0.76 %, v 12-18 -0.46 / -0.41 / -0.37 %,
T 12-18 -0.99 / -0.99 / -0.88 %, speed tail 12-18 -1.00 / -0.84 / -1.03 %, p18/p1 -7.0 / -7.2 / -6.8 % (all CIs below 0).
The pressure gain comes from 0-30 deg (-13 to -14 %) and 30-50 deg (-11 to -12 %); poleward of 50 deg it is not clear. It holds in all four seasons.

## 2c. The gate's tail cells favour too narrow ensembles

`rebuild_exp.tails` takes each station's q10 and q90 from the same 24 or so cases it then scores. The threshold moves with the outcome,
so the score is no longer proper. Synthetic check (truth N(0, 1), 24 cases, 100 members), tail score against spread 1.0:

| ensemble spread | 0.8 | 0.9 | 1.1 | 1.2 |
|---|---|---|---|---|
| threshold from the scored cases (gate) | -2.5 % | -1.8 % | +3.0 % | +7.4 % |
| threshold from 36 other cases | +1.2 % | +0.2 % | +0.9 % | +3.0 % |

On real data (stations with at least 20 cases in 2019-21):

- 28 of the 113 FAILs found in the score logs rest only on tail cells. 23 of these fail again when recomputed; with 2019-21 thresholds 14 of the 23
  have no failing cell. One of the 14 compares two seeds of the same recipe.
- s1.107 (a), 12-18 km spread inflation, is among them on all three orders: tail changes of +1.8 to +2.4 % become 0.0 to +0.5 %, not significant.
- Our tail ratio to Earth-GRAM (order a, no CI) is below 1 in 10 of 12 cells with gate thresholds and in 12 of 12 with 2019-21 thresholds.
- The blend, the re-ordering and the wind base mix do not depend on this: no tail cell is worse with gate thresholds on a, b or c.

A gate that favours low spread may also have helped select nets that are under-spread aloft (guess, not tested). An agent report had listed
the threshold source as low severity; this check raises it. Spread factors are still not worth adding after the blend (dr.13).
Step now: print both versions (dr.12). Changing the gate rule is a user decision.

## 2d. Further checks of agent ideas (CPU, not gates)

- **Old sparse soundings teach smoother winds.** Same station, month and hour; 612 stations. Step variance in sparse against dense station-years:
  u 0.85 and v 0.78 at 1-5 km, 0.89 and 0.81 at 5-11 km; level variance is equal (0.98-1.02). Sparse years are also more bursty (excess kurtosis
  of high vertical modes about 1.8 against 0.9). But raw `gxs_lr4nf4k` s100 and the order-a stack already have 7 to 24 % more step variance than
  truth at 1-11 km, so removing the smoothing may not help the score. Parked (dr.17).
- **Remaining mean error is not linearly correctable:** a ridge correction fit on 2019-21 improves no CRPS cell and makes several worse (order a, dr.15).
- **Height-local Student-t scale:** no free gain when swapped in at sampling time (one seed, dr.16).
- **dr.09 with v measured poleward:** member v 1-3 km against T 0-1 km correlation goes from +0.06 to +0.24 (truth +0.28), scores stay flat (order a).
  It improves realism only. It supports a hemisphere-sign input, which is untested.
- **Agent ideas not re-measured and without a plan row:** tropics-only fade of the T departure near the ground; mean departure always, random part on the
  anomaly only; batch 8192 on `gxs_lr4nf4k`; RH off the trunk (after dr.07); 8 Student-t scales for T; joint u/v SimSchaake template;
  station-left-out row for fitted post steps. Details are in the agent reports.

## 3. What to do, in order (updated 2026-12-22; replaces the 2026-12-21 table)

The working queue with run order and commands is `docs/plans/V3_SPRINT_PLAN.md` §2.10 (s1.132-s1.152).

**A. No training. Gate these on nets we already have, in this order.**

| # | step | what it fixes | plan row |
|---|---|---|---|
| 1 | Print pressure, density, column-mean T and fair tail cells beside every gate | today's cells cannot see section 1 and favour narrow ensembles | dr.03, dr.12 |
| 2 | 16k base above 9-12 km, then the 50/50 base blend | u, v, T at 12-18 km | dr.26, dr.01 |
| 3 | T member re-ordering, then one lapse-rate cap | pressure spread; unstable layers | dr.02, dr.11 |
| 4 | Three noise matrices in the 19-34 km extension | profiles too jagged at 24-34 km | dr.28 |
| 5 | Shrink wind toward the station's own past (known stations only, reported apart) | u, v at 1-12 km | dr.21 |

Steps 2 and 3 were checked together with the rule set first (`scripts_main/full_post_stack.py`, DEV, 1056 cases). Change against today's stack:

| cell | a | b | c |
|---|---|---|---|
| u 12-18 km | -1.22 % | -1.00 % | -0.87 % |
| v 12-18 km | -0.53 % | -0.55 % | -0.40 % |
| T 12-18 km | -1.34 % | -1.33 % | -1.15 % |
| p18/p1 | -6.65 % | -6.95 % | -6.67 % |

No cell got worse. DEV has been looked at many times, so only the gate can confirm this.

**B. Training, base stage, before Grace.** dr.22 (clean the T departure) and dr.23 (layer score on T) as a 2 x 2 test, with dr.25 (stable target from
500 m) and dr.14 (conditional departure) as separate arms. They aim at the cause of the lost see-saw, which section 8 describes.

**C. Training, fine-tune stage.** dr.20 (one splice spec for u, v and T); dr.24 (paired anchor) is its alternative.

**Code for B and C is written and tested on CPU, but not applied:** `docs/ideas/deep_research_2026-12-21/pregrace_code_spec.md` (patch, 18 configs, 16 tests
passed twice). With the new keys off, training is bit-identical on CPU. Nothing was run on a GPU and no arm has a score. Order of runs:

1. dr.25: two fine-tunes, config only.
2. dr.22 (a) x dr.23 on the base, seeds 0 and 100: 8 bases, or 7 if `i5e_base` serves as a control.
3. dr.22 (b), only if (a) leaves the see-saw too weak.
4. Fine-tunes on the winning base, then the gate.
5. dr.20, then dr.24, then dr.14.

Traps: `--resume` accepts a run whose new keys changed, so every arm needs a new `--out`; a misspelt key only gives a warning; the frozen Grace kit
cannot run these rows; the weights 0.3 (dr.23) and 1.0 (dr.24) are guesses.

If B or C works, part of A may no longer be needed. Test A again on the new nets instead of assuming the gains add up.

## 4. Bugs and risks

| what | state | who |
|---|---|---|
| Grace job: `v3_grace_gx22le.slurm` has two configs. The shipped `--array=0-1` is fine, but with three seeds (`0-2`) tasks 1 and 2 would train the same config into the same output | checked | user (kit is frozen, s1.86) |
| Grace kit check skips config paths that do not exist; `code.tar.gz` has no stored hash; the kit trains the old recipe | checked | user |
| A stale `.resume` continues silently after a change of learning rate, init, loss weights or anchor settings: its check (`train.py:1340`) covers only steps, seed, members, rows and column counts | checked in code | before Grace: add a hash of the full config and the init file to the check; user re-freezes the kit |
| Splice loses variance over 11-15.5 km when the ramp weight is below the correlation; winds under-spread at 13-14 km (error/spread 1.09-1.25) | algebra checked, sizes report | dr.05 |
| T 14-18 km under-spread has a further unknown cause | report | open |
| `clim_2deg.npz` was fitted on 1991-2023 and feeds 51 inputs, so 2022-23 scores are not fully clean (effect probably small) | report | refit up to 2021 before Grace |
| SimSchaake picks different template days for u and v | checked; the gain did not repeat (energy -0.02 %, CI crosses 0) | no change |
| Gate tail cells use thresholds from the scored truth and favour too narrow ensembles (section 2c) | checked | dr.12; rule change: user |
| Ledger tools: init/seed pairs counted as training levers; changes under 0.1 % counted as "better" | report | tooling |

## 5. Directions

**Go:** links between heights, base-stage noise, checks on what users read (pressure, density), targets and information.

**Stop:** small config levers (158 pairs, median about 0, none better than -0.5 %), spread inflation, heavier or Gaussian tails, white
noise per height, pooled correlation maps, group DRO, year dropout, new architectures, wind re-ordering. Reports, except wind re-ordering (checked).

**Later, untested:** report-density input for old smoothed soundings; tail scale that varies with height; climatology shrink with local spread;
spherical harmonics in the slope net only (needs a ruling on the raw lat/lon ban).

## 6. User decisions

1. A2: prompt-audit findings 6 and 8.
2. Gate rule: the "no seed may be worse" veto gives 8 / 15 / 22 % false FAILs with 1 / 2 / 3 seeds (simulated, report). Proposal: test the seed mean.
   Tail cells: take thresholds from 2019-21 truth instead of the scored truth (section 2c), and look again at the 14 closed arms?
3. s1.86: re-freeze the Grace kit with the fixes in section 4 and the new recipe.
4. s1.35: IAGOS account.
5. `ALL_EXPERIMENTS.md` line 358 has absolute Earth-GRAM scores and is already on the pushed branch. Replace with ratios?
6. Raw lat/lon ban: does it cover spherical harmonics in the slope net?
7. May wind and T use ERA5 of days t-9 to t-5, as `vf50` does (dr.33)?
8. ~~Apply the pre-Grace patch (section 3 B, C)?~~ Handed to another session by the user on 2026-12-22 (plan §2.10, s1.134). The Grace re-freeze stays the user's.

## 7. Limits

DEV 2022-23 has been looked at many times, and the CIs cover stations, not dates or training seeds. The three seed orders share the same three
nets, so they are not three independent repeats. The "report" items need a check before anyone relies on them.

## 8. Update 2026-12-22: causes found since, and corrections

- **Where the see-saw is lost (checked).** In the tropics it is already missing in the base-stage target: the random balloon departure has one sign over the
  whole column (correlation +0.59 between the two layers), and 54 % of its column variance is a fixed station offset. At 25-55 deg the target has it
  and the base does not learn it. So the splice (section 1) is only part of the cause. dr.22 and dr.23 replace dr.08.
- **Unstable layers at 300-1000 m** come from the same random departure: 0.5 % of balloon layers at 500-750 m pass 10.5 K/km, 9.0 % of targets, 9.2 % of members
  (iss.16, dr.25).
- **Error carried upward from 18 km.** The join at 18 km is fine. A better 18 km top changes the T spread at 36-76 km by only 1-4 %. The separate fault
  above it was one noise matrix for all weather, which made 24-34 km too jagged (iss.18, dr.28). Three matrices cut the 2 km step CRPS by 1.2-2.5 % at 24-30 km and
  1.5-5.1 % at 30-34 km on 2015 and 2019. The nets had trained on those years, so this confirms the noise structure, not skill on new years.
- **T 5-12 km:** no post step helps (at most 0.16 %). Only the training arms can.
- **u and v at 1-12 km: close to the limit of the present inputs.** On 2022-23 the stack ties a tuned climatology of each station's own balloons in u 1-5, v 1-5 and v 5-12 km,
  and beats it by about 1.9 % in u 5-12 km. Spread and shape cost at most about 0.2 %, and no unused slow signal was found. The v response to the daily indices looks memorised
  (dr.29, dr.30: small gains expected). Known stations gain about 0.4-0.5 % in v from their own past (dr.21). A stronger version of dr.21 missed its rule on a second ensemble mean.

### Innovation round (2026-12-22, CPU checks on 2022-23, no gates)

- **Largest effect found: use a recent balloon (dr.31).** Updating the draws on one balloon cuts CRPS above 1 km by 31-34 % when it is 12 h old and 18-19 % at 24 h (own station).
  From a station 300-600 km away it still gives 14 % at 24 h; beyond 1500 km nothing. It is a short-range forecast from one sounding, so it does not improve the climate mode, and Mode F is far better when a forecast exists (last bullets below).
- **At places without a station** several nearby balloons together give -19.6 % (12 and 24 h old) and -12.6 % (24 and 48 h old). The preset rule asked for -20 and -12 %, so the first part is narrowly missed.
  Where the nearest balloon is over 800 km away the gain is only 2-5 %, so oceans and much of the south gain little.
- **Largest effect without a balloon: last week's global flow (dr.33).** u 5-12 km -1.3 %, u and T 12-18 km about -1.9 %, v nothing. Confirmed on a second ensemble mean. It needs a user ruling on recent ERA5 input.
- **T below 1 km at known stations (dr.34):** about -1.75 % from the station's own old soundings.
- **No maths tool gives a jump in climate mode.** For wind at 1-12 km the repeatable station signal still unused is 0-2 % of the variance (dr.36). A large step has to come from new information about the day.
- **A fault no gate cell sees (iss.19, dr.35):** the upper part of a draw hardly depends on its lower part.
- **The flow patterns do not pass on the full post stack.** The gains at u 5-18 km and T 12-18 km stay (-1.2 to -1.9 %), but the warm tail of T at
  5-12 km gets 1.9 % worse on all three draws, so the rule set before the run fails (`scripts_main/flow_on_stack.py`). dr.33 stays parked.
- **Independent review of both (`flow_shift_review.md`).** Flow patterns: no leak, real new information. With 80 patterns instead of 20 the rule is met on all three draws
  (u 12-18 km -2.6 %, T 12-18 km -2.4 %), but weakly, and not blind to DEV. The clean next arm is the wind shift only. Station blend below 1 km: holds (about -2.4 %), but
  most of it comes from 2022, it must run before the lapse cap, and it still adds too steep layers near the ground.
- **Members lack the tie between wind and temperature (iss.20, dr.37), and the cause is known.** Warm air near the ground comes with poleward wind: +.29 in balloons, +.32 in the base's training targets,
  only +.10 in the base's members. The loss has no pair across variables. The fix is a few more pairs in `cross_corr`. It helps joint structure, hardly the level scores.
- **Ideas from other fields gave no jump (`innov_outside_fields.md`).** Predictable components: 0.00 %. Balance repair after the fact: no better than its control.
- **Recent flow does not predict spread or shape (`innov_flow_spread.md`),** at most 0.1 %. The place's own values of 5-9 days ago may still add 0.2-1 % to the mean for u and T (dr.38, ERA5 only).
- **The balloon update is for calls without a forecast (`observe_profile_spec.md`).** 61 cases of 2023 at 24 h, against climatology: Mode F -63 %, own balloon 12 h old -34 %, 24 h old -21 %, V3 alone -1.4 %.
  On top of a forecast it adds about 2 % (stand-in, not Mode F). A draft patch exists and is not applied: coverage is slightly low in 3 of 9 situations.
- **To check: fixed T offsets per station in Mode F (dr.39).** On the stand-in a small table cut T CRPS by 12-30 %. Mode F may already remove this.
- **The wind-temperature tie has a tested patch (`scripts_tie_patch/`), not applied.** With the weight at 0, training is unchanged. No arm has been trained, so its effect on scores is unknown.

### Where this leaves the search

No Student-t-size gain was found for the climate mode. The largest climate-mode effects are p18/p1 (about -6.7 %, post stack) and last week's flow (1-3 % in upper wind and T, weak pass, needs a ruling).
What the present inputs still allow in wind at 1-12 km is small, so larger steps need information about the day. The pre-Grace training arms (dr.20-dr.25, dr.37) fix faults found in the code and logs; their size is unknown until trained.
