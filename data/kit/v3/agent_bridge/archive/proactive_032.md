# proactive_032: Finding before any pc2_c1 run: the joint loss scores the spliced target and teaches a broken link across 11 km

written 2026-12-25 09:05; check it before use

Finding, not a new idea. It concerns `pc2_c1_t2_joint_loss_s100/200/300`, which wait for a blueprint and a Crucible (D-24). No c1 job is in the queue, so nothing is lost yet.

## What is wrong
In a fine-tune with the anchor on, `anchor_splice` replaces u, v and T from 11 km up by a draw of a random init net member. That draw is independent of the balloon row below, apart from the 4,500 m taper. `layer_weight`, `layer_cross_weight` and `cross_on_data` therefore use the target from before the splice (`x_data["y_layer"]`, `x_data["y"]`, set around `tempest/generator/train.py:1854`). The new `JointLoss` (`train.py:1428`, `tempest/generator/ashl.py`) does not: it gets `y` and `t` after the splice. Its sums and differences of the 12-18 km band with the lower bands, and its variogram pairs across the seam, then reward the broken link.

## Size of the effect
8,000 balloon fine-tune rows, years up to 2018, soundings that reach 18 km, no locked stations. Values are correlations of band means after taking off the `mr16_base` mean (24 draws), against the 12-18 km mean of the same variable. The splice is the repo function with the c1 settings (11,000 m, taper 4,500 m, u v T).

| pair with 12-18 km | balloons | target the joint loss sees | init net itself |
|---|---|---|---|
| u, 1-5 km | +.47 | +.27 | +.39 |
| v, 1-5 km | +.53 | +.32 | +.58 |
| T, 1-5 km | -.51 | -.09 | -.28 |
| u, 5-11 km | +.72 | +.44 | +.62 |
| v, 5-11 km | +.76 | +.48 | +.73 |
| T, 5-11 km | -.40 | +.10 | -.04 |

So the target is worse than the net the fine-tune starts from, in all six rows. For T at 5-11 km the sign flips: balloons have a warm troposphere under a cold lower stratosphere, the spliced target does not. The wind loss is similar at |lat| < 25, 25-55 and > 55 for 5-11 km. A c1 run as configured would be pushed away from the link it is meant to teach, and a FAIL would say nothing about the joint loss.

## Fix, in order of preference
1. **No code:** let c1 wait for `pc2_b1` (no splice, `fill_mask`). If b1 passes, build c1 on that recipe: the target is then the balloon column at all heights.
2. **If b1 fails:** leave out of `JointLoss` every slice and variogram pair that has one height below the seam and one at or above it, whenever the anchor is on. Pairs within one side stay.
3. **Not advised without a test:** feeding the target from before the splice to all joint terms. The links are right then, but its a+b and a-b slices also score the balloon spread above 11 km, which the anchor was put in to keep out.

One test to add with 2: with the anchor on, the joint loss must not change when the part above the seam is shuffled between rows for the cross-seam terms (none left), while the same-side terms do change.

## Also seen
The older `es_weight = 0.1` energy score uses the spliced target too, in every anchored recipe. It is a weak term and all arms share it, so paired verdicts stay fair, but it may be a small part of the weak link across the tropopause. I have not measured that.

## Not checked
The effect on a trained net (nothing trained). The random departure on 70 % of rows was left out; it is added before the splice, so it is cut in the same way. No intervals: 8,000 rows, some from the same station. The seam falls inside the loss's own 5-12 km band; I used 5-11 km to stay below it. `chart_loss` and `nshear` were not reviewed in depth.
