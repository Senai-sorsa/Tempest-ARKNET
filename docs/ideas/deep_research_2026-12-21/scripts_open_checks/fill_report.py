p = "docs/ideas/deep_research_2026-12-21/open_checks.md"
t = open(p, encoding="utf-8").read()
R = {
"BOTTOM": """Two items leave a plan row that needs no training: the station-bank shrink (3.1) and the 16k base used only aloft (3.2).
Closed as proposed: dr.06 for mean skill, grid-climatology shrink with SD gain, cross-fit slopes (T1), conditional splice, dr.07 for gradient conflict.
Harmonics: u 12-18 gains on every split (-1.3 to -2.2 % squared error), but v 12-18 vanishes on unseen regions, so the pre-stated rule FAILS. Parked.
Hemisphere sign: the mean rule FAILS narrowly, but southern members turn the wrong way with height and present inputs do not capture it. Needs training (3.3); expect realism, not CRPS.
The lat/lon ruling for harmonics and for the hemisphere input is the user's.""",
"V2": "close in this form (kill rule met; one linear proxy)",
"ITEM2": """`s245_ridge.py 200000 year`: ERA5 rows <= 2021, 6 folds of 2-year blocks, slopes on 7 slow drivers x 160 random functions of the place and season inputs. Ratio = out-of-year / in-sample squared error. Rule from `frontier_scan.md`: stop if the ratio at 17 km is under 1.05.

| 17 km, CI over years | weakest penalty | strongest penalty (best out of year for u and v) | without slopes |
|---|---|---|---|
| u | 1.034 [1.027, 1.042] | 1.017 [1.014, 1.020] | 1.005 |
| v | 1.021 [1.017, 1.027] | 1.008 [1.007, 1.009] | 1.002 |
| T | 1.042 [1.032, 1.055] | 1.026 [1.019, 1.035] | 1.008 |

- All point values are under 1.05 at every penalty. Only the upper CI end of T at the weakest penalty reaches 1.055. At 13 km, outside the rule, T is 1.051 [1.032, 1.079] at the weakest penalty and 1.027 at the strongest.
- So in-sample residuals understate the unseen-year variance by at most about 4 %, or 2 % in SD, and by 1-3 % in variance at a sensible penalty (inferred from the ratios).
- This agrees with `theory_year_uncertainty.md`: error/spread is 1.22 in seen and 1.21 in unseen years, so the spread deficit is not mainly a year effect.
- The slopes themselves help out of year at 17 km: u -4.2 %, T -4.2 to -4.4 %. For v they do not help (+0.1 % or worse).
- Limit: a ridge fit stands in for the slope network, which may overfit years more.""",
"V4": "pre-stated rule FAILS on unseen regions; park, do not close",
"ITEM4": """`s245_ridge.py`, 200 000 ERA5 rows <= 2021, 11 heights. The flaw is fixed: harmonics have their own penalty, chosen on the other five folds, and "no harmonics" is an allowed choice. Every test row is in an unseen year; "cell" also hides random 10-degree cells, "region" hides 120 degrees of longitude x hemisphere. BQ is a control with the same number of extra columns and no place information.
**Rule written before the run:** harmonics beat both the present slope form and BQ, CI below 0 and <= -0.4 %, in u **and** v 12-18 on the cell **and** region splits, and no band is worse with CI above 0.

| squared error, harmonics vs present form | u 12-18 | v 12-18 | T 12-18 |
|---|---|---|---|
| unseen years | -2.17 [-2.40, -1.95] | -0.48 [-0.60, -0.35] | -1.11 [-1.24, -0.96] |
| + unseen cells | -2.03 [-2.39, -1.70] | -0.50 [-0.74, -0.27] | -1.15 |
| + unseen regions | **-1.28 [-1.63, -0.94]** | **-0.02 [-0.07, +0.02]** | **+0.27 [+0.06, +0.51]** |
| + unseen regions, vs BQ | -1.36 [-1.72, -0.98] | -0.02 [-0.07, +0.02] | +0.45 [+0.21, +0.70] |

- Two parts of the rule fail on regions: v 12-18 has no gain and T 12-18 gets worse. Inferred: the v and T gains are interpolation between neighbouring places, not a law that transfers.
- The u gain is robust and mostly tropical: on regions tropics -2.36 [-3.11, -1.61], NH -0.55 [-0.95, -0.14], SH 0.00 (harmonics never chosen). In the tropics u also gains lower down (1-5 km -2.64 [-3.37, -1.87]).
- The original estimate for u (-0.94 %) was therefore too low, and for v (-0.58 %) it does not hold on unseen regions.
- The effect on spread is negligible (log-spread target at most -0.11 %).
- **For the user's ruling on lat/lon.** For: ERA5 covers the globe, so in use no region is unseen and the cell or year split is closer to practice. Against: harmonics up to degree 6 are smooth functions of raw lat and lon, and the region split shows that part of the gain is place memory. An earlier trial with harmonics and SIREN fed to the whole network hurt T 12-18.""",
"V5": "mean rule FAILS narrowly; the turning residual is real; needs training",
"ITEM5": """**Can present inputs express it? (ERA5 ridge, unseen years and places.)** H1 adds tanh(lat/10) x functions of the present inputs; Q adds the same number of new functions without the sign; H2 lets the driver response depend on the sign. **Rule written before the run:** H1 vs Q or H2 vs A at <= -0.4 % with CI below 0 in any u or v band on the cell split.

| squared error, H1 vs Q | unseen years | + unseen cells | + unseen regions |
|---|---|---|---|
| u 12-18 mean | -0.37 [-0.52, -0.21] | **-0.36 [-0.64, -0.08]** | -0.73 [-1.12, -0.33] |
| turning product 100 / 500 m, all | -2.81 [-3.41, -2.24] | -3.38 [-4.34, -2.54] | -5.12 [-6.00, -4.15] |
| turning product 100 / 500 m, SH | -8.61 [-11.18, -6.60] | -9.02 [-12.76, -5.82] | -12.96 [-16.37, -9.87] |
| turning product 100 / 2000 m, SH | -4.48 [-6.04, -3.20] | -4.98 [-7.07, -3.09] | -7.10 [-9.30, -5.15] |

- **The mean rule fails:** -0.36 against a bar of -0.40. The region value passes the bar, but the rule named the cell split. No other u or v band moves by more than 0.06 % there. H2 gives at most -0.20 %. T is worse than Q by 0.9 to 1.7 %, so plain capacity is worth more to T than the sign.
- **The joint structure is a real gap.** The sign helps the turning product in all 6 folds of all three splits, in every zone. I added this target **after** writing the rule, so it is exploratory.
- Answer: yes for wind turning with height, and it matches the wrong-signed turning of southern members; no usable amount for the means.""",
"IDEAS": """### 3.3 Hemisphere-sign input (needs training; before Grace only if the user allows the input)
- **Change:** append `hem = tanh(lat / 10)` as the last conditioning column of the training store and the bench inputs (about 5 lines). **Step A**, one fine-tune at seed 100: the `gxs_lr4nf4k` config with `init_widen = true`, `init_widen_lr = 10.0`. **Step B**, only if A moves the turning but misses the rule: a new base with the column, then the same fine-tune, because the fault is already in the base.
- **Mechanism:** Coriolis turning is odd in latitude. Without the sign the network averages the two hemispheres, and the hemisphere with 16 % of the rows loses.
- **Pass rule (stated before any run), DEV, against the same recipe and seed without the column:** (1) the SH turning product of member departures, now -0.078, reaches at least +0.10 (truth +0.28), and its paired change has a CI above 0; (2) the NH product is no further from the truth; (3) the low-level energy score is not worse with CI above 0; (4) no gate cell FAIL. Confirm on two more seeds.
- **Size:** realism of southern low-level wind. CRPS is expected to tie, since rotating finished members did not improve it. Confidence medium for turning, low for any score. **Most at risk:** T 0-1. **Cost:** A is one fine-tune, B one base plus one fine-tune.
- **Limits:** the column leaks latitude within about 20 degrees of the equator, hence the ruling. A hard sign(lat) leaks less but jumps at the equator.
- **Closest rows:** s1.54 (boundary-layer prior with the sign of f) and RA28 (post-hoc rotation, CRPS-neutral). No `ideas.jsonl` entry covers this input.
### 3.4 Harmonics in the slope network only (parked, needs a ruling and training)
- **Change:** an opt-in path that feeds degree <= 6 harmonics to the slope network alone, about 15 lines in `model.py` / `train.py` plus a test, and a new base. The existing `geo_sh` switch also feeds the main network and is not the same thing.
- **Not proposed before Grace:** it failed its own rule. If the user allows it, the case is u only: crps u 12-18 better with CI below 0 on all three seed orders, tropics reported apart, T 12-18 not worse with CI above 0, no gate cell FAIL. **Ceiling:** about -0.6 to -1 % CRPS in u 12-18 (inferred, half rule). Variants not tried: degree <= 3, u-only output, zonal terms only.""",
"KILLED": """- T1, cross-fit slopes with out-of-year residual targets: 17 km ratio at most 1.042 against a stop line of 1.05. One proxy test, not 5-10 variants; reopen only if the slope network itself is shown to overfit years more.
- dr.07 (RH weight 0) as a cure for gradient conflict: no conflict at the start of the fine-tune.""",
"OPEN": """- User: do degree <= 6 harmonics, or tanh(lat/10), break the ban on raw lat/lon inputs?
- Does the trained slope network overfit years more than the ridge proxy? Not measured.
- Does a fine-tune with `init_widen` suffice to flip the southern turning, or does it need a new base? Not measured.
- Mirror augmentation (`symmetry_frames.md` 3.2 B) was not tested.""",
}
for k, v in R.items():
    assert t.count(f"@@{k}@@") == 1, k
    t = t.replace(f"@@{k}@@", v)
assert "@@" not in t
open(p, "w", encoding="utf-8", newline="\n").write(t)
