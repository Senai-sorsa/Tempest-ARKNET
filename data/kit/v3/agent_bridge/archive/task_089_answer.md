# Answer to task_089

answered 2026-12-26 19:49; check it before use

# Answer to task_089

## 1. Answer
1. **Cause:** the local noise did not shrink and was not cancelled. It stayed near its start size (about 1 % of the step variance), because the loss charges for free layers and pays almost nothing back. Part of the fault is in the target: 29 % of rows are bare ERA5, and that chance draw ties all layers of a member together.
2. **Stop here with noise changes for iss.58.** The one clean noise variant (dr.41 wind above 1 km only) reaches about .935, short of the .90 line. A peak-shear loss on today's target would pay for the wrong thing.
3. **One lever is proven in a trained pair:** a departure on every row, peak error .861 [.847, .875]. It is your open idea `depart-every-row`. My forecast for its size-neutral form is .92-.96, so I would not run it alone; put it in the next bank rebuild.

## 2. Evidence
CPU, 4 threads, printed only. Peak = largest wind step 3-12 km, 1/s x 1000. Ranges: station bootstrap.

### Q1. What the training did with `noise_local`

| dr43, rms local size (starts at .1) | 1-3 km | 3-6 | 6-9 | 9-12 | 12-18 |
| --- | --- | --- | --- | --- | --- |
| size, standardised steps | .162 | .166 | .190 | .194 | .163 |
| share of the members' step variance, % | .9 | .9 | 1.2 | 1.3 | .5 |

So it grew a little and was never taken up. Loss change when I move part of the wind-step variance to free Gaussian numbers (total 2.598, all x 1e-3):

| part moved | total | of which shear tail | energy score |
| --- | --- | --- | --- |
| 10 % | +16.9 | +13.7 | -.4 to -1.3 over the three rows |
| 25 % | +48.7 | +39.7 | |
| 50 % | +111.8 | +90.6 | |

- **The payer is the shear-tail term** (58 % of the shown loss). Free Gaussian numbers have thinner tails than the shared ones.
- Independence itself is cheap but still uphill: dealing whole layer steps out anew among members keeps each layer's spread, and costs +3.2 to +3.9 (a quarter of layers), +9 (half), +17 (all).

**The target holds a coin flip** (12,000 rows, 2010-18):

| rows | peak mean | q10 / 50 / 90 | link, 4 layers apart |
| --- | --- | --- | --- |
| with departure, 71 % | 16.8 | 9.8 / 15.3 / 24.7 | .17 |
| bare ERA5, 29 % | 7.0 | 3.5 / 6.3 / 11.3 | .32 |
| all | 13.9 | 5.1 / 12.9 / 22.8 | .27 |
| balloons 2019-21 | 14.7 | | .11 |

The net cannot see which kind of row it has. The right answer to that target is a member that is loud, or quiet, at every height.

**How much of the link is this? Only part.** Old nets of one recipe, chance .7 (two seeds) against 1.0:

| net | target link | net link | target peak | net peak |
| --- | --- | --- | --- | --- |
| `t6a_p07_fair`, `t6a_p07_s100` | .25 | .41, .40 | 11.8 | 9.9, 9.9 |
| `t6a_depart10` | .18 | .37 | 13.9 | 11.1 |

The target row uses the present base's bank with factor 1, so it is close to but not the same as what these nets saw. Even with the flip gone the net's link is twice its target's. The rest is the net's own: few shared numbers and no loss term that objects.

### Q2. Can dr.41's gain be kept without its cost?

| form | peak against the reference | low Ri 0-1 / 6-12 km, % |
| --- | --- | --- |
| reference | 1 | 26.4 / 6.2 |
| dr.41 as trained | .935 [.923, .948] | - / 6.8 |
| dr.41 steps above 1 km on the reference below, reference T | about .935 | 26.7 / 6.1 |

(These are my 911 complete cases; your .924 is on your case set.) The low-Ri rise aloft comes from its temperature, the 0-1 km cost from its lowest steps. So "shared wind numbers only above 1 km" is clean, but it misses .90. The random join costs .7 % in u, v level CRPS [.2, 1.1]; a trained form need not.

**A new loss alone does not repair it.** Peak-shear CRPS on 6,000 target rows, change x 1e-3 when layers are dealt out anew:

| layers dealt | all rows | rows with departure | bare rows |
| --- | --- | --- | --- |
| a quarter | -1.9 | -85.8 | +199 |
| half | +24.7 | -104.5 | +334 |
| all | +71 | -95.7 | +471 |

On today's target such a term would reward the wrong link. The target has to change first.

### Q3. Ceiling on balloons, 2019-21 (911 cases, 44 stations; climatology on 845)

| change to finished members | peak against the reference | against climatology | u, v levels |
| --- | --- | --- | --- |
| reference as is | 1 | 1.205 [1.148, 1.263] | 1 |
| a quarter of layers dealt | .846 [.824, .873] | 1.017 [.982, 1.053] | 1.012 |
| half dealt | .838 | 1.005 [.960, 1.056] | 1.024 |
| half, only the size dealt | .829 [.789, .879] | not printed here | 1.009 |
| steps x 1.1 and a quarter dealt | .826 | .992 | not compared |
| arm I as is | .913 [.896, .930] | 1.096 [1.053, 1.138] | - |
| arm I, a quarter dealt | - | .991 [.960, 1.022] | - |

Noise can remove about all of the excess and reach climatology; nothing I tried is clearly below it. Beating climatology needs skill in the size of the day's shear. Your 1.264 is on another case set (559); compare within a table only. The dealt rows are diagnosis, not a product: applied after sampling they would be HIDES.

### The lever that did move a trained net
453 balloons (every second b5 case), 2019-21, raw, same recipe and seed:

| | `t6a_p07_s100` (seed noise) | `t6a_depart10` (every row) |
| --- | --- | --- |
| peak against `t6a_p07_fair` | 1.001 [.993, 1.008] | **.861 [.847, .875]** |
| u, v level CRPS, 4 bands | .990-1.002 | .990-1.007, no range clear of 1 |
| T level CRPS, 4 bands | .988-1.000 | .993-1.006, no range clear of 1 |
| low Ri 3-6 / 6-12 km, % (balloons .7 / 1.4) | 1.0 / 2.6 (base 1.0 / 2.7) | **1.5 / 4.1** |

Part of the gain is only size: full-size departures on every row raise the total variance. Shrinking to keep it lifts the target peak by 6.3 % (13.89 to 14.76), not 17.6 %. Hence my forecast of .92-.96. In the target, low Ri with the shrunk form goes 69 to 82 per 1000 at 1-3 km, 38 to 36 at 3-6 and 67 to 68 at 6-12.

## Blueprint (for the next bank rebuild, not for a run now)

## 1. id_and_title
- id: depart-every-row
- title: Every base row gets a balloon departure, at a size that keeps today's total variance
## 2. target_bottleneck
- target: peak wind shear 3-12 km, fair CRPS, raw, b5 balloons 2019-21 (iss.58)
- gap: base net 1.205 of climatology [1.148, 1.263] on 911 cases; mean peak 11.6 against 14.75 1/s x 1000; link of layers 4 apart .50 against .11
## 3. thinking_move
- move: ASSUMPTION_DELETER: drops the assumption that a training row may be a bare ERA5 column; no real column looks like one
## 4. exact_math_and_mechanism
- equation: y = y_ERA5 + s_v d_j with chance 1 (today chance .7); s_v = sqrt(.7) x today's factor, so u, v 1.3 to 1.09 and T 1.4 to 1.17; the variance p s^2 of the departure part stays as it is
- shapes: departure (B, 176), chance mask (B,) becomes all true where the class has donors; targets stay 179
- fixes: FIXES. The raw net trains on a target without the coin flip; nothing is changed after sampling
## 5. code_insertion_point_and_shipping
- insertion: no code; config keys read at tempest/generator/train.py:2190
- flag: depart_prob = 1.0 and depart_var_scale = { u = 1.09, v = 1.09, T = 1.17 } in the arm file; defaults unchanged
- onnx: no change, training only
- bundle_mb: 72.4
- latency_ms: 131 estimate
- parity: exported graph is the same, present tolerance holds
## 6. graveyard_clearance
- nearest: depart-every-row (open, target screen missed iss.56 by .019, 0x9a), depart-every-row-wind-complete (graveyard), gxs_dp85 (0tb, closed on T tails), t6a_depart10
- difference: this is the open idea itself, not a new one. Its record reopens it only inside the next departure bank rebuild, judged on other years with the rule written first. New is a trained dose pair for iss.58: .861 [.847, .875]. The earlier nets with a higher chance kept the full size; this one shrinks it
## 7. falsifiable_prediction
- metric: paired peak shear CRPS .92 to .96 of the reference, mean peak 11.6 to about 12.1, link .50 to about .45
- flight: peak shear between 3 and 12 km sets the bending load near highest dynamic pressure, so members that are too smooth hide the loads that matter
- why: in the dose pair a target peak 17.6 % higher gave the net 11.8 % and an error of .861; this form lifts the target peak by only 6.3 %
## 8. discriminating_screen_2019_21
- data: b5 balloons 2019-21, raw, seed 101 against mr33_siteT10_lw3, only after Main settles the reopening condition and the judge years
- hours: 0.9
- pass: paired peak shear at most .90 with range below 1, link at most .40, no Rule S cell more than 1 % worse clear, T above q90 not worse clear in any band, low Ri at 0-1, 1-3, 3-6 and 6-12 km not above the reference by more than 5 %
- fail: any line missed closes it for iss.58 without a second seed

## 3. What could make it wrong
- **The reopening rule stands in the way.** `depart-every-row` missed its target line by .019 (0x9a) and its record asks for a bank rebuild, other years and a rule written first. I looked at 2019-21 for this answer, so those years are no longer fresh for it. The screen block names them only because the form asks for them; Main must set other judge years.
- The old pair is one seed of the arm, an older recipe (4,000 steps, no layer weight) and another bank, with no year limit found in its config. It may have trained on 2019-21, for both sides alike. The paired reading holds, the absolute one does not.
- Warm T tails were the fault of 0tb (chance .85, full size). I did not score T tails here.
- The loss figures leave out `layer_weight` and are a rebuild of the terms on 6,000 rows, not the training log.
- The forecast .92-.96 is a scaling from one pair, not a measurement.

## 4. Next experiment, with a pass rule written first
None now for iss.58. Suggested record: "noise route closed: dr.41, dr.43 and the splice miss .90; ceiling is climatology".

When the bank is rebuilt (dr.25 / iss.47), add the arm above, seed 101 first. **Pass:** paired peak at most .90 with range below 1; link at most .40; no Rule S cell more than 1 % worse clear; T above q90 not worse clear; low Ri in all four bands not more than 5 % above the reference. Any miss closes it for iss.58 without a second seed. A peak-shear loss is worth a new look only on that target.
