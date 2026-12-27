# Answer to task_045

answered 2026-12-25 23:46; check it before use

# task_045: why the airport net still misses the day swing

## 1. Answer
**The other training rows pull the 10 m wind flat.** That costs about .28 of the missing .41; inputs, training length and station count cost little. One candidate (x10 weight on airport rows only) should reach about .58, just under the asked .60. Night inversions: KILL for loss changes, the training rows do not hold them.

## 2. Evidence
All numbers are mine, from small CPU counts on `rebuild_g4v3_1M_airport_tle2018.npz` (rows through 2018), `truth_fit_v2` / `truth_v3` (2019-21) and saved draws, unless a record is named. "Seen" = airports in the fit, "unseen" = airports left out. Shares on training rows have the noise of the truth removed by split halves.

### 2.1 Question 1: the missing .41 at fit airports
The gap is already there in training: on its own airport rows the net holds .57 to .61 of the swing in wind speed (reference net .25), against .588 on the 2019-21 reports.

**Probe:** a closed-form ridge fit of 10 m speed on the net's own inputs (no lat, lon) with 1,000 to 1,400 random cosine features, weighted by the real draw shares. No training run. It lands close to the real net, so I use it to split the loss.

| rows in the fit | seen | unseen |
|---|---|---|
| airports only | .914 | .744 |
| + land rows that kept their 10 m wind | .766 | .647 |
| + sea rows | .727 | .616 |
| + both (what the net trains on) | **.628** | **.529** |
| real net `mr44_swap_w10_v2` | .588 | .482 |

| cause | share of the .41 |
|---|---|
| (a) mixed training rows | **about .28** (half sea, half leftover land) |
| (b) inputs do not fix it | .02 to .09 (airports alone reach .91 to .98) |
| (c) loss on u and v, not on speed, and the rest | about .04, by subtraction |
| (d) training length | none seen: validation flat from step 7000 to 8000; 10 m wind is not logged alone |
| training rows against 2019-21 reports | about .02 |

- Airport rows are only 20 % of the 10 m wind draws. Leftover land rows are 21 %, sea and shore rows the rest.
- The leftover land rows are those `swap_of_base` (`build_airport_rows.py:147`) leaves outside the airports' range: median height 1,529 m, 90th percentile 4,112 m, and polar land. Below 60 degrees they have a mean 10 m wind of 1.7 to 2.0 m/s, airports 2.9 to 3.3.
- **Do not drop them:** without them the probe's error on those rows nearly doubles (from 1.8 to 3.2-3.4 m/s).
- Afternoon spread is also short: true error variance over net variance is 1.12 to 1.14 at 9 to 18 h, 0.98 to 1.06 at night.

Dose of airport rows in the same probe (two seeds, 1,000 features):

| airport weight | seen | unseen | sea error, m/s |
|---|---|---|---|
| now | .654 / .693 | .502 / .598 | 2.87 / 2.84 |
| x4 | .779 / .800 | .577 / .680 | 2.90 / 2.88 |
| **x10** | .844 / .852 | .604 / .707 | 2.94 / 2.92 |
| x30 | .903 / .898 | .615 / .722 | 3.02 / 3.01 |

x10 takes nearly all the unseen gain (+.10 to +.11). **CANDIDATE**, blueprint in section 4.

### 2.2 Question 4: night inversions
Share of night rows with 100 m warmer than 2 m, the judge's own pair where a tower has a 2 m sensor:

| rows | training rows | `mr44_swap_w10_v2` |
|---|---|---|
| airport rows | .494 | .547 |
| land rows without 10 m wind, below 60 degrees | .473 | .585 |
| leftover land rows, below 60 degrees | .335 | not read |

- 100 m over 10 m gives the same picture: airport rows .524, net .541.
- Open towers, night: .61 against 2 m (5 towers), .78 against 10 m (8 towers).
- **The net already shows as many as its rows, or more. Meeting the rows exactly gains nothing. KILL** any loss weight or inversion term for this.
- WAIT for rows that hold the towers' inversions. Towers are judge only, so it must be another source.
- Not split: balloon rows apart from ERA5 rows (the file has no such label), and why the net gives .434 at the tower sites but .55 to .59 on training rows.

### 2.3 Question 3: the 100 m swing
It leaks up. Size and hour of the pooled speed cycle by height, airport rows, first sample:

| height | training rows | reference net | airport net |
|---|---|---|---|
| 10 m | .76 at 13.6 h | .25 at 14.4 h | .56 at 13.9 h |
| 50 m | .33 at 15.1 h | .09 at 20.5 h | .27 at 14.6 h |
| 100 m | .37 at 23.4 h | .18 at 23.3 h | .13 at 16.0 h |
| 150 m | .43 at 0.0 h | .23 at 0.2 h | .06 at 18.2 h |
| 200 m | .48 at 0.5 h | .28 at 0.8 h | .07 at 23.5 h |

- **Sign turn:** training rows between 50 and 100 m, reference net between 10 and 50 m, airport net only between 150 and 200 m.
- The airport rows teach nothing from 100 m up. The land rows that do teach it have .39 at 22.4 h.
- A second row sample (below 60 degrees) at 100 m: two references .31 and .30, `mr44_swap_v2` .15, `mr44_swap_w10_v2` .11. The loss is far larger than the gap between the two references, so it is real on training rows. On the towers (.347 to .315, seed gap .017) it is likely but not proven.
- It comes with the airport rows, not with the x10 weight: the swap without the weight already halves it. Record 0xaa's false kink at 50 to 100 m is the likely path. **WAIT** for the 10-m-only rows; keep it as a guard here.

### 2.4 Question 2: the .106 between fit and judge airports
- The probe shows the same step (.628 to .529) and keeps it with airports only. So it is a limit of carrying over to new places, not of the net.
- **Latitude:** all of it sits below 45 degrees. 0-30: .526 to .409. 30-45: .636 to .462. Above 45: .617 to .622.
- **Size of the swing:** worst where the true swing is largest: .513 at fit and .371 at judge airports.
- **Distance to the nearest fit airport:** 300-600 km .493 [.42, .57] (48 airports), over 600 km .442 [.34, .59] (15). Not separable. No inland judge airport is nearer than 300 km.
- **Height:** over 400 m .416, 100-400 m .550, below 100 m .491; ranges overlap.
- **Number of stations** (linear probe, mean of 3 draws): 20 .55, 40 .68, 80 .80, 120 .73, 157 .76. Flat from about 80.
- More stations of the same archive: **WAIT**, small gain expected. Not tested: roughness and coast distance at the judge airports, and which input is missing.

## 3. What could make this wrong
- The probe fits mean speed by squared error; the net fits u and v by CRPS. It matches the net within .05, but the .28 is an estimate, not a measurement on the net.
- A deeper net may separate sea from land better than the probe. Then the gain is smaller.
- Probe results move by up to .10 between seeds on unseen airports; gains within a seed are steadier.
- The arm also takes the x10 off 10 m T and RH and off the sea rows. That goes back to the reference weights, but 10 m T must be watched.
- My own odds: about 30 % for the .60 line, about 80 % that the judge share rises clearly.

## 4. Next experiment
#### 1. id_and_title
- id: airport-only-ten-metre-boost
- title: Put the x10 weight on the 10 m wind of the airport rows only

#### 2. target_bottleneck
- target: day swing of 10 m wind at inland judge airports (mr.44, iss.21), raw model, 2019-21
- gap: share .482 at 69 inland judge airports and .588 at 197 fit airports, asked .60; on its own airport training rows the net holds .57 to .61

#### 3. thinking_move
- move: ASSUMPTION_DELETER: deletes the assumption that every row's 10 m wind deserves the same extra weight. Sea rows and mountain or polar land rows carry 80 % of the 10 m wind draws and pull the shared function flat.

#### 4. exact_math_and_mechanism
- equation: L_new = L_base + b / (B * D) * sum over rows i with ground_swap_i = 2 and columns c in {u 10 m, v 10 m} of afCRPS(s_ic, y_ic), with b = 9, B = batch rows, D = 179; low_weight goes from 1.2 back to 1.0
- shapes: s (B, 4, 179), y (B, 179), kind (B,), columns 0 and 44; output one scalar
- fixes: FIXES the raw 10 m wind law at airports by changing what the training loss counts; no step after sampling

#### 5. code_insertion_point_and_shipping
- insertion: tempest/generator/train.py:1604 (one more term next to low_weight; score() needs the row kind, passed at lines 2192 and 2259 beside ground_swap_mixed)
- flag: airport_low_boost, default 0.0 = bit for bit as before; refuse it without ground_swap_array
- onnx: 0 added (training only)
- bundle_mb: 0 added (training only)
- latency_ms: 0 added (training only)
- parity: 0 added (training only)

#### 6. graveyard_clearance
- nearest: ten-metre-base-weight (record 0x88, x10 on the 10 m columns of ALL rows, already inside mr44_swap_w10_v2) and neural-site-head (graveyard)
- difference: same dose, but only where the 10 m wind is a surface report; no site head, no new input, no new parameter

#### 7. falsifiable_prediction
- metric: 10 m swing share at fit airports .588 to about .75, at inland judge airports .482 to about .58 (the closed-form probe gains .16 to .19 and .10 to .11)
- flight: landing and rail 0-30 m wind at inland pads: truer afternoon wind and calmer nights
- why: airports alone teach .91 of the swing, airports among all rows .63, and x10 on the airport rows brings back .80 to .85

#### 8. discriminating_screen_2019_21
- data: fit through 2018, raw model on 2019-21, truth_fit_v2 first and then truth_v3, same training seed as mr44_swap_w10_v2 so the pair needs no second reference
- hours: 0.9 GPU hours for all steps, futility read after 0.7
- pass: inland judge airports 10 m swing share .60 or more with its paired gain over mr44_swap_w10_v2 clear of 0, and no guard fails (guards: 10 m wind CRPS at coast and at open towers not over 1 % worse with a clear range; open towers 100 m swing .298 or more; rule S against b5_mr33_siteT10_lw3)
- fail: fit airports below .68 after training stops the arm before any judge score; judge share below .60 closes the one variant of mr.44

**Config Main writes,** `configs/rebuild/mr44_swap_aw10.toml`: copy `mr44_swap_w10.toml`, set `low_weight = 1.0`, add `airport_low_boost = 9.0`, leave `low_top_m = 10.0`.

**Before the run:** flag at 0 gives the same loss bit for bit; with the flag, gradients at columns 0 and 44 change on rows of kind 2 only.

**Queue rows** (about 0.4 GB on disk). The judge draw and the bench wait for the fit score. The runner does not know the .68 line, so Main must read the fit score and cancel the rest if it is missed:

```json
{"id": "mr44_swap_aw10_train", "idea_id": "airport-only-ten-metre-boost", "plan_row": "mr.44", "priority": "8_SEC_ARCH", "order": 340, "lane": "gpu", "threads": 6, "ram_gb": 10, "max_hours": 2, "depends_on": [], "out": "data/kit/v3/q7/mr44_swap_aw10_train", "cmd": ".venv/Scripts/python -W ignore -u -m tempest.generator.train --data data/train/rebuild_g4v3_1M_airport_tle2018.npz --out models/rebuild/mr44_swap_aw10.pt --min-year 1991 --max-year 2018 --config configs/rebuild/mr44_swap_aw10.toml", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "models/rebuild/mr44_swap_aw10.pt"}
{"id": "mr44_swap_aw10_fit", "idea_id": "airport-only-ten-metre-boost", "plan_row": "mr.44", "priority": "8_SEC_ARCH", "order": 341, "lane": "gpu", "threads": 6, "ram_gb": 6, "max_hours": 2, "depends_on": ["mr44_swap_aw10_train"], "out": "data/kit/v3/q7/mr44_swap_aw10_fit", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_mr18_lowlevel_judge.py draw --truth data/kit/v3/mr18/truth_fit_v2.npz --pt models/rebuild/mr44_swap_aw10.pt --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --out data/kit/rebuild/llfit_mr44_swap_aw10.npz", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "data/kit/rebuild/llfit_mr44_swap_aw10.npz"}
{"id": "mr44_swap_aw10_fit_score", "idea_id": "airport-only-ten-metre-boost", "plan_row": "mr.44", "priority": "8_SEC_ARCH", "order": 342, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 1, "depends_on": ["mr44_swap_aw10_fit", "mr44_swap_w10_v2_fit"], "out": "data/kit/v3/q7/mr44_swap_aw10_fit_score", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_mr18_lowlevel_judge.py score --truth data/kit/v3/mr18/truth_fit_v2.npz --base data/kit/rebuild/llfit_mr44_swap_w10_v2.npz --arm data/kit/rebuild/llfit_mr44_swap_aw10.npz --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "mr44_swap_aw10_low", "idea_id": "airport-only-ten-metre-boost", "plan_row": "mr.44", "priority": "8_SEC_ARCH", "order": 343, "lane": "gpu", "threads": 6, "ram_gb": 6, "max_hours": 2, "depends_on": ["mr44_swap_aw10_train", "mr44_swap_aw10_fit_score"], "out": "data/kit/v3/q7/mr44_swap_aw10_low", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_mr18_lowlevel_judge.py draw --truth data/kit/v3/mr18/truth_v3.npz --pt models/rebuild/mr44_swap_aw10.pt --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --out data/kit/rebuild/ll_mr44_swap_aw10.npz", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "data/kit/rebuild/ll_mr44_swap_aw10.npz"}
{"id": "mr44_swap_aw10_low_score", "idea_id": "airport-only-ten-metre-boost", "plan_row": "mr.44", "priority": "8_SEC_ARCH", "order": 344, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 1, "depends_on": ["mr44_swap_aw10_low"], "out": "data/kit/v3/q7/mr44_swap_aw10_low_score", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_mr18_lowlevel_judge.py score --truth data/kit/v3/mr18/truth_v3.npz --base data/kit/rebuild/ll_mr44_swap_w10_v2.npz --arm data/kit/rebuild/ll_mr44_swap_aw10.npz --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "mr44_swap_aw10_bench", "idea_id": "airport-only-ten-metre-boost", "plan_row": "mr.44", "priority": "8_SEC_ARCH", "order": 345, "lane": "gpu", "threads": 6, "ram_gb": 8, "max_hours": 0.5, "depends_on": ["mr44_swap_aw10_train", "mr44_swap_aw10_fit_score"], "out": "data/kit/v3/q7/mr44_swap_aw10_bench", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/rebuild_bench.py model --tag b5 --pt models/rebuild/mr44_swap_aw10.pt --raw --ix-fill0 --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --model-out b5_mr44_swap_aw10", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "data/kit/rebuild/b5_mr44_swap_aw10.npz"}
{"id": "mr44_swap_aw10_score", "idea_id": "airport-only-ten-metre-boost", "plan_row": "mr.44", "priority": "8_SEC_ARCH", "order": 346, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["mr44_swap_aw10_bench"], "out": "data/kit/v3/q7/mr44_swap_aw10_score", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_screen_score.py --row mr.44 --base b5_mr33_siteT10_lw3 --arm b5_mr44_swap_aw10 --target 'crps all, shear tail and roughness shown' --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
```

## 5. Finished run: `gapf_ftI_s100`
TIE on the raw model: mean of 15 cells -0.01 % [-0.03, +0.02], stability PASS. Two warnings: strong winds at 0-1 km are 0.77 % worse [+0.16, +1.59], and the 0-3 km peak-shear CRPS rises from .01048 to .01087 (+3.7 %, no range given). The low-level score and the dose read are not finished, so there is no reason yet to add gap-fill rows to the queue.
