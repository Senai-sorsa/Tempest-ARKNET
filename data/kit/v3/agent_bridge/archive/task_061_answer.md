# Answer to task_061

answered 2026-12-26 06:24; check it before use

# task_061: pad wind against the station climatology

## 1. Answer
About two thirds of the loss is a fixed offset per site: the net is too windy at sheltered pads. A day-night swing per site adds about a sixth, season 2 %; spread is not a cause, and calm nights are a result of the offset.
The present inputs do not hold that offset. With the site's own record up to 2018 the loss shrinks to about 1.05 (a small loss, not a win); without a record it stays near 1.23 at independent sites.
**Recommendation: a station-history input to the core net**, off when there is no record. For pads without a record, state the loss as a limit.

## 2. Evidence
All raw, 2019-21, fair CRPS of pad wind (5/6 of 10 m + 1/6 of 50 m) over the station's own climatology up to 2018. Ranges are 95 % over stations. Swaps are diagnostics only, not proposed as fixes.

**2a. The loss** (`v3_goal2_table.py`, 559 cases with at least 30 climatology members, 28 stations)

| net | ratio |
|---|---|
| mr33_siteT10_lw3 | 1.323 [1.174, 1.517] |
| arm I, seed 100 / 200 | 1.134 [1.063, 1.237] / 1.133 [1.062, 1.237] |
| v4_ftK_s100 | 1.140 [1.068, 1.245] |

2021 alone gives 1.134 for arm I, so the reference is not flattered by 2019-20.

**2b. The split, arm I seed 100**

| what is replaced | b5, 28 stations | 133 sites, 10 m, 12,300 cases |
|---|---|---|
| nothing | 1.134 | 1.248 [1.199, 1.303] |
| one factor per site, from its past | 1.040 [1.015, 1.065] | 1.088 [1.071, 1.110] |
| factor per site and month | not run | 1.082 |
| factor per site and 3 h | not run | 1.046 [1.036, 1.056] |
| factor per case | 1.013 [.995, 1.034] | 1.032 [1.026, 1.039] |
| spread only | 1.190 (worse) | 1.303 (worse) |

The 133 sites are surface sites of `mr18/truth_v3.npz`, with their own 2014-18 past as reference.

1. **Representativeness: 65-70 %.** The factor from the past correlates .966 with the factor of 2019-21, so it is stable. 61 % of the sites are more than 20 % off, in both directions.
2. **Hour: about 17 % at the 133 sites. Season: about 2 %.** On b5 the day is a tie, 1.027 [.970, 1.102]; the night is not, 1.167 [1.037, 1.365].
3. **Spread: none.** Giving the net the climatology's spread makes it worse.
4. **Calm nights: a result.** Night mean 2.94 m/s in balloons, 3.87 in the net; under 1 m/s in 16.8 % against 7.3 %.
5. **A few stations carry b5.** KSM00047155 22 % of the net loss, USM00072233 22 %, USM00070361 13 %. KSM00047155: balloons 1.28 m/s, net 3.06, own past 1.47.

**2c. Why training did not learn it.** On 797 training stations (2004-18) arm I still misses by a log factor with sd .29 between sites, noise removed. Leave-one-out share of that offset explained by the static inputs: .06 or less; by position, .10 or less. So a new loss weight or a longer run has nothing to learn from. This fits `mr44_swap_aw10`, which failed its stop rule.

**2d. Ceiling, arm I**

| | history not added | history added |
|---|---|---|
| b5, stations in the balloon training file (26, 534 cases) | 1.131 [1.054, 1.238] | 1.060 [1.027, 1.104] one factor; 1.046 [1.018, 1.083] day and night; 1.011 [.994, 1.032] per case |
| b5, stations not in it (2, 25 cases) | 1.200 [1.172, 1.227] | 1.076 [.981, 1.172]; 1.061 [.951, 1.172]; 1.049 [.936, 1.164] |
| 133 surface sites, not training stations | 1.248; best 1.229 [1.190, 1.271] with offsets borrowed from neighbours | 1.088 one factor; 1.046 per 3 h |

- The "added" columns of b5 take the factor from the climatology of the same case mix. They are estimates of a ceiling, not of a trained arm.
- For seen stations "not added" is what the net does now. Position is an ignored input, so it cannot tell a seen station from a new one. Opening lat / lon would help seen stations only by memory.
- Neighbours do not replace a record: the offsets correlate .78 at 150-400 km but only .42 at 400-1,000 km.

## 3. What could make it wrong
- Only 2 scored b5 stations are outside the training file (nearest training point more than 15 km away, or under 30 rows). The left-out result rests on the 133 surface sites, where the instrument is a mast, not a balloon.
- One factor scales the whole draw, so part of its gain may come from shape. The split is a sequence of swaps, not a sum of independent parts.
- The "with history" numbers use the reference's own past. A net given that past can at best match the reference there, so **this measure cannot be a goal-2 win by this route, only a tie**.
- Prior art: s1.205 / s1.216 replaced pad winds from the station's own balloons. They cut 10 m speed CRPS but failed their rules, and other stations' balloons made it worse. That supports the cause (mast exposure). It was a post-hoc step; this is an input.
- mr.31 `site_effect` (`train.py:201`) learns a code per station but does not save it, so a served pad gets a random one. It can make the spread at new pads honest. It cannot lower the offset at a pad with a record.

## 4. Next experiment
**`mr31_hist_s100`: arm I with four appended input columns.** The trainer already supports it: `init_widen` (`train.py:198`, `:1134`) starts new columns at weight 0, so the start model is unchanged. No change to the net is needed, only a dataset script.

- **Columns:** log mean pad speed by day, the same by night, log(1 + number of records), and a flag. With no record all four are 0.
- **Leakage guards:** (1) training rows use the station's other years only, never their own year; (2) nothing after 2018; (3) at least 30 records by day and by night, else flag 0; (4) no holdout station; (5) half of the training rows get flag 0 at random, so the net keeps its present answer without a record.
- **Same instrument:** balloon history for a climb, airport history for surface use, as in s1.209.
- **Cost:** a copy of the .45 GB condition file, one 16-minute fine-tune (the ftK time), a 2-minute bench. A few KB in the bundle.

**Rule, set before the run** (raw, 2019-21, paired with arm I seed 100):
1. Pad wind over the climatology at most 1.07 on b5, and the paired ratio to arm I clearly below 1.
2. Night share under 1 m/s at least .11 (now .073, balloons .168).
3. With all flags 0: pad wind within 1 % of arm I. This is the promise for pads without a record.
4. No Rule S cell more than 1 % worse with a clear range, with flags on and with flags 0.
5. **Shuffle control:** with each station given another station's history, pad wind must be worse than with its own, range clear. If not, the gain is not history.

Prediction: 1.06 (1.04-1.09), shuffled above 1.15. Line 1 or 5 fails: close, no second seed. Pass: seed 200, then the served claim is written as "with a site record" beside "without".

**Seed:** 100, not 101, because arm I exists only as seeds 100 and 200 and a paired reference is needed.

**No job rows yet.** The dataset script and the bench option for the four columns (own, 0, shuffled) do not exist, so rows would fail. If Main wants it, send a packet and I draft both as a diff with the rows. Disk is 22 GB free; this needs about .5 GB.

**Report rule:** always show pad wind twice, with and without a record.

## Side note: v4_ftK_s100 verdict
`v4_ftK_s100` (no splice at 11 km) **fails its target**: u CRPS 12-18 km -.05 % [-.69, +.59], asked -.5 %. It is otherwise a tie: 1 cell better (v roughness -.9 %), 0 worse, 35 tie. The u link at 13-16 km moves toward the balloons (.605 -> .648, balloons .726), and one new advisory flag appears (SH-5, u 15-18 km). Goal-2 table: 0 wins, 3 losses (turbulent layers 1.815, peak loads 1.042, pad wind 1.140). Peak shear is 1.133; task_060 predicted 1.12 (1.09-1.15), so that held. The hot-extreme part of that prediction (below 1 km) was not checked. Recommendation: no second seed for CRPS; let `v4_ftKm_s100` finish, as it is already training.

Not checked: seed 200 at the 133 sites, gusts, wind direction at the pad, 2022-23, and any trained arm with history.
