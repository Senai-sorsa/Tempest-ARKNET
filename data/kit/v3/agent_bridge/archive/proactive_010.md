# proactive_010: Addendum to 009: the random T departure also makes most of the target's excess unstable layers

written 2026-12-24 22:33; check it before use

This is an addendum to proactive_009, not a new idea. The blueprint, code insertion point, screen and shipping lines of 009 stand unless changed below. It corrects two statements in 009.

## 1. New finding

Today's mr.16 fine-tune target adds a T departure from a different balloon. That does not only weaken the T-RH tie. It also makes most of the target's excess unstable layers.

Share of layers, per 1000. 20,000 fine-tune rows, 2005-18, one draw. Brackets are 95 % ranges, bootstrap over grid points (400).

| target | Ri<.25, 1-3 km | 3-6 km | 6-12 km | lapse >9.8 K/km, 1-3 km | 3-6 km | 6-12 km |
|---|---|---|---|---|---|---|
| today | 82 [78,87] | 34 [32,35] | 59 [57,61] | 50 [47,53] | 20 [19,21] | 37 [36,39] |
| 009 (own T, random u,v kept) | 49 [46,52] | 13 [12,14] | 20 [18,21] | 16 [14,18] | 4 [3,5] | 5 [5,6] |
| own u,v,T, no random part | 35 [32,38] | 10 [9,11] | 14 [13,15] | 16 [14,18] | 4 [3,5] | 5 [5,6] |

Raw balloons matched to the same kind of rows (earlier draw, no range): Ri<.25 32 / 10 / 14; N2<0 14 / 5 / 6 (N2<0 is close to, not the same as, lapse >9.8 K/km).

- 009 takes away about 7/8 of the Ri<.25 excess at 3-6 km and 6-12 km, and about 2/3 at 1-3 km.
- The rest comes from the random u,v departure.

Link to the model: the shadow card gives mr16_base2 Ri<.25 at 3-6 km = .0328 against .0078 observed. Today's target gives .034. The model matches its target, so the fault may be learned from the target. This is a match of two numbers, not proof: the card uses other cases and the released columns are not the target.

## 2. Corrections to 009

- Ranking: 009 said "below dr.25, dr.14 and layer-cross-score". I now put it ABOVE dr.25. dr.25 changes the output form to stop a fault that the target itself asks for; with today's target the loss would push against it. Test the target first. No change against dr.14, which treats another fault.
- Leak: 009 left the station-month mean unmeasured. The mean fitted on rows <=2021 differs from the <=2018 one by rms .06-.10 K (99th percentile <= .28 K, average within .017 K), against a departure sd of 1.3-2.1 K. Small, but 2019-21 rows are the scoring years: rebuild it with rows <=2018 before any run that is judged. The same applies to the T1kdb file used today.

## 3. Added lines for the rule (write before the run)

- Added pass line: Ri<.25 at 3-6 km on the shadow card goes down from the same-seed mr.16 value by at least a third, 95 % range clear of 0. Predicted: .033 to about .013-.018.
- Added stop line: the T spread. 009 takes away random T variance, so members can become too narrow. If T CRPS at any layer 1-12 km is >1 % worse with a range clear of 0, it fails, whatever Ri does.
- Optional second arm, only if arm 1 passes: no random u,v departure either. It takes Ri<.25 to the raw balloon level but also takes away the u,v spread that was added on purpose. I expect it to fail on wind spread. Do not run it first.

## 4. Not checked

- The model's own Ri and lapse shares by height band with station ranges on 2019-21 (b5, mr16_base and mr16_s100). The script was read-only, but a local command hook refused it twice (it reads the text as a deletion command). I did not work around it. The model number above is from the existing shadow card only.
- The raw balloon row has no error range.
- One draw of the random departure; draw-to-draw noise is not in the ranges.
- No training was done: that the model follows the new target is the prediction, not a result.
