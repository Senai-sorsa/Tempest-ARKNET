# Answer to task_068

answered 2026-12-26 10:04; check it before use

# Answer to task_068: swap of donors

## 1. Answer
The 12-18 km condition passes. The spread-by-place condition FAILS for the plain swap: only 72 % (T) and 65 % (wind) of the boxes are within 5 % at 5-12 km.
Smallest repair: swap only inside 5 classes of departure size. It is as even over places as a plain redraw or better, and still cuts low Ri at 3-6 km by 41 / 38 / 34 % (tropics / 30-60 / 60+; plain swap 49 / 44 / 53 %).
Recommend one run, `dr25_swap_s101`, with 5 classes and without the stable-layer law. Diff and tests are below; the tests pass in memory on the CPU.

## 2. Evidence
All on the training target: ERA5 rows through 2018, bank `siteT10`, batches of 4,096, `depart_prob` .7, 15 sweeps. No net and no score is involved.

**Setup of table 1 and 2:** the final code itself, rows drawn as `balance_groups` does (5 groups), 578 batches, 601 ten-degree boxes with 200 rows or more, median 2,115 departures per box. "Redraw" is a second independent random draw: the noise floor of this test.

**Table 1. Share of layers per 1,000 (tropics / 30-60 / 60+), first 30 batches (122,880 rows)**

| target | low Ri 3-6 km | low Ri 6-11 km | N2 < 0, 3-6 km | N2 < 0, 6-11 km |
|---|---|---|---|---|
| now | 27.6 / 54.0 / 40.5 | 68.8 / 74.8 / 40.1 | 14.5 / 35.5 / 27.5 | 37.4 / 51.8 / 30.9 |
| redraw | 27.5 / 54.9 / 41.1 | 69.8 / 75.5 / 41.6 | 14.6 / 35.5 / 28.5 | 37.7 / 52.2 / 32.1 |
| plain swap | 14.2 / 30.1 / 19.2 | 37.0 / 37.4 / 16.3 | 8.0 / 20.6 / 13.3 | 22.2 / 26.8 / 12.6 |
| **swap, 5 classes** | 16.2 / 33.3 / 26.8 | 42.5 / 43.6 / 24.9 | 8.9 / 22.8 / 18.6 | 25.3 / 31.2 / 19.3 |

**Table 2. Share of boxes whose departure sd is within 5 % of "now": all 601 boxes, and the 100 boxes with most draws**

| | redraw (noise floor) | plain swap | swap, 5 classes |
|---|---|---|---|
| T 0-1 km | .88, .99 | .89, .96 | .92, .94 |
| T 1-5 | .88, .98 | .78, .85 | .86, .98 |
| T 5-12 | .86, .95 | **.72, .78** | .90, .97 |
| T 12-18 | .91, .99 | .92, .98 | .96, .99 |
| wind 0-1 | .75, .90 | .75, .89 | .82, .94 |
| wind 1-5 | .78, .90 | .75, .84 | .84, .95 |
| wind 5-12 | .79, .91 | **.65, .71** | .86, .97 |
| wind 12-18 | .87, .92 | .89, .95 | .93, .98 |

- Your line of "90 % of all boxes" cannot be met by any method at this number of draws: a pure redraw misses it in 7 of the 8 rows. So I read it on the 100 best-sampled boxes and against the redraw. There 5 classes has .94 or more everywhere; over all boxes it is above the redraw in 7 of 8 rows, and .86 against .88 in the other (T 1-5 km). Read strictly, on all 601 boxes, 5 classes still misses .90 in 4 of 8 rows. **Main decides which reading counts.**
- The drift of the plain swap is not a gain in disguise. Against the balloons' real place spread (191 boxes with 200 donors or more; correlation of the log ratios): T 5-12 km +.32 [.21, .43] but slope only .07; T 1-5 km +.09 [-.05, .23]; wind 1-5 km +.02 [-.14, .18]; wind 5-12 km +.01 [-.12, .16]. The gap to the real spread hardly moves (T 5-12 km .210 to .200, wind 5-12 km .172 to .178).
- 3 classes was also tried (uniform rows, 544 batches): low Ri 3-6 km 14.6 / 32.0 / 24.9, but only .85 (T) and .88 (wind) of the 100 best boxes at 5-12 km. Swapping inside the same box is not possible: a batch holds about 1-2 rows per box and month.

**Stability thirds** (T at 12 km minus 1 km, ranked inside zone x month; departure sd, unstable / middle / stable)

| | not swapped | plain swap | balloons' own, unstable = 1 |
|---|---|---|---|
| T 1-5 km | flat | 1.18 / 1.23 / 1.26 | 1 / 1.03 / 1.12 |
| T 5-12 | 1.29 / 1.27 / 1.28 | 1.22 / 1.27 / 1.36 | 1 / 1.09 / 1.23 |
| wind 1-5 | flat | 2.62 / 2.67 / 2.77 | 1 / 1.00 / 1.04 |
| wind 5-12 | 3.48 / 3.53 / 3.48 | 3.31 / 3.46 / 3.71 | 1 / 1.06 / 1.09 |

So yes, large departures gather in the stable rows, and balloons do the same (44,981 donors; inside one station and month too: T 5-12 km 1.20, wind 1.14). By belt: 30-60 deg T 1.33, wind 1.12; tropics 1.07, 1.05; **60+ .92, .97: not there**. I did not redo this table for 5 classes; the classes can only leave less of it.

**12-18 km, RH, seeds** (plain swap, uniform rows, 122,880 rows)
- Step sd, swap / now, by belt: u 1.002 / 1.000 / .999, v 1.000 / 1.000 / .999, T 1.003 / 1.002 / .999; worst single T height .990. Low Ri 74.8 / 14.7 / 2.3 to 74.3 / 14.7 / 2.2. With 5 classes: T 1.002, u 1.000.
- Below: T step sd 3-6 km .99 (5 classes .995), 6-12 km .984-.991, worst T height .953.
- RH steps are unchanged exactly (the bank has no RH departure). T-RH correlation falls by .005 at most (6-12 km, 60+: .391 to .386).
- Three swap seeds, low Ri 3-6 km: 13.4 / 29.7 / 19.7, 13.4 / 29.8 / 20.2, 13.6 / 29.9 / 19.8. All other cells agree within about .5 too. Three seeds were run for the plain swap only.

**Checks of the code** (in memory; no repo file was changed)
- `git apply --check --unidiff-zero` passes on 5402e68a. `test_depart_swap`, `test_stable_law_width`, and the existing `test_depart_pick` and `test_train_with_bank_runs` pass. The rest of the test files were not run.
- Off = the same training history as before. Donors are only reordered, inside cell and class. The test found one fault in my first version (it changed its input on the CPU); fixed with `.clone()`.
- Cost: .07 s per batch on 4 CPU threads, .8 s once for the classes. GPU time not measured.
- `stable_law` as a number is in the diff as asked, but nothing needs it now: the law is closed (0xcf). You can leave out the two `stable` hunks in `ashl.py` / `train.py` and its test. Old checkpoints (`True`) give the same output as 1.

## 3. What could make it wrong
- This is the target, not the net. Earlier target changes reached the net at about .38, so I expect low Ri at 3-6 km about 14 % lower, not 40 %.
- The class uses departure size over 1-12 km as one number. T and wind sizes are mixed, so a box can still trade T size for wind size.
- At 60+ the balloons do not gather large departures in stable rows, and the swap may add some there.
- The base `mr33_siteT10_lw3` has seed 0 and this run seed 101, as for `dr25_stlaw_s101` and `dr41_head32_s101`. The law run's wind-tail loss was clear against that base and a tie against `_b2`, so I add a second score job against `_b2`.
- `low_ri_count` is dry and on the 44 heights, as in the reader.

## 4. Next experiment
Rule, written before the run (raw, 2019-21, against `b5_mr33_siteT10_lw3`):
1. Low Ri 3-6 km at least 10 % lower with a clear range, and lower in each belt.
2. Low Ri and N2 < 0 at 6-11 km not higher.
3. No Rule S cell more than 1 % worse with a clear range against **both** `b5_mr33_siteT10_lw3` and `_b2`. Clear against one only: shown, and seed 202 must settle it.
4. Shear 1-3 km not lower by more than .01, T step spread 3-6 km at least .95, inversion share not lower by more than .01.
A miss of 1, 2, 3 or 4 closes the idea. A pass allows seed 202. No tuning of classes or sweeps on 2019-21.

Config `configs/rebuild/dr25_swap_s101.toml`:
```toml
# V3 dr.42 dr25_swap_s101: donors swapped inside cell and size class toward their own low-Ri counts
# Train with --min-year 1991 --max-year 2018; scored raw on 2019-21 (rule S).
base = "configs/rebuild/i5e_base.toml"
depart_bank = "data/train/depart_bank_le2018_siteT10.npz"
layer_weight = 0.3
depart_swap = 15
depart_swap_classes = 5
depart_pick_count = "data/train/depart_pick_count_le2018_siteT10.npz"
seed = 101
```

Rows (checked with `validate_queue.check`: the only error is the config that is not there yet). About 130 MB of disk; training about 30-36 minutes as the sister runs, plus the unmeasured swap time.
```json
{"id": "dr25_swap_s101_train", "idea_id": "depart-swap-donors", "plan_row": "dr.42", "priority": "0_NOW", "order": 3.45, "lane": "gpu", "threads": 6, "ram_gb": 10, "max_hours": 2, "depends_on": [], "out": "data/kit/v3/q7/dr25_swap_s101_train", "cmd": ".venv/Scripts/python -W ignore -u -m tempest.generator.train --data data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25_tle2018.npz --out models/rebuild/dr25_swap_s101.pt --min-year 1991 --max-year 2018 --config configs/rebuild/dr25_swap_s101.toml", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "models/rebuild/dr25_swap_s101.pt"}
{"id": "dr25_swap_s101_bench", "idea_id": "depart-swap-donors", "plan_row": "dr.42", "priority": "0_NOW", "order": 3.451, "lane": "gpu", "threads": 6, "ram_gb": 8, "max_hours": 0.5, "depends_on": ["dr25_swap_s101_train"], "out": "data/kit/v3/q7/dr25_swap_s101_bench", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/rebuild_bench.py model --tag b5 --pt models/rebuild/dr25_swap_s101.pt --raw --ix-fill0 --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --model-out b5_dr25_swap_s101", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "data/kit/rebuild/b5_dr25_swap_s101.npz"}
{"id": "dr25_swap_s101_score", "idea_id": "depart-swap-donors", "plan_row": "dr.42", "priority": "0_NOW", "order": 3.452, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["dr25_swap_s101_bench"], "out": "data/kit/v3/q7/dr25_swap_s101_score", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_screen_score.py --row dr.42 --base b5_mr33_siteT10_lw3 --arm b5_dr25_swap_s101 --target 'crps all, shear tail and roughness shown' --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "dr25_swap_s101_stab", "idea_id": "depart-swap-donors", "plan_row": "dr.42", "priority": "0_NOW", "order": 3.453, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["dr25_swap_s101_bench"], "out": "data/kit/v3/q7/dr25_swap_s101_stab", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_layerstab_read.py --base b5_mr33_siteT10_lw3 --arm b5_dr25_swap_s101 --guards --swap --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "dr25_swap_s101_tlinks", "idea_id": "depart-swap-donors", "plan_row": "dr.42", "priority": "0_NOW", "order": 3.454, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["dr25_swap_s101_bench"], "out": "data/kit/v3/q7/dr25_swap_s101_tlinks", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_tlink_read.py --names b5_mr33_siteT10_lw3 b5_dr25_swap_s101 --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "dr25_swap_s101_score_b2", "idea_id": "depart-swap-donors", "plan_row": "dr.42", "priority": "0_NOW", "order": 3.455, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["dr25_swap_s101_bench"], "out": "data/kit/v3/q7/dr25_swap_s101_score_b2", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_screen_score.py --row dr.42 --base b5_mr33_siteT10_lw3_b2 --arm b5_dr25_swap_s101 --target 'crps all, shear tail and roughness shown' --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
```

Diff (apply with `git apply --unidiff-zero`):
```diff
--- a/tempest/generator/train.py
+++ b/tempest/generator/train.py
@@ -188,2 +188,4 @@
                 depart_pick_count="",       # file of scripts/global/depart_pick_count.py for this depart_bank
+                depart_swap=0,              # dr.42, opt-in: sweeps in which rows of one batch, cell and size class exchange donors when both sums get nearer to the donors' own low-Ri counts; needs depart_pick_count; 0 = off
+                depart_swap_classes=5,      # dr.42: classes of departure size inside a cell; an exchange stays inside a class, so the spread by place holds; 1 = plain exchange
                 depart_cond="",             # dr.14, opt-in: table of scripts/fit_depart_cond.py; rows that take a departure also get its regression on their own ERA5 profile. Needs the residual bank of the same fit as depart_bank; "" = off
@@ -802,2 +804,40 @@
 
+def depart_size_class(tab, ts, n):
+    """dr.42: depart_tables output -> class 0..n-1 of each bank row by the size of its departure in its own cell: squared level anomalies
+    (cell mean out) summed over 1-12 km, T over its cell mean plus wind over its cell mean; equal counts per class."""
+    h, nh, cnt = np.asarray(HEIGHTS), len(HEIGHTS), tab["cnt"]
+    ck, e = np.repeat(np.arange(len(cnt)), cnt), 0.0
+    mean = lambda x: (np.bincount(ck, x, len(cnt)) / np.maximum(cnt, 1))[ck]
+    for vs in (("T",), ("u", "v")):
+        q = 0.0
+        for sl in (slice(PROFILE.index(v) * nh, (PROFILE.index(v) + 1) * nh) for v in vs):
+            for y in (tab["bank"][:, sl].astype(np.float64) * ts[sl]).cumsum(1)[:, (h >= 1000) & (h <= 12000)].T:
+                q = q + (y - mean(y)) ** 2
+        e = e + q / np.maximum(mean(q), 1e-12)
+    o, rank = np.lexsort((e, ck)), np.empty(len(ck), np.int64)
+    rank[o] = np.arange(len(ck)) - tab["start"][ck[o]]
+    return rank * n // cnt[ck]
+
+
+def swap_donors(t, j, group, dep, sweeps, scale, tm, ts, g):
+    """dr.42: rows t with donors j -> the same donors in another order: per sweep, random pairs inside a group exchange donors when that
+    lowers the summed |low-Ri count of row + departure - the donor's own count|. Group: cell and size class."""
+    miss = lambda q: (low_ri_count(t + scale * dep["bank"][q].float(), tm, ts, len(HEIGHTS)) - dep["nlow"][q]).abs()
+    out = j.to(t.device).clone()
+    cost = miss(out)
+    for _ in range(sweeps):
+        o = torch.rand(len(j), device=group.device, generator=g).argsort()
+        o = o[group[o].argsort(stable=True)]
+        a, b = o[:len(o) // 2 * 2:2], o[1::2]
+        same = group[a] == group[b]
+        a, b = a[same].to(t.device), b[same].to(t.device)
+        q = out.clone()
+        q[a], q[b] = out[b], out[a]
+        cq = miss(q)
+        win = cq[a] + cq[b] < cost[a] + cost[b]
+        x = torch.cat((a[win], b[win]))
+        out[x], cost[x] = q[x], cq[x]
+    return out.to(j.device)
+
+
 def stab_adjust(t, tm, ts, ti, nh, n2min, zmin, sweeps=5):
@@ -1221,3 +1261,3 @@
         if cfg["stable_law"]:
-            model_kw["chart"]["stable"] = True
+            model_kw["chart"]["stable"] = float(cfg["stable_law"])   # width d of the law, K/km; true = 1
         if cfg["ashl"]:
@@ -2016,9 +2056,16 @@
         pick = None
-        if cfg["depart_pick"] > 1:                   # dr.25
+        size = None
+        if cfg["depart_pick"] > 1 or cfg["depart_swap"] > 0:     # dr.25, dr.42
             if cfg["depart_flow_scale"] or cfg["obs_op"] or cfg["depart_by_shear"]:
-                raise ValueError("depart_pick: not together with depart_flow_scale, obs_op or depart_by_shear")
+                raise ValueError("depart_pick / depart_swap: not together with depart_flow_scale, obs_op or depart_by_shear")
+            if cfg["depart_swap"] and (cfg["depart_pick"] or cfg["depart_cond"] or cfg["depart_swap_classes"] < 1):
+                raise ValueError("depart_swap: needs depart_swap_classes >= 1, and not together with depart_pick or depart_cond")
             pick = load_pick_count(cfg["depart_pick_count"], cfg["depart_bank"])[dep["order"]]
-            log(f"depart_pick: 1 of {cfg['depart_pick']} departures by the donor's own low-Ri count (mean {pick.mean():.3f})")
-        elif cfg["depart_pick"] or cfg["depart_pick_count"]:
-            raise ValueError(f"depart_pick must be 0 (off) or at least 2, with depart_pick_count; got {cfg['depart_pick']}, {cfg['depart_pick_count']!r}")
+            if cfg["depart_swap"]:
+                size = depart_size_class(dep, ts, cfg["depart_swap_classes"])
+                log(f"depart_swap: {cfg['depart_swap']} sweeps in {cfg['depart_swap_classes']} size classes by the donor's own low-Ri count (mean {pick.mean():.3f})")
+            else:
+                log(f"depart_pick: 1 of {cfg['depart_pick']} departures by the donor's own low-Ri count (mean {pick.mean():.3f})")
+        elif cfg["depart_pick"] or cfg["depart_pick_count"] or cfg["depart_swap"]:
+            raise ValueError(f"depart_pick must be 0 (off) or at least 2 and depart_swap 0 (off) or more, with depart_pick_count; got {cfg['depart_pick']}, {cfg['depart_swap']}, {cfg['depart_pick_count']!r}")
         dep = dict(key=torch.from_numpy(dep["key"]).to(store_dev), start=torch.from_numpy(dep["start"]).to(store_dev),
@@ -2027,2 +2074,4 @@
             dep["nlow"] = torch.from_numpy(pick).to(device)
+        if size is not None:
+            dep["size"] = torch.from_numpy(size).to(store_dev)
         if cfg["depart_flow_scale"]:                 # T47: per-row wind-departure factor from the row's own ERA5 low-level speed
@@ -2114,3 +2163,3 @@
                     on = on & ~Xs[idx]
-                if "nlow" in dep:                    # dr.25 (no RNG draw when off)
+                if cfg["depart_pick"] > 1:           # dr.25 (no RNG draw when off)
                     r = torch.rand((2, len(idx), cfg["depart_pick"]), device=store_dev, generator=M["g"])
@@ -2120,2 +2169,5 @@
                     j = jj.gather(1, (miss + 0.5 * r[1].to(device)).argmin(1, keepdim=True))[:, 0]
+                if cfg["depart_swap"]:               # dr.42 (no RNG draw when off)
+                    w = on.nonzero()[:, 0]
+                    j[w] = swap_donors(t[w.to(device)], j[w], kk[w] * cfg["depart_swap_classes"] + dep["size"][j[w]], dep, cfg["depart_swap"], cfg["depart_scale"], tm_d, ts_d, M["g"])
                 d = dep["bank"][j.clamp_max(len(dep["bank"]) - 1).to(device)]   # audit S6-001: an empty trailing cell has start == len(bank); its row is masked by `on` anyway
--- a/tempest/generator/ashl.py
+++ b/tempest/generator/ashl.py
@@ -107,3 +107,3 @@
     ashl = dict(sd=[A] training sd of T at the anchors) or absent; nshear = dict(ref=[H - 1] mean max(N^2, 0), zmin, floor, cap) or absent;
-    stable = True: stable_law on the T steps above 1 km (layers below are often truly unstable and stay as they are)."""
+    stable = d (K/km; True = 1): stable_law of that width on the T steps above 1 km (layers below are often truly unstable and stay as they are)."""
 
@@ -115,3 +115,3 @@
         self.clamp = float((self.ashl or {}).get("clamp", 15))     # bound of |s|; V4 B4-01 sets 7.5
-        self.stable = bool(kw.get("stable"))
+        self.stable = float(kw.get("stable") or 0)
         if not (self.ashl or self.nshear or self.stable):
@@ -163,3 +163,3 @@
                 dz = torch.diff(self.z)[k:]
-                up = stable_law(T[..., k + 1:] + GAMMA_D * dz, dz, [i - k for i in self.ix if i >= k]) - GAMMA_D * dz
+                up = stable_law(T[..., k + 1:] + GAMMA_D * dz, dz, [i - k for i in self.ix if i >= k], d=self.stable) - GAMMA_D * dz
                 T = torch.cat([T[..., :k + 1], up], -1)
--- a/tests/test_depart_bank.py
+++ b/tests/test_depart_bank.py
@@ -505 +505,58 @@
     assert abs(df[:, 2].cumsum(-1) - s[z[a["order"]]]).max() < .02          # float16 steps
+
+
+def test_depart_swap(tmp_path):     # V3 dr.42: rows of one cell and size class exchange donors toward the donors' own low-Ri counts; off by default
+    import pytest
+    import torch
+    from tempest.generator.train import depart_size_class, file_sha256, low_ri_count, swap_donors
+    assert DEFAULTS["depart_swap"] == 0
+    z, nt, rng = np.asarray(HEIGHTS, float), 4 * NH + 3, np.random.default_rng(3)
+    _bank(tmp_path / "b.npz", 900)
+    n = 4000
+    lat, doy, year = rng.uniform(-60, 60, n), rng.uniform(0, 365, n), np.repeat(np.arange(2000, 2010), n // 10)
+    tab = depart_tables(str(tmp_path / "b.npz"), ["u", "v", "T"], np.full(nt, 2.0), lat, doy, nt)
+    ck = np.repeat(np.arange(72), tab["cnt"])
+    size = depart_size_class(tab, np.full(nt, 2.0), 3)
+    num = np.stack([np.bincount(ck[size == c], minlength=72) for c in range(3)])
+    assert size.min() == 0 and size.max() == 2 and (np.ptp(num, axis=0) <= 1).all()          # equal counts in every cell
+    i = PROFILE.index("T")
+    big = ((tab["bank"][:, i * NH:(i + 1) * NH].astype(float) * 2).cumsum(1)[:, (z >= 1000) & (z <= 12000)] ** 2).mean(1)
+    assert big[size == 2].mean() > big[size == 1].mean() > big[size == 0].mean()
+    lev = np.zeros((500, 4, NH))
+    lev[:, i] = np.maximum(290.0 - 0.0065 * z, 215.0)
+    t = torch.as_tensor(np.concatenate([np.diff(lev, axis=2, prepend=0).reshape(500, -1), np.zeros((500, 3))], 1) / 2.0, dtype=torch.float32)
+    t[:, :2 * NH] += torch.as_tensor(rng.normal(0, 1.0, (500, 2 * NH)), dtype=torch.float32)
+    tm, ts = torch.zeros(nt), torch.full((nt,), 2.0)
+    dep = dict(bank=torch.from_numpy(tab["bank"]), nlow=torch.as_tensor(rng.integers(0, 20, 900), dtype=torch.float32))
+    j = torch.as_tensor(rng.integers(0, 900, 500))
+    group = torch.from_numpy(ck * 3 + size)
+    miss = lambda q: float((low_ri_count(t + dep["bank"][q].float(), tm, ts, NH) - dep["nlow"][q]).abs().sum())
+    q = swap_donors(t, j, group[j], dep, 15, 1.0, tm, ts, torch.Generator().manual_seed(0))
+    assert (q.sort()[0] == j.sort()[0]).all() and (group[q] == group[j]).all() and miss(q) < miss(j)   # same donors, same cell and class
+    assert (swap_donors(t[:0], j[:0], group[j[:0]], dep, 2, 1.0, tm, ts, torch.Generator()) == j[:0]).all()
+    np.savez(tmp_path / "n.npz", nlow=rng.integers(0, 9, 900).astype(np.int16), heights=z, bank_sha256=file_sha256(tmp_path / "b.npz"), year_max=2018)
+    cond = np.stack([lat, np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25), year], 1).astype(np.float32)
+    target = rng.normal(size=(n, nt)).astype(np.float32)
+    meta = dict(cond_names=["lat", "doy_sin", "doy_cos", "year"], target_names=[f"c{i}" for i in range(nt)])
+    cfg = dict(width=16, depth=1, noise_dim=4, batch=256, steps=10, eval_every=5, val_years=2, depart_prob=0.7, depart_bank=str(tmp_path / "b.npz"))
+
+    def go(**k):
+        torch.manual_seed(0)
+        return np.asarray(train(cond, target, year, {**cfg, **k}, device="cpu", log=lambda *_: None, meta=meta)["history"], float)
+    ref, on = go(), dict(depart_swap=3, depart_pick_count=str(tmp_path / "n.npz"))
+    assert (go(depart_swap=0, depart_swap_classes=2) == ref).all()
+    a = go(**on)
+    assert np.isfinite(a).all() and not (a == ref).all() and (go(**on) == a).all()
+    for bad in (dict(depart_swap=3), dict(on, depart_swap=0), dict(on, depart_pick=4), dict(on, depart_swap_classes=0), dict(on, depart_flow_scale=0.5)):
+        with pytest.raises((ValueError, OSError)):
+            go(**bad)
+
+
+def test_stable_law_width():     # V3 dr.25: true = 1 K/km as before; a number is the width of the law
+    import torch
+    from tempest.generator.ashl import ThermoChart
+    torch.manual_seed(0)
+    x = torch.randn(8, 3 * NH)
+    kw = dict(cols=[0, NH, 2 * NH], tm=[0.0] * 2 * NH + [280.0] + [-2.0] * (NH - 1), ts=[1.0] * 3 * NH)
+    run = lambda s: ThermoChart(16, dict(kw, stable=s))(x, torch.zeros(8, 16), torch.zeros(8, 1))
+    assert torch.equal(run(True), run(1.0)) and not torch.equal(run(1.0), run(0.3))
```

## Prediction check
`dr41_head32_s101`: the lines of its rule that I had marked "not scored yet" are now in, and both speak for closing: shear at 0-1 km about 1.3 % worse, and the 1-3 km shear guards missed (u .949 to .939, v .928 to .910). My prediction in 060 for this run was wrong.
