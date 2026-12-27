# Answer to task_071

answered 2026-12-26 11:13; check it before use

## 1. Answer
The tie is lost in two steps: the target (a donor of another day, plus the 30 % of rows with no departure) takes the weak ratio at 3-6 km from .85 to 1.07, and the net takes it to 1.39. A perfect tie would close 63 % of the low-Ri gap there, a realistic one 41 %, so I went on.
No tie fix reaches balloons. A pair loss alone gives about 33.9 -> 30.4, too little. Pair loss plus a retied target gives about 27.2.
Recommended: run the donor swap (task_068) first, then one seed of `dr44-tie-pair` below. Expect about a quarter of the gap, not a cure.

## 2. Evidence
All mine, inline and printed only. "Weak" = shear rms in the least stable tenth over the rms of all rows, per layer, then averaged. Low Ri per 1,000. Bands 1-3 / 3-6 / 6-12 km. Net = raw `b5_mr33_siteT10_lw3`.

**Where it is lost**

| step | weak | low Ri |
|---|---|---|
| balloons <= 2018, matched latitudes | .85 / .86 / .81 | 23.6 / 3.7 / 6.1 |
| balloons 2019-21 (b5) | .81 / .81 / .71 | 21.5 / 8.2 / 8.6 |
| ERA5 rows | .88 / .84 / .79 | 5-6 / .1 / .3 |
| ERA5 + bank, factors 1 | .96 / .97 / .95 | 73.9 / 29.4 / 47.4 |
| the real target (factors 1.3 and 1.4, `depart_prob` .7) | 1.01 / 1.07 / 1.11 | 76.9 / 41.4 / 61.2 |
| net, mean of 100 members | 1.00 / 1.12 / .88 | not a member statistic |
| net members | 1.33 / 1.39 / 1.30 | 58.5 / 33.9 / 58.8 |

- Net members are U-shaped: shear is large at both ends of stability (strong tenth 1.34 / 1.40 / 1.12), and the rank correlation is about 0 (.03 / -.01 / -.04; balloons .21 / .21 / .19). This fits one shared noise size per member: a member with large noise has both extreme stability and extreme shear. `_b2` gives the same (1.31 / 1.39 / 1.27).
- Most of the target's low Ri is N2 < 0 (57.9 / 26.3 / 39.4). No shear tie can cure that part.

**Ceiling, with the net's own spreads kept**

| re-pairing of the net's own values | low Ri | share of gap closed |
|---|---|---|
| perfect tie | 40.1 / 17.8 / 34.9 | 50 / 63 / 48 % |
| balloon rank link | 50.0 / 23.3 / 45.0 | 23 / 41 / 27 % |

Balloon stability with the net's shear and the net's link gives 26.3 at 3-6 km; balloon stability plus balloon link gives 9.0. Both parts are needed, as 0xb9 said.

**Does a pair loss see the tie?** Yes, weakly. Fair CRPS of T step +/- shear, change against untied members, station bootstrap, 3-6 km: tie .1 -.21 % [-.29, -.14], tie .2 -.46 % [-.56, -.37], tie .4 -.51 % [-.65, -.38], the net as it is +.42 % [+.23, +.61]. A second reshuffle gives +.02 %, the noise floor. Best score is near the balloon value, so the loss is not biased to too much tie.

**Three fixes compared.** "Rank link" = the net's own spreads with the target's rank link. ".81 closed" = the share the turning pairs reached (0xd1), assumed to hold here.

| fix | low Ri 3-6 km | shear rms | T step sd, column mean T | peak shear 3-12 km |
|---|---|---|---|---|
| pair loss on today's target | rank link 29.6, .81 closed 30.4 (-10 %) | unchanged by construction | unchanged by construction | not measured |
| `one-sided-shear-link` (0xc5, other net) | 26.1 -> 15.7, on members that already carry the stable-layer law | 1.002 / .994 / 1.000 | T not touched | +4.5 % |
| my idea: retie the target (p = .25) + pair loss | rank link 25.7, .81 closed 27.2 (-20 %) | target 1.000 / 1.000 / .998 | target unchanged exactly | target +2.3 % |

- "By construction" is about the toy, which only re-pairs values. Real training can move spreads.
- `one-sided-shear-link` is the largest, but it is a law on finished members. The packet rules that out; it stays the fallback.
- The same estimate for the other bands: pair loss alone 58.4 -> 56.3 and 59.2 -> 56.7; with retie 52.5 and 53.2.
- **Retie:** each departure wind step is multiplied by (target N2 / ERA5 N2)^p, layer size and block sums kept, so winds at 1, 3, 6, 9 and 12 km stay. p = .25 gives weak .81 / .86 / .88, next to balloons <= 2018. p = .5 overshoots (.71 / .75 / .76) and costs +4.9 % peak shear; p = 1 costs +8.9 %.
- **Retie without the loss is not worth a run:** the target's low Ri falls only 41.4 -> 37.0. `dr25_pick8` cut the target 57 % and the net only 22 % (0xba).
- **Donor swap (068)** does something else: target low Ri 41.4 -> 25.1, weak only 1.07 -> 1.03. The two add up in the target (23.3).

## 3. What could make it wrong
- .81 comes from linear layer means. |shear| is not linear and the signal is only about .9 % of the pair CRPS, so the closing may be much lower. At half closing the arm gives about 29.8 and fails.
- The shared noise size may be what makes the U shape. If the loss cannot undo it, dr.43 (free noise size per layer) is the better lever.
- p was picked from .25 / .5 / 1 while looking at balloons 2019-21 too. It also fits <= 2018, but it is not a blind choice. Keep it frozen.
- The retie bends ERA5 + bank rows toward a balloon statistic. It is a model of the tie, not a measured pair.
- The arm changes two things at once. Each alone is predicted to miss the line, so I would split them only after a pass.
- `film-ri-shear` was killed at a 10 % cut where 15 % was asked. I use the same 15 % line.
- Not checked: single belts and seasons, RH, the 0-1 km layer, the fine-tuned net, real training. No code was written and no test was run.

## 4. Next experiment, rule first
**Pass rule, seed 101, raw, 2019-21, against `mr33_siteT10_lw3` and `_b2` both:** low Ri 3-6 km at most 28.8 with the paired range below 0; weak ratio 3-6 km at most 1.10; T step sd and shear rms 1-12 km within 2 %; column mean T within .05 K; peak shear 3-12 km CRPS and every Rule S cell not more than 1 % worse clear. Any miss closes it, with no second seed.

**Order:** `dr25_swap_s101` first. If it is adopted, dr44 is rerun on that base and 28.8 becomes 15 % under the new base's value. Needs a tested patch before any row is queued.

## 1. id_and_title
- id: dr44-tie-pair
- title: Layer pair loss of T step with wind step size, on a target whose departure shear follows its own stability
## 2. target_bottleneck
- target: low Ri 3-6 km on balloons 2019-21, raw mr33_siteT10_lw3 33.9 per 1,000 against 8.2 in balloons
- gap: shear rms in the weakest-stability tenth over all layers is 1.39 in the net and .81 in balloons
## 3. thinking_move
- move: ASSUMPTION_DELETER: drops the assumption that adding a wind departure and a T departure to an ERA5 row keeps the tie between them
## 4. exact_math_and_mechanism
- equation: target: r_l = clip(N2_l(ERA5 + dep) / max(N2_l(ERA5), 2e-5), .1, 4)^.25; du_l = k_l r_l du_l, same for dv, with k_l frozen so the layer rms of the departure stays; then in each block 1-3, 3-6, 6-9, 9-12 km the lost sum is put back in proportion to dz. Loss: + .3 * mean over layers 1-12 km of fair CRPS on a + b and a - b, a = T step / sd, b = sqrt(du^2 + dv^2 + 1e-6) / sd, member against target
- shapes: 179 targets unchanged; departure (B, 176); pair features (B, m, 2 L), L = layers with middle height 1-12 km
- fixes: FIXES. The raw net learns the joint law of stability and shear in training; nothing is changed after sampling
## 5. code_insertion_point_and_shipping
- insertion: tempest/generator/train.py:1680 for the loss, and after the bank draw near tempest/generator/train.py:2113 for the target
- flag: depart_retie = 0.25 and tie_pair_weight = 0.3, both default 0, stream and histories unchanged when 0
- onnx: no change, training only
- bundle_mb: 72.4
- latency_ms: 131 estimate
- parity: exported graph is the same, present tolerance holds
## 6. graveyard_clearance
- nearest: film-ri-shear, one-sided-shear-link (0xc5), dr25_pick8 (0xba), dr25_stlaw (0xcf)
- difference: the first two gate or rescale the net's output; the last two choose or bend T in the target and give the loss nothing that sees the pair. Here T is untouched and the loss sees the pair
## 7. falsifiable_prediction
- metric: low Ri 3-6 km from 33.9 to about 27 per 1,000, weak ratio 3-6 km from 1.39 to about 1.0, shear rms and T step sd within 2 %
- flight: false thin turbulent layers raise the gust and buffet load cases in ascent
- why: giving the net the rank link of the retied target, marginals fixed, gives 25.7; closing .81 of the way, as the turning pairs did, gives 27.2
## 8. discriminating_screen_2019_21
- data: b5 balloons 2019-21, raw, seed 101 against mr33_siteT10_lw3 and _b2
- hours: 0.9
- pass: against both, low Ri 3-6 km at most 28.8 with paired range below 0, weak ratio 3-6 km at most 1.10, T step sd and shear rms 1-12 km within 2 %, column mean T within .05 K, peak shear 3-12 km CRPS and every Rule S cell not more than 1 % worse clear
- fail: any line missed closes the idea without a second seed

**Queue notes (not part of 071)**
- **Disk:** C: had 6.3 GB free at my last check, and the dispatcher starts nothing below 16 GB (`scripts/queue/dispatch.py:31`). The digest of 11:10 shows `eg26_b5_run_v2` held for this reason. The Windows page file was 21.4 GB and changed at 11:02, so it is my main suspect, not proven. I freed nothing.
- `q7_lso_ftI_s100_score_v2` is done: u, v, T CRPS 0-1 km +2.04 % [+.66, +3.85], so it fails. This agrees with 0xb8, mostly recall.
- `dr25_swap` has no row in `queue.jsonl` yet.
