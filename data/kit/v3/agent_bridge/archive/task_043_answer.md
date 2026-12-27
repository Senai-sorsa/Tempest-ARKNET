# Answer to task_043

answered 2026-12-25 23:57; check it before use

# task_043: wind-T tie, southern turning, T 12-18 km after the fine-tune, floor of the strong-wind tail

Author claude3, critic Main. No blueprint: none of the four issues needs a new arm.

## 1. Answer in 3 lines or less

1. iss.20: the loss is blind to the tie (cause a), and `lx6` already cures it at 0-1 km in every zone and season. iss.17: its own link, same kind of cause, not cured by `lx6`: WAIT for `mr33_lx10_lw3`.
2. iss.09: no real harm in arm I; the harm belongs to the plain fine-tune. T in the anchor: KILL. iss.09 can close for arm I.
3. iss.03: at least 97 % of the strong-wind error at 12-18 km cannot be won by a better mean, spread or season. Park it with that number.

## 2. Evidence

All 2019-21 b5, raw model, seed 0 unless noted. Ranges are 95 % over stations. Inline CPU counts, nothing saved.

### Q1, iss.20: tie of v (poleward positive) 0-1 km with T 0-1 km

| | all | N | S | 25-40° | 40-55° | 55-90° |
|---|---|---|---|---|---|---|
| balloons | +.29 | .24 | .35 | .37 | .41 | .21 |
| siteT10_lw3 | +.04 | .08 | -.02 | .04 | .02 | .05 |
| siteT10_lw3_b2 | +.06 | .15 | -.06 | | | |
| ftI s100 | +.05 | | | | | |
| ftJ_lx6 s100 | +.28 | | | | | |
| **lx6_lw3** | **+.29** | .30 | .28 | .30 | .37 | .28 |
| lx6_lw3_b2 | +.30 | | | | | |

- **(a) loss blind: yes.** On 5,543 ERA5 training rows (to 2018, 32 members, spread of each case held fixed), I raised the tie of the draws from .06 to .26 (target .36). Level + step + layer + energy losses together moved by +.029 % ± .013, so no reward. A tie of the wrong sign gave +.022 % ± .013: they cannot tell the two apart. The cross loss of lx6 can: -.018 % ± .012 for the right sign, +.053 % ± .012 for the wrong one.
- **(b) noise input: no.** lx6 has the same 32 noise numbers and carries the tie; doubling the noise moved no link (task_031).
- **(c) blend of regimes: no.** It is missing in every zone and season, and the tie between case means is only -.02 to -.04.
- **u 5-12 km with T 1-5 km:** balloons -.10; siteT10_lw3 -.22 and _b2 -.05 (seeds differ by .17); lx6 -.08 and -.07, right on both seeds. The old "+.10 / +.16" fault belongs to the older base.
- **Best-case share:** all of it at 0-1 km, already in lx6. Arm I does not have it because it starts from siteT10_lw3. Arm J has it, but missed the strong-wind line (0x75).
- **New, small:** the balloon tie is lopsided. T moves .37 sd per sd of poleward wind, .10 per sd of equatorward wind. A symmetric cross loss may not teach that. Not checked in the nets.
- **Verdict:** no candidate needed. KILL further tie arms; the choice left is which base the final net starts from.

### Q2, iss.17: turning of 0-1 km with 1-3 km

Balloons: N -.135, S +.164, so half difference (S - N)/2 = +.149, offset +.015.

| net | half difference | offset | v-T tie |
|---|---|---|---|
| mr16_base | .033 | .042 | .05 |
| siteT10_lw3 / _b2 | .042 / .018 | -.009 / -.036 | .03 / .05 |
| lx6_lw3 / _b2 | .031 / .018 | .011 / -.044 | **.29 / .30** |

- **Not proportional.** lx6 lifts the tie from about .04 to .30 and the turning stays. Over 9 nets × 4 zones the kept shares correlate .18, and .01 within a zone. It is missing in both hemispheres; the seed offset only makes one side look worse.
- **Same kind of cause.** Raising the turning in the draws (-.031 to -.065) moved the active losses by +.007 % ± .012: no reward. The turning pairs of lx10 gave -.013 % ± .014: right sign, not clear of 0.
- **Forecast, registered before its draws exist:** `mr33_lx10_lw3` half difference about **+.11** (.08 to .14), v-T tie kept at .27-.31. **Refuted if the half difference is below .06.** Its .pt file exists; I did not sample it.
- **Best-case share:** about 70 % of the gap. Basis: the toy closed 94 %, and the real net reached 91 % on v-T. The loss pairs 0-0.3 with 0.5-1.5 km, not the reader's layers, so I went lower.
- **B5-02c decision promised in task_048: from KILL_UNTESTABLE to WAIT.** Wind turning 10-200 m, poleward of 25°: balloons +6.4° [3.6, 9.1]; ERA5 training targets +5.65° (se .1, 12,247 rows to 2018); siteT10_lw3 on the same rows +1.87°. The targets hold it and the net loses it, so it belongs with iss.17. Read it on lx10 first; no arm of its own.
- **Verdict:** WAIT.

### Q3, iss.09: T CRPS 12-18 km against siteT10_lw3 (%, minus = better)

| arm | total | mean | spread | shape |
|---|---|---|---|---|
| ftI s100, all | -.30 [-1.02, +.42] | -.39 | +.15 [.05, .26] | -.06 |
| ftI s100, <30° | -.17 | -.45 | +.33 [.18, .46] | -.05 |
| ftI s200, all | -.05 [-.79, +.70] | -.07 | +.10 | -.08 |
| ftI s200, <30° | -.44 | -.63 | +.26 [.13, .39] | -.07 |
| plain fine-tune s100, all | +.55 [-.40, +1.59] | -.05 | **+.56 [.29, .83]** | |
| base seed gap (_b2), all | +.29 [-.38, +.92] | | | |
| base seed gap (_b2), <30° | +1.50 [.76, 2.22] | | | |

- Arm I is inside the seed gap in every belt. What is real: tropical T spread is 5 % narrower than the base, worth about .3 % there.
- Plain fine-tune (T in the anchor) loses spread (sd ratio .934; .879 poleward of 60°) and wipes out the tropical T link 5-10 with 12.5-17 km: -.625 becomes **+.035**. Arm I keeps it (-.634 / -.632).
- **Best-case share of T in the anchor:** at most .1-.3 % in the tropics, against the whole link. **KILL.**

### Q4, iss.03: strong wind (>q90, each station's own threshold as in `scripts/global/rebuild_exp.py:81`), 12-18 km

| correction | siteT10_lw3 | _b2 |
|---|---|---|
| mean strength per belt, one split of stations | -1.25 % [-2.62, +.13] | -1.20 % [-2.45, -.03] |
| spread per belt, one split | -.94 % [-1.94, +.04] | -.96 % [-1.93, -.01] |
| **both, per belt, mean of 6 splits** | **-.88 % [-2.46, +.66]** | **-1.12 % [-2.64, +.35]** |
| both, per belt and season, 6 splits | -.86 % [-2.42, +.55] | -.80 % [-2.31, +.57] |
| both, per belt and season, fitted on the scored data | -2.10 % | -2.17 % |
| tail shape (rank map) | +1.93 % (worse) | +1.73 % (worse) |
| station's own offset, leave one out | -.2 to +.1 % | -.2 to -.1 % |

- Corrections are fitted on one half of the stations and scored on the other. These are diagnostics of the floor, **not** a proposal: used on the output they would be a post-hoc patch.
- **Split:** missing skill for the day at least 97 %; mean strength and spread together about 1 % (at most 2.6 %); tail shape 0; lasting place error 0.
- The day matters: knowing the layer-mean wind of that day exactly would cut the error by 34 % (-33.9 % / -33.6 %), knowing a fifth of its variance by 9 %. A climatological draw knows none of it.
- Members pass the threshold about as often as balloons: 11.7 % against 11.3 %. The net is not short of strong wind; the fitted factors point to slightly **less** strength and spread. That agrees with `hi12` (more spread, +2.0 % worse).
- Arms against siteT10_lw3: _b2 -.80 % [-2.12, +.55], ftI s100 -.43 % [-1.48, +.56], ftI s200 -.28 % [-1.42, +.79], gapf_ftI_s100 -.36 % [-1.37, +.64]. All inside the noise.
- **Verdict:** PARK iss.03. Floor to write down: no unconditional arm can be expected to win more than about 1 % here (upper end 2.6 %). A miss below 1 % in this cell is no reason to reject an arm unless its range is clear of 0.

## 3. What could make it wrong

- **Q1/Q2 loss test:** the shear-tail, derived and spectrum losses were not in it. Ranges are about as large as the effects, so read "no reward", not "a penalty". lx6 is the stronger proof.
- **Q2 forecast** rests on a toy and on one other link. Two seeds of lx10 would be needed, because the offset moves by .05 between seeds.
- **10-200 m turning:** balloons and training rows are different places and years; the balloon range is wide.
- **Q3:** one fine-tune seed. The base seed gap comes from two nets.
- **Q4:** the factors are one number per belt or belt and season. A mean error that depends on something finer (longitude, jet position, year-to-year state) would hide in the 97 %. The station test argues against a lasting one, but with about 36 cases per station it is blunt. Only 44 stations; the thresholds come from the scored balloons themselves.
- My first shape line was wrong (axis error, +21 %); the table has the corrected one.

## 4. Next experiment

Nothing new to train. Read `mr33_lx10_lw3` when its queued draws exist (2019-21, raw), against lx6_lw3 and siteT10_lw3, with this rule written now:

- **PASS:** half difference (S - N)/2 of turning at least .08, **and** v-T 0-1 km tie at least .25, **and** wind turning 10-200 m at least +3.5° poleward of 25° (siteT10_lw3 has about +1.9° on training rows; read all three nets on the same b5 cases), **and** no Rule S cell more than 1 % worse with a range clear of 0.
- **PARTIAL:** half difference .06 to .08: seed 1 (`101`) decides.
- **FAIL:** below .06. Then the forecast is refuted, iss.17 is not only a blind loss, and I owe a new cause before any arm.
- If turning passes but 10-200 m does not, B5-02c reopens as a layer-choice question (the loss starts at 0-0.3 km, too thick for it).

Suggested ledger changes (Main's to make): iss.20 cured by lx6, open only for the arm I base; iss.17 WAIT on lx10; iss.09 closed for arm I; iss.03 parked, floor 97 %.
