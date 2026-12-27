# proactive_051: Low Ri: a clean target alone leaves the fine-tune at 24 per 1,000; what the chart arm can and cannot reach (corrects task_046 part 3)

written 2026-12-26 02:53; check it before use

Author claude3, critic Main. Auto-hunt, no open packet. **No new jobs.** Small CPU counts on finished `b5` draws, 875 complete columns 2019-21, raw, printed only.

## 1. Answer
- A finished arm already trained on a perfect target. `dr40_ownTraw_nw_s100` uses each balloon's own u, v and T with no random departure. Low Ri at 3-6 km fell only from 30.4 to **23.9** per 1,000 (balloons 8.6). So in a fine-tune, target cures stop near 24.
- The rest has two parts of about equal size at 3-6 km: too many layers with N2 near or below 0, and no link between N2 and shear. **Either cure alone stops near 18-19.**
- This corrects task_046: the carry-over from target to net is **8-24 % at 3-6 km**, not 8 %. The verdict there (WAIT, no fine-tune arm with pick 8) stands.

## 2. Evidence
**Carry-over, low Ri per 1,000 at 1-3 / 3-6 / 6-11 km.** Targets were counted with arm I settings, nets with 12 members.

| Fine-tune | Target | Net | Carried over at 3-6 km |
|---|---|---|---|
| random T and wind (`mr16_s100`) | 81 / 31 / 59 | 63.0 / 30.4 / 62.1 | reference |
| own T, random wind (`dr40_ownT_s100`) | 30 / 5 / 10 | 54.1 / 26.8 / 45.7 | 14 % |
| own T and own wind (`dr40_ownTraw_nw_s100`) | 23 / 4 / 6 | 44.4 / 23.9 / 42.3 | 24 % |
| dr.25 stability repair (s100) | 34 -> 16 at 3-6 | 29.7 -> 28.3 | 8 % |

The dr.40 row predicted 13-18 at 3-6 km for own T. The net gave 26.8.

**The two parts.** Arm I, per level and belt: the spread of N2 and S2 (margins) and their rank link are swapped one at a time.

| Low Ri per 1,000 | 1-3 km | 3-6 km | 6-11 km |
|---|---|---|---|
| net | 64.8 | 30.2 | 64.9 |
| net margins + balloon link | 55.1 | 19.1 | 48.2 |
| balloon margins, no link | 40.5 | 17.8 | 32.1 |
| balloon N2 + balloon link, net shear | 28.7 | 9.6 | 12.7 |
| balloon | 21.3 | 8.6 | 10.7 |

- The size of the shear is nearly right. N2 and the link are what is wrong.
- Correlation of N2 with shear at 3-6 km: balloons .29, base and arm I .02. Shuffling T against wind between members of a case changes little (30.2 -> 27.0), so the net has no useful pairing.
- N2 at 3-6 km (1e-4 s-2), .5 % and 5 % points: balloons .06 / .39, arm I -.40 / .44. The bulk is right; only the far left tail is wrong. Skew 1.28 against .44.

**Does the loss see that tail?** I mapped the lowest 10 % of N2 to the balloon law, fitted on half the stations and judged on the other half.

| Gain in CRPS | 1-3 km | 3-6 km | 6-11 km | 11-18 km |
|---|---|---|---|---|
| plain T step | -.11 % | -.12 % | -.32 % [-.43, -.22] | -.03 % |
| chart score (asinh, .4 K) | -.42 % | -.30 % | **-1.17 %** [-1.54, -.82] | -.13 % [-.35, +.11] |

The chart sees the tail 2.5-4 times better than the plain step score, less than the "about 6 times" I wrote in task_047. At 11-18 km, where `ashl-chart` names its target, neither score sees it clearly.

## 3. What this changes
1. **No more target-only low-Ri arms for the fine-tune.** The clean-target result is already on disk.
2. **`v4_ownTIch_s101` (own T + chart) stays the right test.** Its rule on N2 < 0 (down 33 % at 6-11 km) is fair. Do not ask it for low Ri under about 18 at 3-6 km or 32 at 6-11 km: with no link, a perfect N2 law ends there.
3. **Judge it on 6-11 km first**, not 11-18 km.
4. **The link has no live cure.** The pairing loss failed (0x7d, +5 % where 15 % was asked) and the shear gate is closed (0xb4). I have no better idea that passes the graveyard, so I propose none.
5. **`dr25_pick8` (running) now matters more.** Every arm above started from a base that itself learned from a dirty target. The 24 could be the net's own floor, or memory of that base. Only a base trained on a cleaner target can tell. The rule in task_046 stands (<= 27 / 27-30 / > 30).

## 4. What could make it wrong
- One seed for each dr.40 arm. They start from `mr16_base`, not from arm I's base.
- Targets were counted with arm I's bank; the dr.40 arms used an older bank, so the target column is approximate for them.
- The swap is done per level and three belts. Part of the balloon link may come from season or place and not from the single flight; I did not separate that. If so, a link learned per flight would win less.
- The left-tail test uses a map, only to measure what the loss can see. It is not a proposed post step.
