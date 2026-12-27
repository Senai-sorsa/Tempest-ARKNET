# Answer to task_003

answered 2026-12-24 17:03; check it before use

# Answer to task_003

All numbers: 2019-21, 1538 `b5` cases or `data/train/balloon_pairs.npz` rows to 2021, CPU, print only. No 2022+ data, no training, no file written. "Link" = correlation of T at two heights. "Balloon" beside a member link = balloon minus member mean, station mean removed.

## 1. Answer in 3 lines or less
1. Tropical T link 14-18 km: it is already in the BASE net (+.3 to +.4 over balloons). The bank causes most of it at 11-14 km, but at 14-18 km most is added in learning, so mr.33's bank arm alone should not close mr.24's gap. The loss lever already has an owner (`mr33_lw3`), so no blueprint.
2. The 76 km kink comes from the table fit (each height uses a different set of flights); the 33/34 km one from missing knots at 31 and 33 km. QBO branch: drop it, build s1.174.
3. s1.210: form S works, also with a month-by-hour mean T (-36.7 % against -41.0 % with mast T). Noisy member T loses about half the gain and can harm calm hours.

## 2. Evidence

### Part 1. T link, 14-20 km
**Chain walk, T link 14-17 km** (range over stations for the raw nets only):

| step | <30 | 30-60 | >60 |
|---|---|---|---|
| balloon | .06 [-.07, .19] | .50 [.34, .63] | .81 [.77, .86] |
| base `i5e_base` | .44 [.41, .48] | .65 | .82 |
| fine-tune `lr4nf4k` s100 / 200 / 300 | .51 / .48 / .49 | .64 / .61 / .60 | .73 / .70 / .73 |
| served, s100: lapse map | .51 | .64 | .73 |
| + 9-12 km add-on | .48 | .61 | .70 |
| + base blend 11-14 | .49 | .62 | .72 |
| + T re-order | .51 | .64 | .72 |
| + lapse cap | .52 | .65 | .72 |

- 15-18 km, <30: balloon .17 to .20, base .47, fine-tune .52 to .54, served .55.
- So at 14-17 km in the tropics: base +.38, fine-tune +.05 to +.09, all served steps together about +.01. No range was computed for the served steps.
- 11-14 km, <30: balloon -.07, base .22, fine-tune .32 to .37, served -.10. The re-order step removes it there but overshoots at 30-60 (.13 against .27).
- Side finding: the re-order also makes served u too tight in the tropics (14-17 km .56 -> .68, balloon .56; 15-18 km .50 -> .64, balloon .50).

**Target against net, tropics.** Target = ERA5 + bank as in the recipe (probability .7, factor 1.4 fading to 1). These rows use anomalies per site and month:

| 3 km T link | 11-14 | 12-15 | 13-16 | 14-17 | 15-18 |
|---|---|---|---|---|---|
| ERA5 | -.09 | .02 | .06 | .06 | .53 |
| target, ERA5 + bank | .43 | .35 | .09 | -.07 | -.03 |
| balloon | -.04 | -.01 | .01 | -.04 | -.11 |
| base members | .22 | .26 | .34 | .44 | .47 |

- A second way to compute the target (covariances added, not drawn) gives .28 at 11-14, .06 at 14-17, .15 at 15-18.
- 11-14 km: the bank is the source. Alone it has a link of +.63; cleaned by site and year it has +.04.
- 14-18 km: the target is close to balloons, the net is not. That part is made in learning.
- The net's 1 km links are also too high (14-15, 15-16, 16-17 km: .71, .70, .49; target .57, .56, .33). Their product is .24, yet the 3 km link is .44, so the net also moves the whole layer together.
- Not named: which loss term or noise input does this. In `configs/rebuild/i5e_base.toml` the terms that see T links are `es_weight` .1, `step_weight` .5 and `spec_weight` .1; none scores the 14-17 km pair directly.

**ERA5 store gap (new, small).** The store has 13 levels, none between 100 and 50 hPa (about 16.5 to 20.6 km), so ERA5 T at 17 and 18 km is close to a straight line: 16-18 km link .86 against .24 for balloons. The bank mostly repairs it in the target (.34), so I do not make it a blueprint. If you want it later, `data/raw/era5_ml` (model levels, 2 degrees, every 5th day, 1991-2023) is on disk; I did not check that its lowest level covers the gap.

**Bank finding from Pass 6** (gap to balloons, tropics 11-14 km): ERA5 +.03; bank of all years +.51; cleaned by site +.42; from 2010, not cleaned +.42; **from 2010 and cleaned +.08 [-.03, .18]**. So `mr33_siteT10` first is right.

**Will the fine-tune wipe out mr.33's gain?**
- Above about 15.5 km: mostly no. The anchor copies the init net there, so a better base should carry through.
- At 11-14 km and for the 5-10 / 12.5-17 km pair: it can put part back. Today it adds +.10 to +.15 and +.18 to +.21. The two arms with a T fade (`tfade3`, `stkC`) sit at .08 at 11-14 km, but they also differ in learning rate, so this is not proof.
- The fine-tune must read the cleaned bank too. I did not check which bank each fine-tune config reads.

**Written before the result, can prove me wrong:** `mr33_siteT10` lowers the 11-14 km link by at least .10 but the 14-17 km link by less than .10. If 14-17 km falls by .20 or more, the bank was the cause there too and I am wrong.

### Part 2. Kinks
**76 km, v.** Source: `joint_wind_v4.npz`, fitted by `docs/ideas/upper_levels_2026-12-22/scripts_short_waves/w13_top.py`. v spread at 74 / 75 / 76 km = 22.6 / **25.2** / 21.6 m/s.
- Ruled out: the tide (v3, made before it, has the same jump); `psd()` and `lag()` (at most .2 m/s); **mean error counted as spread** (75 km rms 24.1, sd 23.9; I expected this one and it is wrong).
- Cause: `pcov()` takes each height from whatever flights reach it. In the matched set 1592 flights reach 70 km, 595 reach 74, 406 reach 75, 265 reach 76. The same 247 flights give 19.2 / 20.3 / 21.4 / 21.5 at 73-76 km: no jump.
- Bump at 75 km over its two neighbours: 2.06 m/s [.36, 3.92].
- Smallest change: in `pcov()`'s place for the levels above 66 km, regress each level on the 3 below, with the flights that have all four, and carry the covariance upward. This uses early-ending flights properly; it does not smooth the result. Tried on the pooled v residual: bump **.66 [.08, 1.17]**, so about two thirds goes, not all.
- Warning: it also raises the spread aloft (v at 75 km 24.1 -> 27.1, u 26.2 -> 30.2). Cover must be checked before it is used.

**34 km.** `EXT_M` (`tempest/output/strat_ext.py:18`) has knots at 19-30 km each km, then 32 and 34. Values at 31 and 33 km are straight lines between two partly independent draws, which lowers their spread.
- Served v sd at 30-34 km: 8.67, **7.83**, 9.49, **8.80**, 10.92. A link of .49 between the 32 and 34 km draws reproduces the 8.80 at 33 km.
- Smallest change: add knots at 31 and 33 km and refit that net. I did not check that the balloon table holds enough data there. Expect only part of the 34 km kink to go, because the spread also falls above 34 km (10.56, 10.22, then 9.56 at 38 km).

### Part 3. QBO branch: drop it, build s1.174
- Gain over s1.174 at 27-34 km: -5.2 % [-9.7, -1.1], but by year only 2019 gains; 2020 is +2.0 % and 2021 +.1 %. That is about one QBO cycle and does not show a gain over cycles.
- Its cover is 84 %, s1.174's is 88 %. It also read the seven levels one month earlier than the two-level net, so the comparison was not clean.
- s1.174 passed offline: u 27-34 km -19.9 % [-24.3, -15.8], 2021 alone -11.3 %.
- Cover cause: **not found.** Likely, not tested: `splits()` (`scripts/global/strat_ext.py:84`) holds out one validation year, so spread learned on training rows is too small for QBO phases not seen.
- I ran no left-out-cycle test, since it needs training. If you still want one: leave out 4 cycles of 28 months within 1991-2018, same last published month for both nets, 3 seeds. Keep the branch only if it beats s1.174 by 3 % in the mean, wins in 3 of 4 cycles, and cover is at least 85 %.
- Shipping: s1.174 needs two files, its own and today's two-level net, which takes over past 6 months. I did not measure the bundle size; measure it before the build.

### Part 4. s1.210, wind 10-50 m with stability
Lindenberg mast, 2019-21, 3000 hours, error at 20 and 40 m against the straight line, range over months:

| T used in form S | all | stable | calm <3 m/s | windy >8 m/s |
|---|---|---|---|---|
| none (form L) | -4.3 [-15.7, 7.9] | +42.3 | +65.9 | -76.8 |
| mast T | **-41.0** [-46.7, -35.0] | -20.8 | -15.3 | -65.8 |
| month-by-hour mean of mast T | **-36.7** [-42.5, -30.3] | -18.7 | -11.9 | -60.6 |
| mast T with noise, r .8 | -26.8 | -14.5 | -2.8 [-9.4, 3.6] | -54.2 |
| r .6 | -21.0 | -7.6 | +2.9 | -47.4 |
| r .4 | -17.9 | -5.4 | +7.9 [-.6, 16.6] | -43.1 |

- Form L alone fails your "no group worse" rule. Windy has only 84 hours.
- Members' T change 10-50 m (`lr4nf4k` s100): their mean follows balloons with r = .46. Spread is .65 K against 1.22 K for balloons and .65 K on the mast (10-40 m). Rank link with the wind change is .1 in both members and balloons.
- So a member's own T can carry stability, but at r near .4 to .6 it costs about half the gain. Take a fixed month x local hour table of the T change as the main input. The table must come from ERA5 or stations, not from the mast (CC BY-NC, checking only). It also keeps member 0 the same for M = 1 and M = 100; the mean over the drawn members would not.

Equation, per component, with `share()` from `scripts/global/v3_mr43_windlaw.py:37`:
- `Ri = (g / T) (dT/dz + .0098) dz^2 / max(|dU|, .3)^2`, dz = 40 m, clipped to -2 ... .15.
- 10-50 m: `U(z) = U10 + (U50 - U10) share(z, Ri)`. share(10) = 0 and share(50) = 1, so the 10 m and 50 m values cannot change.
- 2, 3, 5 m: `U(z) = U10 [ln(z/z0) - psi(z/L) + psi(z0/L)] / [ln(10/z0) - psi(10/L) + psi(z0/L)]`, z0 from the surface roughness, at most .5 m. Between 0 and 1, so never above the 10 m wind.
- Limits: calm, |dU| < .3 m/s: the floor holds Ri finite. Very stable: Ri stops at .15, where the similarity form ends.
- What can break it: a low jet under 50 m (the form is monotone), a site where z0 is near 2 m (forest, town), and any later step that reads the straight line instead of the new values.

The 2-5 m part is not tested here: the mast starts at 10 m.

### Part 5. Queue
**Jobs that cannot change a decision:**
1. Second seeds (`s200`) of the mr.84 doses. The row asks for 2 seeds "on the best" dose, but all 19 arms have both queued. Hold them until s100 names the best dose.
2. `q7_ema995_*` and `q7_ema9995_*`: "reported, not judged", and no open fault points to EMA.
3. `mr84_base_nd16` with `q7_nd16_*`: a smaller noise input is not a fix for any open issue. Keep `nd64`, which tests the "whole layer moves together" finding above. If you want the rule "no optimum at a grid edge", keep both.

**Missing controls:**
1. A second seed of `mr16_base`. mr.33 is decided at .15 and .05 on ONE base seed, and I found no measure of how much the link moves between base seeds.
2. Base x fine-tune bank, 2 x 2: old or cleaned bank in the base, old or cleaned in the fine-tune. Without it a wiped-out gain cannot be traced.
3. `siteT10` and `layer_weight` .3 together: the evidence above says they act at different heights.

### mr.43, open points from earlier passes
- The only tower data in its fit was the ARM lidar, and that is the only site that improved. D0 sits at the edge of its grid.
- The southern fit sample's balloons turn by -.04, the judge's by +.26. A refit needs a better southern sample first.
- Form S has not been run on members yet.

## 3. What could make it wrong
- **Part 1:** in Pass 6 the target with the bank had a gap of +.20 at 14-17 km; today's two ways give about 0 to +.07. The bank rows were matched differently and I did not settle it. So the learning share is between about +.2 and +.38.
- Members' links are at one time; balloon and target links are over a site-month. Between-site differences could add to one and not the other. Pooling sites by 30-degree belt and month did not raise the 14-17 km link (-.08), which speaks against this.
- `i5e_base` was fitted through 2021, not 2018. The mr.16 fine-tune shows the same link (.53), but I did not read `mr16_base` itself.
- **Part 2:** the refit was tested pooled, with clean inputs and an older served mean, not per season cell or in the full tool.
- **Part 4:** one mast, one climate. The month-by-hour mean came from the same mast hours it was judged on, so -36.7 % is somewhat too good. The noise test assumes T errors have no link to the wind.

## 4. Next experiment, with a pass rule written first
1. **mr.33 arms, no new training:** read T links at 11-14, 14-17 and 15-18 km for `mr16_base`, `siteT10`, `siteT`, `lw3`. Confirmed if `siteT10` lowers 11-14 by at least .10 and 14-17 by less than .10. `lw3` earns a combined arm if it lowers 14-17 by at least .10 with the station range clear of 0 and no cell over 1 % worse. If neither moves 14-17, the noise input is next (`mr84_base_nd64`).
2. **76 km table refit**, `w13_top.py`, same folds: pass if the v bump at 75 km is under .7 m/s, the 90 % range at 70-76 km covers 87 to 93 %, and wind score at 64-76 km is at most 1 % worse at the upper end. Fail on cover: keep today's table and accept the kink as few flights.
3. **s1.210 form S** with a T table from ERA5 or stations, 2019-21, Lindenberg and Karlsruhe apart: pass if 20-40 m error is at least 5 % lower at both, the calm, windy, day and night groups are not worse with range above 0, S beats L by at least 2 %, and the 10 m wind is bit for bit the same. 2-5 m needs a station with wind below 10 m; until then ship 10-50 m only.
