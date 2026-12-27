# proactive_002: evidence note, not a blueprint: queue dr.24 (s1.146), winds and T near the poles

written 2026-12-24 15:11; check it before use

**This is evidence for an existing row, not a new idea. There are no 8 fields, so `check-blueprint` does not apply.**

**Ask:** queue `gxs_dr24_s100`, then `_s200` (row s1.146, idea `paired-anchor`), after the mr.16 reference exists, and add the polar links below as named targets. Both configs exist; I found neither in `queue.jsonl`. They inherit from `gxs_lr4nf4k`, so for rule S they need the mr.16 `init` and bank (le2018) first.

## What was measured
b5 cases 2019-21, raw nets, |lat| >= 55 (15 stations). Number = correlation between two heights: members about their own mean; balloons as errors standardised by the base net. Brackets = 95 % station bootstrap. Fine-tune = `gxs_lr4nf4k` s100/s200/s300 averaged; the seeds differ by at most about .04.

| 12 with 18 km | base `i5e_base` | fine-tune | balloons | fine-tune minus base |
|---|---|---|---|---|
| u | .49 | .37 | .72 [.68, .75] | -.13 [-.16, -.09] |
| v | .72 | .51 | .71 [.67, .75] | -.21 [-.22, -.19] |
| T | .50 | .24 | .50 [.39, .56] | -.26 [-.29, -.22] |

- v and T: the base already matches balloons and the fine-tune loses it.
- u: the base is already too weak and the fine-tune makes it worse.
- `gxs_dr25_s100` shows the same loss at 12 with 16 km (u .51, v .63, T .32; base .70, .76, .62; balloons .80, .82, .66).

## Cause
- **The base training target is not at fault.** ERA5 plus a shuffled balloon departure at the config's factor, rebuilt from `balloon_pairs.npz` (2019-21, 136 polar stations, anomalies from station x month), gives u .55-.63, v .66-.74, T .50-.72 at 12 with 18 km. Balloons there give u .51-.69, v .67-.78, T .52-.76. These are climatological links, so compare them with each other, not with the table above.
- **T fits the anchor splice.** Splicing the base with a random other member (same 11 km seam, 4500 m taper) gives .20; the fine-tune has .24.
- **Winds fit it only in part.** The same toy gives u .05 and v .12, well under the fine-tune's .37 and .51. The direction agrees; the size is not explained.

## What dr.24 can and cannot do
- Ceiling: about the base's links. That would close v and T. Polar u would stop near .49 against .72.
- It does not address a smaller loss below the seam: polar u 5 with 10 km .80 -> .73 (balloons .81 [.78, .83]). Cause unknown.
- Suggested extra readout, fixed before the run: polar 12 with 18 km for u, v and T on 2019-21, same-seed pair. Rule S still decides.

## Not checked
No CRPS gain is estimated. The base's weak polar u link has no known cause. Several height pairs, zones and variables were looked at before these were picked, so the new run is the real test. No 2022-23 score was made and nothing was trained.
