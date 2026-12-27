# Answer to task_063

answered 2026-12-26 06:56; check it before use

## 1. Answer

The false layers come from the departure of another day (pairing) and then from the factor 1.4 on its temperature; ERA5 itself and .1 K rounding give almost none.
Cheapest change: keep every drawn departure and swap them between rows of the same zone and month until each fits its column (`depart_swap = 15`). It cuts target low Ri at 3-6 km by 47 %; spread and tails of the departures stay exact.
It **adds to** the stable-layer law. Expect only about -16 % in the net: hold it until `dr25_stlaw_s101` is scored, then one seed-101 run.

## 2. Evidence

All counts are layers per 1,000, as tropics / 30-60 / over 60 degrees.

**A. Source by height and belt** (7,498 donor flights through 2018, about 2,500 per belt, every row with a departure). Each line adds one thing.

| Target | N²<0 1-3 km | N²<0 3-6 | N²<0 6-11 | low Ri 3-6 | low Ri 6-11 |
|---|---|---|---|---|---|
| ERA5 alone | 5.8/6.1/1.5 | .4/0/0 | .1/0/0 | .5/0/0 | .5/0/.1 |
| The balloon itself | 9.1/14.8/8.3 | 4.0/3.7/2.5 | 3.4/4.7/3.2 | 9.1/8.8/7.2 | 17.9/12.6/8.3 |
| ERA5 + own departure, siteT10 bank | 17.9/18.8/12.6 | 3.8/3.2/2.7 | 3.2/5.9/4.0 | 9.9/8.0/7.7 | 18.0/15.9/9.8 |
| + departure of another day, factor 1 | 43.8/65.7/40.7 | 13.0/21.3/14.9 | 21.0/48.5/35.5 | 22.1/31.5/22.0 | 41.7/68.7/45.9 |
| + wind factor 1.3 only | same | same | same | 30.7/40.7/27.6 | 57.7/81.9/51.3 |
| + T factor 1.4 only | 43.8/108.8/80.2 | 19.8/49.9/34.5 | 47.3/80.6/58.3 | 30.1/64.3/45.4 | 74.2/102.8/68.8 |
| both (now) | 43.8/108.8/80.2 | 19.8/49.9/34.5 | 47.3/80.6/58.3 | 39.1/74.1/52.1 | 90.4/113.8/75.0 |

Read for N²<0 at 3-6 km, 30-60 degrees: 3 real, 18 from pairing, 29 from the factor 1.4. At 6-11 km pairing is the larger part outside the tropics (43 against 32).
- **Rounding:** another .1 K of rounding noise moves the balloon's own count from 4.0/3.7/2.5 to 3.4/3.2/2.4. About zero.
- **Interpolation between heights:** I could not separate it. It is inside the balloon's own row, so at most 4 per 1,000 at 3-6 km.
- **Height shift:** I read this as the site cleaning of the siteT10 bank. It matters only below 3 km (9.1/14.8/8.3 to 17.9/18.8/12.6); aloft about 0 to +1.

**B. The swap on the real base rows** (12,288 ERA5 rows through 2018, batches of 4,096, probability .7):

| Target | N²<0 3-6 | N²<0 6-11 | low Ri 3-6 | low Ri 6-11 |
|---|---|---|---|---|
| now | 12.2/35.3/25.6 | 37.3/54.2/26.4 | 24.8/52.8/38.9 | 69.7/78.3/33.8 |
| now + law | 1.4/7.1/4.3 | 5.3/17.5/9.8 | 15.1/31.3/21.7 | 44.5/56.2/22.6 |
| swap 15 | 7.5/20.4/12.1 | 22.7/28.4/11.8 | 13.7/28.7/17.8 | 37.6/40.5/15.7 |
| swap 15 + law | 1.0/6.0/1.9 | 4.2/10.4/5.1 | 9.1/20.6/10.5 | 28.8/32.9/11.7 |

The law removes N²<0, the swap removes wrong pairing. Together they come closest to the balloons; neither replaces the other.

**C. What the swap costs.** T level spread is the same (1.162/.895/1.056 both). T step spread falls 1-2 % (1.512/1.000/1.640 to 1.491/.992/1.623). On 2,747 flights of 2019-21 with donors through 2018, low Ri 3-6 km falls 38.4 to 20.5, shear 1-3 / 3-6 km goes .966/1.035 to .962/1.033, and no u, v or T cell of target CRPS is worse with a clear range. Pick 8 in the same kind of test cut the T departure spread ratio from 1.28-1.35 to 1.13-1.19.

**D. Ceiling.** Pick 8 cut the target 57 % (39.7 to 17.0) and the net only 22 % (34.0 to 26.6): about .38 passes through. The swap on top of the law cuts the target about 41 %, so expect about -16 % in the net (range -10 to -22 %). This does not reach the balloons.

### Blueprint (passes `check-blueprint`)

## 1. id_and_title
- id: depart-swap-donors
- title: Exchange donors inside a batch cell until each departure sits on a column it fits
## 2. target_bottleneck
- target: low-Ri and unstable layers, 3-11 km, base training target
- gap: target has 24.8/52.8/38.9 low-Ri layers per 1,000 at 3-6 km (tropics/30-60/60+, rows through 2018); balloons 9.1/8.8/7.2
## 3. thinking_move
- move: ASSUMPTION_DELETER: drops the assumption that departure and ERA5 column are independent inside a zone and month
## 4. exact_math_and_mechanism
- equation: minimise over permutations p inside each cell sum_i |N(x_i + d_p(i)) - n_p(i)|, N = low-Ri layers at 1-12 km, n = the donor balloon's own count; 15 sweeps of random pair exchanges, kept when the pair's sum falls
- shapes: x (B,176) steps, d (B,176), p permutation of the rows with a departure, B = 4096
- fixes: FIXES the training target, no output is touched; each drawn donor is used exactly once, so sum over rows of d and of d^2 is the same before and after for every p: spread and tails of the departure cannot change
## 5. code_insertion_point_and_shipping
- insertion: tempest/generator/train.py:2120, after the depart_pick block
- flag: depart_swap = 0 (off, no random draw)
- onnx: unchanged, training only
- bundle_mb: 72.4
- latency_ms: 131 (estimate, unchanged)
- parity: flag off gives the same random stream and the same weights
## 6. graveyard_clearance
- nearest: m5-hard-ri-cone and depart-pick-own-stability (dr25_pick8, 0xba)
- difference: no cone on the output; pick 8 selects small departures and lost T spread and shear, a swap uses each drawn donor exactly once and changes no factor
## 7. falsifiable_prediction
- metric: raw low-Ri layers 3-6 km on 2019-21, same seed with and without the swap: -16 % (range -10 to -22 %)
- flight: fewer false turbulent layers per sounding, same wind and temperature spread
- why: pick 8 cut the target 57 % and the net 22 %, a pass-through near .38; the swap cuts the target about 41 % on top of the law
## 8. discriminating_screen_2019_21
- data: 2,747 flights 2019-21, donors through 2018, already run on CPU
- hours: 0.1
- pass: target low Ri 3-6 km down at least 30 %, no target CRPS cell worse with a clear range
- fail: any of the two missed

- **Cost:** 15 extra row evaluations a batch, pick 8 needs 8. On a synthetic batch the whole block took under .1 s on 4 CPU threads. Files: one checkpoint about 54 MB, one member file about 72 MB (sizes of the pick 8 run); 22 GB free now.
- **Strongest objection:** a large departure can move to the more stable rows or places of a cell, so the spread by place can change while the cell total does not.

### Diff (not applied; the block was run inline on a synthetic batch against the repo's `low_ri_count`: donors conserved, same cell, rows without a departure untouched, mean miss 1.81 to .75)

Defaults, after `train.py:188`: `depart_swap=0,  # dr.42, opt-in: sweeps of donor exchanges inside a batch cell; needs depart_pick_count; 0 = off`

Load, replacing `train.py:2017-2023`:

```python
if cfg["depart_pick"] > 1 or cfg["depart_swap"] > 0:     # dr.25, dr.42
    if cfg["depart_flow_scale"] or cfg["obs_op"] or cfg["depart_by_shear"]:
        raise ValueError("depart_pick / depart_swap: not together with depart_flow_scale, obs_op or depart_by_shear")
    if cfg["depart_swap"] and (cfg["depart_pick"] or cfg["depart_cond"]):
        raise ValueError("depart_swap: not together with depart_pick or depart_cond")
    pick = load_pick_count(cfg["depart_pick_count"], cfg["depart_bank"])[dep["order"]]
    log(f"depart_pick {cfg['depart_pick']}, depart_swap {cfg['depart_swap']}: by the donor's own low-Ri count (mean {pick.mean():.3f})")
elif cfg["depart_pick"] or cfg["depart_pick_count"] or cfg["depart_swap"]:
    raise ValueError(f"depart_pick must be 0 or at least 2, depart_swap 0 or more, with depart_pick_count; got {cfg['depart_pick']}, {cfg['depart_swap']}, {cfg['depart_pick_count']!r}")
```

`train.py:2115`: `if "nlow" in dep:` becomes `if cfg["depart_pick"] > 1:` (otherwise the pick block runs with 0 draws). Then after line 2120:

```python
if cfg["depart_swap"]:               # dr.42 (no RNG draw when off)
    w = on.nonzero()[:, 0]
    kw, tw, jw = kk[w], t[w.to(device)], j[w].to(device)
    miss = lambda q: (low_ri_count(tw + cfg["depart_scale"] * dep["bank"][q].float(), tm_d, ts_d, len(HEIGHTS)) - dep["nlow"][q]).abs()
    cost = miss(jw)
    for _ in range(cfg["depart_swap"]):
        o = torch.rand(len(w), device=store_dev, generator=M["g"]).argsort()
        o = o[kw[o].argsort(stable=True)]
        a, b = o[:len(o) // 2 * 2:2], o[1::2]
        same = kw[a] == kw[b]
        a, b = a[same].to(device), b[same].to(device)
        q = jw.clone()
        q[a], q[b] = jw[b], jw[a]
        cq = miss(q)
        win = cq[a] + cq[b] < cost[a] + cost[b]
        x = torch.cat((a[win], b[win]))
        jw[x], cost[x] = q[x], cq[x]
    j[w.to(j.device)] = jw.to(j.device)
```

Before a run: a short CPU test that the default keeps the old random stream, and that donors are conserved.

## 3. What could make it wrong

- The .38 pass-through comes from one arm and one seed, and that arm also changed the factors. The net could move by less than the rule asks.
- My target counts come from one swap seed. The count file covers 1-12 km only: 12-18 km was not checked.
- Not checked: RH, the T-RH link, spread by place inside a cell, tails outside 5-95 %, GPU time.
- The low-Ri part from the wind factor 1.3 stays. So does part of the factor 1.4: the swap only finds it a better row.

## 4. Next experiment

**Gate:** nothing starts until `dr25_stlaw_s101` is scored.
- Law passes 0xc0: run `dr25_swap_s101` = law + swap against `dr25_stlaw_s101` (rows below).
- Law fails on N²<0 aloft: do 062's gate first (`dr25_stlaw2_s101`), not this.
- Law fails on CRPS, T step or shear: take `stable_law` out of the config, set the seed of `mr33_siteT10_lw3`, and use that model as the base in the three judge rows.

**Pass rule, written first** (raw, 2019-21, same seed, paired). All must hold:
1. low Ri 3-6 km down at least 10 %, range below 0, and down in each belt;
2. low Ri and N²<0 at 6-11 km not higher;
3. no Rule S cell more than 1 % worse with a clear range;
4. shear 1-3 km not lower by more than .01, T step spread 3-6 km at least .95, inversion share not lower by more than .01.

A miss closes the idea: no other number of sweeps, no other factor with it. A pass asks for seed 202 before any claim.

Config `configs/rebuild/dr25_swap_s101.toml` (Main to write; it is the only thing `validate_queue.check` still misses with these rows added to the present queue):

```toml
base = "configs/rebuild/i5e_base.toml"
depart_bank = "data/train/depart_bank_le2018_siteT10.npz"
layer_weight = 0.3
stable_law = true
depart_swap = 15
depart_pick_count = "data/train/depart_pick_count_le2018_siteT10.npz"
seed = 101
```

Job rows (plan row `dr.42` is my suggestion; Main sets it):

```json
{"id": "dr25_swap_s101_train", "idea_id": "depart-swap-donors", "plan_row": "dr.42", "priority": "0_NOW", "order": 3.45, "lane": "gpu", "threads": 6, "ram_gb": 10, "max_hours": 2, "depends_on": ["dr25_stlaw_s101_score", "dr25_stlaw_s101_stab"], "out": "data/kit/v3/q7/dr25_swap_s101_train", "cmd": ".venv/Scripts/python -W ignore -u -m tempest.generator.train --data data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25_tle2018.npz --out models/rebuild/dr25_swap_s101.pt --min-year 1991 --max-year 2018 --config configs/rebuild/dr25_swap_s101.toml", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "models/rebuild/dr25_swap_s101.pt"}
{"id": "dr25_swap_s101_bench", "idea_id": "depart-swap-donors", "plan_row": "dr.42", "priority": "0_NOW", "order": 3.451, "lane": "gpu", "threads": 6, "ram_gb": 8, "max_hours": 0.5, "depends_on": ["dr25_swap_s101_train"], "out": "data/kit/v3/q7/dr25_swap_s101_bench", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/rebuild_bench.py model --tag b5 --pt models/rebuild/dr25_swap_s101.pt --raw --ix-fill0 --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --model-out b5_dr25_swap_s101", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "data/kit/rebuild/b5_dr25_swap_s101.npz"}
{"id": "dr25_swap_s101_score", "idea_id": "depart-swap-donors", "plan_row": "dr.42", "priority": "0_NOW", "order": 3.452, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["dr25_swap_s101_bench"], "out": "data/kit/v3/q7/dr25_swap_s101_score", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_screen_score.py --row dr.42 --base b5_dr25_stlaw_s101 --arm b5_dr25_swap_s101 --target 'crps all, shear tail and roughness shown' --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "dr25_swap_s101_stab", "idea_id": "depart-swap-donors", "plan_row": "dr.42", "priority": "0_NOW", "order": 3.453, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["dr25_swap_s101_bench"], "out": "data/kit/v3/q7/dr25_swap_s101_stab", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_layerstab_read.py --base b5_dr25_stlaw_s101 --arm b5_dr25_swap_s101 --guards --swap --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "dr25_swap_s101_tlinks", "idea_id": "depart-swap-donors", "plan_row": "dr.42", "priority": "0_NOW", "order": 3.454, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["dr25_swap_s101_bench"], "out": "data/kit/v3/q7/dr25_swap_s101_tlinks", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_tlink_read.py --names b5_dr25_stlaw_s101 b5_dr25_swap_s101 --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
```

## Queue verdict: v4_ftKm_s100

FAIL by its own rule: u CRPS 12-18 km -0.00 % [-0.68, +0.71], asked at most -.5 % and clear of 0. Otherwise a tie: raw cells 1 better, 0 worse, 35 tie; the one gain is v variogram -1.0 % [-1.3, -0.7]. With `v4_ftK_s100` also failing on that same measure, both seed-100 runs of `ft-no-splice` miss. I recommend no second seed for either, which saves the GPU time and disk.
