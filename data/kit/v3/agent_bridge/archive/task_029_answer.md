# Answer to task_029

answered 2026-12-25 15:10; check it before use

# task_029: strong winds poleward of 60 deg at 12-18 km (iss.51)

## 1. Answer
**Close the polar part of iss.51 as mostly reference and weather. There is no cure to build, so no blueprint.** The net does have a steady fault on its own training rows, but it is small: +.09 | +.02 m/s (12-15 | 15-18 km), against the +.31 | +.32 seen at the balloons.
None of the causes on your list explains the rest. The tropical part of iss.51 stays with `rtf12_base`.

## 2. Evidence
All on `mr16_base`, raw, 8 draws, CPU. "Excess" = mean of max(speed - q90, 0), net minus reference, in m/s, 12-15 | 15-18 km.

**B first: is the fault on the training rows?** Reference = the training target (ERA5 row + balloon departure on 70 % of rows), years <= 2018, q90 per 8 x 40 deg cell, about 24,000 rows per pole, ranges over years.

| rows | all months | local winter |
|---|---|---|
| north of 60 | +.081 [.010, .143] \| -.005 [-.114, .081] | +.144 [-.031, .275] \| -.025 [-.277, .179] |
| south of 60 | +.075 [.032, .110] \| +.041 [-.024, .101] | +.043 [-.055, .126] \| +.029 [-.108, .143] |
| 30-60 N | +.065 [.021, .104] \| +.052 [-.002, .107] | -.011 \| -.009 |
| within 30 | +.002 \| +.008 | -.024 \| -.049 |

So it is real at 12-15 km, small, no larger than at 30-60 N, and not separable from 0 at 15-18 km. (018 had winter +.17 | +.11 north of 60 on a smaller sample; the 15-18 km part does not repeat.)

**A. The suspects**

| suspect | test | result |
|---|---|---|
| few polar rows under `balance_groups` | share of rows against share of draws | ruled out: polar rows are drawn slightly more than their share (60-70 N .044 -> .059, 80-90 N .007 -> .008) |
| latitude hidden by `ignore_inputs` | excess per latitude band, 60 to 90 | not supported: no growth to the pole (N 12-15 km: +.09, .09, .06, .05, .09) |
| u/v frame near the pole | net sd / target sd per band | not supported: v is 3-4 % too wide in the north and 4-6 % in the south at 12-15 km, about the same at 60-65 as at 80-90; u is within about 2 % |
| that v width itself | v draws shrunk by 1/1.035 about their own mean (diagnosis only, not a cure) | small: training +.092 \| +.016 -> +.061 \| -.008; balloons +.312 \| +.320 -> +.276 \| +.291 |
| season link too smooth | excess per month | no steady pattern: N Nov-Dec +.17 to +.28, Jan-Mar +.05 to +.10 at 12-15 but -.13 to -.22 at 15-18 |
| vortex state the net does not see | winters 1991-2018 | **real, and it is weather**: see next |

**Weather.** North of 60 the winter excess varies between winters with sd .45 | .63. Winters split by ERA5 speed at 15-18 km: strong half -.14 | -.42, weak half +.44 | +.39. The net follows about half of the year-to-year swing (sd of yearly mean speed .44 | .65 against .88 | 1.27; gap against target speed r = -.90 | -.92). `vf50` is already an input.

**Three-year windows.** The balloon test takes q90 from the same three years it judges. I did the same on training rows (60-76 N, 40,000 rows, 26 windows 1991-2018): mean +.13 | +.08, **sd .10 | .14**, range -.06 to +.31 | -.14 to +.35. The three-year method alone adds about +.04 | +.06 to the all-year figure.

**Adding up**

| part | 12-15 | 15-18 |
|---|---|---|
| seen at the balloons, 2019-21 | +.31 | +.32 |
| launches that reach 18 km are the calmer ones (018, weighted back to +.17 \| +.10) | -.14 | -.22 |
| three-year q90 | -.04 | -.06 |
| steady net fault on training rows (of which v width about .03 \| .02) | -.09 | -.02 |
| left | +.04 | +.02 |

What is left is well inside one window sd. After the weighting, 38 % | 46 % of the training windows show as much excess as 2019-21.
At the balloons the excess sits in particular seasons: N Dec-Feb 2019 +1.16 | +1.77, 2020 +.71 | +.58, 2021 +.37 | +.84; N Jun-Aug +.12 to +.18 | +.04; N spring and autumn 2020 -.16 | -.58 (calendar years).

**C. Wording for closing the polar part of iss.51**
> Poleward of 60 deg: closed as mostly reference and weather. Of +.31 | +.32 m/s at the balloons of 2019-21, .14 | .22 is the calmer launches that reach 18 km and about .04 | .06 is q90 taken from the same three years. The net's steady fault on its training rows (<= 2018) is +.09 | +.02. The remainder is inside the spread of three-year windows (sd .10 | .14). Row share ruled out; hidden latitude and the polar frame not supported. Vortex state: strong winters -.14 | -.42, weak +.44 | +.39.

**Ceiling:** a perfect cure of the steady fault would move the polar excess by about .09 | .02. That is below what 2019-21 can show.

## 3. What could make it wrong
- The sum mixes sources: the calm-launch part comes from 018 on balloon rows, the other parts from grid rows. Treat the split as approximate.
- The 26 windows overlap, so about 9 are independent; the sd is rough. They cover 60-76 N only. 91 % of the polar balloon rows are northern, so the southern verdict rests on the training rows.
- The split into strong and weak winters uses the same ERA5 wind that the excess is measured against, so part of its contrast is built in. It shows size, not a missing input.
- I did not test whether a better vortex input would let the net follow more than half of the yearly swing. 018 found that the daily inputs do not remove the excess.
- **Discarded run:** my first pass over the training file had no year filter, and that file holds rows to 2023. It compared the net with its own training target only (no balloon, no score). Its net-against-target numbers are not used here; everything above was redone with year <= 2018. The row shares in the first suspect row are counts over the whole file. Worth a note beside the file: `_tle2018` in its name does not mean the rows stop in 2018.

## 4. Next experiment
None to train. One reading rule, on numbers you already make:
- **Pass rule:** a new arm is blamed for polar strong winds only if its excess minus `mr16_base`, on the same launches, is above 0 with a clear 95 % range, and a second seed agrees. The absolute polar excess is a report line, not a gate.
- **Reopen if:** the excess weighted for calm launches goes above +.34 | +.36 (window mean + 2 sd).
- `rtf12_base` read this way: -.017 | -.005 against `mr16_base` poleward of 60, so neither harm nor cure there. Judge it on the tropics.
