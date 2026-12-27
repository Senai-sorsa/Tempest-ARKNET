# Answer to task_067

answered 2026-12-26 09:38; check it before use

# Answer 067: small form of the shared noise head, and the size of the wind draw

## 1. Answer
- **A.** `dr41_head32_s101` has finished its bench and **misses line 2 of its rule: close it, no second seed, no control run.** Peak shear is better (.924, clear) but the link of layers 4 apart is .41 (needed .35) and the mean peak 12.4 (needed 12.7). My cause in answer 060 was incomplete: the number of head inputs is only part of it. The other part is that each member's own noise also sets the sizes. The small form is therefore one free number per wind layer with a size set by place and season only: +.15 MB, not +41 MB. It needs code, so it is a new idea (dr.43), Blueprint below.
- **B.** The 4 % cost comes from the smaller amplitude alone. The larger draw was covering up the bunched shear. No size between .4 and .7 gives both a step variance near 1 and a cost below 1 % (that needs about .64, which keeps 77 % of the surplus).
- **Recommend for B: do not adopt .4 now and do not run another size.** Keep arm I; test .4 again only on a base whose bunching is repaired.

## 2. Evidence
b5 balloons 2019-21, raw members. "vs clim" = fair CRPS of peak shear 3-12 km over `clim_le2018`, 559 cases, 95 % station range. Peak, link and variance use all 875 complete balloons. Peaks here differ from 060 by about .1 to .2 (060 did not state which case set its peak column used), so compare within this table only.

**A1. dr41 against its own rule (lines 1 and 2)**

| | peak, 1e-3/s | link, 4 apart | vs clim |
|---|---|---|---|
| Balloons | 14.7 (559 cases) | .11 | |
| siteT10_lw3 | 11.60 | .50 | 1.264 [1.203, 1.326] |
| siteT10_lw3_b2 | 11.63 | .50 | 1.263 [1.205, 1.324] |
| dr41_head32_s101 | **12.36** | **.41** | 1.168 [1.125, 1.214] |

- Line 1: paired .924 [.908, .941], and .925 [.911, .942] against `_b2`: met. Line 2: both parts missed. Lines 3 and 4 were not scored when I wrote this; they cannot rescue it.
- I predicted link .28 and peak 13.0. Both were wrong.

**A2. Where the remaining link comes from.** 1,600 training rows of 2015-18, 16 members each. I re-drew only the head part of the finished nets (diagnosis, not a fix).

| Head part | 4 numbers: link / peak | 32 numbers: link / peak |
|---|---|---|
| as is | .52 / 11.6 | .41 / 12.4 |
| draws not shared with the trunk | .54 / 11.7 | .38 / 12.2 |
| same, and normal instead of Student-t | .44 / 12.5 | .34 / 12.5 |
| same, and sizes fixed by the state | .37 / 12.3 | **.14 / 13.1** |
| one free number per layer, sizes by the state | .08 / 14.5 | .08 / 13.4 |

- dr41 does use its 32 numbers evenly (effective number 31). It fails because the sizes come from `self.tail(hn)` (`tempest/generator/model.py:347`), and `hn` already holds the member's noise. A "loud" state is loud at every height.
- Both changes are needed: many numbers alone give .41, state-only sizes alone .37, both together .14.

**A3. The small form**

70 numbers: u and v steps for the 35 layers with a base at or above 1 km. Sizes come from the 79 noise-free inputs through 64 hidden units.

| | numbers per net | added to the bundle |
|---|---|---|
| dr41, 32 full patterns | +2.57 M | about 41 MB |
| dr43, per layer | +9,670 | .15 MB |

Reach on paper: finished members with part of their step variance moved to free numbers, total variance unchanged (test only).

| Share moved | siteT10_lw3: link / peak / vs clim | arm I s100 | ft_wd4z3_s100 |
|---|---|---|---|
| 0 | .50 / 11.6 / 1.264 | .45 / 12.5 / 1.129 | .45 / 12.1 / 1.176 |
| 25 % | .36 / 12.7 / 1.118 | .33 / 13.5 / 1.029 | .33 / 13.1 / 1.066 |
| 50 % | .24 / 13.4 / 1.066 | .22 / 14.1 / 1.009 | .22 / 13.6 / 1.033 |

- Coarser bands are weaker. One number per 3 layers (32 for the column) at 50 %: siteT10 1.106, arm I 1.026. Per layer costs almost nothing more, and balloon steps are nearly free of each other (correlation .27 at 1 layer, .05 at 2).
- **Why `t3_lowrank8_invts` tied:** 8 numbers, each a smooth pattern of 12 cosines over 18 km, with sizes from the noisy state (`lr_net(h)`). It added a few more column-wide patterns, which is the fault itself. Peak shear was never judged there. `local-t-scale` was a sampling-time change; its ledger note allows a trained version only.

**A4. Control.** If dr41 had passed: `noise_t_dims = 32`, `noise_t_head = 4`, config only, same size as now. It gives heavy tails on all inputs without the extra head numbers. It is **not needed now**. The table above already sizes the tail effect: about .04 of link at 32 numbers and .10 at 4.

**A5. Fine-tune.** The init is loaded strictly (`tempest/generator/train.py:1849` region, `elif init_ck`), so a fine-tune with the old config would stop on a shape error. It must carry the same noise keys as its base. It does not repair the link by itself: siteT10 .50 -> arm I .45.

**B. Wind draw**

| | paired vs arm I, same seed | peak | link | step variance 3-5 km u / v | 5-11 km u / v |
|---|---|---|---|---|---|
| arm I s100 | 1 | 12.45 | .45 | 1.11 / 1.08 | 1.10 / 1.07 |
| ft_wd4_s100 | 1.043 [1.035, 1.052] | 12.04 | .45 | .98 / .92 | .99 / .94 |
| ft_wd4z3_s100 | 1.042 [1.034, 1.050] | 12.05 | .45 | .97 / .92 | .99 / .94 |
| ft_wd4z3_s200 | 1.042 [1.035, 1.050] | 12.07 | .45 | .97 / .93 | .99 / .94 |

(Variance here is all members over all balloons, pooled over layers. It is not the same measure as in 0xbe and 0xcd, which give 1.25 / 1.17 at 1-5 km for arm I.)

- **Cause test:** scale the steps of `ft_wd4z3` up to arm I's size and the cost is gone: .997 [.994, 1.001] and .998 [.995, 1.002]. Scale arm I down and the cost appears: 1.045 and 1.044. The link does not change. So it is amplitude, not a new structural fault.
- **Between .4 and .7:** the cost is a straight line in the surplus variance kept.

| Surplus kept | draw size, about | cost, s100 / s200 |
|---|---|---|
| 25 % | .49 | 3.3 / 3.3 % |
| 50 % | .57 | 2.2 / 2.1 % |
| 75 % | .64 | 1.1 / 1.0 % |

- Peak shear is a loss against climatology with either draw (1.13 or 1.17), so .4 does not change a goal-2 letter there, it deepens the loss. Its gains (low Ri 31.3 -> 28.9, step variance near 1) are real.

**060 prediction check:** `ft_wd4z3_s200` 1.171 [1.119, 1.228], predicted 1.155-1.195: held. `dr25_stlaw_s101` 1.272, predicted 1.23-1.29: held. dr41: missed, as above.

## 3. What could make it wrong
- **Strongest objection to dr43:** the loss may not ask for it. Per-layer CRPS cannot see whether loud layers come together; only the 10 % energy-score share and the level scores can. The net may put little variance on the free numbers. dr41 shows that numbers on offer do get used, but not in what share.
- A start size of exactly 0 is a saddle for fair CRPS, hence the start at .1.
- Free wind noise without matching T could raise low Ri at 3-6 km. Line 4 guards this; I did not test it.
- The paper table moves noise at a fixed share in every state. A trained net will not.
- Fixing sizes by the state also removes real "rough day" bunching. The training target has a link of .19 on the same kind of rows, so some must stay. The old 4 numbers are kept for that.
- The draw sizes in B assume surplus variance grows with the square of the draw. No run between .4 and .7 exists.

## 4. Next experiment
**dr43_locnoise_s101**, after the Crucible and about 25 lines of opt-in code. Rule, set now, against `mr33_siteT10_lw3`, b5 2019-21, raw. All must hold:
1. Peak shear 3-12 km: paired ratio at most **.90** with the range below 1 (dr41 reached .924).
2. Mean peak at least 12.7 and link at most .35 (on the 875 complete balloons; reference 11.60 and .50).
3. No Rule S cell more than 1 % worse with a clear range, also against `_b2`.
4. Low Ri 3-6 km not above the reference with a clear range.

Any line missed: close, no second seed. All met: seeds 202 and 303, then the fine-tune with the same key, and there arm I's draw against .4.
Prediction: ratio .84-.90, peak 12.7-13.4, link .24-.36.

**Code:** `noise_local = true`, default off. Widen `eps` by 70; the trunk reads only its first 32, so its layer shapes do not change. Test: off = same weights and same draws as today; on = output unchanged when the 70 numbers are 0.

**Blueprint (checker: 8 of 8 fields filled; Crucible not run, it needs the other agent)**
## 1. id_and_title
- id: dr43-state-sized-layer-noise
- title: One free noise number per wind layer, with a size set by place and season only
## 2. target_bottleneck
- target: peak wind shear 3-12 km (iss.58), fair CRPS over the station climatology 1.264 for mr33_siteT10_lw3 on balloons 2019-21
- gap: layer shears 4 apart are linked .50 in the net and .11 in balloons, mean peak 11.6 against 14.7
## 3. thinking_move
- move: ASSUMPTION_DELETER: drops the assumption that a member's own noise state may set how rough its whole column is
## 4. exact_math_and_mechanism
- equation: out[j] += g[j] * softplus(W2 silu(W1 c))[j], g ~ N(0,1) independent per layer and component, c = the noise-free normalised inputs, j = u and v steps with base at or above 1 km; the W2 bias starts so that softplus = .1, because size 0 is a saddle for fair CRPS
- shapes: c (B, 79), W1 79 to 64, W2 64 to 70, g (B, m, 70); eps grows from 32 to 102 and the trunk still reads its first 32
- fixes: FIXES. The raw net draws small-scale shear as separate events, trained with the same loss; nothing is changed after sampling
## 5. code_insertion_point_and_shipping
- insertion: tempest/generator/model.py:347
- flag: noise_local = true, default off, stored weights and draws unchanged when off
- onnx: MatMul, Softplus, Mul, Add; eps input grows, no random op in the graph
- bundle_mb: 72.6
- latency_ms: 132 estimate
- parity: torch against ONNX on fixed eps and chi, within the present export tolerance
## 6. graveyard_clearance
- nearest: t3_lowrank8_invts, local-t-scale, more-shared-head-noise (dr.41)
- difference: all three either sized the noise from the trunk state, which holds the member's own noise, or were added at sampling time; here the size cannot see the noise and it is trained
## 7. falsifiable_prediction
- metric: peak shear 3-12 km paired ratio to mr33_siteT10_lw3 between .84 and .90, mean peak at least 12.7, link of layers 4 apart at most .35
- flight: peak wind shear sets the bending load and control margin in ascent
- why: on finished members, giving 25 to 50 % of the step variance to free numbers moves the link to .36-.24 and the ratio to .88-.84
## 8. discriminating_screen_2019_21
- data: b5 balloons 2019-21, raw, seed 101 against mr33_siteT10_lw3 and _b2
- hours: 0.8
- pass: paired ratio at most .90 with range below 1, mean peak at least 12.7, link at most .35, no Rule S cell more than 1 % worse clear, low Ri 3-6 km not higher clear
- fail: any line missed closes the idea without a second seed

**Config** `configs/rebuild/dr43_locnoise_s101.toml`: as `mr33_siteT10_lw3` (`noise_t_dims = 8`, `noise_t_head = 4`) with `noise_local = true`, `seed = 101`.

**Queue rows:** copy the seven `dr41_head32_s101_*` rows with `dr41_head32_s101` -> `dr43_locnoise_s101`, `dr.41` -> `dr.43`, `more-shared-head-noise` -> `state-sized-layer-noise`, and order + .04 (3.47 to 3.476). `validate_queue.check` on the result gives one complaint only: the config does not exist yet. Disk under .3 GB. **Do not queue before the code and its test exist.**

Not checked: Rule S cells and low Ri of dr41, RH and T links, belts and seasons, heights outside 3-12 km, years outside 2019-21, the pooled four-seed net, real ONNX size and speed.
