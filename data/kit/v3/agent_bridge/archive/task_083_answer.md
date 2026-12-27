# Answer to task_083

answered 2026-12-26 15:40; check it before use

# task_083: three missed guards against Earth-GRAM 2026

## 1. Answer
1. **Calm with inversion at the pad:** the net has no tie between calm and inversion inside a case. The training target already lost it: a random day's departure is added without looking at the row's wind or stability. Fix: turn the donor to the row's wind, draw it from the same low-level state. Blueprint below. Today's loss is also blind to the tie; a pair score sees it and is step two.
2. **250 m wind steps:** mostly the yardstick. With the same report heights on both sides, 1.13 becomes **1.05 [.99, 1.10]**, inside the guard. No net fix. The same fair reading puts the base nets at .80, which today's reading hides.
3. **Low Ri:** mostly the net. 5.26 becomes 4.56 on the fair reading; with `depart_swap` it is 4.24. `dr44-tie-pair` on top is worth a run, but **no known fix reaches the 20 % guard**.

## 2. Evidence
b5, 2019-21, the 875 complete cases, raw members. Ranges: 95 %, stations redrawn. All looks are exploratory; nothing here is a verdict.

### Part 3, pad (first)
Net / balloon, arm I seed 100. Lift = joint share / (calm share x inversion share).

| Group | Joint | Calm < 2 m/s | Inversion > 2 K | Lift |
|---|---|---|---|---|
| All | .021 / .082 (.25) | .214 / .283 | .083 / .129 | 1.18 / 2.25 |
| Night | .031 / .130 | .230 / .375 | .122 / .185 | 1.12 / 1.88 |
| Day | .013 / .045 | .201 / .212 | .052 / .086 | 1.19 / 2.47 |
| Below 30 deg | .013 / .040 | .230 / .241 | .037 / .053 | 1.51 / 3.12 |
| 30-60 deg | .029 / .139 | .228 / .417 | .104 / .176 | 1.21 / 1.89 |
| Above 60 deg | .024 / .078 | .164 / .170 | .135 / .199 | 1.08 / 2.30 |
| **Without seven stations** (719 cases) | .016 / .045 (.35) | **.191 / .191** | .072 / .097 | 1.13 / 2.40 |
| Seven stations only (156) | .045 / .256 (.18) | .317 / .712 | .135 / .276 | 1.06 / 1.31 |

- **Split of the miss (log shares, all cases):** missing tie about 47 %, too few inversions about 32 %, too few calms about 21 %.
- **The calm part is seven stations** (KSM00047155, INM00042182, CIM00085586, USM00072233, USM00070361, SAM00040394, RSM00024688). Elsewhere the calm share is right, and the tie is still missing.
- **No tie inside a case:** independent draws of calm and inversion inside each case would give a lift of 1.17. The net gives 1.18. When there is an inversion it is calm in 25 % of members and 64 % of balloons.
- Base net `mr33_siteT10_lw3`: ratio .19, lift 1.19. `dr25_swap_s101`: .18, 1.15. The donor swap does not touch this.

**Where the target loses it.** Balloon-ERA5 pairs; donors through 2018 from half of the places, judged on 22,148 soundings of 2019-21 at the other 405 places. Factors as in training, 70 % of rows take a departure.

| Target | Calm | Inversion | Joint | Lift | > 10 m/s | CRPS 10 m speed |
|---|---|---|---|---|---|---|
| Balloon | .377 | .133 | .075 | 1.50 [1.39, 1.61] | .0187 | |
| ERA5 | .317 | .078 | .030 | 1.23 | .0157 | |
| **Today** | .286 | .126 | .041 | **1.13** [1.03, 1.23] | .0184 | 1.233 |
| Wind shift by the row (dr.14) | .361 | .127 | .054 | 1.19 | .0106 | 1.119 |
| Shift + direction octant (open idea) | .381 | .127 | .061 | 1.27 | .0108 | 1.106 |
| Donor turned to the row's wind | .356 | .126 | .055 | 1.23 | .0163 | 1.169 |
| Turned + same speed and inversion class | .366 | .125 | .066 | 1.44 [1.35, 1.53] | .0164 | 1.147 |
| **Shift + turned + class, ground factor .75** | .389 | .125 | **.071** | **1.46** [1.38, 1.54] | .0163 | 1.063 |

- Only the class brings the tie back. The shift or the octant alone stays at 1.27 or below.
- Turning brings the calms back without cutting each cell into eight.
- Cost: speed CRPS of the target at 3-10 km +1 to +2 %, because cells are thinner. Spread of u and v at 1, 3, 6 and 10 km moves by at most 1 %.

**Today's loss does not see the tie; a pair score does.** Balloons through 2018. Members are four other days of the same place, month and half day; in the untied set each member takes its inversion from yet another day. All eight days differ. Cells with at least 9 / 12 / 16 days (91,494 / 66,205 / 36,569 cases).

| Score | Untied members are worse by, % |
|---|---|
| Each quantity alone (today's loss) | +.12 [-.20, +.44] / +.05 / +.12: blind |
| **Speed + inversion and speed - inversion, scaled** | **+.97 [+.62, +1.33] / +.93 [+.48, +1.28] / +1.30 [+.77, +1.90]** |
| Calm depth x inversion depth | +.92 [.00, +1.85] / +.86 [-.32, +1.94] / +1.43 [+.19, +2.70] |
| Noise check: tied against four other tied days, pair score | +.04 / +.09 / +.33 |

- **Two earlier versions of this test gave the opposite sign** for the pair score (-1.95 % and -1.33 %). They were faulty: days could repeat within a case, or members shared days, and both make the spread term wrong. I replaced them because of that fault. If you repeat the test, use days that all differ.
- Order: target first. A pair loss on today's target would teach a lift of 1.13. Ledger 0x9e put the wind-stability loss on hold for the same reason.
- Arm I learns from real balloons and still has a lift of 1.18, in line with a loss that cannot see the tie.

### Part 1, wind steps
Fair reading: for each balloon keep only the grid heights with a report in their own half step, draw straight lines between them, and do the same to every member.

| Step | As judged | Same heights, arm I | Same heights, base | Same heights, `dr25_swap_s101` |
|---|---|---|---|---|
| 250 m | 1.130 [1.08, 1.19] | **1.050 [.99, 1.10]** | **.799 [.76, .84]** | .804 |
| 500 m | 1.042 | .984 | .900 | .901 |
| 1000 m | 1.028 | 1.000 | .927 | .927 |
| 2000 m | 1.024 | 1.012 | .951 | .947 |

- Seeds 200 and 300 give 1.051 and 1.050.
- The guard's 250 m steps lie only between 500 and 2000 m (four layers): 1.109 at 500-1000 m, 1.154 at 1000-2000 m. Belts (< 30 / 30-60 / > 60): 1.16 / 1.06 / 1.10 and 1.23 / 1.13 / 1.08.
- By number of wind reports between 500 and 2000 m: 0-4 reports 1.48, 5-9 reports 1.07, 10 or more 1.09. On the fair reading 1.20, 1.00, 1.08.
- **Do not use "layers with a report at both ends".** It gives .98, but significant levels are sent where the wind bends, so those layers are picked for large steps. In the densest quarter of soundings the plain ratio is still 1.16 [1.04, 1.29]. That is why I use the same-heights reading.

### Part 2, low Ri
Per 1,000 layers, net / balloon, as judged and with the same heights on both sides.

| Height | Arm I as judged | Arm I fair | `dr25_swap_s101` fair |
|---|---|---|---|
| All from 1 km | 44.1 / 8.4 = 5.26 | 34.0 / 7.4 = **4.56** [3.8, 5.8] | 31.6 / 7.4 = **4.24** [3.4, 5.6] |
| 1-3 km | 3.37 | 3.10 | 2.39 |
| 3-6 km | 3.80 | 3.13 | 3.10 |
| 6-9 km | 6.36 | 5.10 | 4.36 |
| 9-12 km | 6.44 | 5.76 | 4.81 |
| 12-18 km | 8.36 | 7.10 | 9.02 |

- Straight lines do not hide many layers: the balloons' share falls from 8.4 to 7.4 when thinned by their own reports, the net's from 44 to 34.
- `dr25_swap_s101` is a base net and arm I a fine-tuned one. Against its own base (4.68 fair) the swap gives 4.24.
- Cause as in task_076: another day's T departure in kelvin, plus what the net adds itself.

**What is left for `dr44-tie-pair` with the swap on** (rows through 2018, real `swap_donors`, 15 sweeps, 5 classes, batches of 2048), 3-6 km:

| | Low Ri | Weak ratio |
|---|---|---|
| Target today | 42.0 | 1.10 |
| Target with swap | 29.1 | 1.06 |
| Target with swap and retie | 27.1 | .86 |
| Net `dr25_swap_s101` as it is | 30.3 | 1.34 |
| Same net, link of the swap target (pair loss alone) | 24.0 | |
| Same net, link of swap + retie (both parts) | **21.4** | |

At most -29 %, and about -24 % at the closure seen for the turning pairs (.81). That is above your 10 % line, so task_077 goes on. Almost all of it needs the pair loss: the retie alone takes 2 off the target.

### Attack on line 4 of 0xdf
- **"0.986 of balloons as rms" says nothing.** The rms is almost all mean lapse rate (about 6 K/km), so any net passes.
- The centred spread is the honest number, and it misses for every net: .867 swap, .870 and .869 references, .845 arm I; .81 on the same heights.
- **But narrowing is not how the swap won.** I narrowed the references' T steps to the swap net's spread, layer by layer: that explains 8 % and 5 % of the drop in low Ri. The pass stands.
- What the number hides is a wrong shape. dT/dz at 3-6 km, K/km: .1 % point -10.0 balloons, -12.9 swap, -13.2 reference; 99 % point **+.2 balloons, -.9 swap, -1.0 reference**. Too many overturning layers and too few stable ones.
- For seed 202 the written rule stays as it is. For later rows use centred spread against balloons, plus the 1 % and 99 % points.

## 3. What could make it wrong
- The target table chose turning, classes and the factor .75 on 2019-21. It needs a clean judge (section 4).
- The pair-score test uses other days as members, so it shows that the score can see the tie, not that training with it works.
- The same-heights reading uses T and wind reports from the raw files within one hour of the case. Reports between grid heights move to the nearest one.
- Balloon counts are small in the seven-station group (156) and for low Ri above 12 km (about 3 per 1,000).
- The log split of the pad miss depends on the order of the parts by a few points.
- The re-paired net values are a ceiling. Training may move the spreads too.
- Not checked: the other goal-2 rows on the fair reading, other seeds for the pad table, seasons.

## 4. Next experiment, with a pass rule written first
**A. Pad target, before any training (CPU, about 5 minutes).** Same code, frozen choices, on data I have not used: land places of the unused half, 1991-94, donors from the other half without those years. Pass: lift of shift + turned + class at least .85 of the balloons' and above today's with a clear range; joint share .80 to 1.20 of balloons; share above 10 m/s .80 to 1.20; spread of u and v at 1-10 km within 2 %. A miss closes the idea before a GPU hour is spent.

**B. One base seed (101)** only after A. Rule in the Blueprint.

**C. Guard wording, your decision.** I propose to print the same-heights ratio beside today's for guards 1 and 2 and to let it decide in future tables only. By that reading arm I meets guard 1 (1.05) and still misses guard 2 (4.56). The base nets would miss guard 1 (.80), so this is not a loosening. Table 0xde stays as written.

## 1. id_and_title
- id: depart-state-turn
- title: Balloon departure turned to the row's wind and drawn from the same low-level state
## 2. target_bottleneck
- target: calm with inversion at the pad, share of members over share of balloons, goal-2 guard 7, b5 2019-21
- gap: .19 in the base net and .25 in arm I, guard asks .80 to 1.20; lift 1.19 and 1.18 against 2.25
## 3. thinking_move
- move: ASSUMPTION_DELETER: drops the assumption that the gap between balloon and ERA5 does not depend on the wind direction, wind speed and stability of the day
## 4. exact_math_and_mechanism
- equation: class k = (30 deg zone, month, ERA5 10 m speed in {<1.5, 1.5-3, 3-5, >5} m/s, ERA5 T300-T10 in {<-1.5, -1.5-0, 0-2, >2} K); donor j drawn uniformly in k; a = angle of row's ERA5 10 m wind minus donor's; (du, dv) = R(a) (du_j, dv_j) at all heights, dT = dT_j; plus linear shift m(x) = W_cell [1, u and v at 10, 100, 300, 1000 m, T300-T10, T1000-T10], faded to 0 at 3 km, departures being residuals of it; ground wind factor .75 rising to 1 at 1 km
- shapes: class key (B,), angle (B,), departure (B, 176), W (72, 11, 3 x 44); targets stay 179
- fixes: FIXES. The raw net trains on a target that holds the tie of calm and inversion; nothing is changed after sampling
## 5. code_insertion_point_and_shipping
- insertion: tempest/generator/train.py:2202 for the turn, and tempest/generator/train.py:693 for the class key
- flag: depart_state_turn = true with its own bank file, default false, random stream and histories unchanged when false
- onnx: no change, training only
- bundle_mb: 72.4
- latency_ms: 131 estimate
- parity: exported graph is the same, present tolerance holds
## 6. graveyard_clearance
- nearest: depart-by-flow-direction (closed, 0x92), depart-ground-shift-by-direction (open), depart-cond dr.14
- difference: the closed one keyed on direction only and was judged on night calm, where it added .0033 over the shift; here the donor is turned, not keyed, and the new part is the speed and inversion class, the only one that moves the lift (1.27 to 1.46). It takes over the open idea and does not run beside it
## 7. falsifiable_prediction
- metric: goal-2 guard 7 from .19 to about .34 in the base net, lift from 1.19 to at least 1.30, calm share from .193 to about .25
- flight: calm with a strong inversion holds toxic exhaust and fog at the pad, so launch rules turn on this joint share
- why: the target's joint share rises from .041 to .071; the base net holds .016, 39 % of today's target, and the same part of .071 is .028 against .082 in balloons (two different sets of places, so a rough figure)
## 8. discriminating_screen_2019_21
- data: b5 balloons 2019-21, raw, seed 101 against mr33_siteT10_lw3 and _b2, with and without the seven stations
- hours: 0.9
- pass: against both, joint share ratio at least .30 with the paired gain clear of 0, lift at least 1.30, calm share not above balloons in the 719 cases by more than 10 %, share above 10 m/s within 10 % of the reference, every Rule S cell not more than 1 % worse clear
- fail: any line missed closes it without a second seed; meeting it does not meet the guard

**Notes for a patch, not written yet**
- Step two, only if B passes: the pair score on 10 m speed and T300-T10 as its own arm, weight 0 by default.
- The bank has no donor wind or state. It needs a new file with the donors' ERA5 10 m wind and T300-T10; old arrays stay bit for bit.
- `depart_swap` cannot simply be combined: with 16 more classes a batch leaves two or three rows per group. Test this arm alone first.
- Ask for the patch only if A passes.
