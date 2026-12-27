# Answer to task_006

answered 2026-12-24 21:44; check it before use

# Answer to task_006, parts 2-4 (part 1 is `proactive_007.md`: REPAIR)

**1. Short answer**
- Part 2: the unstable layers are in the training target. The random-day departure and its x1.4 scale make over 90 % of the excess; the net adds under 10 %.
- Part 3: the loss of the v-T tie is not shown to come from the layer loss (second seed says no); 15-18 km is a net fault that the loss cannot see; the p18 gain is real below 60 deg, not above; the fine-tune rule can be fooled in four ways.
- Part 4: v 1-5 and v 5-12 have at most about 1.5 % left without same-day information. Stop using them as targets. For wind above its 90 % point the balloons cannot tell.

Data unless stated: b5 cases, 1,538 cases, 44 stations, 2019-21, raw nets, ranges = 95 % from resampling stations. All CPU, inline code, nothing written. "Not re-run" marks numbers taken from files.

# Part 2. Unstable T layers (iss.12)

**Finding.** Layers steeper than 9.8 K/km, per 1000 height steps above 1 km:

| | all | <30 | 30-60 | >60 |
|---|---|---|---|---|
| balloons, same grid | 1.9 | 2.4 | 1.6 | 1.6 |
| `b5_mr16_base` | 25.3 | 30.2 | 29.2 | 16.2 |
| `b5_mr33_lw3` | 26.3 | 32.5 | 29.8 | 16.3 |
| `b5_mr33_siteT10_lw3` | 24.7 | 28.5 | 29.4 | 16.1 |
| `b5_mr16_s100` | 23.4 | 29.8 | 26.4 | 13.4 |

Worst step 1000-1250 m (67, balloons 13.7), a second hump of 32-42 at 6.5-10.5 km, 40-47 at 10-14 km in the tropics.

The same count on 8,192 random training rows (1991-2018, not group-balanced as in training), <30 / 30-60 / >60:
- ERA5 alone .3 / .8 / .1
- ERA5 + departure x1: 31.2 / 28.2 / 14.2
- ERA5 + departure as configured: 52.9 / 51.0 / 28.5
- what training serves (70 % of rows get one): 37.5 / 35.5 / 20.2
- the net on those rows: 40.8 / 37.0 / 20.7

**Ranking, share of the excess over balloons (<30 / 30-60 / >60):**
1. departure of another day added in kelvin: 51 / 52 / 44 %
2. T scale x1.4 on top: 41 / 44 / 53 %
3. everything in the net together (loss, noise end, grid, `ztrop`, residual basis): 9 / 4 / 3 %

I did not split item 3, since it is too small to matter. Grid: balloons on the same grid have 1.9, so interpolation is not it. Splice: base and `_s100` are alike.
Credit: s1.44 already named the random-day departure on 2026-12-17. New here are the shares and the form below.

**What would prove it wrong.** A base trained with `depart_scale_anom` off (x1) that does not lose about 40 % of the excess.

**Killed on the way.** A stronger N2 clip on the target (`KILL_GRAVEYARD`: E15 FAIL, s1.78 TIE). It piles steps up at the limit. Reopen if a clip form keeps the lapse distribution.

**Blueprint** (`check-blueprint`: COMPLETE)

## 1. id_and_title
- id: `depart-log-stability`
- title: Add the random-day balloon departure to temperature in log stability, not in kelvin
## 2. target_bottleneck
- target: iss.12, too many superadiabatic layers above 1 km in the raw base net
- gap: layers steeper than 9.8 K/km per 1000 steps above 1 km, b5 cases 2019-21: `b5_mr16_base` 25.3, balloons 1.9 (under 30 deg 30.2 / 2.4, 30-60 29.2 / 1.6, over 60 16.2 / 1.6). On 8,192 training rows the target itself has 37.5 / 35.5 / 20.2 and the net 40.8 / 37.0 / 20.7.
## 3. thinking_move
- move: EQUATION_IMPORTER. Potential-temperature stratification is a positive quantity, so its errors multiply and do not add (the same reason humidity errors are handled in log form).
## 4. exact_math_and_mechanism
- equation: G = dT/dz + 9.8 K/km on each layer; q_j = log(max(G_obs,1) / max(G_era,1)) of balloon j, drawn as today from the same zone and month; G_target = max(G_era5,1) * exp(w * q_j) + (1 - w) * (dT/dz of departure j); w = clip((z_mid - 500 m) / 1000 m, 0, 1); T_target = integral of (G_target - 9.8) dz, shifted so that its column mean = ERA5 column mean + column mean of departure j (scale 1, no x1.4).
- shapes: bank gains one block (200000, 43) for q; per batch G (B, 43), T (B, 44); wind and RH blocks unchanged
- fixes: FIXES. The unstable layers are in the training target because the difference of two days is added to a third day in kelvin. The multiplicative form cannot cross G = 0 where w = 1, so the net no longer sees them. Nothing is clipped and no output is touched.
## 5. code_insertion_point_and_shipping
- insertion: tempest/generator/train.py:1726-1731 (where the departure is added), bank in `depart_tables` tempest/generator/train.py:577-672
- flag: `depart_log_stab = false` (default off, bit for bit)
- onnx: no change, training only
- bundle_mb: 72.4 (0 added, training only)
- latency_ms: 131 (0 added, training only)
- parity: with the flag off, same loss for 10 steps to the last bit; with it on, the same random draws as the additive form
## 6. graveyard_clearance
- nearest: `m5-hard-ri-cone` and the N2 clip `depart_stab_n2` (s1.44 / E15 FAIL, s1.78 TIE, dr.25 PASS near the ground only); T6b shear-keyed departures; hinge losses RA23a-f
- difference: those cut or penalise layers after the sum, which piles steps up at the limit (lapse distance to balloons .331-.452 K/km in the toy check). This changes how the sum is made (.173-.217), acts on the target only and sets no limit on a drawn member.
## 7. falsifiable_prediction
- metric: raw base net, b5 2019-21: superadiabatic share above 1 km at most half of `mr16_base` in every belt; unpaired low-Ri excess at least 30 % smaller
- flight: fewer false thin layers of low Ri, so fewer false gust and shear warnings
- why: in 60,000 random pairs the target goes from 52.6 / 56.6 / 36.2 to 1.1 / 2.9 / 1.9 per 1000 (balloons 2.5 / 2.5 / 1.2), and the net adds only .5-3.3 to its target
## 8. discriminating_screen_2019_21
- data: `data/train/balloon_pairs.npz`; ratios q from pairs up to 2018, applied to ERA5 rows of 2019-21, compared with the balloons of 2019-21; arms: as configured, additive x1, log form. CPU
- hours: 0.5
- pass: in every belt the log arm has a superadiabatic share within 2 per 1000 of the balloons, a lapse distance at least 20 % below additive x1 with range clear of 0, and T sd ratio .95-1.10 at 0-1, 1-5 and 5-18 km. Only then one base training under rule S.
- fail: any belt misses one of the three. If additive x1 passes the same three, take that simpler arm and close this one.

**Toy check behind it** (60,000 random pairs 1991-2018, complete columns only: 5,920 / 8,235 / 1,074 by belt, about a third of all pairs; in-sample, no net trained). Lapse distance to balloons in K/km:

| | <30 | 30-60 | >60 |
|---|---|---|---|
| as configured | .436 | .569 | .528 |
| clip | .343 | .440 | .452 |
| additive x1 | .245 | .296 | .293 |
| log form | .173 [.161, .189] | .176 [.163, .194] | .217 [.190, .254] |

The target's low-Ri excess falls from 10.0 / 14.0 / 17.7 to 4.3 / 6.2 / 7.5 (my own band version of `ri_excess`, wind still x1.3).
**Risks.** The x1.4 goes, so T coverage may drop. Near the ground the pure log form makes T too wide (1.12-1.25), hence the fade. The net may not learn the skew fully.
**Next step for the row.** CPU job A below, then two base arms: additive x1 as control, and the log form.

# Part 3. Attack on the layer loss (mr.33) and the fine-tune plan (s1.145)

**(a) v-T tie at 0-1 km: broken before the loss; harm by the loss is not shown.**
Poleward v x T, 25-90 deg, 1,250 cases, station means out of the balloons. Balloons +.28 [.20, .37] (your .37 is another subset or definition).

| | tie | change against base |
|---|---|---|
| `mr16_base` | .053 | |
| `mr16_base2` | .061 | [-.010, .024] |
| `siteT10` | .061 | [-.019, .029] |
| `lw3` | .019 | -.034 [-.062, -.010] |
| `lw3_b2` | .049 | [-.032, .028] |
| `siteT10_lw3` | .041 | [-.033, .012] |

One arm of three falls clearly, and its second seed does not. The spread of v and T hardly moves, so it is the pairing.
Nothing in the data path removes the tie. 250,000 training pairs up to 2018, month and place means out, north / south:
- balloons .28 / .34
- same-day ERA5 .30 / .39
- ERA5 + departure as configured .25 / .33
- departure alone .04 / .03

So the target has it and the net loses it. This agrees with `tie_in_targets.log` (not re-run).
Worth a look: the net has .074 in the north and .024 in the south (base); with `lw3` the south turns to -.083, change [-.133, -.083]. The sign of v flips with the hemisphere, and the south has far fewer rows (22,420 against 163,909 ERA5 rows in this sample). `siteT10` raises the north (.121, change [.026, .065]) and lowers the south ([-.069, -.031]), so a pooled number hides opposite moves. Report the tie per hemisphere.
Wrong if: `siteT10_lw3_b2` shows a fall with range clear of 0 in the pooled number.

**(b) 15 against 18 km, T link under 30 deg.** Balloons .19 [.07, .31], base .42, `base2` .41, `siteT10` .36, `lw3` .43, `lw3_b2` .39, `siteT10_lw3` .41.
- *Explanation 1, the station mean in the balloon number:* rejected. Left in, it is .17 [.06, .30].
- *Explanation 2, the target brings it (ERA5 too smooth, or the T scale fading out at 16-18 km):* rejected. Training pairs: same-day ERA5 is indeed .55, but the departure (-.01) brings the target down to .18 at x1 and .13 [.12, .15] as configured. Balloons there: .04 [.01, .08]. The net is at .42.
- *Explanation 3, the loss cannot see it:* fits. The layer loss averages 12.5-17 km into one value, so 15 against 18 km is no pair in it, and arms with the loss sit within .03 of the base. This says why the loss does not help, not why the net ties the two heights. That cause is open; (a) is the same kind of fault, a tie the target has and the net does not keep.

Next: split the top layer into 12.5-16 and 16.5-18 km in the layer loss, opt-in, weight as now. PASS: 15-18 km link under 30 deg at most .30, no layer link further from the balloons by more than .05, no cell over 1 % worse with range clear of 0.

**(c) p18 error over spread: real under 60 deg, too narrow above.** Stand-in for p18: height-weighted mean T of 0-18 km, complete columns (411 / 324 / 229 cases).

| `mr16_base` -> `siteT10_lw3` | error | spread | error/spread | CRPS change | outside 5-95 % (should be .10) |
|---|---|---|---|---|---|
| <30 | .785 -> .772 | 1.303 -> .798 | .60 -> .96 | -9.5 to -2.5 % | .015 -> .114 |
| 30-60 | 1.264 -> 1.244 | 1.956 -> 1.384 | .64 -> .89 | -7.2 to -1.3 % | .025 -> .096 |
| >60 | 2.364 -> 2.368 | 2.391 -> 2.114 | .98 -> 1.11 | -2.4 to +1.1 % | .079 -> .144 |

The spread shrinks and the error stays, so it is not "larger spread". The old members were far too wide. It is a gain in honesty, not in the mean. Over 60 deg the base was right already and the loss makes it overconfident. The pooled .93 hides that.
I did not recompute p18 itself. `lw3_b2` repeats the pattern (.84 / .86 / 1.07).

**(d) Outcomes that pass the written rule and are still wrong**
1. *Overshoot.* The link limits are one-sided: -.95 passes, balloons are about -.6 to -.7. Set a two-sided window, -.30 to -.80 under 30 deg.
2. *Damage to a link the rule does not name.* Already there: 0-1 with 10-12.5 km goes from +.06 to -.08 under 30 deg (balloons +.10 [.03, .17]) and from -.08 to -.22 at 30-60 (balloons -.09 [-.15, -.03]). The mean matrix gap still improves (.199 -> .102 and .178 -> .077). Add: no single link further from the balloons than the init net by more than .10.
3. *Too narrow columns over 60 deg.* The rule asks nothing there. Add: p18 error over spread at most 1.10 in every belt.
4. *One lucky seed.* Seed 100 alone passes, and two base seeds differ by up to .10 on single links. Read seed 100 as "go on", and give the verdict on both seeds.

These additions have to be written before the arm is queued. It is not queued yet, so this is not a change after the result.

# Part 4. Cells that never move, and the CPU lane

**Finding.** Two estimates of what a climate distribution can score, in % of the CRPS of `mr16_base` (negative = room):

| | perfect climate, balloon pairs of 2019-21 | station climatology `b5_clim` |
|---|---|---|
| v 1-5 | +.5 [-1.5, 2.4] | -.4 [-1.3, .5] |
| v 5-12 | +.8 [-1.4, 3.0] | +.9 [.2, 1.5] |
| wind >q90, 12-18 | +4.2 [-5.6, 16.1] | +13.6 [7.6, 20.1] |
| T 0-1, for contrast | -1.6 [-6.3, 2.5] | -4.7 [-7.6, -1.9] |

Method, first column: the CRPS of a perfect climate is half the mean distance between two independent balloons of the same station, within 30 days of the year, 3 h of the day, more than 10 days apart (2,120 pairs, 44 stations). With 15 days: +.9 [-1.9, 3.4] and +.9 [-2.3, 4.0]. For the q90 cell the same idea with three or more partner balloons (1,120 of 1,941 values, 38 stations).
The second column uses 100 members per station from the existing file; its fit years I did not check.

**Reading.**
- v 1-5 and v 5-12: at most about 1.5 % of room, best guess none. The missing input is the weather of the day (a forecast or a recent balloon), not a structure. `KILL_UNTESTABLE` for any training lever aimed at these two; reopen with a same-day input. Keep both as guards.
- Wind above q90: undecided, the range is too wide. This cell also rewards the wrong thing, since cases are picked by the outcome: widening the wind-speed members by 1.2 improves it by 2.7 % while all cases get .1 % worse (`mr16_base`). Replace it with a score over all cases, such as the threshold-weighted CRPS (the `tw` cells) or the share above the members' 95 % point (now .074 for `mr16_base`, .089 for `mr16_s100`, should be about .05).
- T 0-1 km is where a climate still beats the net clearly: -4.7 %, and -8.8 % under 30 deg. That is a better target than the three cells asked about.

**What could make it wrong.** The 30-day window mixes in some season, which makes the "perfect" score too large and hides some room; the 15-day run does not show it. Three years only: slow year-to-year signals count as noise here.

**CPU jobs (my time guesses, not measured)**
- **A. Log-stability target on held-out years (iss.12, dr.11), about 1 h.** Screen of field 8 with all pairs, incomplete columns too. Rule: as in field 8.
- **B. dr.14, spread of the conditional departure with the scale factors on, 1-2 h.** The row itself asks for this before any run. Fit up to 2018, target spread against balloons of 2019-21. Rule: PASS if the tropical sd ratio of u and v at 18 km is within .90-1.10 and T at 15-16 km is no further from 1 than today; else close dr.14.
- **C. Where the net loses its ties (dr.37, mr.33), 1-2 h, forward passes only.** `mr16_base` on 8,192 rows up to 2018: noise the target to each level, denoise in one step, and measure v-T 0-1 km (per hemisphere) and T 15-18 km against the target's value. Rule: tie kept (at least 80 % of the target's) at low noise and lost at high noise means the noise weighting is at fault, so test a schedule; lost at all levels means the net or its loss, so test a pair term; kept at all levels means the sampler, so test more steps.

Order: C, A, B. C decides what the next loss arm should be.

**Not checked:** p18 itself, served columns, 2022-23, the fit years of `b5_clim`, any trained arm of the blueprint. Links in (d) 2 come from my earlier run on the same b5 arrays.
