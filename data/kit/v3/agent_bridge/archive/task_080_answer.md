# Answer to task_080

answered 2026-12-26 19:24; check it before use

## 1. Answer
Today every path uses the centred ONI: `oni_complete` has no caller outside its test. The patch below adds the causal form as an option (`--oni causal`), writes the form on the cards, and refuses a base and an arm with different forms.
Finished nets can be scored with the causal form without retraining: the largest pooled change is +.09 % CRPS (wind 1-5 km). New training files should use the causal form too, with the same form for base and arm.
No row waiting in the queue has to switch.

## 2. Evidence

### 2.1 Where ONI enters (question 1)
`indices.read_oni` files a season under its middle month, so month t holds data of t+1.

| Place | Lines | Form today | With the patch |
|---|---|---|---|
| Training files: `tempest/generator/build_dataset.py` | 83, 112 | centred | unchanged; new files through the converter (block B) |
| `tempest/generator/build_global.py` | 168, 191, 202 | centred | same |
| `scripts/global/build_airport_rows.py` | 126-137 | centred | same |
| `scripts/global/build_balloon_ft.py` | 142, 188, 194 | centred | same |
| Global one-call tool `tempest/output/global_atmosphere.py` | 246-257 | centred | `oni="causal"` or `--oni causal` |
| Raw bench `scripts/global/rebuild_bench.py` (also drawn drivers, 199) | 376 | centred, through the tool | `--oni causal`, output name must carry `_onic` |
| `v3_screen_score.py` (site share) | 177 | centred | follows the form of the benches |
| Other scripts that build `GlobalAtmosphere`: `v3_shadow_card.py:400`, `stack_atmosphere.py:115`, `tempest/forecast/modeF_global_eval.py:206`, `v3_mr18_lowlevel_judge.py:289`, `v3_mr07/08/11/14/43/48/50`, `earthgram_global.py:123`, `v3_20`, `v3_22`, `v3_24`, `v3_s1217_*` | | centred | **still centred**: each needs `oni="causal"` when it gets a clean / V4 or live row |
| Older launch-site tool `tempest/output/atmosphere.py` | 63-103 | centred `oni`; its P2 nets take `oni_lag3` | unchanged |
| `tempest/export_tool.py` (snapshot `indices.npz`) | 278-282 | centred | unchanged; **must change before a live release of that export** |
| `tempest/scoring/{score,sonde,ridge_drivers,stress}.py` | `ridge_drivers.py:23` | centred | unchanged (older launch-site scores) |

The climatology has no ONI (no use in `tempest/geo/*.py`). The V3 base nets have one ONI input, `oni`; none uses `oni_lag3`, `oni_pos` or `oni_neg`.

### 2.2 `oni_complete` and `oni_lag3` (question 2)
- `oni_complete` is the right function: at month t it gives the season centred on t-2 (months t-3 to t-1).
- `oni_lag3` is the season centred on t-3 (months t-4 to t-2). It is causal already and needs no change. It is one month older than needed; changing it would break nets trained on it.
- The danger was real: `feature_extras` computes `oni_lag3` from whatever table it gets, so on a causal table the lag would have been added twice. The patch removes this. The causal table keeps the centred column as `oni_centred`, `oni_lag` always reads that one, and a second `oni_complete` is refused.

### 2.3 Size of the shift (question 3)
Causal minus centred ONI:

| Set | mean | rms | largest | correlation | El Niño / La Niña class changes |
|---|---|---|---|---|---|
| 1991-2018, 336 months | -.004 | .377 | 1.12 | .895 | 76 of 336 |
| 2019-21, 36 months | +.106 | .284 | .57 | .928 | 12 of 36 |

The rms is largest in April to June (.45-.48) and smallest in January (.21).

CRPS change, causal against centred: all 1538 cases of 2019-21, 100 members, same noise for both, CPU. Positive = causal is worse. Ranges resample stations / the 36 months.

| % CRPS | `mr33_ftI_noix_lr1_s100` | tropics only | `mr33_siteT10_lw3` |
|---|---|---|---|
| u 0-1 km | +.06 [-.01, .13] / [.00, .12] | | +.03 |
| u 1-5 km | **+.09 [.01, .18] / [.01, .18]** | +.49 | +.05 |
| u 5-12 km | +.05 [-.05, .16] | +.36 | -.03 |
| u 12-18 km | -.04 [-.20, .16] | +.44 | -.05 |
| v, four bands | +.01 to +.04, none clear | | -.01 to +.02 |
| T 1-5 km | -.01 | -.39 | -.03 |
| T 5-12 km | -.04 [-.12, .03] | -.25 | -.05 |
| T 12-18 km | +.03 [-.11, .16] | | +.07 |

- No range of `mr33_siteT10_lw3` is clear of 0. All pooled changes are more than ten times smaller than the 1 % line of rule S.
- The ensemble mean moves by at most .32 m/s (u, 12-18 km) and .10 K.
- Check of my run: the centred half agrees with the stored benches within .92 % CRPS in every band. It is not the same bits, because I ran on the CPU and the noise is drawn differently there. So a causal bench must be compared with other causal benches; do not read its difference from a stored centred bench as the effect of ONI.

**Training files.** The three files in use (base 999,598 rows, balloons 667,358, airports 984,897) hold the centred ONI in every row, to the last bit. For new nets the causal form costs almost nothing and makes training and use the same input. I did not measure a gain; I expect less than .1 %.

### 2.4 Tests
- With the default, `GlobalAtmosphere` gives the same bits as the present code on two places with 50 members. `info` has one more key, `oni_form`.
- 194 tests ran against the patched copies (3 new, 191 from the test files that use these modules): 193 passed. The one failure, `test_p2_data.py::test_default_features_unchanged`, comes from test order: it fails the same way on the present code in the same order, and passes alone with the patch.
- The diffs were applied with `patch -p1` to copies of the present files and gave the tested files exactly.

### 2.5 What the cards show
`oni_form` is written in the bench file (only when causal, so default files keep their keys), on the cards of `v3_screen_score.py`, `v3_layerstab_read.py` and `v3_goal2_table.py`, and in `info` of the one-call tool. A file without the key counts as centred. Default benches keep their contents; the three cards get this one new key also in the default case.

## Block A: apply first (seven existing files)
The diffs have LF line ends. `indices.py`, `global_atmosphere.py`, `rebuild_bench.py`, `v3_screen_score.py` and `v3_goal2_table.py` are CRLF in the working folder: turn their part of the diff to CRLF (`sed 's/$/\r/'`) and use `patch -p1 --binary`. `v3_layerstab_read.py` and `rebuild_rh.py` are LF. Apply while no job that imports these files is about to start.

```diff
--- a/tempest/ingest/indices.py
+++ b/tempest/ingest/indices.py
@@ -37,10 +37,18 @@
     return pd.Series(out)
 
 
-def load(root="data/raw/indices"):
+ONI_FORMS = ("centred", "causal")
+
+
+def load(root="data/raw/indices", oni="centred"):
+    """oni="causal" (user ruling D-30, opt-in): the ONI of month t is the last season complete before t (oni_complete); the
+    default "centred" files a season under its middle month, so month t holds data of t+1."""
+    if oni not in ONI_FORMS:
+        raise ValueError(f"oni must be one of {ONI_FORMS}, got {oni!r}")
     j = lambda n: os.path.join(root, n)
-    return pd.DataFrame(dict(oni=read_oni(j("oni.txt")), qbo30=read_qbo(j("qbo_u30.txt")),
-                             qbo50=read_qbo(j("qbo_u50.txt")), wwv=read_wwv(j("wwv.txt")))).sort_index()
+    t = pd.DataFrame(dict(oni=read_oni(j("oni.txt")), qbo30=read_qbo(j("qbo_u30.txt")),
+                          qbo50=read_qbo(j("qbo_u50.txt")), wwv=read_wwv(j("wwv.txt")))).sort_index()
+    return t if oni == "centred" else oni_complete(t)
 
 
 def at(table, times):
@@ -90,14 +98,19 @@
 def oni_complete(table):
     """Opt-in (PC2 brief 3.2): copy of `table` whose ONI at month t is the last season complete before t starts, i.e. the one
     centred on t-2 (months t-3 .. t-1). read_oni files a season under its centre month, so the plain column at t holds data of
-    month t+1. Do not combine with oni_lag on the same table (that would add its own lag on top)."""
+    month t+1. The centred column is kept as `oni_centred`: oni_lag reads that one, so its lag is never added on top."""
+    if "oni_centred" in table:
+        raise ValueError("oni_complete: this table is causal already")
     out = table.copy()
+    out["oni_centred"] = table["oni"]
     out["oni"] = table["oni"].reindex(table.index - pd.DateOffset(months=2)).to_numpy()   # by date, so a missing month stays missing
     return out
 
 
 def oni_lag(table, times, months=3):
-    """ONI of `months` months before each timestamp's month (float32)."""
+    """ONI of `months` months before each timestamp's month (float32), from the centred column (also of an oni_complete table)."""
+    if "oni_centred" in table:
+        table = table.assign(oni=table["oni_centred"])
     return at(table, pd.DatetimeIndex(times) - pd.DateOffset(months=months))[:, 0]
 
 
--- a/tempest/output/global_atmosphere.py
+++ b/tempest/output/global_atmosphere.py
@@ -207,7 +207,7 @@
 
 
 class GlobalAtmosphere:
-    def __init__(self, bundle="models/global/bundle_v3", indices_root="data/raw/indices", threads=4):
+    def __init__(self, bundle="models/global/bundle_v3", indices_root="data/raw/indices", threads=4, oni="centred"):
         from tempest.runtime.onnx import session          # s2.02: torch-free (tempest.export_onnx imports torch)
         from tempest.generator import features as feat
         from tempest.generator import sample
@@ -243,8 +243,9 @@
         sample.set_rh_target("dpd")                      # v3 targets are dew-point depressions (g4.sh --rh-target dpd)
         self.sess = session(j("generator_int8.onnx"), threads)
         from tempest.ingest import indices
-        tab = indices.load(indices_root).dropna(subset=["oni", "qbo30", "qbo50", "wwv"])
+        tab = indices.load(indices_root, oni).dropna(subset=["oni", "qbo30", "qbo50", "wwv"])
         self.table = tab[tab.index < "2026-01-01"]       # G stages never read 2026 (the laptop's copy runs into 2026): later months are forecast
+        self.oni = oni                                   # D-30: "causal" for clean, V4 and live use; "centred" matches the older V3 cards
 
     def drivers(self, t, n, rng):
         """(n, 4) oni, wwv, qbo30, qbo50 for t's month: the record when known, else ridge forecast draws (as output.atmosphere)."""
@@ -467,7 +468,7 @@
                 out = aux_override(out, ref.astype(np.float64).mean(0), aux)
         r_all = float(np.median(rb))
         flag = str(FLAGS[int(r_all > 1) + int(r_all > 1.5)] if np.isfinite(r_all) else FLAGS[-1])   # audit S6-03: a NaN distance is not 'inside'
-        info = dict(lat=lat, lon=lon, time_utc=str(t), ground_m=z0, n=n, drivers=note, aoa_r=r_all, aoa=flag,
+        info = dict(lat=lat, lon=lon, time_utc=str(t), ground_m=z0, n=n, drivers=note, oni_form=self.oni, aoa_r=r_all, aoa=flag,
                     blend_w=dict(zip(self.bands, np.mean(ws, 0).round(3).tolist())),
                     elevation_m=elevation, grid_elevation_m=z0, dz_m=dz, heights_above="grid" if elevation is None else "site",
                     site_shift=method if dz else None)
@@ -491,9 +492,10 @@
     ap.add_argument("--out", help="write samples + info to this .npz")
     ap.add_argument("--elevation", type=float, help="site elevation (m above MSL): heights above the site instead of the grid ground")
     ap.add_argument("--site-shift", default=None, help="shift method with --elevation (tempest.output.site_shift.METHODS; default its DEFAULT)")
+    ap.add_argument("--oni", choices=("centred", "causal"), default="centred", help="D-30: causal = the last ONI season complete before the month (clean, V4, live)")
     a = ap.parse_args(argv)
     from tempest.scoring.score import physical_names
-    x, info = GlobalAtmosphere(a.bundle).sample(a.lat, a.lon, a.when, a.n, a.seed, elevation=a.elevation, site_shift=a.site_shift)
+    x, info = GlobalAtmosphere(a.bundle, oni=a.oni).sample(a.lat, a.lon, a.when, a.n, a.seed, elevation=a.elevation, site_shift=a.site_shift)
     print(json.dumps(info, indent=1))
     if a.out:
         np.savez(a.out, samples=x, names=np.array(physical_names()), info=json.dumps(info))
--- a/scripts/global/rebuild_bench.py
+++ b/scripts/global/rebuild_bench.py
@@ -5,7 +5,7 @@
   python scripts/global/rebuild_bench.py cases            -> data/kit/rebuild/dev_cases.csv (+ truth)
   python scripts/global/rebuild_bench.py model            -> data/kit/rebuild/dev_model.npz (bundle_v3, site elevation, 100 members)
 Holdout places are never touched: the 44 stations are the comparison set, checked against configs/global_holdout.toml below."""
-import argparse, os, sys, tomllib
+import argparse, os, re, sys, tomllib
 import numpy as np, pandas as pd
 ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
 sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
@@ -363,17 +363,35 @@
     ga.sp0, ga.oro_g = cb.grids(t)
 
 
+ONI_MARK = re.compile(r"_onic(?=_|$)")     # D-30: the name of a bench run on the causal ONI
+
+
+def oni_form(names):
+    """D-30: the one ONI form of these benches; a base and an arm on different forms are refused. Climatology and Earth-GRAM files have none."""
+    got = {}
+    for n in names:
+        with np.load(os.path.join(OUT, n + ".npz")) as z:
+            got[n] = str(z["oni_form"]) if "oni_form" in z.files else "centred"
+        if (got[n] == "causal") != bool(ONI_MARK.search(n)):
+            raise SystemExit(f"{n}: the name and the file name different ONI forms (file: {got[n]})")
+    if len(set(got.values())) > 1:
+        raise SystemExit(f"mixed ONI forms, not a fair pair: {got}")
+    return next(iter(got.values()))
+
+
 def cmd_model(a):
-    for k, v in dict(clim=None, site_shift=None, members=EG.M, drivers_drawn=None).items():   # callers with their own parser (rebuild_rh.py) lack the PC2 options
+    for k, v in dict(oni="centred", clim=None, site_shift=None, members=EG.M, drivers_drawn=None).items():   # callers with their own parser (rebuild_rh.py) lack the PC2 options
         vars(a).setdefault(k, v)
     from tempest.output.global_atmosphere import GlobalAtmosphere
     from tempest.scoring.score import physical_names
     c = pd.read_csv(case_files(a.tag)[0])
     n_fill0 = 0
+    if (a.oni == "causal") != bool(ONI_MARK.search(a.model_out)):
+        raise SystemExit(f"--oni {a.oni} with --model-out {a.model_out}: a causal bench carries _onic before the seed (NAME_onic_s101), a centred one never")
     dst = os.path.join(OUT, a.model_out + ".npz")
     if os.path.exists(dst):
         raise SystemExit(f"{dst} exists: never overwritten, pick another --model-out")
-    ga = GlobalAtmosphere(a.bundle)
+    ga = GlobalAtmosphere(a.bundle, **(dict(oni="causal") if a.oni == "causal" else {}))
     if a.ztrop:   # AUD-105 (0mg), opt-in: the ztrop_clim input from this tropopause table instead of the bundle's tropo_clim.npz
         ga.ztab = dict(np.load(a.ztrop))
     if a.clim:
@@ -430,7 +448,7 @@
             print(f"{i}/{len(c)}", flush=True)
     if n_fill0:
         print(f"ix_fill0: {n_fill0} cases (years >= 2024) took index value 0 for a missing day", flush=True)
-    np.savez_compressed(dst, case=c.case.to_numpy(str), **out)
+    np.savez_compressed(dst, case=c.case.to_numpy(str), **out, **(dict(oni_form=np.array("causal")) if a.oni == "causal" else {}))
     print(f"wrote {a.model_out}.npz")
 
 
@@ -542,6 +560,7 @@
     ap.add_argument("--clim", help="V4 (0x87), opt-in, model: climatology table for the clim_* inputs and the blend, on the bundle table's EOF coordinates; default the bundle's")
     ap.add_argument("--ztrop", help="AUD-105, opt-in, model: tropopause table (tempest.geo.tropo_clim fit output) for the ztrop_clim input; default the bundle's")
     ap.add_argument("--site-shift", choices=SHIFTS, help="PC2 M1, opt-in, model: grid -> station height shift (tempest.output.site_shift.METHODS); default its DEFAULT")
+    ap.add_argument("--oni", choices=("centred", "causal"), default="centred", help="D-30, opt-in, model: causal = the last ONI season complete before the month, for clean and V4 scoring; --model-out must then carry _onic")
     ap.add_argument("--members", type=int, default=EG.M, help="PC2, opt-in, model: members kept per case (default 100, the scorers' size; 1000 for v3_s2_score.py split-half)")
     ap.add_argument("--drivers-drawn", type=int, metavar="LEAD", help="PC2 Goal 1 headline column, opt-in, model with --pt: monthly drivers from their forecast law LEAD months ahead, daily indices from past years; default observed")
     ap.add_argument("--jobs", type=int, default=2, help="gram: parallel GRAM processes")
--- a/scripts/global/v3_screen_score.py
+++ b/scripts/global/v3_screen_score.py
@@ -162,7 +162,7 @@
 
 
 # ---------- site share of the model (mr.31) ----------
-def model_share(pt, c, j, ztrop, cases=30, sites=64, inner=16, seed=5):
+def model_share(pt, c, j, ztrop, cases=30, sites=64, inner=16, seed=5, oni="centred"):
     """{v: share of the served variance that one drawn site code fixes}, mean over cases and the levels j; codes stand in the noise numbers after the
     Student-t ones, as tempest.generator.train.site_eps trained them"""
     import torch
@@ -174,7 +174,7 @@
     cfg = torch.load(pt, map_location="cpu", weights_only=True); cfg = cfg.get("members", [cfg])[0]["cfg"]; K, sd, d0 = int(cfg.get("site_effect") or 0), float(cfg.get("site_effect_sd", .3)), int(cfg.get("noise_t_dims") or 0)
     if not K:
         raise SystemExit(f"{pt}: trained without site_effect, it has no site share to check")
-    ga = GlobalAtmosphere(BUNDLE); ga.ztab = dict(np.load(ztrop)); ga.cal = None; ga.floor, ga.end = np.zeros_like(ga.floor), np.full_like(ga.end, 1e9)
+    ga = GlobalAtmosphere(BUNDLE, oni=oni); ga.ztab = dict(np.load(ztrop)); ga.cal = None; ga.floor, ga.end = np.zeros_like(ga.floor), np.full_like(ga.end, 1e9)
     c = c.iloc[np.unique(np.linspace(0, len(c) - 1, cases).astype(int))].reset_index(drop=True); smp, set_case = RB.pt_raw(ga, c, pt, ix_fill0=True); seen = []
 
     class Tap(Sampler):
@@ -313,6 +313,7 @@
     from tempest.scoring import tail_thresholds as TT
     if [n for n in a.base + a.arm if POST_TAG.search(n)]:
         raise SystemExit(f"{[n for n in a.base + a.arm if POST_TAG.search(n)]}: a post step is in this bench; rule S reads bare nets")
+    form = RB.oni_form(a.base + a.arm)      # D-30: base and arm on the same ONI
     t0 = time.time(); fc, ft = RB.case_files("b5"); c = pd.read_csv(fc); z = np.load(ft)
     if list(z["case"]) != c.case.tolist() or not c.year.between(*YEARS).all():
         raise SystemExit("b5 cases: truth order or years are not 2019-21")
@@ -368,8 +369,8 @@
                 SC.save(path, dict(card=SC.VERSION, arm=lab[k], digest=dig, data=f"2019-21 balloons, n {len(c)}, mean of {len(cards[k])} seeds", report_only=True, part_a=mean_card[k], lines=SC.lines_a(mean_card[k])))
 
     def share():
-        pts = [os.path.join(a.models, (n[3:] if n.startswith("b5_") else n) + ".pt") for n in a.arm]
-        return mean_side[1]["share"], leaf_mean([model_share(p, c, low, a.ztrop, cases=6 if a.smoke else 30) for p in pts])
+        pts = [os.path.join(a.models, RB.ONI_MARK.sub("", n[3:] if n.startswith("b5_") else n) + ".pt") for n in a.arm]
+        return mean_side[1]["share"], leaf_mean([model_share(p, c, low, a.ztrop, cases=6 if a.smoke else 30, oni=form) for p in pts])
     R = dict(rel=lambda n: boot(T, n), cells15=cells15, bands=list(band), within=a.rule == "within2pct", cards=mean_card, tlink=lambda: link_change(*lk, st), share=share, spread=lambda: [s["spread"] for s in mean_side], cover=lambda: [s["cover"] for s in mean_side])
     got, named = clauses(a.target, R)
     hurt = [m for m, v in cells.items() if m not in named and v[0] > 1 and v[1] > 0]; fault = [k for k in lines[1] if lines[0].get(k) and not lines[1][k]]
@@ -379,7 +380,7 @@
     word = "TIE" if not judged else "PASS" if all(judged) and not veto else "FAIL"
     why = "; ".join(bad + veto) or ("shown only, the dose curve is read at the end" if word == "TIE" else "; ".join(f"{q_}: {r['text']}" for q_, r in got))
     W, SW = ([leaf_mean(w) for w in g] for g in (ws, sws)); m15, b15, s15 = (boot(t, cells15) for t in (T, B, S)); mean_w = lambda g: dict(base=round(float(np.mean(list(g[0].values()))), 4), arm=round(float(np.mean(list(g[1].values()))), 4))  # noqa: E731
-    d = dict(signal=SIGNAL, verdict=f"{word} (raw model): {why}", row=a.row, base=a.base, arm=a.arm, target=a.target, rule=a.rule or "S", smoke=bool(a.smoke), cases=len(c), stations=len(set(st)),
+    d = dict(signal=SIGNAL, verdict=f"{word} (raw model): {why}", row=a.row, base=a.base, arm=a.arm, oni_form=form, target=a.target, rule=a.rule or "S", smoke=bool(a.smoke), cases=len(c), stations=len(set(st)),
              targets={q_: r for q_, r in got}, cells=cells, mean_of_15=dict(zip(("mean", "lo", "hi"), m15)), other_cells_worse=hurt, new_shadow_faults=fault,
              shadow_rule=f"hard ({len(a.arm)} seeds)" if hard and not R["within"] else f"advisory ({len(a.arm)} seed{'s' * (len(a.arm) > 1)})", advisory=[] if hard and not R["within"] else flags,
              seeds={n: {m: round(float(100 * np.nanmean(p[m] - r[m]) / np.nanmean(r[m])), 3) for m in cells15} for n, r, p in zip(a.arm, *raw)},
--- a/scripts/global/v3_layerstab_read.py
+++ b/scripts/global/v3_layerstab_read.py
@@ -113,6 +113,7 @@
     import v3_screen_score as SS
     if os.path.exists(a.out):
         raise SystemExit(f"{a.out} exists")
+    form = RB.oni_form([a.base, a.arm])      # D-30: base and arm on the same ONI
     fc, ft = RB.case_files("b5"); c = pd.read_csv(fc); z = np.load(ft)
     if list(z["case"]) != c.case.tolist() or not c.year.between(*SS.YEARS).all():
         raise SystemExit("b5 cases: truth order or years are not 2019-21")
@@ -157,7 +158,7 @@
         verdict = "PASS" if all(met.values()) else "FAIL"
     print(verdict, met)
     with open(a.out, "x", encoding="utf-8") as f:
-        json.dump(dict(row="dr.40 layer stability", verdict=verdict, base=a.base, arm=a.arm, need_ri36=a.need_ri36, need=need, met=met, guards=dict(base=gb, arm=gr), years=list(SS.YEARS), shares=R, **({"calm_tie": calm} if a.guards else {}), **({"swap": swap} if a.swap else {})), f, indent=1)
+        json.dump(dict(row="dr.40 layer stability", verdict=verdict, base=a.base, arm=a.arm, oni_form=form, need_ri36=a.need_ri36, need=need, met=met, guards=dict(base=gb, arm=gr), years=list(SS.YEARS), shares=R, **({"calm_tie": calm} if a.guards else {}), **({"swap": swap} if a.swap else {})), f, indent=1)
 
 
 if __name__ == "__main__":
--- a/scripts/global/v3_goal2_table.py
+++ b/scripts/global/v3_goal2_table.py
@@ -114,6 +114,8 @@
     p.add_argument("--selftest", action="store_true"); a = p.parse_args()
     if a.out and os.path.exists(a.out):
         raise SystemExit(f"{a.out} exists: never overwritten")
+    nets = a.arm + ([a.ref] if a.ref and not a.ref.startswith(("clim", "gram")) else [])
+    form = RB.oni_form(["b5_" + n for n in nets])      # D-30: one ONI form
     fc, ft = RB.case_files("b5"); c = pd.read_csv(fc); assert c.year.max() <= 2021
     with np.load(ft) as z:
         y = {k: z[k].astype(float) for k in "uvT"}
@@ -142,7 +144,7 @@
     v = [r["verdict"] for r in rows.values()]; miss = [n for n, r in rows.items() if not r["guard_met"]]
     print(f"against {a.ref or 'the noise floor'}: wins {v.count('W')} of 7, losses {v.count('L')}, undecided {v.count('undecided')}, guards missed: {', '.join(miss) or 'none'}")
     if a.out:
-        json.dump(dict(arm=a.arm, ref=a.ref, cases=len(ok), rows=rows), open(a.out, "w"), indent=1)
+        json.dump(dict(arm=a.arm, ref=a.ref, oni_form=form, cases=len(ok), rows=rows), open(a.out, "w"), indent=1)
 
 if __name__ == "__main__":
     main()
--- a/scripts/global/rebuild_rh.py
+++ b/scripts/global/rebuild_rh.py
@@ -123,6 +123,7 @@
     ap.add_argument("--var", default="RH", choices=("RH", "u", "v", "T"), help="score: the variable (u/v/T arms = rebuild_bench model files; default RH)")
     ap.add_argument("--raw", action="store_true")
     ap.add_argument("--ztrop", help="as rebuild_bench.py (AUD-105, opt-in): tropopause table; give the one of the u/v/T bench, or the members differ")
+    ap.add_argument("--oni", choices=("centred", "causal"), default="centred", help="as rebuild_bench.py (D-30, opt-in); give the form of the u/v/T bench")
     ap.add_argument("--with-t", action="store_true", help="model, opt-in: save T too, so a reader can check the members against the u/v/T bench file")
     ap.add_argument("--site-elev-input", action="store_true", help="as rebuild_bench.py (H1b, opt-in, with --pt); rebuild_bench.cmd_model reads it")
     a = ap.parse_args()
```

## Block B: new files (converter for training files, tests)
The converter writes a small overlay beside the base file. It first checks that the stored ONI is the centred table to the last bit. I tested it on small made files only; on the three real files I ran its check, not the writing. An overlay repeats the whole input table: about .34 GB for the base file.

```diff
--- /dev/null
+++ b/scripts/global/oni_causal_overlay.py
@@ -0,0 +1,43 @@
+"""D-30: copy a training file with its ONI column on the causal form (the last season complete before the row's month).
+Rows, targets and every other input stay as they are; the copy is an overlay on the same base file (tempest.generator.train._load).
+Works for base, balloon and airport files. Refused: a stored ONI that is not the centred table's to the last bit (another index
+file, or causal already), any second column built from ONI, an existing destination.
+
+    python scripts/global/oni_causal_overlay.py SRC.npz DST.npz
+"""
+import os
+import sys
+
+import numpy as np
+
+ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
+sys.path.insert(0, ROOT)
+
+
+def main(src, dst, root=os.path.join(ROOT, "data", "raw", "indices")):
+    from tempest.generator.train import _load
+    from tempest.ingest import indices
+    if os.path.exists(dst):
+        raise SystemExit(f"{dst} exists: never overwritten")
+    with np.load(src) as h:
+        base = str(h["base_npz"]) if "base_npz" in h.files else os.path.abspath(src)
+        extra = {k: h[k] for k in h.files if k not in ("base_npz", "cond", "cond_names")} if "base_npz" in h.files else {}
+    z = _load(src); names = [str(x) for x in z["cond_names"]]; used = [n for n in names if "oni" in n.lower()]
+    if "oni_form" in z or used != ["oni"]:
+        raise SystemExit(f"{src}: causal already, or other inputs built from ONI: {used}")
+    k, t = names.index("oni"), np.asarray(z["row_time"]); cond = np.array(z["cond"])
+    old, new = (indices.at(indices.load(root, f), t)[:, 0].astype(cond.dtype) for f in indices.ONI_FORMS)
+    if not np.array_equal(cond[:, k], old):
+        raise SystemExit(f"{src}: {int((cond[:, k] != old).sum())} of {len(old)} rows do not hold the centred ONI of {root}")
+    if not np.isfinite(new).all():
+        raise SystemExit("rows without a causal ONI")
+    cond[:, k] = new
+    with open(dst, "xb") as f:
+        np.savez(f, base_npz=np.array(base), cond=cond, cond_names=np.array(names), oni_form=np.array("causal"), **extra)
+    print(f"wrote {dst}: {len(new)} rows, ONI changed by {np.sqrt(np.mean((new - old) ** 2.0)):.3f} rms")
+
+
+if __name__ == "__main__":
+    if len(sys.argv) != 3:
+        raise SystemExit(__doc__)
+    main(*sys.argv[1:])
--- /dev/null
+++ b/tests/test_v3_oni_form.py
@@ -0,0 +1,77 @@
+"""D-30: opt-in causal ONI (indices.load, the one-call tool, the bench) and the check that a base and an arm hold the same form."""
+import argparse
+import os
+import sys
+
+import numpy as np
+import pandas as pd
+import pytest
+
+sys.path[:0] = [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "global"), os.path.dirname(os.path.abspath(__file__))]
+import oni_causal_overlay as OV
+import rebuild_bench as RB
+import test_v3_pc2_bench as PB
+from tempest.ingest import indices
+
+
+def tree(p):
+    """index files whose ONI is the month's running number, so a lag can be read off the value"""
+    m = pd.date_range("1990-01-01", periods=48, freq="MS")
+    (p / "oni.txt").write_text("SEAS YR TOTAL ANOM\n" + "".join(f"{indices.ONI_SEASONS[t.month - 1]} {t.year} 0 {i}\n" for i, t in enumerate(m)))
+    for n in ("qbo_u30.txt", "qbo_u50.txt"):
+        (p / n).write_text("a\nb\nc\nd\n" + "".join(f"{y}" + "".join(f"{1.5:7.2f}" for _ in range(12)) + "\n" for y in range(1990, 1994)))
+    (p / "wwv.txt").write_text("".join(f"{t:%Y%m} 0 {i}\n" for i, t in enumerate(m)))
+    return str(p)
+
+
+def test_causal_table_and_lag(tmp_path):
+    r = tree(tmp_path); a, b = indices.load(r), indices.load(r, "causal"); t = pd.DatetimeIndex(["1991-06-15", "1992-01-01"])
+    assert list(a) == indices.COLS and a.equals(indices.load(r, "centred"))          # the default table is the old one
+    assert indices.at(b, t)[:, 0].tolist() == (indices.at(a, t)[:, 0] - 2).tolist()
+    assert np.array_equal(indices.at(b, t)[:, 1:], indices.at(a, t)[:, 1:])
+    assert indices.oni_lag(b, t).tolist() == indices.oni_lag(a, t).tolist()          # oni_lag3 never gets a second lag
+    with pytest.raises(ValueError):
+        indices.oni_complete(b)
+    with pytest.raises(ValueError):
+        indices.load(r, "late")
+
+
+def test_bench_names_and_form(tmp_path, monkeypatch):
+    z, _ = PB.bench(tmp_path, monkeypatch)
+    assert "oni_form" not in z.files                                                 # the default file keeps its keys
+    for kw in (dict(oni="causal", model_out="y"), dict(model_out="y_onic_s1")):
+        with pytest.raises(SystemExit):
+            PB.bench(tmp_path, monkeypatch, **kw)
+
+    class Causal(PB.FakeGA):
+        def __init__(self, bundle, oni="centred"):
+            assert oni == "causal"
+    import tempest.output.global_atmosphere as G
+    monkeypatch.setattr(G, "GlobalAtmosphere", Causal)
+    RB.cmd_model(argparse.Namespace(tag="b5", model_out="y_onic_s1", bundle="", ztrop=None, pt=None, raw=False, obs=None, qmc=False, ix_fill0=False, site_elev_input=False, oni="causal"))
+    assert RB.oni_form(["x"]) == "centred" and RB.oni_form(["y_onic_s1"]) == "causal"
+    with pytest.raises(SystemExit, match="mixed"):
+        RB.oni_form(["x", "y_onic_s1"])
+    os.replace(tmp_path / "y_onic_s1.npz", tmp_path / "y_s1.npz")
+    with pytest.raises(SystemExit, match="different"):
+        RB.oni_form(["y_s1"])
+    assert RB.ONI_MARK.sub("", "a_onic_s101") == "a_s101" and not RB.ONI_MARK.search("a_onice_s1")
+
+
+def test_overlay(tmp_path):
+    r = tree(tmp_path); t = pd.date_range("1991-01-05", periods=20, freq="40D").to_numpy(); full, thin = tmp_path / "f.npz", tmp_path / "t.npz"
+    c = np.stack([np.arange(20.0), indices.at(indices.load(r), t)[:, 0]], 1).astype(np.float32)
+    np.savez(full, cond=c, cond_names=np.array(["lat", "oni"]), year=np.zeros(20), row_time=t, target=np.ones((20, 3)))
+    np.savez(thin, base_npz=np.array(str(full)), cond=c, cond_names=np.array(["lat", "oni"]), ple_edges=np.arange(3))
+    from tempest.generator.train import _load
+    for src in (full, thin):
+        dst = tmp_path / f"{src.stem}_onic.npz"; OV.main(str(src), str(dst), r); z = _load(str(dst))
+        assert np.array_equal(z["cond"][:, 1], c[:, 1] - 2) and np.array_equal(z["cond"][:, 0], c[:, 0]) and np.array_equal(z["target"], np.ones((20, 3)))
+        with pytest.raises(SystemExit):
+            OV.main(str(src), str(dst), r)                                           # never overwritten
+        with pytest.raises(SystemExit, match="causal already"):
+            OV.main(str(dst), str(tmp_path / "again.npz"), r)
+    assert np.array_equal(_load(str(tmp_path / "t_onic.npz"))["ple_edges"], np.arange(3))
+    c[3, 1] += 1; np.savez(thin, base_npz=np.array(str(full)), cond=c, cond_names=np.array(["lat", "oni"]))
+    with pytest.raises(SystemExit, match="1 of 20"):
+        OV.main(str(thin), str(tmp_path / "bad.npz"), r)
```

## Rows for `scripts/queue/queue.jsonl`
**Must switch now: none.** Still open are `mr50_launch` and `fc02_rough_judge_2022_v2` (running, both on finished centred inputs; leave them) and two test jobs.

**Must stay centred:** every row that compares with a stored `b5_*` bench, which includes all present seed pairs and `_b2` files.

**Switch as a pair:** the next clean / V4 comparison. It needs its base once on the causal form. These two rows make the two most used bases (72 MB each, about 3 minutes each on the GPU). Add only the one the next arm needs. Both pass `validate_queue.py --no-parse`; the parser check needs the patch in place.

```jsonl
{"id": "oni_mr33_siteT10_lw3_bench", "idea_id": "causal-oni", "plan_row": "D-30", "priority": "0_NOW", "order": 3.5, "lane": "gpu", "threads": 6, "ram_gb": 8, "max_hours": 0.5, "depends_on": [], "out": "data/kit/v3/q7/oni_mr33_siteT10_lw3_bench", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/rebuild_bench.py model --tag b5 --pt models/rebuild/mr33_siteT10_lw3.pt --raw --ix-fill0 --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --oni causal --model-out b5_mr33_siteT10_lw3_onic", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "data/kit/rebuild/b5_mr33_siteT10_lw3_onic.npz"}
{"id": "oni_mr33_ftI_noix_lr1_s100_bench", "idea_id": "causal-oni", "plan_row": "D-30", "priority": "0_NOW", "order": 3.501, "lane": "gpu", "threads": 6, "ram_gb": 8, "max_hours": 0.5, "depends_on": [], "out": "data/kit/v3/q7/oni_mr33_ftI_noix_lr1_s100_bench", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/rebuild_bench.py model --tag b5 --pt models/rebuild/mr33_ftI_noix_lr1_s100.pt --raw --ix-fill0 --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --oni causal --model-out b5_mr33_ftI_noix_lr1_s100_onic", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "data/kit/rebuild/b5_mr33_ftI_noix_lr1_s100_onic.npz"}
```

For the arm: the same row with its own `.pt` and `--model-out b5_NAME_onic`. Then score with `--base b5_mr33_siteT10_lw3_onic --arm b5_NAME_onic`. With a seed in the name, `_onic` goes before it or at the end; both are read.

## 3. What could make it wrong
- **Not covered by D-30:** WWV and QBO of month t are also values of the same month, which a forecast made before t does not have. In live use these months are missing, so the tool draws all four drivers from the forecast law. Clean scoring with observed drivers still uses them. This needs its own decision.
- The season t-3 to t-1 is published some days into month t. In the first days of a month a live call may not have it yet; the tool then falls back to drawn drivers. I did not check the exact release day.
- Old ONI values are revised later, and we use today's file. The effect was not measured.
- Readers without the form check (`v3_tlink_read.py`, `v3_tstep_read.py` and others) do not refuse a mixed pair; there only `_onic` in the name shows it.
- In the site-share check of `v3_screen_score.py` only the site-effect net itself follows the form. The served-stack partner nets in the diagnostic part stay centred.
- Not checked: RH, 2022-23, the older launch-site nets, and any net trained on the causal form.

## 4. Next experiment, with a pass rule written first
None of its own: with an effect below .1 % a training run for ONI alone would be wasted. Fold it into the next base net that is trained anyway: convert its file first, and train base and arm on the same converted file.
Rule for accepting the causal bench of a finished net: every u, v, T band within 1 % CRPS of the centred bench made **on the same machine with the same seeds**. If a band is worse by more than 1 % with a range clear of 0, that net keeps its centred card and is not used for live.
