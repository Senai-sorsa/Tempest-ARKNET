# Answer to task_047

answered 2026-12-25 23:12; check it before use

# 1. Answer

As coded, B2-01, B6-01 and Stacks A / B / C / core should not be queued. B2-01 has a sampler fault: its 3-level training samples are 150 to 345 times too wide, and its 20-level output is 8 to 10 % too wide even with a perfect net.
B6-01 stays closed on its merits, not on speed. The stacks are replaced by one stack on the one-shot net that adds passed parts one by one.
B1-01 is cut to its flight term and B4-01 to chart plus chart loss on own-T rows: seed 101 first, about .5 GB for all four arms, and not before v4_ftK_s100 is read.

| part | verdict | the line that fails, or the strongest objection |
|---|---|---|
| B1-01 as coded, and PC2 c1 | KILL_GRAVEYARD for the signature term (c1-sig-goursat-adapt); KILL_SLOP for the energy-score copy | "w_alpha0 = 1.0": gradient cosine 1.00 with the shipped energy score. c1 is likely the same copy; its gradient was not measured |
| B1-01, flight term only | PASS | it takes the maximum over a column from 4 members, so its gradient is noisy; it may buy bending with too much shear elsewhere |
| B4-01 as coded, PC2 c2 | REPAIR, field 4 (done below) | "chart_loss_weight = 0.05" on random T departures: the chart cannot teach what the target T rows do not hold. The tie arm becomes a unit test |
| PC2 c3 | KILL_POSTHOC_OR_BLOAT for now | one more knob, and train.py refuses it beside ri_shear |
| B4-01, own-T rows, weight .25 | PASS | the plain step score already sees part of the fault; the chart may only move it |
| B2-01 as coded | KILL_MATH_OR_LEAK | "score_steps = 3", "sampler_steps = 20" with rho -10 |
| B2-01, new noise grid | REPAIR done for field 4; only the no-training check may run | six flow arms (s1.102a) lost .5 to 3.5 % CRPS, also with the spread right |
| B6-01 (FiLM + shear gate) | KILL_GRAVEYARD | reopen_if "reaches -15 % low Ri on paper": the honest gate reaches -10 % |
| Stacks A / B / C / core | KILL_UNTESTABLE as written | all start from v4_b2_01_base.pt, which does not exist, and change four things at once |
| One-shot stack, add one | PASS, after its parts pass | the parts may cancel; this was not measured |

# 2. Evidence

**B2-01, new.** I ran the real CnoHaarT.sample_std (tempest/generator/cno_haart.py:209-221) with an exact Gaussian denoiser. The target covariance was that of the mr16_s100 member anomalies, 6,000 samples, CPU, no training. Sampled sd over true sd:

| levels, grid | u | v | T |
|---|---|---|---|
| 3, rho -10, 341.6 (score term) | 196 | 153 | 345 |
| 5 | 8.8 | 11.0 | 6.6 |
| 10 | 1.52 | 1.56 | 1.41 |
| 20 (config) | 1.099 | 1.097 | 1.077 |
| 40 | 1.029 | 1.012 | 1.013 |
| 80 | 1.02 | 1.009 | 1.005 |
| 20, rho 7, sigma_max 20 (range over u, v, T) | 1.025 to 1.034 | | |

- cno_haart.py:261 feeds the 3-level samples to the ensemble score. By the comment at :249-250 it is "the only path that trains the output stages": FiLM, shear gate, chart and the B1 terms. In every B2-based stack these parts would learn from profiles over 150 times too wide.
- An untrained real net shows the same: sd 167 at 3 levels, 1.13 at 20.
- The noise weights and the Student-t noise themselves are sound.
- Other weak points: one net against four pooled ones, about 5 h base plus 4 h per seed, and no anchor against an anchored mr16, so a result could not be read cleanly.

**B6-01 on its merits.**
- Gate: with a mean-keeping form, low Ri at 3-6 km falls 31.3 to 28.2 per 1000 (-10 %, asked -15 %). As coded, u CRPS at 11-18 km is +2.62 % (proactive_039).
- No teacher: level CRPS moves .06 % or less along the gate's strength.
- Cause: about half of low Ri at 3-6 km is N2 < 0 (14.9 of 31.3), which no wind gate can cure.
- FiLM, new test (1,538 cases, 36 months, months resampled as blocks, zone and season taken out; oni, wwv, qbo30, qbo50): the spread error follows a driver in 3 of 48 tests, where chance gives 2.4. The same for arm I and mr16. The mean error follows one in 21 of 144 (7 by chance), at most .15 to .18 sd per driver sd, and linear_features already owns that path. So there is no measured need for a driver-dependent spread. year, vf50 and eesc were not tested.
- Its Kalman and thermal-wind functions are not called by the sampler.

**B1-01 and B4-01.** From task_022: flight term cosine .22 or less with every shipped term, gradient .30 to .44 of the shipped sum; variogram term 1 to 1.5 % of the shipped gradient, so it is left out. Arm I's bending ratio is .859 by the code's own t_6dof (b101_loss.py:31), not .883.

**Stacks.** A uses CGLS-LC100, which is not on disk. B and C need the observation store, blocked by 0xb1. data_weight .85 weakens every shipped term at the same time.

**mr44_swap_v2, finished 22:50, one-paragraph verdict.** TIE, and the weaker of the two swap arms on the thing it was built for. Raw cells against mr33_siteT10_lw3: 2 better, 3 worse, 31 tie. Coastal airports gain -4.2 % [-6.1, -2.4] on 10 m wind, but the w10 v2 arm gave -5.49 % (0xae). The airport day swing goes from .143 to .200 of the observed one [.157, .247], where w10 v2 reached .482; calm nights .121 to .145 against .236 observed. The price: coast towers +5.8 % [+3.0, +8.0] on 10 m wind (w10 v2: +8.9 %), with their low bias going from -1.28 to -1.64 m/s; v high-wind Brier +1.0 % [+.4, +1.6]; v CRPS 1-5 km +.7 % [+.2, +1.1]; peak shear 0-3 km .0332 to .0365 (balloons .032). SH-5 at T 14-17 km is new, advisory at one seed. Reading: more airport rows teach the airport anemometer level, and the same shift is wrong at coast towers, so the surface kind is not told apart. No extra seeds for this arm. Read mr44_swap_v2_fit_score before choosing, and judge the choice on coast towers and swing together.

**Disk.** df shows 22 GB free, the dispatcher 23. That is 7 to 8 GB above the 15 GB floor, not 12, and 59 GPU rows are still queued. One seed-1 arm costs about .13 GB (model 54 MB, 100-member bench 72 MB). The 1000-member rows of jobs_v4.jsonl cost about .72 GB each: do not use them for seed 1.

**Not checked:** the B2 sampler with a case-dependent mean; whether that architecture accepts linear_features = []; the four new configs were not smoke-tested (I may not write or run them); causes of the older rh_* crashes.

# 3. What could make it wrong

- The sampler test is Gaussian. A trained net could partly make up for the grid, but it is trained as a denoiser and does not see the grid.
- The members of mr16 stand in for the true covariance. The ratio depends on the grid more than on the covariance, which I did not vary.
- The FiLM test looks at 36 months. A slow driver that acts over a decade would not show.
- Bending rests on one arm at one seed; ftK can move it before the flight term is added. Read the reference first.
- One seed can miss a cell change below about .75 %.

# 4. Next experiment

**Wave 1, only if v4_ftK_s100 passes its own rule.** Ten GPU and CPU rows in two pairs, about .5 GB. The reference v4_ftK_s101 also serves as a second seed of ftK.

Configs to write first, each with --smoke before it is added:

```toml
# configs/rebuild/v4_ftK_s101.toml: a copy of v4_ftK_s100.toml with seed = 101
# configs/rebuild/v4_ftKfl_s101.toml: the same, plus
b101_weight = 1.0
w_tf = 0.25
w_alpha0 = 0.0
w_gvs = 0.0
w_csig = 0.0

# configs/rebuild/v4_ownTI_s101.toml: arm I's settings on own-T rows
base = "configs/rebuild/dr40_ownTraw_s100.toml"
seed = 101
init = "models/rebuild/mr33_siteT10_lw3.pt"
depart_bank = "data/train/depart_bank_le2018_siteT10.npz"
ft_anchor_vars = ["u", "v"]
layer_weight = 0.3
ignore_inputs = ["lat", "lon", "ixnao", "ixpna", "ixrmm1", "ixrmm2"]
lr = 1e-4
# configs/rebuild/v4_ownTIch_s101.toml: the same, plus
ashl = true
ashl_clamp = 7.5
chart_loss_weight = 0.25
```

Rows, pair 1 (flight term):

```json
{"id": "v4_ftK_s101_train", "idea_id": "ft-no-splice", "plan_row": "s1.145", "priority": "2_WAVE05", "order": 300, "lane": "gpu", "threads": 6, "ram_gb": 10.0, "max_hours": 2.0, "depends_on": [], "out": "data/kit/v3/q7/v4_ftK_s101_train", "cmd": ".venv/Scripts/python -W ignore -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle2018.npz --out models/rebuild/v4_ftK_s101.pt --min-year 1991 --max-year 2018 --config configs/rebuild/v4_ftK_s101.toml", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "models/rebuild/v4_ftK_s101.pt"}
{"id": "v4_ftK_s101_bench", "idea_id": "ft-no-splice", "plan_row": "s1.145", "priority": "2_WAVE05", "order": 301, "lane": "gpu", "threads": 6, "ram_gb": 8.0, "max_hours": 0.5, "depends_on": ["v4_ftK_s101_train", "mr14_clim18_v2"], "out": "data/kit/v3/q7/v4_ftK_s101_bench", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/rebuild_bench.py model --tag b5 --pt models/rebuild/v4_ftK_s101.pt --raw --ix-fill0 --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --model-out b5_v4_ftK_s101 --clim data/kit/v3/q7/mr14_le2018_v2/clim_2deg_le2018.npz", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "data/kit/rebuild/b5_v4_ftK_s101.npz"}
{"id": "v4_ftKfl_s101_train", "idea_id": "joint-profile-loss", "plan_row": "s1.145", "priority": "2_WAVE05", "order": 302, "lane": "gpu", "threads": 6, "ram_gb": 10.0, "max_hours": 2.0, "depends_on": [], "out": "data/kit/v3/q7/v4_ftKfl_s101_train", "cmd": ".venv/Scripts/python -W ignore -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle2018.npz --out models/rebuild/v4_ftKfl_s101.pt --min-year 1991 --max-year 2018 --config configs/rebuild/v4_ftKfl_s101.toml", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "models/rebuild/v4_ftKfl_s101.pt"}
{"id": "v4_ftKfl_s101_bench", "idea_id": "joint-profile-loss", "plan_row": "s1.145", "priority": "2_WAVE05", "order": 303, "lane": "gpu", "threads": 6, "ram_gb": 8.0, "max_hours": 0.5, "depends_on": ["v4_ftKfl_s101_train", "mr14_clim18_v2"], "out": "data/kit/v3/q7/v4_ftKfl_s101_bench", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/rebuild_bench.py model --tag b5 --pt models/rebuild/v4_ftKfl_s101.pt --raw --ix-fill0 --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --model-out b5_v4_ftKfl_s101 --clim data/kit/v3/q7/mr14_le2018_v2/clim_2deg_le2018.npz", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "data/kit/rebuild/b5_v4_ftKfl_s101.npz"}
{"id": "v4_ftKfl_s101_score", "idea_id": "joint-profile-loss", "plan_row": "s1.145", "priority": "2_WAVE05", "order": 304, "lane": "cpu_light", "threads": 4, "ram_gb": 4.0, "max_hours": 0.5, "depends_on": ["v4_ftKfl_s101_bench", "v4_ftK_s101_bench"], "out": "data/kit/v3/q7/v4_ftKfl_s101_score", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_screen_score.py --row s1.145 --base b5_v4_ftK_s101 --arm b5_v4_ftKfl_s101 --target 'crps all' --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
```

Rows, pair 2 (chart):

```json
{"id": "v4_ownTI_s101_train", "idea_id": "same-balloon-t-rh", "plan_row": "dr.40", "priority": "2_WAVE05", "order": 310, "lane": "gpu", "threads": 6, "ram_gb": 10.0, "max_hours": 2.0, "depends_on": [], "out": "data/kit/v3/q7/v4_ownTI_s101_train", "cmd": ".venv/Scripts/python -W ignore -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_ee_tfs_tfd25_ple16_ix_tle2018.npz --out models/rebuild/v4_ownTI_s101.pt --min-year 1991 --max-year 2018 --config configs/rebuild/v4_ownTI_s101.toml", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "models/rebuild/v4_ownTI_s101.pt"}
{"id": "v4_ownTI_s101_bench", "idea_id": "same-balloon-t-rh", "plan_row": "dr.40", "priority": "2_WAVE05", "order": 311, "lane": "gpu", "threads": 6, "ram_gb": 8.0, "max_hours": 0.5, "depends_on": ["v4_ownTI_s101_train", "mr14_clim18_v2"], "out": "data/kit/v3/q7/v4_ownTI_s101_bench", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/rebuild_bench.py model --tag b5 --pt models/rebuild/v4_ownTI_s101.pt --raw --ix-fill0 --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --model-out b5_v4_ownTI_s101 --clim data/kit/v3/q7/mr14_le2018_v2/clim_2deg_le2018.npz", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "data/kit/rebuild/b5_v4_ownTI_s101.npz"}
{"id": "v4_ownTIch_s101_train", "idea_id": "ashl-chart", "plan_row": "dr.40", "priority": "2_WAVE05", "order": 312, "lane": "gpu", "threads": 6, "ram_gb": 10.0, "max_hours": 2.0, "depends_on": [], "out": "data/kit/v3/q7/v4_ownTIch_s101_train", "cmd": ".venv/Scripts/python -W ignore -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_ee_tfs_tfd25_ple16_ix_tle2018.npz --out models/rebuild/v4_ownTIch_s101.pt --min-year 1991 --max-year 2018 --config configs/rebuild/v4_ownTIch_s101.toml", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "models/rebuild/v4_ownTIch_s101.pt"}
{"id": "v4_ownTIch_s101_bench", "idea_id": "ashl-chart", "plan_row": "dr.40", "priority": "2_WAVE05", "order": 313, "lane": "gpu", "threads": 6, "ram_gb": 8.0, "max_hours": 0.5, "depends_on": ["v4_ownTIch_s101_train", "mr14_clim18_v2"], "out": "data/kit/v3/q7/v4_ownTIch_s101_bench", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/rebuild_bench.py model --tag b5 --pt models/rebuild/v4_ownTIch_s101.pt --raw --ix-fill0 --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --model-out b5_v4_ownTIch_s101 --clim data/kit/v3/q7/mr14_le2018_v2/clim_2deg_le2018.npz", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "data/kit/rebuild/b5_v4_ownTIch_s101.npz"}
{"id": "v4_ownTIch_s101_score", "idea_id": "ashl-chart", "plan_row": "dr.40", "priority": "2_WAVE05", "order": 314, "lane": "cpu_light", "threads": 4, "ram_gb": 4.0, "max_hours": 0.5, "depends_on": ["v4_ownTIch_s101_bench", "v4_ownTI_s101_bench"], "out": "data/kit/v3/q7/v4_ownTIch_s101_score", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_screen_score.py --row dr.40 --base b5_v4_ownTI_s101 --arm b5_v4_ownTIch_s101 --target 'crps all' --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
```

I ran validate_queue.check on the live queue plus these ten rows, without the script-loading part: the only complaints about them are the four configs that are not written yet. The score rows give the CRPS cells and vetoes only. Send me the two bench names when they are done and I will read bending and N2 < 0 from the files.

**Rules, written now.** Flight term: bending ratio .93 or more and bending CRPS lower with a clear range, low Ri 3-6 km not up over 5 %, no cell over 1 % worse with a clear range; under .90, or bending CRPS not lower, closes B1-01 whole. Between .90 and .93 it is a miss: no more seeds. Chart: N2 < 0 down 33 % at 6-11 km and 25 % at 3-6 km; under 15 % at 6-11 km closes chart and loss together. Seeds 202 and 303 only after a pass.

**B2-01, if it is wanted at all.** First the no-training check below. Then one base run (about 5 h) with score_weight 0, and before any fine-tune this rule: raw CRPS on 2019-21, averaged over u, v, T and four height bands, no more than 1 % worse than one single net of the present base. Otherwise it closes. I would not spend those 5 h before the present queue is empty.

**Not to queue:** every row of jobs_v4_pass2.jsonl that names b2_01, b6_01 or a stack, and the tie rows 406-413 of jobs_v4.jsonl.

# Blueprints

### A. B1-01, flight term only (PASS)

#### 1. id_and_title
- id: flight-functional-es
- title: Energy score of the bending and drift functionals alone (B1-01, cut to its one new direction)

#### 2. target_bottleneck
- target: max wind bending 8-16 km
- gap: member mean of max bending is .859 of balloons in arm I by the code's own t_6dof; 28.5 % of balloons fall in the top fifth of the members and 6.8 % in the lowest, 2019-21.

#### 3. thinking_move
- move: CONFOUNDED_RESCUER
- The confound: B1-01 mixed one new term with a copy of a shipped term, so neither could be read.

#### 4. exact_math_and_mechanism
- equation: L = L_shipped + 0.25 * fES_1(T_6dof(u, v, T)); w_alpha0 = 0, w_gvs = 0, w_csig = 0
- shapes: (B, 4, 132) profiles to (B, 4, 3) flight quantities of the existing t_6dof
- fixes: FIXES the raw net's max bending by scoring it directly in training

#### 5. code_insertion_point_and_shipping
- insertion: tempest/generator/b101_loss.py:122-160, tempest/generator/train.py:210-217
- flag: b101_weight = 1.0, w_tf = 0.25 (existing keys; default b101_weight 0 = bit identical)
- onnx: none, training only
- bundle_mb: 0 added (training only)
- latency_ms: 0 added (training only)
- parity: same inputs and outputs of the net

#### 6. graveyard_clearance
- nearest: es_weight dose map (mr.84), bt4v1-goursat-signature, c1-sig-goursat-adapt
- difference: the energy-score copy (cosine 1.00 with the shipped one) and the signature term are taken out; the flight term has cosine .22 or less with every shipped term.

#### 7. falsifiable_prediction
- metric: member-to-balloon ratio of mean max bending 8-16 km, raw, 2019-21, from .859 (arm I; read it again on the reference) to at least .93
- flight: max bending 8-16 km; drift is already sized right (spread over error .99 and 1.01), so no drift gain is claimed
- why: no shipped term looks at the maximum over a column, and the gradient of this term is .30 to .44 of the shipped sum.

#### 8. discriminating_screen_2019_21
- data: 2019-21, 1,538 cases, fit through 2018, reference = v4_ftK (arm I without the 11 km splice), same seed 101
- hours: 0.6
- pass: seed 1: bending ratio >= .93 and bending CRPS lower with range below 0, VS cross d < 0, low Ri 3-6 km not up by over 5 %, no cell over 1 % worse with a clear range
- fail: bending ratio under .90 or bending CRPS not lower closes B1-01 whole

### B. B4-01, chart on own-T rows (PASS)

#### 1. id_and_title
- id: spine-ashl-chart
- title: Static-energy chart for T on own-T rows with arm I's settings (B4-01, repaired)

#### 2. target_bottleneck
- target: layers with N2 < 0, about 40 to 55 % of all low-Ri layers between 1 and 11 km
- gap: N2 < 0 per 1000 in dr40_ownTraw_s100 against balloons: 11.0 / 3.5 at 3-6 km, 18.6 / 3.2 at 6-11 km, 17.9 / .4 at 11-18 km (2019-21).

#### 3. thinking_move
- move: EQUATION_IMPORTER
- Dry static energy as the coordinate, so that a small change near neutral is a large change of the output.

#### 4. exact_math_and_mechanism
- equation: D = layer step of static energy; s = asinh(D / 2 delta) + ds, |s| <= 7.5, delta = .1 K, 9 anchors with closure; loss + .25 * CRPS(asinh(D / .2 K)); no N-scaled shear
- shapes: (B, m, 43) for T; anchors (B, m, 9)
- fixes: FIXES the raw net's T steps near neutral; no layer is cut or sorted after sampling

#### 5. code_insertion_point_and_shipping
- insertion: tempest/generator/ashl.py:90-130, tempest/generator/train.py:1066-1088, tempest/generator/train.py:1475
- flag: ashl = true, ashl_clamp = 7.5, chart_loss_weight = 0.25, nshear = false (default off = bit identical)
- onnx: Asinh and Sinh or their Log and Exp form, opset 17
- bundle_mb: 72.5 (estimate)
- latency_ms: 136 (estimate: 131 measured plus the chart; measure before a merge)
- parity: torch against ONNX within 1e-3 K at M = 1 and M = 100

#### 6. graveyard_clearance
- nearest: m5-hard-ri-cone, depart_stab_n2
- difference: no hard limit; unstable layers stay possible at the balloon rate

#### 7. falsifiable_prediction
- metric: N2 < 0 share 6-11 km, raw, 2019-21, down by a third or more from the same-seed reference
- flight: density and Mach in the layers that carry max bending
- why: setting all unstable layers to neutral lowers the chart CRPS by .07 to .51 % and the plain step CRPS by .01 to .09 %, so the chart sees the fault about 6 times better.

#### 8. discriminating_screen_2019_21
- data: 2019-21, 1,538 cases, fit through 2018, reference = own-T rows with arm I's settings and no chart, same seed 101
- hours: 0.9
- pass: seed 1: N2 < 0 down >= 33 % at 6-11 km and >= 25 % at 3-6 km, ranges below 0, no T cell over 1 % worse with a clear range
- fail: under 15 % at 6-11 km closes the chart and its loss together

### C. B2-01, new noise grid (REPAIR; only the check without training)

#### 1. id_and_title
- id: cno-sampler-grid
- title: A noise grid that samples the right spread, and no 3-level score term (B2-01, repaired)

#### 2. target_bottleneck
- target: spread of the B2-01 sampler, before any claim on wind or temperature skill
- gap: with a perfect Gaussian denoiser the present 20-level grid gives member sd 1.099 / 1.097 / 1.077 times the true sd (u / v / T), and the 3-level grid of the score term gives 196 / 153 / 345 times.

#### 3. thinking_move
- move: ASSUMPTION_DELETER
- The assumption deleted: that a grid with rho -10 from 341.6 to .002 is fine at any number of levels. At 3 levels it jumps 341.6 -> .149 -> .002.

#### 4. exact_math_and_mechanism
- equation: s_k = (s_max^(1/r) + k/(n-1) (s_min^(1/r) - s_max^(1/r)))^r with r = 7, s_max = 20, s_min = .002, n = 20 (fallback: the old r = -10, s_max = 341.565 with n = 40); training loss = the denoising loss alone, score_weight = 0
- shapes: x (B m, D), one column per row, 2n - 1 net calls
- fixes: FIXES the raw sampler; no spread factor after sampling

#### 5. code_insertion_point_and_shipping
- insertion: tempest/generator/cno_haart.py:203-207, tempest/generator/cno_haart.py:260-263 (config keys only)
- flag: [s25] rho = 7.0, sigma_max = 20.0, sampler_steps = 20, score_weight = 0.0; film_sa07 = false and linear_features = [], because cno_haart.py:138 hides the slow drivers from the net and only FiLM brought them back
- onnx: one denoiser graph, loop outside it
- bundle_mb: 200 (upper guess, not measured; 200 MB to 2 GB is allowed by 0xb1)
- latency_ms: 5200 (39 calls; allowed by 0xb1)
- parity: torch against ONNX per denoiser call within 1e-4

#### 6. graveyard_clearance
- nearest: cno-haar-student-t (reopened by 0xb1), pathfm-runtime-flow, s1.102a (flow refiner, 6 arms failed)
- difference: it repairs a measured discretisation error first. s1.102a v1 had the same kind of fault (spread .78 at 4 steps), and v2 still lost .5 to .8 % CRPS with the spread right, so this repair is needed but not shown to be enough.

#### 7. falsifiable_prediction
- metric: sampled sd over true sd with an exact denoiser within 1.00 +- .04 for u, v and T
- flight: none claimed at this stage
- why: measured 1.025 to 1.034 with r = 7, s_max = 20, 20 levels, and 1.012 to 1.029 with the old grid at 40 levels.

#### 8. discriminating_screen_2019_21
- data: covariance of the mr16_s100 member anomalies on the 2019-21 cases, exact Gaussian denoiser, no training
- hours: 0.1
- pass: sd ratio .96 to 1.04 for u, v, T and for the steps; only then may the base run (about 5 h) be asked for, with the rule in part 4
- fail: a ratio outside that range closes B2-01 on this grid

### D. B6-01 in its best form (KILL_GRAVEYARD)

Kept so that the kill is judged on the strongest version. The -10 % in part 2 replaces the "31.3 to 25.4" of field 7: that figure came from the form that moved the mean wind (withdrawn in proactive_039).

#### 1. id_and_title
- id: ri-shear-anomaly-gate
- title: Wind-step noise scaled by the member's own stability, exponent fixed from balloons (B6-01, repaired)

#### 2. target_bottleneck
- target: low-Ri share 3-6 km (iss.53, dr.40)
- gap: d log(shear anomaly squared) / d log(.4 N2 + 4e-5) at 3-6 km is +1.06 in balloons and -.11 in the members of arm I (1,538 cases, 2019-21); low Ri is 31.3 against 8.2 per 1000.

#### 3. thinking_move
- move: ASSUMPTION_DELETER
- The assumption deleted: that a per-level score teaches the net how shear and stability go together. It is flat along alpha, so the exponent is set from data and not learned.

#### 4. exact_math_and_mechanism
- equation: mu = net(cond, eps = 0); d = step - mu for u and v; step' = mu + d * exp(.5 * (alpha_l * log r_l - c_l)); r_l = (.4 max(N2, 0) + 4e-5) / (.4 ref_l + 4e-5); c_l = log E[r_l ^ alpha_l], which holds the variance to first order. alpha_l = the balloon slope per layer, fitted on rows through 2018, clipped to [0, 1], 0 below 1 km. N2 from the member's own T, detached. No driver part W.
- shapes: d (B, m, 43) for u and v; alpha, c, ref (43) buffers; no trained parameter.
- fixes: FIXES the missing link inside the raw net, which is trained with the gate in place. Nothing is changed after sampling.

#### 5. code_insertion_point_and_shipping
- insertion: tempest/generator/film_sa07.py:44-85, tempest/generator/model.py:357-360, tempest/generator/train.py:1090-1110
- flag: ri_shear = "anomaly" (default false = bit identical)
- onnx: one more input row with zero noise per call, then Exp, Log, Mul, Sub; opset 17 operators
- bundle_mb: 72.4
- latency_ms: 133 (estimate: 131 measured plus one row; measure before a merge)
- parity: torch against ONNX at M = 1 and M = 100, same member for the same noise, within 1e-4

#### 6. graveyard_clearance
- nearest: m5-hard-ri-cone, bsd1000_base (0x82), ss_link .05
- difference: no cone and no cut: thin low-Ri layers stay possible, and the shear variance per layer is held by c_l, while 0x82 bought low Ri with less shear. ss_link was a loss; this is a stage of the net.

#### 7. falsifiable_prediction
- metric: low-Ri share 3-6 km, raw, 2019-21, falls by 15 to 25 % (31.3 to about 25 per 1000)
- flight: shear load on the rocket in stable layers, max bending 8-16 km
- why: the same gate on finished members gives 31.3 to 25.4 with every level CRPS inside .05 %.

#### 8. discriminating_screen_2019_21
- data: 2019-21, 1,538 cases, fit through 2018, reference arm I same seed
- hours: 0.6
- pass: seed 1: low Ri 3-6 km <= -15 % with paired station range below 0, shear ratio u and v >= .95 in every band, no u, v, T cell over 1 % worse with a clear range
- fail: low Ri fall under 10 %, or the member slope 3-6 km stays under +.5, closes it

### E. One-shot stack (PASS, after its parts pass)

#### 1. id_and_title
- id: v4-stack-oneshot-add-one
- title: V4 stack on the one-shot net, one passed part at a time (replaces Stacks A, B, C and core)

#### 2. target_bottleneck
- target: max wind bending 8-16 km and layers with N2 < 0 at 6-11 km
- gap: bending ratio .859 in arm I (want 1); N2 < 0 at 6-11 km 18.6 per 1000 against 3.2 in balloons (dr40_ownTraw_s100).

#### 3. thinking_move
- move: CONFOUNDED_RESCUER
- The confound: A, B, C and core change the network, the loss, the output stages and the data weight in one step, so neither a win nor a loss could be read.

#### 4. exact_math_and_mechanism
- equation: L = L_shipped + .25 CRPS(chart steps) + .25 fES_1(T_6dof), data_weight = 1; parts enter in the order chart, flight term, and only parts that passed alone
- shapes: as the one-shot net: (B, 4, 4, 44) profiles, 4 pooled nets
- fixes: FIXES the raw net; no FiLM, no shear gate, no copy of the energy score, no signature term

#### 5. code_insertion_point_and_shipping
- insertion: tempest/generator/train.py:1481-1490, tempest/generator/train.py:1646-1671
- flag: ashl = true, ashl_clamp = 7.5, chart_loss_weight = .25, b101_weight = 1, w_tf = .25, w_alpha0 = w_gvs = w_csig = 0
- onnx: as spine-ashl-chart; the losses do not ship
- bundle_mb: 72.5 (estimate)
- latency_ms: 136 (estimate)
- parity: torch against ONNX within 1e-3 K at M = 1 and M = 100

#### 6. graveyard_clearance
- nearest: film-ri-shear, c1-sig-goursat-adapt, bt4v1-goursat-signature, s1.102a
- difference: all four are left out of the stack.

#### 7. falsifiable_prediction
- metric: each part keeps at least half of its solo gain in the pair, raw, 2019-21
- flight: max bending 8-16 km, density in the layers that carry it
- why: the chart acts on T steps and the flight term mostly on wind steps, so they should add; the overlap was not measured.

#### 8. discriminating_screen_2019_21
- data: 2019-21, 1,538 cases, fit through 2018, seed 101, reference = the better single part
- hours: 0.9
- pass: both targets keep at least half of the solo gain with ranges clear of 0, no u, v, T cell over 1 % worse with a clear range
- fail: a part under half of its solo gain leaves the stack; both under half closes the stack
