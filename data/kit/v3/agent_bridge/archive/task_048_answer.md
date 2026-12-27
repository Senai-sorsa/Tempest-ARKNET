# Answer to task_048

answered 2026-12-25 23:36; check it before use

# task_048: B5-01 with era5_fsr, B5-02a/b/c, B3-01 raw fixes

## 1. Answer
1. **B5-01: REPAIR, run one seed (101), last in line.** I expect it to fail: a residual from place, clock, ground and fsr has almost nothing to win on T 0-1 km, and fsr adds 0.00.
2. **B5-02a: REPAIR** (put the head on the mr.44 net, where a mean clock-by-place error is known). **B5-02b: KILL_MATH_OR_LEAK for now. B5-02c: KILL_UNTESTABLE until one CPU check of the targets.**
3. **B3-01 raw fixes: nothing new to queue.** No-splice is already queued as v4_ftK_s100; dequant and release minute are too small to see; Frank CG has no caller. The token arm stays blocked.

## 2. Evidence
Everything below was printed from small CPU runs or read in code. Nothing was saved, nothing trained.

**B5-01, what the head is.** `tempest/generator/loc_head.py:1,66-74`: a fixed residual, equal for all members of a row, from harmonics, solar clock, season, ground columns and ln z0. It sees no weather and no member noise, so it can only move a mean.

**B5-01, ceiling.** I regressed the error of `mr16_s100` (8 members) on the same inputs, linear, best of 4 penalties, which favours the head. 95 % ranges by station. Change of CRPS:

| Test | T 0-1 km | u 0-1 km | 10 m wind |
|---|---|---|---|
| 415 stations left out, harmonics + clock | -.56 % [-.70,-.41] | -.01 % [-.02,+.01] | .00 |
| same, + ground | -.56 % | nothing or worse | nothing or worse |
| same, + ground + fsr | -.56 % [-.69,-.42] | nothing or worse | nothing or worse |
| fit 2007-15, read 2016-18 | -.28 % [-.48,-.07] | 0 | not better |
| b5 2019-21, harmonics + clock only | **+.70 % [-.07,+1.56]** | -.06 % [-.12,-.01] | not read |

- With a penalty so strong that only a near-constant shift is left, the first row still gives -.51 %. So the gain is mostly one offset, and it points the wrong way in 2019-21.
- fsr adds 0.00. This agrees with 0x84 and extends it from the 10 m wind to T and wind in 0-1 km.

**B5-01, faults in the staged arm.**
- Confounded: other climatology table (`raw1`) and other seed (101 against 100) than its reference. The repair trains `mr16_s101` on the same data, so only the head differs. If it passes, repeat on the 2018 climatology before any claim.
- `raw1` also needs `v4_p2_clim18_t1kdb`, which is not in the live queue. The repair needs no new data file.
- `configs/v4/b5_01_raw1.toml` says `cgls_lc100`; the ruling says `era5_fsr`.
- "Uncapped" depth has a floor of 100 m, but the bulk-Ri depth is under 100 m in 27.8 % of b5 columns and 45.2 % of nights. I left the floor alone: the regression above had no depth gate at all and still found no gain.
- "Clamped 0-50 m MOST" is not in the net or its loss. It sits in the judge (`v3_mr18_lowlevel_judge.py`, `--most-safe`) and acts under 10 m only. A gain there would be HIDES, so report it, never pass on it.

**B5-02a.** The day swing is a mean error by place and hour, which is what this head can represent. Swing share inland: `mr44_swap_w10_v2` .588 [.560,.618] at trained airports, .482 [.423,.545] at unseen ones. The filed rule "roughness must not carry the phase" adds no information (0x84).

**B5-02b.** Night calm share, inland, seen / reference / `mr44_swap_w10_v2`: trained airports .333 / .191 / .282; unseen .393 / .228 / .316. Correcting the target closed 64 % of the gap at trained airports without a gate. At unseen airports 39 % of the missing night calm sits at seven stations.

**B5-02c.** Turning from 10 to 200 m, b5 2019-21, winds over 2 m/s at both heights: all hours poleward of 20 degrees balloons +6.4 deg [+3.6,+9.1], net +3.0. Night +6.5 [+2.0,+11.1] against +4.2, day +2.5 [-1.0,+6.0] against +1.2: neither is clear alone. Daytime shear 0-200 m is right (3.1 against 3.1 m/s). I did not get the night shear (gaps in the truth), nor the turning of the training targets.

**B3-01 raw fixes.**

| Fix | Finding | Verdict |
|---|---|---|
| `--no-splice` | `v4_ftK_s100` already has anchor 0, taper 0 and fill_mask; `v4_ftKm_s100` follows it | KILL_GRAVEYARD as a new row (duplicate); wait for ftK |
| dequant +-.05 | adds at most 2.5 % to the variance of the smallest step (u 2.1, v 2.5, T 1.1 %) | KILL_UNTESTABLE |
| release minute | 389,473 launches, 67 stations, 2010-18: 37.4 % have no minute; station median -30 min, spread between stations 21 min. The net changes T by .16-.19 K and wind by .05-.07 m/s per hour, so 21 min costs about .02 % CRPS or less | KILL_UNTESTABLE |
| Frank CG | only its unit test calls it, and our targets stop at 18 km | KILL_UNTESTABLE |

The token part needs occultation data through 2018 (COSMIC-1 or MetOp GRAS). COSMIC-2 starts in 2019 and cannot serve a fit through 2018.

**Corrections to my task_047 answer.**
- I compared the coast swing of `mr44_swap_v2` with the inland swing of `w10_v2`. Like for like (`_low_score.json` files), swap_v2 against w10_v2: **inland** swing .360 against .482, 10 m wind CRPS -3.72 % against -5.49 %; **coast** swing .200 against .254, CRPS -4.20 % against -3.72 %. swap_v2 is still weaker inland and in swing, but slightly better on coast CRPS.
- `mr44_swap_v2` at trained inland airports: swing .420 [.390,.452] (reference .292), bias .246, against .588 and .103 for w10_v2.
- `check-blueprint` marks my B2-01 blueprint INCOMPLETE on bundle_mb and latency_ms only. Those limits were retired by 0xb1; the checker still has them.

### Blueprints
Bundle and latency figures marked "estimate" were not measured.

#### B5-01
#### 1. id_and_title
- id: v4-abl-head
- title: B5-01 repaired: local head with era5_fsr, seed 101, paired reference
#### 2. target_bottleneck
- target: T CRPS 0-1 km (rule S, raw, 2019-21)
- gap: staged target -0.5 %; measured ceiling of a place/clock/ground/fsr residual -0.56 % on training stations left out of the fit, +0.70 % (worse) on 2019-21
#### 3. thinking_move
- move: CONFOUNDED_RESCUER: the staged arm changes the head, the climatology table and the seed at once; here only the head changes
#### 4. exact_math_and_mechanism
- equation: level residual r(z) = sd(z) * w(z; h) * MLP[P Y_24(lat,lon), solar clock, season, ground, ln z0_fsr]; step = diff_z r / sd_step; h = 1000 softplus(a) + 100 m; loss + 0.08 * smoothL1(ln h, ln max(h_Ri, 50 m)); harmonic weights shrink by clip(1 - 12 lr (l/24)^3, 0, 1)
- shapes: (B, n_cond) -> residual (B, n_out), h (B,); 44 heights, 4 columns
- fixes: FIXES only a mean error tied to place and clock. The residual is the same for all members of a row, so spread, calm share and gusts cannot come from it
#### 5. code_insertion_point_and_shipping
- insertion: tempest/generator/train.py:1013 (head build), tempest/generator/loc_head.py:60 (features)
- flag: loc_head_l = 24, roughness = "era5_fsr" (off: loc_head_l = 0)
- onnx: harmonics, matrix products and table lookup; the export was not run here
- bundle_mb: 1 (estimate: small MLP plus one 721 x 1440 roughness grid; not exported)
- latency_ms: 1 (estimate: one small MLP per call; not timed)
- parity: flag off builds the same net and the same draws, bit for bit
#### 6. graveyard_clearance
- nearest: record 0x84 (roughness against the 10 m wind offset by site)
- difference: 0x84 tested the 10 m mean wind only; this asks for T and wind over 0-1 km, with place and clock in the same head
#### 7. falsifiable_prediction
- metric: T CRPS 0-1 km, paired, 95 % range by station
- flight: lowest 1 km of ascent at a site away from the training balloons
- why: if the net blurs place, a direct place path lowers the mean error there
#### 8. discriminating_screen_2019_21
- data: b5 2019-21, 1538 columns, 100 members, 2018-limited balloon set already on disk
- hours: 0.9 h GPU for the two trainings (mr16 seeds took 23-25 min each) plus benches
- pass: rule S: T CRPS 0-1 km at or below -0.5 % with the range clear of 0, no other cell over 1 % worse with a clear range
- fail: point estimate above -0.25 %, or a guard broken: close the head, no seeds 202/303, no raw0, no L40

**Verdict: REPAIR** (fields 5 and 8: seed, table and roughness, done above). Strongest objection: the ceiling test says there is nothing to find.

#### B5-02a
#### 1. id_and_title
- id: v4-b5-02a-diurnal-terrain-split
- title: B5-02a repaired: local head on the airport-taught net, for the day swing
#### 2. target_bottleneck
- target: 10 m wind day swing at inland airports
- gap: swing share .588 [.560,.618] at trained airports and .482 [.423,.545] at unseen ones (mr44_swap_w10_v2); 1 is right
#### 3. thinking_move
- move: CONFOUNDED_RESCUER: B5-01 is judged on T where there is no ceiling; the same head is put where a mean place-by-clock error is known to remain
#### 4. exact_math_and_mechanism
- equation: u10,v10 residual = sd * MLP[P Y_24(lat,lon), solar clock, season, ground, ln z0_fsr], trained with the airport rows of mr.44; no phase penalty, no split of the features
- shapes: (B, n_cond) -> (B, n_out)
- fixes: FIXES the mean wind by hour at a place, which is what the swing share measures
#### 5. code_insertion_point_and_shipping
- insertion: tempest/generator/train.py:1013 (head build)
- flag: loc_head_l = 24 on top of configs/rebuild/mr44_swap_w10.toml (off: 0)
- onnx: same graph as B5-01
- bundle_mb: 1 (estimate, as B5-01)
- latency_ms: 1 (estimate, as B5-01)
- parity: flag off builds the same net and the same draws, bit for bit
#### 6. graveyard_clearance
- nearest: v4-b5-02a as filed: a rule that roughness must not carry the daily phase
- difference: the filed rule adds no information and 0x84 already says roughness explains about 0; the repair adds a path, not a rule
#### 7. falsifiable_prediction
- metric: swing share, inland, low-level judge
- flight: low, slow flight by day and night near the surface
- why: the clock reaches the shared net, but it learns .59 of the swing even at airports it trained on
#### 8. discriminating_screen_2019_21
- data: low-level judge fit set first (trained airports, through 2018), then truth_v3 on 2019-21
- hours: 0.9 h GPU guessed for one training, on the airport set of mr.44
- pass: fit airports: swing at or above .65 with its range above .588; then unseen inland airports above .545 and no wind CRPS cell over 1 % worse
- fail: fit swing below .62: the head is not the missing part; close and leave the swing to the training dose (task_045)

**Verdict: REPAIR.** Run it only if task_045 finds that more airport rows do not lift the trained-airport swing. Not checked: that the head builds on `i5e_base`.

#### B5-02b
#### 1. id_and_title
- id: v4-b5-02b-night-calm-gate
- title: B5-02b: gated mixture for calm nights
#### 2. target_bottleneck
- target: share of calm 10 m winds at night
- gap: trained inland airports .333 seen, .191 reference, .282 mr44_swap_w10_v2; unseen .393 seen, .316
#### 3. thinking_move
- move: ASSUMPTION_DELETER: drops the assumption that one smooth map from noise can hold a calm state beside a windy one
#### 4. exact_math_and_mechanism
- equation: x = (1 - g) f_wind(c, n) + g f_calm(c, n), g = 1[sigmoid(a(c)) > U]
- shapes: g (B, m); f (B, m, 176)
- fixes: FIXES nothing until the target holds the calm: fair CRPS is lowest at the calm share of the target (0x91)
#### 5. code_insertion_point_and_shipping
- insertion: tempest/generator/train.py:1013 (beside the head build)
- flag: night_gate = 0 (new, off)
- onnx: the hard gate needs its uniform draw as an input
- bundle_mb: 1 (estimate)
- latency_ms: 1 (estimate)
- parity: flag off builds the same net and the same draws, bit for bit
#### 6. graveyard_clearance
- nearest: record 0x91 (calm nights are lost in the target, the net copies its share)
- difference: none while the ERA5 target is used; with airport rows the target holds the calm and the gap falls from .142 to .050
#### 7. falsifiable_prediction
- metric: calm share at night, with and without the seven worst stations
- flight: night launch or landing in near-calm air
- why: a gate can only help if a gap stays after the target is right
#### 8. discriminating_screen_2019_21
- data: low-level judge on 2019-21, unseen inland airports; trained airports read beside it
- hours: 0.1 h CPU, reading only
- pass: gap at trained airports still above .05 after the final mr.44 arm, with less than half of it at seven stations
- fail: gap at or below .05, or at least half at seven stations: closed

**Verdict: KILL_MATH_OR_LEAK** on "FIXES nothing until the target holds the calm". Reopens by its own pass line after the final mr.44 arm.

#### B5-02c
#### 1. id_and_title
- id: v4-b5-02c-ekman-turning-low-shear
- title: B5-02c: turning of the wind in the lowest 200 m
#### 2. target_bottleneck
- target: turning of the wind from 10 to 200 m, poleward of 20 degrees
- gap: balloons +6.4 deg [+3.6,+9.1], net mr16_s100 +3.0 deg (positive = clockwise with height in the north, mirrored in the south)
#### 3. thinking_move
- move: EQUATION_IMPORTER: steady Ekman balance ties turning to the Coriolis term and mixing
#### 4. exact_math_and_mechanism
- equation: L = turn_weight * (mean_ij ang(V_200, V_10) - A(stability) * f / sqrt(f^2 + f0^2))^2, A fitted on the balloon mean turning; 0 at the equator
- shapes: (B, m, 2) at 10 m and 200 m -> one mean angle per group
- fixes: FIXES the raw joint draw of u and v at two heights, if the gap is real
#### 5. code_insertion_point_and_shipping
- insertion: tempest/generator/train.py:2204 (beside the depth loss)
- flag: turn_weight = 0 (new, off)
- onnx: training only
- bundle_mb: 0 added (training only)
- latency_ms: 0 added (training only)
- parity: flag off builds the same net and the same draws, bit for bit
#### 6. graveyard_clearance
- nearest: task_043 (southern turning the net does not learn)
- difference: 043 covers the whole column; this is only 10-200 m
#### 7. falsifiable_prediction
- metric: mean turning 10-200 m, day and night
- flight: crosswind change on the first 200 m of climb
- why: ERA5 targets turn too little near the ground (from general knowledge, not measured here)
#### 8. discriminating_screen_2019_21
- data: b5 2019-21 plus the balloon training rows
- hours: 0.1 h CPU for the target check, 0.5 h GPU only if it passes
- pass: target check: training targets turn at least 1.5 deg less than the balloons, range clear of 0; arm: gap halved, u and v CRPS 0-1 km not worse
- fail: targets turn as much as the net does or the gap at night stays inside its range: closed

**Verdict: KILL_UNTESTABLE** on "ERA5 targets turn too little near the ground (from general knowledge, not measured here)". I will take that check into task_043.

#### B3-01 raw fixes
#### 1. id_and_title
- id: v4-b3-01-raw-fixes
- title: B3-01 raw-mode fixes without tokens: no splice only
#### 2. target_bottleneck
- target: u CRPS 12-18 km
- gap: staged as 4 changes at once; 3 cannot move a cell: dequant adds at most 2.5 % of the smallest step variance, release minute about 0.02 % CRPS, Frank CG has 0 callers
#### 3. thinking_move
- move: CONFOUNDED_RESCUER: splits a four-part bundle and keeps the only part with a possible effect
#### 4. exact_math_and_mechanism
- equation: anchor weight a(z) = 0 at every height, so the balloon rows teach the whole column; loss masked above the balloon top
- shapes: mask (B, 44)
- fixes: FIXES the raw net above 11 km, which now follows a frozen first net
#### 5. code_insertion_point_and_shipping
- insertion: tempest/generator/train.py:2387 (no-splice switch)
- flag: ft_anchor_zmin = 0, ft_anchor_taper = 0, fill_mask = true
- onnx: training only
- bundle_mb: 0 added (training only)
- latency_ms: 0 added (training only)
- parity: flag off builds the same net and the same draws, bit for bit
#### 6. graveyard_clearance
- nearest: idea ft-no-splice (v4_ftK_s100, v4_ftKm_s100, already queued)
- difference: none: it is the same test, so no new run
#### 7. falsifiable_prediction
- metric: u CRPS 12-18 km
- flight: cruise and the climb through the jet
- why: the splice holds the top of the column at the first net
#### 8. discriminating_screen_2019_21
- data: b5 2019-21, the two queued arms
- hours: 0.9 h GPU, already in the queue
- pass: the registered rule of v4_ftK_s100: u CRPS 12-18 km -0.5 % with the range clear of 0
- fail: the registered rule fails: B3-01 loses its last raw fix and only the token part is left

**Verdict: KILL_GRAVEYARD** as a new row: "it is the same test, so no new run".

## 3. What could make it wrong
- The ceiling is linear, on one net and one seed, and the net had trained on those rows. A nonlinear head could find more. The 2019-21 line had 44 stations and no ground or fsr columns.
- A head trained together with the net can change the net too; a regression on a finished net cannot show that. This is the main reason one real seed is still worth its hour.
- The release-minute cost uses the net's own clock sensitivity. If the net underrates the daily cycle, the true cost is higher, though it would need to be many times higher to be seen.
- Turning at night has a wide range; the gap may be chance.

## 4. Next experiment
**One arm, B5-01 seed 101, after the V3 stack.** Pass rule, written now: T CRPS 0-1 km at or below -.5 %, range clear of 0, against `mr16_s101`, and no other cell over 1 % worse with a clear range. **Stop rule:** point estimate above -.25 % or a guard broken closes B5-01 with raw0, L40 and seeds 202/303. Between the two: Main decides on seed 202. The low-level judge is a report, not a gate.

Disk: about .50 GB (two nets .11, two benches .15, two low-level draws .23). GPU: about 50 min of training, plus benches and draws.

Main writes `configs/rebuild/v4_b5_01_fsr_s101.toml`:
```toml
# V4 B5-01 screen, seed 101: mr16 + local head, roughness from era5_fsr; same data and climatology as its reference mr16_s101
base = "configs/rebuild/mr16_s100.toml"
seed = 101
loc_head_l = 24
roughness = "era5_fsr"
satclip = "none"
b5_abl_data = 0.08
decoupled_sobolev_lambda = 1.0
sobolev_s = 1.5
sh_proj_weight_decay_in_adamw = 0.0
```
Rows for `queue.jsonl` (checked against the live queue with `validate_queue.check(parse=False)`: one complaint, the config above does not exist yet; not added):
```json
{"id": "mr16_s101_train", "idea_id": "baseline-through-2018", "plan_row": "v4.b5", "priority": "8_SEC_ARCH", "order": 320, "lane": "gpu", "threads": 6, "ram_gb": 10, "max_hours": 2, "depends_on": [], "out": "data/kit/v3/q7/mr16_s101_train", "cmd": ".venv/Scripts/python -W ignore -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle2018.npz --out models/rebuild/mr16_s101.pt --min-year 1991 --max-year 2018 --config configs/rebuild/mr16_s100.toml --seed 101", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "models/rebuild/mr16_s101.pt"}
{"id": "mr16_s101_bench", "idea_id": "baseline-through-2018", "plan_row": "v4.b5", "priority": "8_SEC_ARCH", "order": 321, "lane": "gpu", "threads": 6, "ram_gb": 10, "max_hours": 1, "depends_on": ["mr16_s101_train"], "out": "data/kit/v3/q7/mr16_s101_bench", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/rebuild_bench.py model --tag b5 --pt models/rebuild/mr16_s101.pt --raw --ix-fill0 --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --model-out b5_mr16_s101", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "data/kit/rebuild/b5_mr16_s101.npz"}
{"id": "mr16_s101_low", "idea_id": "low-level-tower-judge", "plan_row": "v4.b5", "priority": "8_SEC_ARCH", "order": 322, "lane": "gpu", "threads": 6, "ram_gb": 6, "max_hours": 2, "depends_on": ["mr16_s101_train"], "out": "data/kit/v3/q7/mr16_s101_low", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_mr18_lowlevel_judge.py draw --truth data/kit/v3/mr18/truth_v3.npz --pt models/rebuild/mr16_s101.pt --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --out data/kit/rebuild/ll_mr16_s101.npz", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "data/kit/rebuild/ll_mr16_s101.npz"}
{"id": "v4_b5_01_fsr_s101_train", "idea_id": "v4-abl-head", "plan_row": "v4.b5", "priority": "8_SEC_ARCH", "order": 323, "lane": "gpu", "threads": 6, "ram_gb": 10, "max_hours": 2, "depends_on": [], "out": "data/kit/v3/q7/v4_b5_01_fsr_s101_train", "cmd": ".venv/Scripts/python -W ignore -u -m tempest.generator.train --data data/train/rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle2018.npz --out models/rebuild/v4_b5_01_fsr_s101.pt --min-year 1991 --max-year 2018 --config configs/rebuild/v4_b5_01_fsr_s101.toml --seed 101", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "models/rebuild/v4_b5_01_fsr_s101.pt"}
{"id": "v4_b5_01_fsr_s101_bench", "idea_id": "v4-abl-head", "plan_row": "v4.b5", "priority": "8_SEC_ARCH", "order": 324, "lane": "gpu", "threads": 6, "ram_gb": 10, "max_hours": 1, "depends_on": ["v4_b5_01_fsr_s101_train"], "out": "data/kit/v3/q7/v4_b5_01_fsr_s101_bench", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/rebuild_bench.py model --tag b5 --pt models/rebuild/v4_b5_01_fsr_s101.pt --raw --ix-fill0 --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --model-out b5_v4_b5_01_fsr_s101", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "data/kit/rebuild/b5_v4_b5_01_fsr_s101.npz"}
{"id": "v4_b5_01_fsr_s101_low", "idea_id": "low-level-tower-judge", "plan_row": "v4.b5", "priority": "8_SEC_ARCH", "order": 325, "lane": "gpu", "threads": 6, "ram_gb": 6, "max_hours": 2, "depends_on": ["v4_b5_01_fsr_s101_train"], "out": "data/kit/v3/q7/v4_b5_01_fsr_s101_low", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_mr18_lowlevel_judge.py draw --truth data/kit/v3/mr18/truth_v3.npz --pt models/rebuild/v4_b5_01_fsr_s101.pt --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --out data/kit/rebuild/ll_v4_b5_01_fsr_s101.npz", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "data/kit/rebuild/ll_v4_b5_01_fsr_s101.npz"}
{"id": "v4_b5_01_fsr_s101_score", "idea_id": "v4-abl-head", "plan_row": "v4.b5", "priority": "8_SEC_ARCH", "order": 326, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 1, "depends_on": ["mr16_s101_bench", "v4_b5_01_fsr_s101_bench"], "out": "data/kit/v3/q7/v4_b5_01_fsr_s101_score", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_screen_score.py --row v4.b5 --base b5_mr16_s101 --arm b5_v4_b5_01_fsr_s101 --target 'T crps 0-1 km -.5 %' --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "v4_b5_01_fsr_s101_low_score", "idea_id": "low-level-tower-judge", "plan_row": "v4.b5", "priority": "8_SEC_ARCH", "order": 327, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 1, "depends_on": ["mr16_s101_low", "v4_b5_01_fsr_s101_low"], "out": "data/kit/v3/q7/v4_b5_01_fsr_s101_low_score", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_mr18_lowlevel_judge.py score --truth data/kit/v3/mr18/truth_v3.npz --base data/kit/rebuild/ll_mr16_s101.npz --arm data/kit/rebuild/ll_v4_b5_01_fsr_s101.npz --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
```
Not checked: the training command was not started, so a crash on the first step is possible. The two `_low` draws and `_low_score` can be dropped to save .23 GB.
