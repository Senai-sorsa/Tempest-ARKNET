p="docs/ideas/forecast_research_2026-12-22/math_probability.md"
s=open(p,encoding="utf-8").read()
a=s.index("## 1. Bottom line"); b=s.index("## 2. Theorems"); c=s.index("Read: Wilkinson")
theorems=s[b:c].rstrip()
theorems+="\n| 23 | **Rubin, ignorable missingness**: if the gap depends only on things that are known, the rest can be used without modelling the gap | columns whose top is missing over high ground | yes: it depends on ground height and pressure | the tool need not refuse these places (test D) |\n"
theorems=theorems.replace("a test for free skill (test A1, A2) |","a test for free skill (test A1, A2: the property is broken, worth 1-2 %) |").replace("(test A3) |","(test A3: true only after a fitted factor) |")
read=s[c:].strip()
head=s[:a].replace(" (in progress)","")
new=head+"""## 1. Bottom line
1. **New ability, no training, passed: forecasts for high ground.** The tool refuses every column whose top is missing (13 % of the sample, 44 % of the cases above 1500 m). Fill the gap and the present net beats a locally fitted raw forecast by 9-12 % (u, v, T) and 17 % (RH), with 90 % coverage .89-.90.
2. **New output: "decide now or wait".** Computed from today's forecast alone it cuts the cost of a go / no-go choice by 10-13 % at the best price of waiting, 4-9 % around it. A simple rule of thumb gets part of that.
3. Served forecasts are not a martingale: they jump too much from run to run. Repairing it gives only 1-2 % CRPS, as already seen in training.
4. Place offsets give T -5 %, wind -2 % below 1 km at known places, almost nothing at a new place. No 5 % gain on a main score over all heights.

"""+theorems+"\n\n"+read+"""

## 3. Findings
Fitted on 2021, scored on 2022 (60 valid times), CRPS change in %, brackets = 95 % intervals over whole valid times. Truth is ERA5 everywhere; no balloon check was made.
**Sample used.** The shared memory lock stayed taken, so tests A and B ran on a thinned sample held small enough to need no lock (`thin.py`: every 4th level; A also every 2nd place; B at leads 1, 2, 3, 5, 10). A was repeated on the other places at other levels. The full-size runs were cancelled.

**F1. High ground is refused, and need not be (test D, `d_high_ground.log`; measured).** `tempest/output/global_forecast.py:263` raises an error when any forecast level is missing; `tempest/forecast/modeF_global.py:148` drops the same rows in training and scoring. Only levels from 14.5 km up are missing. Rule: >= 3 % better than the raw forecast with shift and scale fitted on these same places, for u, v, T at 0-12 km, coverage .86-.94. **Pass, for all three fills.**

| Fill "hold the last value", 0-12 km | u | v | T | RH |
|---|---|---|---|---|
| days 1-10 | -11.3 [-12.2, -10.4] | -12.0 [-13.2, -10.7] | -9.4 [-10.4, -8.3] | -16.6 [-17.2, -16.0] |
| days 1-3 | -4.9 | -6.3 | -7.9 | -15.8 |
| days 7-10 | -13.8 | -14.5 | -10.5 | -17.6 |
| 90 % coverage | .899 | .896 | .894 | .901 |

- Control: masking the top of complete columns costs 1-7 % against the true output with "hold", 0-2 % with "last value + mean step of places at that latitude". On the refused places the two fills score the same.
- T at 12-18 km gains nothing (+1.6 to -1.2 %). The filled levels themselves must not be served.
- The error text says training had no rows above about 3 km ground, so the net extrapolates in ground height there. Results were not split at 3 km.

**F2. Forecast revisions are predictable (tests A1, A2; `a_martingale_thin2.log`, `a_martingale_thin_other_half.log`; measured).** For a martingale, mean squared revision / fall in error variance = 1. Found: 1.3-1.7 at days 1-6, 2.4-3.9 at days 9-10 (u, v, T); RH 1.7-6. The best forecast steps back 15-20 % of the last revision at days 1-5, about 34 % at days 8-9.
- Gain, days 1-9, last three older runs: u -1.5, v -1.2, T -2.0 [-2.2, -1.8], RH -1.3; at days 7-9 T -2.6, u -2.0. T lands on the 2 % line in both halves (-2.01 each), u and v are below it. The algebra part measured the same thing independently (1-2 %). **Not worth a new input by itself.**
- Spread from the size of the last revision: -.15 to -.23 %. **Dead** (rule 1 %).

**F3. The forecast can predict its own next version, with one fitted factor (test A3; measured).** The parameter-free law is too narrow for one-day steps: coverage .80-.88 at days 2-7, .58-.72 for day 10 -> 9. **Fails its rule**, because of F2. Over longer steps it nearly holds (.90-.92 for u, v, T, .87-.88 for RH; day 5 -> 2 and 7 -> 3). The variant with one fitted factor per level and lead covers .90-.93 on every step and beats a fixed spread by 2-9 %. It was in the script before the run, but the rule named the parameter-free law, so count it as a variant.

**F4. Wait or decide (test A4; measured).** Event: wind component u above the place's 80 % value. Scrub costs a, a launch into the event costs 1, waiting costs c.

| Loss against the better fixed rule (always now / always wait) | c = half the mean worth of waiting | c = the mean worth | c = 1.5 x |
|---|---|---|---|
| day 5 or 2, a = .1 | -5.2 / -5.7 | -11.7 / -13.3 | -8.1 / -9.1 |
| day 5 or 2, a = .3 | -4.5 / -4.8 | -9.7 / -10.6 | -7.0 / -7.7 |
| day 7 or 3, a = .1 | -4.2 / -4.9 | -11.6 / -12.5 | -5.9 / -6.8 |
| day 7 or 3, a = .3 | -4.5 / -5.3 | -10.8 / -12.0 | -6.5 / -7.3 |

(first / second half of the sample.) Promised and real worth of waiting agree by fifths, promised up to 40 % too high at days 5 -> 2.
- **Passes the 5 % rule from c = 1 to 1.5, and about half the cases at c = .5.** "Middle range" was not given in numbers before the run, so read it as a partial pass.
- Against the rule "wait when the probability is near the limit", given the same share of waiting: -4 to -9 % at a = .1, only -1 to -2 % at a = .3. That rule borrows its share from ours, so it is a hard comparison.

**F5. Place offsets (test B, `b_stein_thin.log`; measured).** Days 1-3, 0-1 km: T -5.2, RH -4.4, u -2.1, v -2.4 (shrunk), against T -4.7, RH -3.9, u -1.6, v -2.0 unshrunk. Shrinking also turns losses above 1 km into zero change. Offsets of a random other place: +2 to +4 %. **Passes its rule (T, wind near the ground)** and agrees with `gap_and_faults.md` 3.3; count it once. **For a new place, estimated from neighbours: -.3 % at best near the ground** (the nearest sample place is 273 km away in the median).

**F6. Stable members by projection (test C, `c_cone_pilot.log`, 10 valid times, 66 places; measured).** Members move .3-.9 % closer to the truth, yet the T energy score is +.31 % worse on day 1 and unchanged on day 10. The reanalysis itself is unstable in 16 % of the layers below 1 km. **Dead in the pilot**; the 6-month run was not made.

**F7. Note for users of the shared sample.** `mu` and `sd` are missing at ALL levels for about 53 of 400 places, `err` only at the top. A comparison such as `abs(r) < 1.645 * sd` gives False there, so coverage looks like .78 instead of .91. My first run had this fault (`a_martingale_thin.log`: its A3 coverage and all of its A4 are wrong; use `thin2`). All results from this sample, except test D, leave out most high ground.

## 4. Ranked ideas
**1. Serve high ground** (changes what the tool can do). *Change:* fill missing top levels before the net, return only real levels, add a flag. *Evidence:* F1. *Kill test:* run, passed. *Cost:* a small change in `forecast_point`, no training; keep the refusal when a level below 12 km is missing. *Before release:* balloon check at stations above 1.5 km (<= 2023), split at 3 km ground. *Better later:* a mask input and a loss over valid levels only, so these rows are trained on. *Could get worse:* nothing where columns are complete. *Closest earlier idea:* none seen in the reports read for this part.
**2. "Decide now or wait" output** (changes the task). *Change:* from P(limit exceeded) and the sd table, report the worth of waiting until day x, and the expected range of the next forecast. *Evidence:* F3, F4. *Cost:* small, CPU only; use the fitted factor of F3. *Could mislead:* the worth is up to 40 % too high at short range. *Next test:* a limit on top wind of the column instead of one height. *Closest:* none in the ledger.
**3. Shrunk place table below 1 km.** F5; same as idea B in `gap_and_faults.md`. For new places only a net with terrain inputs could help.

### Sideline specs (need training or new data; sizes are guesses)
| Idea | Pass rule | Related |
|---|---|---|
| **Mask-aware net**: levels above the forecast top masked at random in training, loss on valid levels, high ground included | refused places >= 3 % better than fill "hold"; complete places not worse by .3 % | F1, sl.03 |
| **Run-consistent training**: two runs for one valid time in a batch, penalty on the part of the revision that is predictable | A2 ratio below 1.15 at days 1-6 and CRPS >= 1 % better with one run as input. Likely small: a single column cannot know the older run (entry 15) | F2, BR13b (closed) |
| **Members through a launch window**: hourly draws tied by an Ornstein-Uhlenbeck process, bridged between forecast steps | lag 1, 3, 6 h correlation of errors within .05 of the real ones; single hours unchanged | sl.04 (days, climatology) |
| **Daily drift alarm (e-values)** on the served coverage | on 2021-22: no alarm in 95 % of calibrated simulations; alarm within 60 days for the tropical T drift found in `gap_and_faults.md` 3.2 | tau-DACI |

## 5. Killed
- Projection on stable columns (F6). Spread from the last revision (F2). Parameter-free forecast of the next forecast (F3). Neighbour offsets for new places (F5).
- Older runs as a mean correction: real but 1-2 %, on the line; matches the closed BR13b.
- By argument only (table above): Tweedie, barycentre, Schrodinger bridge, extreme value limit laws, secretary rule, Benford.

Variants tried: A1 two, A1b one, A3 two, A4 two day pairs x two costs x five prices, B seven, C one, D three fills with and without a shift.

## 6. Open questions
- Does F1 hold against balloons, and above 3 km ground?
- Why do revisions overshoot: noise in the single forecast run (likely, it is not an ensemble mean) or the net? Not tested.
- Does the worth of waiting hold for limits on a whole column?
"""
open(p,"w",encoding="utf-8",newline="\n").write(new)
