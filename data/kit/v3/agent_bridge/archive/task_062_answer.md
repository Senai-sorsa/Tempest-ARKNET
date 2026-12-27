# Answer to task_062

answered 2026-12-26 06:37; check it before use

# task_062: is the shared noise the cause of too many low-Ri layers?

## 1. Answer in 3 lines or less
Only in part. The shared Student-t numbers make the false V shape, but separate noise for T and wind cuts low Ri at 3-6 km by 15-18 % only, and it wipes out the one real wind-T link the net has (v-T below 1 km). No Blueprint, no job rows for a noise split.
The larger part is elsewhere: the net's T steps are nearly symmetric around the case mean (skew .42 with the law, balloons 1.40), and the balloons' real one-sided link is missing.
Next: wait for `dr25_stlaw_s101`; if it helps but is not enough, make the law wider (`d` = 2 K/km). It is a 4-line opt-in change.

## 2. Evidence
Set-up: `mr33_siteT10_lw3` + `stable_law`, random balloon launches of 2019-21 (not the b5 rows of 058). Three draws: 1,000 launches x 20 members, 2,000 x 20, 4,500 x 12. Ranges are 95 %, by site. Low Ri = N2 < .25 S2 or N2 <= 0.

**Row sets differ, so do not hold these numbers against 19.6.** Here the law gives 33.6-34.9 per 1,000 at 3-6 km (b5: 26.1). Full shuffling gives 25.5-27.6 (b5: 19.6). Balloons 8.3-9.7. The fair target here is about 25.5.

**(1) Splitting the noise.** Wind always from the first draw. Low Ri per 1,000, 2,000 launches:

| T noise | 1-3 km | 3-6 km | 6-12 km |
|---|---|---|---|
| balloons | 33.8 | 8.3 | 14.6 |
| as is | 69.7 | 33.6 | 54.1 |
| A: own K = 4 head numbers | 71.4 | 32.9 | 49.4 |
| B: own Student-t numbers, all 8, head and trunk | 67.3 | 28.4 | 49.3 |
| everything separate (members shuffled) | 66.0 | 25.5 | 48.2 |

- Paired change at 3-6 km (first draw): A .970 [.923, 1.016], B .836 [.798, .877], only the 24 Gaussian numbers separate .929 [.899, .961], all .789 [.760, .816]. B repeats in the third draw: 34.5 to 28.2.
- A is not a clean split: the trunk also sees the four numbers and partly offsets the head. With T given other head numbers, N2 <= 0 at 3-6 km rises from 7.0 to 11.3 per 1,000. Use B.

Mean S2 over the band mean, by N2 bin (1e-4 s-2), first draw:

| | 3-6 km: <.25 | .25-.75 | .75-1.5 | 1.5-2.5 | >2.5 | 6-12 km: <.25 | >2.5 |
|---|---|---|---|---|---|---|---|
| balloons | .63 | .74 | .84 | 1.14 | 2.53 | .55 | 1.68 |
| as is | 3.22 | 1.26 | .69 | .88 | 2.45 | 2.25 | 1.19 |
| A | 1.40 | 1.09 | .89 | 1.01 | 1.44 | 1.09 | 1.22 |
| B | 1.39 | 1.11 | .90 | 1.00 | 1.38 | 1.07 | 1.22 |
| all separate | 1.08 | 1.02 | .99 | .99 | 1.05 | .97 | 1.25 |

So 058's suspect is right for the **shape**. It is not the main cause of the **count**.

CRPS: wind is unchanged by construction. T steps, B: 1.000 [.993, 1.007], .996 [.990, 1.002], 1.003 [.998, 1.008] at 1-3, 3-6, 6-12 km. T levels, B: .997 [.987, 1.006]; third draw 1.003 [.997, 1.010] at 1-12 km. Energy score over u, v, T levels 1.000. None of these scores sees the pairing.

**(2) What the shared noise carries.** Correlation of member anomalies at the same height, 30-60 N, 2,310 launches (balloon error +-.04, net +-.01):

| | u-T 0-1 km | u-T 1-6 | u-T 12-18 | v-T 0-1 | v-T 1-6 | v-T 12-18 |
|---|---|---|---|---|---|---|
| balloons | +.02 | -.02 | -.16 | +.27 | +.19 | +.13 |
| as is | -.12 | -.21 | +.02 | +.09 | +.03 | +.04 |
| B | -.07 | -.09 | +.02 | +.01 | +.01 | +.05 |

- **Real, must be kept:** v-T below 1 km (warm air with poleward wind). It is only a third of the balloon size, and B removes it. Also strong shear in very stable layers at 3-6 km (2.45, balloons 2.53; B 1.38).
- **False, may go:** u-T of -.21 at 1-6 km. It has the same sign and size at 30-60 N, 60+ N and 25-60 S (-.21, -.19, -.22); balloons show about 0 in all three (-.02, +.04, -.02).
- **Not at risk:** the u-v link does not change, because wind keeps its own draw. The u-T link above 12 km is already missing in the net (+.02, balloons -.16), so there is nothing to lose.
- **New fault worth a row:** the southern u-v link is missing. 25-60 S balloons -.21 +-.08 at 1-6 km and -.33 +-.10 at 6-11 km; net +.01 and +.03. Only 229 launches, so check it first.

**(3) Where the count comes from.** 3-6 km, 2,000 launches, one step after another:

| step | low Ri per 1,000 | change |
|---|---|---|
| net + law | 33.6 | |
| false pairing removed (shuffle) | 25.5 | -8 |
| N2 and S2 given the balloon distribution, layer by layer | 15.4 | -10 |
| real one-sided link (= balloons) | 8.3 | -7 |

- The order matters a little: balloon N2 distribution alone, net pairing kept, gives 27.1; S2 alone 30.7; both 23.6.
- Check: shuffling the balloon launches gives 14.4, close to 15.4.
- Thin margins, 0 < N2 < .25: net 27.8 per 1,000 at 3-6 km, balloons 17.2; 6-12 km 48.6 against 24.4. N2 <= 0: 7.0 against 4.2, and 14.8 against 5.9.
- Skew of T steps around the case mean at 1-3 / 3-6 / 6-12 km: net .30 / .22 / .23, with the law .59 / .42 / .51, balloons 2.36 / 1.40 / 1.31.
- Why: the T head adds a **linear** sum of four symmetric numbers (`tempest/generator/model.py:345-347`). That head carries most of the T-step spread: without it the total sd ratio at 3-6 km falls from .92 to .42 and low Ri from 33.6 to 4.9, with step CRPS 17 % worse. Nothing in that path can make steps long on the stable side and short on the unstable side.
- The heavy tail is not to blame. Plain Gaussian numbers for T give 35.0, not less.

**A wider law works on this part.** Third draw, no retraining, step CRPS against the law at d = 1:

| | low Ri 1-3 / 3-6 / 6-12 | T step CRPS 1-3 / 3-6 / 6-12 | T-step spread over error, 3-6 km |
|---|---|---|---|
| balloons | 34.6 / 9.3 / 14.8 | | |
| d = 1 (queued arm) | 70.9 / 34.5 / 54.7 | 1 | .94 |
| d = 2 | 53.8 / 24.1 / 40.0 | 1.001 / 1.005 / 1.000 | .86 |
| d = 3 | 43.9 / 18.5 / 32.8 | 1.005 / 1.017 / 1.006 | .78 |
| d = 2 with split B | 48.1 / 17.9 / 34.3 | 1.002 / 1.006 / 1.001 | .86 |

d = 2 cuts low Ri at 3-6 km by 30 %, about twice what the noise split gives, and leaves the pairing alone. The price is spread: about 9 % at 3-6 km before training. Training with the law in place can win it back, but that is not shown. d = 3 breaks the 1 % line on paper.

## 3. What could make it wrong
- The net was trained with shared noise. A net trained with split noise could behave differently, and could rebuild the link through the trunk. I tested sampling only.
- One checkpoint. Arm I and the K = 32 net were not run.
- The split into -8 / -10 / -7 depends on the order of the steps. The balloon distribution mixes sites, so "distribution" includes some error of the case mean.
- Balloon correlations include the error of the case mean, which weakens or adds links a little. South of 25 S there are only 229 launches.
- Balloon skew is inflated by dividing by a 20-member sd; the gap is far larger than that.
- This corrects 058, which named the shared noise as the likely cause without saying how much of the count it explains.

## 4. Next experiment, with a pass rule written first
**Free now:** when `dr41_head32_s101` or any other noise arm is scored, add three report-only numbers: S2 in the lowest N2 bin at 3-6 km (now 3.22, balloons .63), T-step skew at 3-6 km (.42, 1.40), v-T at 0-1 km, 30-60 N (.09, .27).

**`dr25_stlaw2_s101`, only after `dr25_stlaw_s101` is scored.** Queue it if that arm keeps every Rule S cell (none more than 1 % worse, clear range) but its low Ri at 3-6 km stays above 1.5 times the balloons. Do not queue it if the d = 1 arm already lost T-step spread (sd ratio at 3-6 km under .95): a wider law would lose more.

Rule against `dr25_stlaw_s101`, raw, same seed, 2019-21, all lines needed:
1. Low Ri at 3-6 km down by 15 % or more, range clear of 0.
2. T step sd ratio at 3-6 km at least .95, shear rms at 1-3 km at least .97.
3. No Rule S cell more than 1 % worse with a clear range. N2 < 0 at .3-1 km not above the reference.
4. v-T at 0-1 km not lower.

Fail on 1 or 2 closes the law's width as a lever. A pass on seed 101 goes to seed 202 before any claim.

Change (not applied, not run). `true` becomes 1.0, so old checkpoints and the queued arm keep d = 1:
```diff
--- tempest/generator/train.py   (line 1222)
-            model_kw["chart"]["stable"] = True
+            model_kw["chart"]["stable"] = float(cfg["stable_law"])   # width d in K/km; true = 1
--- tempest/generator/ashl.py    (lines 116 and 164)
-        self.stable = bool(kw.get("stable"))
+        self.stable = float(kw.get("stable") or 0)                   # width d of stable_law, K/km
-                up = stable_law(T[..., k + 1:] + GAMMA_D * dz, dz, [i - k for i in self.ix if i >= k]) - GAMMA_D * dz
+                up = stable_law(T[..., k + 1:] + GAMMA_D * dz, dz, [i - k for i in self.ix if i >= k], d=self.stable) - GAMMA_D * dz
```
The config is `dr25_stlaw_s101.toml` with `stable_law = 2.0`. Check first that the config loader accepts a number where the default is `False` (`train.py:215`); I did not. Wait until `dr25_stlaw_s101_train` has ended before editing these files. The job rows are the six `dr25_stlaw_s101_*` rows with new names, orders 3.44 to 3.445.

**Fallback:** `dr25_link_s101` stays a fallback, as in 0xc5. It treats both pairing parts (-8 and -7), which the wider law does not. If the law arm passes and low Ri is still above twice the balloons, the two add up on different parts. Its curve must then be refitted on the new net.

Not checked: ONNX export with d = 2 (same operators), peak shear, b5 rows, effect on goal-2 ratios.
