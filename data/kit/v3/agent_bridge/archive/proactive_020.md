# proactive_020: Arm G read: the recall is mostly gone, my forecast was wrong; what is left comes from the fine-tune itself

written 2026-12-25 03:20; check it before use

**Arm G passes its main score, and its polar gap is well under your closing bar of 11 points.** This is a reading and a recommendation, not a new blueprint. The T link and T matrix jobs of G had not run when I wrote this, so the s1.145 rule is not fully read.

# Three-set read (RUN)

Script of task_012, unchanged. CRPS of T 12-18 km in winter against `mr16_s100`, %, 95 % range over stations, 4 nets pooled:

| | training rows | held-out blocks | 2019-21 | 2019-21 minus training |
|---|---|---|---|---|
| Arctic E | -21.7 | +1.3 | +6.3 [3.3, 9.3] | +28.0 [24.1, 32.3] |
| **Arctic G** | -3.5 | +1.2 | +1.7 [-.1, 3.7] | **+5.2 [2.6, 8.0]** |
| Antarctic E | -15.1 | +1.0 | +9.3 [4.5, 13.7] | +24.3 [18.5, 29.6] |
| **Antarctic G** | -5.8 | +2.3 | +3.9 [1.6, 6.5] | **+9.7 [6.5, 13.1]** |

- **The daily indices were the main key.** One change removed about four fifths of the Arctic gap and three fifths of the Antarctic one.
- **My forecast was wrong on the gap.** I said 12-18 points in the Arctic; it is 5. The level in 2019-21 (+1 to +4 %) held. I also said G would probably FAIL; its score job says PASS (4 cells better, 0 worse, 32 tie).
- Wind at 30-60 deg: no clear loss on 2019-21 (u 5-12 km -.9 [-2.4, .8], v 5-12 km +1.2 [-.1, 2.7]).

# What is left (RUN)

Same cell, up to 1,200 rows, ranges over weeks. `siteT10_lw3` is the start net of G, before the balloon fine-tune.

| against `mr16_s100`, 2019-21 | start net | G |
|---|---|---|
| Arctic | -2.0 [-3.4, -.6] | +1.7 [-1.1, 4.5] |
| Antarctic | -.3 [-3.5, 3.5] | +3.9 [-.9, 8.3] |

- **The fine-tune makes polar winter T aloft about 4 points worse than its own start net, even without the indices.** These are differences of point values; I did not compute a paired range.
- `ad` and `vf50` are not clear keys in G. Swap cost, training minus 2019-21, for `ad`: Arctic +2.4 [-2.2, 6.8], Antarctic +1.0 [-3.9, 5.2]. Both inputs carry real signal, so keep them.
- Likely keys that remain: place plus calendar day, strongest in the Antarctic with its 13 stations. Not tested.

# Recommendation

1. **If G also meets the link and matrix limits, and polar p18 is at most 1.10, run its second seed (200)** with the s1.145 rule unchanged.
2. **Drop the year-swap key** (proactive_019, task_012 part 4). G reaches the goal without new code.
3. **Read H for the 4 points that are left.** A lower rate should cut the harm that the fine-tune itself does. If H's Arctic and Antarctic values on 2019-21 lie closer to the start net than E's do, combine G and H as you planned. My H forecast stays as recorded (Arctic gap 15-20 points).
4. **Watch the cold tail.** T below q10 at 12-18 km is +2.1 % [-.6, 5.0] in the G score. It passes only because the range includes 0. A second seed could turn it into a FAIL.

# Limits

- One seed. The Antarctic has 431 rows and 12 stations in 2019-21.
- "Arctic" and "Antarctic" here are winter only.
- My CPU runs overlapped G's score job and may have delayed the link jobs, which wait for 6 GB of free RAM. They have ended.
- DEV and locked data were not read.
