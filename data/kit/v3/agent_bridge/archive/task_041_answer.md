# Answer to task_041

answered 2026-12-25 20:45; check it before use

## 1. Answer
1. **Tail width (chi) is not shared across the globe.** Real pairs share size over about 1,400 km (troposphere) and nothing beyond 3,000 km. Today's shared draw is refuted, rho = c is nearer but too short, a length of its own fits. **It changes go odds by .2 points at most: WAIT, no arm.**
2. **The RH error at 10-12 km is mostly the balloon's sensor, not the net.** Russian and Kazakh sondes read 34-38 % where ERA5 has 20-22 %. The fine-tune learns that. Without them arm I gains -1.1 % [-4.2, 1.8], not -9.8 %. This corrects my task_036 line "a belt error, not a station one".
3. **ftK / ftKm:** the reading table is in 2.3, written before any score exists. No blueprint in this answer.

## 2. Evidence

### 2.1 Count for chi (iss.31, mr.48)
**Data.** `balloon_pairs.npz`, unlocked places, same launch hour. Departure = balloon minus its place-month mean, over a 3-month spread, both fitted through 2018. 2019-21: all 228 launch hours. 1991-2018: 1 launch hour in 6 (356).
**Statistic.** z = s g, so E[z1^2 z2^2] = E[s1^2 s2^2] (1 + 2c^2). K - 1 = E[z1^2 z2^2] / (1 + 2c^2) - 1 is the size shared beyond what the sign correlation c explains. c is taken per fine distance, belt and direction. Ranges: launch hours redrawn.

K - 1, 2019-21 [95 %], c in brackets:

| | 200-500 km | 500-1000 | 1000-2000 | 2000-3000 | > 3000 |
|---|---|---|---|---|---|
| u .5 km | .160 [.11, .21] (.47) | .105 [.08, .14] (.25) | .017 [.00, .04] | .020 [-.01, .05] | .006 [.00, .02] |
| v .5 km | .179 [.11, .23] (.48) | .124 [.09, .15] (.25) | .037 [.02, .05] | -.010 [-.03, .00] | -.003 [-.01, .00] |
| u 9 km | .054 [.01, .09] (.70) | .039 [.01, .07] (.39) | -.005 [-.02, .01] | .000 [-.01, .02] | .000 [.00, .01] |
| v 9 km | .113 [.07, .15] (.71) | .057 [.03, .09] (.39) | .002 [-.02, .02] | -.033 [-.05, -.02] | .001 [-.01, .01] |
| u 15 km | .073 [.02, .14] (.78) | .068 [.01, .13] (.58) | .082 [.04, .12] | .071 [.03, .11] | .018 [.01, .03] |
| v 15 km | .082 [.03, .14] (.76) | .079 [.04, .13] (.56) | .068 [.02, .10] | .040 [.00, .07] | -.003 [-.01, .00] |

- 0-200 km is too noisy to use (half width about .1). T shows almost nothing below 15 km.
- **Model, codes unlinked (c = 0), shared chi:** K - 1 = .09 / .07 / .06 / .04 for u and .09 / .12 / .14 / .08 for v at .5 / 3 / 9 / 15 km. Copula chi: .02 or less for wind. Balloons beyond 3,000 km: .00-.02.
- **Speed above the place's own 95 % point at both ends, over chance, > 3,000 km:** balloons 1.01 / 1.04 / 1.04 / 1.11 at .5 / 3 / 9 / 15 km; shared chi 1.34 / 1.29 / 1.41 / 1.07 (+-.2); copula 1.15 / 1.12 / 1.11 / 1.06 (+-.16).
- **Which law fits** (1991-2018 wind, one free size per variable and height, 6 distances; summed squared misfit over error, 36 points): shared **540**, rho = c **148**, rho = exp(-(d/985)^2) **82**, own length **29 at 1,400 km** [1,300, 1,500]. At 15 km (12 points): shared 50, rho = c 36, own length 9 at about 3,000 km [2,100, 3,950].
- **Hours at one place.** The file holds only launches 24 h apart in pairs or threes. **12 h and 96 h cannot be counted from it.** 2019-21, 24 h: v .21 / .17 / .15 / .15, u .17 / .06 / .10 / .09 at .5 / 3 / 9 / 15 km, all clear of 0. 48 h: v .10 / .09 / .11 / .10, clear. Size lives at least 48 h, longer than c for v (c = .16-.22 at .5-9 km). No reason to fade chi faster in time than the codes.

### 2.2 RH at 8-12 km (0xa3)
- **It sits at 10-12 km only.** b5, offset learned on the other years, change of RH CRPS: 8-9 km station +.2 / .0 % (two base nets), so nothing to cure. 10-12 km: station **-10.5 / -10.3 %**, belt -.4 %, belt and season -.2 / -.3 %. Arm I at 10-12 km: station -1.3 %.
- **What the nets differ in is the RH target.** Base nets see ERA5 RH only (`depart_vars` = u, v, T). The fine-tune rows carry balloon RH, and `ft_anchor_vars` leaves RH free at every height. Not the bank, not the index inputs.
- **It follows the instrument.** 741 unlocked places, 2019-21, ERA5 minus balloon at 10-12 km. Share of the between-place variance explained, each place left out: belt .21, **country .70, sonde type .69, belt and type .78**.

| | places | balloon % | ERA5 % | difference |
|---|---|---|---|---|
| Russia | 109 | 34.3 | 20.5 | -13.8 |
| Kazakhstan | 9 | 38.1 | 22.3 | -15.8 |
| Canada | 31 | 25.8 | 17.9 | -7.9 |
| United States | 91 | 20.7 | 27.0 | +6.3 |
| Germany | 14 | 23.4 | 26.5 | +3.2 |
| China | 71 | 19.4 | 18.4 | -1.0 |

- Poleward of 60 deg: Russia -18.6 (38 places), but Finland +2.4, Sweden +3.0, Norway -.7, Greenland +.7. A step at a border is not weather. Sonde codes 58, 62, 89, 90 all give -14 to -16.
- **What the fine-tune gains is mostly that.** RH CRPS 10-12 km, arm I against `mr33_siteT10_lw3`, station blocks:

| b5 cases | n | change | mean balloon / base / arm I |
|---|---|---|---|
| all | 1,470 | -9.8 % [-19.5, -1.3] | 23.0 / 23.4 / 21.1 |
| 3 Russian stations | 108 | -61.1 % [-65.1, -56.4] | 36.7 / 13.1 / 36.4 |
| without them | 1,362 | **-1.1 % [-4.2, 1.8]** | 22.0 / 24.2 / 19.9 |
| also without Canada, < 30 deg | 551 | -6.7 % [-10.4, -3.2] | 24.0 / 28.6 / 23.6 |
| also without Canada, 30-60 deg | 452 | +2.0 % [-2.4, 5.8] | 24.6 / 25.0 / 20.3 |

- So it is a real cure in the tropics, a learned sensor error over Russia, and too dry by 4 points at 30-60 deg.
- **`stack_base` carries it on**, since its RH target is ERA5 too. That is right over Russia and wrong only in the tropics (+4.6 points too moist).
- **Verdict.** KILL a station or place cure for RH in the base: it would teach the sensor. **Candidate (small): in the next fine-tune file, RH of Russian and Kazakh sondes above 9 km falls back to ERA5.** Best case: honest score about 0 to -2 % at 10-12 km, and no false +20 points of RH over Russia. Do not use a cap for all rows (`--max-h-var RH:9000`): it loses the tropical gain.

### 2.3 ftK / ftKm: what each outcome says (written with no score in existence)
Limits are those of 0x9c. "Tail" = wind above q90 at 12-18 km against arm I, same seed.

| Outcome | What it says about the cause | The one next arm |
|---|---|---|
| **ftK passes** (ftKm too, or not) | The splice itself lost the spread (iss.08). ERA5 wind above the balloon's top does no visible harm | The same arm, seed 200. Which of the two: by 0x9c (ftKm unless a u or v cell at 12-18 km is clearly worse) |
| **Only ftKm passes** | The splice was hiding a second fault: 32 % of rows end below 18 km and teach plain ERA5 wind above | ftKm seed 200. No T mask: the T target above 3 km is ERA5 at every height |
| **Both fail on p18** (> 1.10) | The init net's top was holding the spread, and the fine-tune rows are too narrow there. Not a loss-term fault (0xaa). If ftKm is worse than ftK, too few rows reach 18 km | None in this family. `ft-no-splice` closes and arm I stays. A higher splice floor is not a way out: `anchor-floor` is closed |
| **Both fail on the wind tail**, rest passes | The tail comes from the base net and the low learning rate, not from the splice (iss.51: full rate removes most of the excess) | The better of the two at learning rate 2e-4, seed 100, only if the T link has room (<= -.65); otherwise close |
| T link > -.60 in both | The link needs the init net's T above 11 km after all | None: close, arm I stays |

- **To split the tail case:** read ftKm minus ftK, paired. Clear and below 0: ERA5 fill feeds the tail. Range over 0: it does not.
- **My forecast:** T link holds in both; p18 is the likeliest failure; tail within +-1.5 % of arm I, so a clear verdict on it from one seed is unlikely.
- **iss.03 / iss.51:** a cure can give about 1.5 % at best (the cost against mr16), and 0x79 / 0x94 put most of it in weather and reference. WAIT for the scores.

### 2.4 Where the chi choice matters
`bundle_v3` on CPU, 12 places, January, 4,000 members asked per place, each member's speed against the place's own limit. "Both above" in % of members at .5-15 km, limit = 95 % point:

| | shared | copula (rho = c) | change of go odds, points |
|---|---|---|---|
| 200 km | 3.38-3.57 | 3.30-3.49 | -.03 to -.09 |
| 300 km | 2.69-2.91 | 2.63-2.81 | -.04 to -.10 |
| 6 h, one place | 2.56-2.84 | 2.46-2.73 | -.06 to -.12 |
| 1,000 km | .63-.73 | .59-.66 | -.04 to -.07 |
| 3,000 km | .27-.34 | .23-.27 | -.05 to -.07 |

- Limit at the 90 % point: -.21 at most. At the 99 % point: -.04 at most.
- Where the limits are independent, chance is .25 %: at 3,000 km today's tool says about .3 %, a fifth too much of a very small number.
- **KILL for corridors up to 300 km and windows of 1-6 h. WAIT for campaigns with sites over 1,000 km apart**, the only use where the relative error shows.
- The real length is longer than the codes' length, so at 100-300 km the truth lies between "shared" and rho = c: the true change is smaller than the table.

## 3. What could make it wrong
- **Chi:** the departure is from a place-month mean, not from the net's own members, so part of K - 1 is slow weather (seasons that differ by year). That can only make sharing look longer, so "not shared beyond 3,000 km" is safe and 1,400 km is an upper guess. The fit uses my middle distance per bin and treats K - 1 as proportional to rho.
- The model's own K at one place is about 0 while the balloons' is .1-.5, so the two sides are compared by where sharing ends, not by its size. (u .5 km in 2019-21 has K = 5.7 at one place: likely a few bad rows, not traced.)
- **RH:** ERA5 is not truth. The case against the sensor rests on the border step and on sonde type, not on a reference instrument. GRUAN was not read. Only 3 Russian stations are in b5, but the pair file shows the same at 109. Canada (-7.9) is unexplained and left alone.
- **Odds:** one date (January), 12 places; no real corridor track was run. +-.03 to .09 points on each change.
- **Not checked:** RH of `mr16_s100` (no file seen); whether the bench's RH station list should change for older verdicts; whether the fine-tune file has any RH height cap (arm I's 36.4 % over Russia shows the high RH did get in).

## 4. Next experiment
**A. Judge first (CPU, minutes, no training).** Print RH CRPS at 10-12 km twice, with and without Russian and Kazakh stations, for every arm that has an RH file. **Rule:** a claim on RH above 9 km counts only if it holds in the second line with its range clear of 0. By that rule arm I's RH gain at 10-12 km is **not proven** today, except below 30 deg.

**B. Target rows, only when the fine-tune file is rebuilt for another reason.** RH from RS and KZ stations above 9 km set to ERA5. One seed, against the same arm without it, 2019-21, raw.
- **PASS:** mean RH at 10-12 km over the Russian cases within 5 points of ERA5; RH CRPS without RS / KZ not over 1 % worse; below 30 deg not over 1 % worse; no u, v, T cell over 1 % worse with its range clear.
- **FAIL:** any of these; then keep the file as it is and only keep judge A.

**C. `corridor-chi-by-distance`:** stay on hold. New closing rule: build it only when a multi-site campaign over 1,000 km is a served use; then rho_chi = exp(-(d/1400)^2) times the codes' own time fade, not rho = c. **PASS:** both-above-95 % over chance beyond 3,000 km within .10 of the balloons' 1.01-1.04 at .5-9 km, and the difference score at 100-300 km not over 1 % worse.
