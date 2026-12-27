# Answer to task_015

answered 2026-12-25 04:48; check it before use

## 1. Answer in 3 lines or less
Q1: by the written rule UNDECIDED at 6-12 km (1.042, between 1.03 and 1.055), so no arm; but what the clean bank ADDED sits in the target above 1 km (each net tracks its own target equally well on either bank), and about two thirds of it at 0-1 km.
Q2: cause of the small net shortfall (4-5 %, 6-12 km) not settled; early stop is ruled out. Q3: the fine-tune target holds the v-T tie fully (N +.290, S +.334); the net does not learn it unless the cross loss asks.
Q4: training noise is likelier than the cross loss: the plain seed change moves the same links by as much or more (+.074, +.077, +.078).

## 2. Evidence

### Q1 (RUN, 769 of the 1,538 cases, 44 stations, station bootstrap)
T error/spread; 1 = right width. "Own" = 20 draws from the net's own target, with the T scale 1.4 and the 70 % share the saved configs hold.

| net | km | vs balloon | vs own target [95 %] | outside share: balloon / own draws |
|---|---|---|---|---|
| mr33_siteT10 | 0-1 | 1.059 | 1.019 [.982, 1.058] | .116 / .116 |
| | 1-3 | 1.040 | .995 [.947, 1.046] | .122 / .112 |
| | 3-6 | 1.052 | 1.024 [.989, 1.061] | .152 / .138 |
| | 6-12 | 1.072 | **1.042 [1.010, 1.076]** | .147 / .141 |
| mr33_siteT10_lw3 | 0-1 | 1.063 | 1.012 [.979, 1.044] | .128 / .118 |
| | 1-3 | 1.064 | 1.017 [.971, 1.065] | .137 / .125 |
| | 3-6 | 1.062 | 1.035 [1.004, 1.073] | .158 / .145 |
| | 6-12 | 1.079 | 1.050 [1.021, 1.082] | .149 / .145 |
| mr16_base | 0-1 | 1.028 | 1.010 [.983, 1.039] | .109 / .123 |
| | 1-3 | 1.025 | .998 [.951, 1.044] | .114 / .119 |
| | 3-6 | 1.024 | 1.022 [.989, 1.059] | .135 / .137 |
| | 6-12 | 1.048 | 1.052 [1.023, 1.084] | .135 / .142 |

By belt, "vs balloon / vs own target":

| net | km | below 30 | 30-60 | above 60 |
|---|---|---|---|---|
| mr33_siteT10 | 0-1 | 1.073 / 1.039 | 1.087 / 1.015 | 1.040 / 1.016 |
| | 1-3 | 1.069 / 1.087 | 1.031 / .980 | 1.040 / .980 |
| | 3-6 | 1.107 / 1.077 | 1.017 / 1.056 | 1.065 / .989 |
| | 6-12 | 1.060 / 1.088 [1.016, 1.159] | 1.072 / 1.050 | 1.075 / 1.020 |
| mr33_siteT10_lw3 | 0-1 | 1.086 / 1.044 | 1.075 / 1.005 | 1.050 / 1.007 |
| | 1-3 | 1.088 / 1.117 | 1.072 / 1.022 | 1.052 / .983 |
| | 3-6 | 1.112 / 1.096 [1.014, 1.172] | 1.044 / 1.083 [1.019, 1.145] | 1.063 / .988 |
| | 6-12 | 1.066 / 1.088 | 1.081 / 1.059 [1.014, 1.111] | 1.082 / 1.030 |

- **Clean bank vs old bank.** Against balloons siteT10 is worse than mr16_base by +.031, +.015, +.028, +.024 (four bands, low to high). Against its own target it is worse by +.009, -.003, +.002, -.010. So the added loss is target width, not net. These differences are read off the two rows; I did not bootstrap them as pairs.
- **Is the frame the explanation?** Supported, not proven. Outside share, siteT10 minus mr16_base, at stations <50 / 50-200 / >200 m off the grid ground (334 / 375 / 60 cases; 20 / 22 / 4 stations): 0-1 km -.005 / +.014 / +.021; 1-3 km +.003 / +.010 / +.020; 3-6 km +.010 / +.023 [.005, .043] / +.017; 6-12 km +.002 / +.021 [.009, .034] / +.016 [-.023, .046]. The old bank helps where station and grid ground differ, and hardly at flat stations. At 0-1 and 1-3 km as well, though those ranges are weak.
- **My task_014 side check fails as literally written** ("no larger at >200 m than at <50 m"). The direction I wrote was wrong for the idea it was meant to test, so I count it as no test passed.

### Poleward of 60 (iss.50)
- Below 6 km the polar nets match their OWN target (.98-1.02 on both site nets) while balloons are 2-8 % further out than target draws: balloon/target error 1.024, 1.061, 1.077 [1.008, 1.157] on siteT10 at 0-1, 1-3, 3-6 km. At 6-12 km 1.054, own 1.020 [.967, 1.071].
- So Main's "T too narrow in every layer" holds against balloons, but the cause below 6 km points to the TARGET, not the net. Only 3-6 km has a range clear of 1; 14 stations.
- For p18 this fits Main's reading: links made right, layer spread still short, so column spread falls short. An older loss with too-strong links was hiding the short layers. I did not re-derive the p18 pairs or the 1.71 / 2.06 ratios (READ from the packet).
- If a fix is wanted there, it is a polar T departure question, not a loss question. Not a request for wider departures: iss.49 already says no to that in general.

### Q2 (READ of logs, code and finished results)
- **Early stop: ruled out.** The saved nets are the last step: `keep_last = true` (`i5e_base.toml:52`), and the saved validation loss equals the step-8000 value in all 16 nets of mr16_base, siteT10, siteT10_lw3, lx6_lw3.
- **Validation cannot answer the question as logged.** It scores against plain ERA5 with NO departure (`train.py:1419`, departures are added to training batches only). T spread/skill there is 1.05 at the end; that is not "5 % too wide against the target".
- **Spread is still growing when training ends:** that number goes .95, .97, .99, 1.01, 1.03, 1.05 over the last 3,000 steps while T CRPS is flat. Total validation loss has its minimum at steps 1000-1500 and rises to the end (siteT10 1.062 to 1.266). Rising is expected when the target is wider than ERA5, but over-fitting would look the same; the log cannot tell them apart.
- **Longer training is already tried and closed:** 16k-step base, after the fine-tune: T miss rate .125 to .114, but T CRPS 5-12 km +.7 % and 0-1 km +.8 % (inside its range) (`MASTER_PLAN.md:702`, 0w6; 12k in 0w9). So step count does move spread, and it is not free. Do not reopen it for this.
- **Member count, energy score:** the CRPS is the fair form (alpha 1), which has no bias to narrow spread at 4 members; the energy-score weight is only .1. Unlikely, not tested.
- **Layer loss:** 1.042 to 1.050 at 6-12 km, .995 to 1.017 at 1-3 km. Small, one seed.
- **Conditioning recall** remains open.
- **Cheapest read that separates recall from the rest** (inference only, no training): the same net's error/spread against its own target, 6-12 km, same stations and months, (a) on the held-out 14-day blocks of years to 2018, (b) on training blocks of those years, (c) on 2019-21. Narrow on (c) only = recall or climate drift. Narrow on all three = loss or steps. Clean on (b) only = over-fitting.

### Q3 (RUN, rows to 2018: 268,874 rows, 551 stations, 478 N and 73 S; |lat| from 25; station x month means out; v sign turned in the south)

| | v 0-1 / T 0-1, N | S | v 1-5 / T 0-1, N | S |
|---|---|---|---|---|
| fine-tune target | +.290 [.276, .304] | +.334 [.276, .389] | +.251 [.238, .263] | +.334 [.290, .374] |
| balloon | +.290 | +.334 | +.251 | +.334 |
| ERA5 | +.310 | +.380 | +.267 | +.357 |
| net siteT10_lw3 (seed 2) | .097 (.148) | -.016 (-.062) | .155 (.203) | -.085 (-.125) |
| net lx6_lw3 | .301 | .289 | .264 | .309 |
| net arm I | .067 | .035 | .142 | -.036 |

- Target = balloon to .001 here, by construction; the splice starts at 11 km. The random departures added during training should dilute the tie by about 5 % (arithmetic, GUESS, not run).
- Arm I against its start net: N -.030, S +.051. Fine-tuning alone neither creates nor destroys the tie.
- lx6 change at 0-1 km: N +.204 [.156, .246], S +.305 [.229, .375]; seed changes are .05 or less. This repair is real beyond seed noise.
- **What would keep it:** start from `mr33_lx6_lw3.pt` AND keep `layer_cross_weight = 0.6` on. Existing switches: the cross loss uses the data target before the splice (`train.py:1388-1390`) and is refused only with `ft_anchor_pair` (1217-1220). No new code, so no blueprint.

### Q4 (RUN, every second case, tropics)

| T link, km | lx6 minus siteT10_lw3 | siteT10_lw3 seed 2 minus seed 1 | mr16_base seed change |
|---|---|---|---|
| 11-14 | -.049 [-.087, -.010] | -.017 | -.051 |
| 12-15 | +.050 [.021, .081] | +.074 [.044, .103] | +.091 |
| 13-16 | +.059 [.006, .104] | +.077 [.052, .103] | +.037 |
| 14-17 | +.023 | +.078 [.057, .095] | +.052 |
| 15-18 | -.046 | -.034 | not tabulated |

- Same sign and pattern as a plain seed change, and no larger. The tropical u 5-12 / T 1-5 tie, the proposed route, did not clearly move (+.032 [-.009, .073]), while the seed change moves it +.117.
- The layer loss itself moves these links far more (12-15 km -.295 and -.178 on two seeds).
- **This cuts the other way too:** the poleward "repair" of the u 5-12 / T 1-5 tie (+.149) is no larger than the seed change (+.169). Do not credit it to the cross loss on one seed.
- The station bootstrap holds no seed noise, so a one-seed range that leaves out 0 does not prove an effect on links.

## 3. What could make it wrong
- **Two departures from the rule I wrote.** Every second case was used (RAM). And "ERA5 of that case" was replaced: only 22 case times were in the store, so each target uses five ERA5 days at the same station in 2019-21 (median 8, at most 20 days away), moved to the case's day and hour. This makes the target draws less tied to the exact day. Any effect of 1-2 % would move the 1.042 across a line.
- **One correction after a first look.** My first target was in the wrong height frame; two far stations showed 4 K offsets. It now re-reads at station height as the bench does. The numbers above are after that fix. Leaving out stations over 200 m off gives 1.037 [1.006, 1.072]: same verdict.
- Many bands, belts and nets were read; single belt ranges just clear of 1 are weak.
- One seed for siteT10_lw3 and siteT10 in Q1. Main's full-sample 1.086 / 1.056 against balloons are 1.072 / 1.048 on my half.
- Q4 compares with one seed change per recipe: a size, not a distribution.
- Not checked: low Ri +1.5 per 1000 at 3-6 km, the p18 pairs, recall in-sample, other variables.

## 4. Next experiment
**Wait for seed 2 of mr33_lx6_lw3 first.** Then one fine-tune: arm I's recipe with two changes made together, `init = models/rebuild/mr33_lx6_lw3.pt` and `layer_cross_weight = 0.6`. Comparison for the tie: arm I, same seed.

Pass rule, all needed:
1. Rule S against `mr16_s100`: no other cell more than 1 % worse with a clear range.
2. v 0-1 / T 0-1 tie at least +.20 in EACH hemisphere, 2019-21 members.
3. Gain over arm I at least +.10 in each hemisphere, lower end above 0.
4. Polar p18 at most 1.10.

- Fail on 2 or 3 = the fine-tune wipes the tie even with the loss on; stop, do not raise the weight.
- Tropical T links: report them, but a change under .08 on one seed is not read as an effect.
- Forecast (GUESS): tie .25-.30 in both hemispheres; the risk is line 4, since arm I passed at 1.069 with little room.
- Seed 2 of the base first needs its own tie: under +.20 in either hemisphere, do not queue this.
