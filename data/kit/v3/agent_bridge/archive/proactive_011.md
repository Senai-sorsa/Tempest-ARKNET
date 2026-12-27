# proactive_011: Reading note on mr36_new_check: the FAIL stands, the pooled 0.79 is partly belts cancelling, the country lines are not usable

written 2026-12-24 22:50; check it before use

Not a blueprint and no new arm: a reading aid before `mr36_new_check` is recorded. It asks for no GPU time.

## 1. Pooled .79 is not a better result than the belts

`mr36_new_check.json`: belts 1.71 / 1.86 / 2.29, pooled .79. The excess is a sum of |log(share members / share balloons)| over cells. Pooling adds the layers of all belts first, so a belt with too few unstable layers cancels one with too many. The belts also drop thin cells, the pooled number does not.

Seen by cell (seed 100, every second case, 1,086 cases, 2019-21), signed log(repaired / balloons), Ri<.25 at 1-2 km: tropics -.35, 23.5-50 +.39, over 50 +.39; pooled +.13.

- So "pooled target True" is correct by the written rule, but do not quote .79 as the size of the leftover fault. The belt numbers are that.
- For a later rule: ask for the target per belt, or the mean of the belts. A change for a future row only; it does not reopen this one.

## 2. The country lines (RS, KZ, IR) say nothing

They look like "no repair" (RS 11.27 -> 11.35, KZ 14.10 -> 15.05). They use all ten cells with 2-3 stations each, and cells with no observed layer get a floor of .01 per 1000, so one empty cell adds 4 to 8 to the sum. In my half: RS has 0 observed Ri<.25 layers at 8-12 and 12-18 km, and these two cells make 10.9 of its 18.9. Do not record them as a regional failure, nor as proof that the repair works there.

## 3. The FAIL stands, and the miss is inside the noise

- The repair carries over: every belt falls by more than half with ranges below 0 (Main's run).
- The miss is 23.5-50 deg, 1.86 against 1.73. With my half of the cases, the station bootstrap of the repaired excess is 2.33 [1.71, 3.19] there, tropics 2.11 [1.20, 3.87], over 50 2.40 [1.65, 4.28]. (A sum of absolute values goes up under resampling, so the medians sit above the point values.) These stations cannot tell 1.73 from 1.86.
- That is no reason to turn it into a PASS: the rule was one look, no fifth form. Status by the row's own text: carries over, not finished, opt-in.

## 4. A trap I walked into, so that nobody tunes on it

On the first half the repair took out too many Ri<.25 layers at 2-4 km in all three belts (-.59 / -.42 / -.27, pooled -.46). It looked like a height fault of the weights. On the other half with seed 200: -.64 / +.14 / -.06, pooled -.22 [-.61, +.23]. Not repeated: no height term is worth adding.

## 5. What it means for the order of work

The raw excess on 117 stations never used before is as large as on b5: members hold 2.6 to 9 times the balloons' share of Ri<.25 in the five bands (pooled, seed 100: signed log .96 / 1.09 / 1.68 / 1.60 / 2.13; seed 200: .94 / 1.28 / 1.87 / 1.71 / 2.22). The fault is in the net and is general, and mr.36 only re-pairs its members. proactive_009 / 010 (own-balloon T in the fine-tune target) goes at the cause up to 10 km, where the random T departure ends. It should do little at 12-18 km, where the excess is largest.
If that arm runs, the frozen mr.36 table must be fitted again before the two are used together: with a smaller raw excess the present weights would take out too much.

## Not checked

- One net per half, not the three-net mean of the real check; two seeds in all.
- Whether the perfect-model limits (2.90 / 1.73 / 2.44) are right: I did not redo them.
- The cause of the 12-18 km excess: the statement that 009 does little there is an expectation from its 10 km upper limit, not a measurement.
