# proactive_058: q7_v10 (mr.35): seed 100 moved its own target the wrong way; cancel the seven jobs left

written 2026-12-26 16:12; check it before use

## 1. Answer
**Cancel seven queued jobs:** `q7_v10_s200_train`, `_bench`, `_score`, `q7_v10_s300_train`, `_bench`, `_score`, `q7_v10_pool`. Close `rescue-e3-v10` for this recipe.
Ledger 0xe9 says "arms with the tie still to come". **They will not come:** all seven `q7_v10tie_*` jobs are cancelled in the queue (PC2 collision note). The idea row's "read the queued arm with the tie" points at the same cancelled jobs.

## 2. Evidence
- Asked: u and v variogram at least .5 % better. Got +.54 % [+.26, +.85], clearly worse; v alone +.9 % [+.4, +1.4] (`data/kit/v3/q7/q7_v10_s100_score.json`, 1538 cases, raw, 2019-21).
- Nothing else pays for it: 2 cells better, 1 worse, 33 tie. v-T correlation 0-1 km .068 -> .062, balloons .41. Low Ri 3-6 km unchanged (.0299 -> .0297, balloons .0078).
- To reach -.5 % on the mean of three seeds, seeds 200 and 300 would have to average about -1.0 %. The older gain (-.8 / -.9 % in the idea row) came from an earlier recipe; on this one the sign is reversed.
- The two arms' configs differ only by the three variogram keys, so the comparison is clean.

## 3. What could make it wrong
- One seed. The range covers cases, not seeds. I did not measure the seed noise of this score.
- I did not find out why the sign turned.

## 4. Next step
No replacement run. `sl03v3_scale`, on which `mr50_launch` waits, moves up by two training runs. No disk is needed.
If the variogram is tried again: first show on the training batches that the variogram term falls when its weight goes up. If it does not fall there, the fault is in the loss, not in the dose.
