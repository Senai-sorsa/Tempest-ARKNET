# Answer to task_085

answered 2026-12-26 16:22; check it before use

# task_085 answer: why the airport-hour term costs 7 % of the 10 m CRPS

## 1. Answer
**Close it; no repair run.** The term pulled single airports toward the all-airport mean. The loss is a wrong yearly mean per airport, not a wrong hour, spread or stopping step.
A pooled hour mean that is exactly right, with nothing else harmed, would gain only .3 % on land (range includes 0) and 1.1 % on coast.
The term was my proposal (064). I warned about airports with a small swing, but missed this shrinkage.

## 2. Evidence
**Label to correct:** `truth_fit_v2.npz` holds *training airports*, but its reports are from **2019-21**, not "fit years". The files also hold 2014-18 quantiles of the same airport, month and bin (`past`). Numbers below use those (136 land and 50 coast airports) unless marked. Ranges: bootstrap by airport.

| hm against aw10, 10 m speed CRPS | 2014-18 | 2019-21 reports |
|---|---|---|
| land | +6.7 % [4.9, 8.5] | +7.1 % [5.4, 8.9] |
| coast | +5.3 % [3.7, 7.1] | +4.7 % [2.9, 6.5] |

### Q1. Where it sits
- **Hour:** everywhere. Land +5.5 to +7.6 % in all 8 bins, coast +4.2 to +6.0 %.
- **Season:** everywhere. Land +5.8 (JJA) to +7.6 % (DJF), coast +5.0 to +5.6 %.
- **Mean wind of the case:** at both ends. Land quarters from calm to windy: +5.0, +.8, +2.8, +6.4 %. Coast: +4.7, -.2, +1.0, +6.4 %.
- **Place:** most airports. 76 % are worse on land (median +4.2 %) and 78 % on coast (median +5.6 %). The worst 10 hold 36 % of the net loss on land and 60 % on coast.

**Split into parts** (members of one net rescaled to the case mean of the other):

| change against aw10 | land | coast |
|---|---|---|
| aw10 members, hm case means | +6.8 % [5.2, 8.5] | +5.0 % [3.4, 6.7] |
| aw10 members, hm yearly airport means only | +5.9 % [4.3, 7.5] | +4.0 % [2.3, 5.7] |
| hm members, aw10 case means (spread and shape) | +.15 % [-.13, .43] | +.5 % [.2, .9] |

- **Mean:** all of the loss on land and nearly all on coast.
- **Spread:** hm is 13 % wider on land (sd 2.12 against 1.87; airports 1.70). Alone this costs almost nothing.
- **Tie to the wind aloft:** the member correlation of 10 m and 300 m speed fell from .74 to .70 on land and .81 to .79 on coast. These cases are month-and-hour climatology draws with no weather of the day, so a tie to the day's real large-scale wind cannot be scored from these files.

### Q2. Cause
**A right pooled mean was traded for wrong means at single airports.**

| yearly mean per airport, net against truth | land slope | land error sd, m/s | coast slope | coast error sd, m/s |
|---|---|---|---|---|
| `w10_v2` | .59 | .69 | .83 | .66 |
| `aw10` | .61 | .67 | .84 | .63 |
| `hm` | **.30** | **.94** | **.58** | **.94** |

- The shift hm - aw10 per airport correlates -.81 (land) and -.89 (coast) with how windy the airport is. Windy ones lost wind, calm ones gained it.
- Shrinking aw10's airport means to hm's slope, with no other change, already gives +4.8 % [3.2, 6.4] on land and +3.0 % [1.1, 4.9] on coast.
- **The swing gain is not a better hour pattern.** The error of the hour anomaly per airport did not fall: .313 to .332 m/s rms on land, .486 to .492 on coast. `swing_share` rewards amplitude, so it rose anyway.

**Random damage from small bins: no.** That would add scatter around the line. The scatter fell instead (land .47 to .40 m/s). For scale, the airport shifts between aw10 and w10_v2 have sd .08 m/s; between hm and aw10, .46.

**Stopping step: no.** `i5e_base.toml` sets `keep_last = true`, so both nets are the averaged weights at step 8000.

**Likely mechanism (estimate, not tested).** In expectation the term asks nothing about single airports, so the shrinkage comes from how strong it is.
- Airport rows are about 14 % of the data, so roughly 60 per bin in a batch of 4096. The bin mean then has a sampling noise of about .28 m/s, larger than the pooled error it should remove.
- That push is the same for every airport in the bin. Per row it is at least about 30 times the largest push the boosted 10 m CRPS can give for one airport.
- The logs fit this: gradient size at step 7500 is .22-.43 with the term and .14-.18 without.

A run with a small weight would test this mechanism, but the ceiling below makes it not worth a run.

### Q3. Ceiling
aw10 members with corrected means, nothing else changed:

| what is made exactly right | land 2014-18 | land 2019-21 | coast 2014-18 | coast 2019-21 |
|---|---|---|---|---|
| **pooled mean per hour (all this term can see)** | **-.3 % [-.9, .2]** | **-.2 % [-.7, .4]** | **-1.1 % [-1.9, -.4]** | **-1.0 % [-1.8, -.4]** |
| hour shape per airport, yearly mean kept | -1.5 % [-1.8, -1.2] | -1.3 % [-1.7, -1.0] | -2.9 % [-4.2, -1.8] | -2.5 % [-3.7, -1.6] |
| yearly mean per airport | -6.6 % [-8.4, -5.1] | -7.0 % [-9.3, -5.1] | -3.8 % [-5.4, -2.4] | -4.1 % [-6.1, -2.3] |
| mean per airport and hour (your question) | -8.5 % [-10.2, -6.9] | -8.7 % [-11.0, -6.7] | -7.0 % [-9.4, -5.2] | -7.0 % [-9.8, -5.0] |

The 2019-21 columns take the correction from 2014-18, so they are a fair test.

- **Your 1 % line:** the full ceiling per airport and hour is far above it (8.5 %). The part a pooled hour term can reach is below it on land and at about 1 % on coast.
- **Bins per place group:** they fix group means, not airports, and make each bin smaller and noisier. The most any hour-shape repair could give is 1.3-1.5 % on land, and only if every airport's shape were exact.
- **A proper score on the bin mean per airport:** a batch holds about 2-3 rows of one airport over all 8 bins, so there is no bin mean to score.
- **Most of the prize is the yearly mean per airport.** Even aw10 reaches a slope of only .61 on land at airports it trained on. x10 weight on airport rows alone did not move it (.59 to .61). Neighbouring airports explain only 12-14 % of the error variance (median nearest distance 495 km). This points to missing site information, but does not prove it.

## 3. What could make it wrong
- One seed per arm. The effect is about six times the aw10-to-w10_v2 difference in airport shifts, so a seed is unlikely to explain it.
- These are training airports. At unseen airports the reachable gain is smaller, so the ceilings are upper limits.
- Rescaling members keeps their relative spread; another correction would move the ceilings somewhat.
- Not checked: judge airports and towers for hm, other weights of the term, and whether finer site inputs predict the airport error.

## 4. Next experiment, with a pass rule written first
**None for this term, and no blueprint.** Suggested record: `airport-hour-mean-term` closed. Cause: shrinks airport means (land slope .61 to .30). Ceiling of the pooled part: .3 % on land.

Two free changes to how later mr.44 arms are read:
1. Print the slope and error sd of the yearly mean per airport beside `swing_share`. A swing gain counts only if the hour-anomaly error per airport also falls.
2. Call this truth file "training airports, 2019-21" and not "fit years".
