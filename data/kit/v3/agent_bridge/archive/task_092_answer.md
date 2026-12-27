# Answer to task_092

answered 2026-12-26 21:16; check it before use

## 1. Answer
Part 1: the net loses at 6 h because it never sees the 6 h old balloon, which is the main information above 3 km. The +7.7 % is the widening factor alone. One owner is possible: the linear law on the served members with a fitted size per case, no net, no widening. It meets every line at 6 and 12 h but **misses u and v at 24 h**, so it is a candidate and not a pass.
Part 2: one training pair is worth the GPU: the 2001-2018 bank rebuild with `depart-every-row`, judged on 1995-2000. Nothing goes in second place, because dr.44 missed its rule.

## 2. Evidence

### Part 1, question 1: why the net loses at 6 h with the lowest 3 km given
I replayed the judge on its own pairs (6 h: 1,613 fit pairs, 1,000 judged). It gives the published +7.7 and +18.0 % again. Percent against dr.32, negative = better:

| height | law on net: u | v | T | net alone: u / v / T |
|---|---|---|---|---|
| 0-3 km | same | same | same | same |
| 3-6 km | +2.9 [0, 6] | +.8 | -1.0 | +18.7 / +9.0 / +14.8 |
| 6-12 km | +9.4 | +8.6 | +19.2 | +44.5 / +37.8 / +63.9 |
| 12-18 km | +9.6 | +4.9 | +7.6 | +54.6 / +44.3 / +47.0 |

- **Fit to the fresh levels:** not the cause. Both sides carry the measured lowest 3 km exactly.
- **Was the pattern trained?** Yes. About 30 % of the training rows show exactly the lowest 3 km.
- **Cause:** the net gets only today's lowest 3 km and never the old balloon. The law after it does not win that back: rms error of the mean at 6-12 km is 6.88 for the law on the net, 6.31 for dr.32, and 6.06 for the same law on plain served members.

### Question 2: the +7.7 % in the largest wind change
Before the widening it is -0.0 % [-4, +4] (mean largest change 9.39, balloons 9.52). After it the mean is 10.76. A widening factor multiplies the wind steps as well, so members become too rough.

The low cover that called for the widening is not a wrong average size (error / spread is about 1.0). The prior's spread varies too much from case to case: error / spread falls from 1.28 in the narrowest fifth of the cases to .91 in the widest at 5-12 km.

### Question 3: one owner for the spread
The repair fits that size per case on left-out stations up to 2018 (class `Sized`, Block A). Same 1,000 judged pairs per lead, against dr.31 (old balloon only) or dr.32 (lowest 3 km too), 95 % ranges in brackets, bold = line missed:

| lead | given | u | v | T | largest wind change | cover |
|---|---|---|---|---|---|---|
| 6 h | old balloon | -6.4 [-7.9, -4.9] | -6.6 [-8.3, -4.9] | -9.2 [-11.1, -7.4] | -1.7 [-5.3, 2.1] | .884 |
| 6 h | + lowest 3 km | -5.8 [-7.2, -4.3] | -5.4 [-7.5, -3.4] | -9.7 [-11.8, -7.5] | -.2 [-5.3, 5.1] | .882 |
| 12 h | old balloon | -2.5 [-3.8, -1.3] | -3.5 [-4.8, -2.3] | -8.9 [-10.6, -7.4] | -3.5 [-6.1, -.9] | .891 |
| 12 h | + lowest 3 km | -3.1 [-4.8, -1.5] | -5.0 [-6.8, -3.4] | -10.2 [-11.8, -8.7] | -8.1 [-12.3, -4.1] | .893 |
| 24 h | old balloon | **-.7 [-1.6, .2]** | **-.8 [-2.1, .5]** | -4.1 [-5.2, -2.9] | -.1 [-2.2, 2.1] | .884 |
| 24 h | + lowest 3 km | **-1.5 [-3.1, .2]** | -4.7 [-6.9, -2.6] | -7.8 [-9.6, -6.0] | -3.1 [-7.2, .8] | .884 |

**The 24 h miss looks like too few fit pairs.** With 1,000 / 2,000 / 3,000 pairs, 24 h u goes +.7 / -.1 / -.7 (old balloon) and +1.6 / -.7 / -1.5 (lowest 3 km too); v goes +1.2 / -.2 / -.8 and +1.4 / -2.0 / -4.7. `--fit 9000` finds 6,603 pairs at 12 h and 7,689 at 24 h (counted with seed 51, at most 12 per station), but only about 1,690 at 6 h. dr.31 is also favoured here, because its numbers were fitted on 2019-21.

**Your candidate, linear update first and the net for what is left:** I tested its cheap form, the net's mean as one more predictor on dr.32 at 6 h. It adds .4 to 1.1 %. That does not pay for a net. I did not train a net on the left-over.

**Alternative form,** the same size law on dr.31 / dr.32 instead of the served members: it meets every line at 12 and 24 h (24 h u -1.6 [-2.1, -1.1], v -1.4 [-2.3, -.6]) but its cover at 6 h is .874-.875, below .88. I do not propose choosing the form per lead: that choice would come from these same pairs.

**Verdict:** close the net route (sl.03 as launch-day update). It reopens only for a net that is given the old balloon as an input. Queue `mr50_sized_s51`.

### Part 2: the next GPU wave
| rank | training | weakness | evidence that it can move it |
|---|---|---|---|
| 1 | bank rebuild 2001-2018: reference and `depart-every-row`, both seed 101 | uneven roughness (iss.56), then peak shear (iss.58) | the net copies its target: 1.653 against 1.616 at 10-18 km; with every row the target has 1.18 |
| - | dr.44, one part alone | low Ri | **dropped:** `dr44_tiepair_s101` missed the T step line (1.024 / 1.022, limit 1.02). Your rule closes it without a second seed; task_093 decides on a new arm |

I found no other open idea that is worth a GPU hour now. An idle GPU is better than a run without a rule.

**Judge years.** 2019-21 has been used for this idea (0x9a), so it is not fresh.
| years | complete columns | mean peak shear 3-12 km, x1000 | use |
|---|---|---|---|
| 1991-94 | 18.7 % of 97,051 | 13.19 | no: old sondes too smooth |
| 1995-2000 | 26.7 % of 137,925 | 14.69 | **yes** |
| 2010-15 | 56.9 % | 15.23 | in training |
| 2016-18 | 58 % | 14.92 | in training |

Peak shear is read on flights without straight-line wind fill, 71-75 % of the flights in every period. Of the 44 b5 stations, 37 have at least 12 good flights in 1995-2000 (13 tropics, 11 middle, 13 polar). At 12 per station and year that is about 2,600 cases.

**Contents and order**
1. CPU, .5 h, about 120 MB: siteT10 donor bank with donors from 2001 on. Needs a `--first-year` option in `scripts/global/v3_site_banks.py` (about 3 lines).
2. CPU: case set `b5e` (1995-2000) from `rebuild_bench.py cases`. Needs the new tag and years there, and a `--cases` option in `v3_screen_score.py`, `v3_layerstab_read.py` and `v3_peak_shear.py`, which have `b5` and 2019-21 built in.
3. GPU, about .6 h each (dr.44 took 36 min): reference R = settings of `mr33_siteT10_lw3` with the new bank and `--min-year 2001`; arm A = R plus `depart_prob = 1.0`, `depart_var_scale = { u = 1.09, v = 1.09, T = 1.17 }`.
4. GPU, about .1 h each: both benches on `b5e`; then the scores on CPU.

`depart-temp-tie-6-12km` and `depart-log-stability` stay out: two changes in one arm could not be told apart. I have written none of the code of steps 1 and 2. I can deliver it as a tested patch.

**What I expect:** roughness spread clearly better, peak shear only .92-.96 of the reference. The older line of .90 for iss.58 would probably be missed, so the main reading is iss.56. **Open point for you:** the old target line was 1.15 and this form missed it by .019. The rule below sets a line for the net (1.25), not for the target. That is a new line and you should accept it knowingly, or refuse the run.

## Blueprint 1
## 1. id_and_title
- id: launch-update-sized-leftover
- title: One launch-day update: linear law on the served members, with the size of what is left fitted per case
## 2. target_bottleneck
- target: launch-day update 0-18 km at 6, 12 and 24 h, with and without today's lowest 3 km, against dr.31 / dr.32 (iss.36, plan row mr.50)
- gap: cover before widening .850 to .867 against .88 to .92; the widening that repairs it makes the largest 0-5 km wind change 7.7 % worse at 6 h
## 3. thinking_move
- move: ASSUMPTION_DELETER: drops the assumption that the left-over error is large on days when the prior is wide; left-out errors vary less from day to day than the prior's spread
## 4. exact_math_and_mechanism
- equation: x_i = m + w D + K q + E T (x_i^prior - m) sqrt(exp(q0 + q1 s + q2 log V) / V), per belt and per group (3 variables x 3 pattern groups); s = storm size, V = prior variance in the group; q0, q1, q2 regress log of the left-out squared error, ridge 30, mean matched
- shapes: members (N, 132) in and out, 27 size numbers per belt and lead; no net
- fixes: FIXES. The update's own error law gets the missing dependence; K and the mean stay as in class Law; nothing is fitted on judged years and no widening follows
## 5. code_insertion_point_and_shipping
- insertion: scripts/global/v3_mr50_launch.py:130 (class Sized(Law), Block A); serving in tempest/output/launch_day.py:226 only after a pass
- flag: --sized, off by default; class Law unchanged
- onnx: no change, numpy after sampling in launch-day mode only
- bundle_mb: 72.4
- latency_ms: 131 estimate
- parity: update absent gives today's output
## 6. graveyard_clearance
- nearest: rescue-sl03-cover (sl.03 net with widening, mr.50 FAIL), dr.31 / dr.32 as served
- difference: no net and no widening factor; one law for both cases, where dr.31 plus dr.32 are two laws in a row with a spread that follows the prior's
## 7. falsifiable_prediction
- metric: seed 51 pairs, --fit 9000: u, v -1 to -2 % at 24 h, -3 to -6 % at 6 and 12 h, T -4 to -11 %, cover .88 to .90, wind change not worse at any lead
- flight: launch-day wind and its change over 0-5 km set the loads and the steering margin on the day
- why: every added 1,000 fit pairs still lowers u and v at 12 and 24 h by .4 to 3 %
## 8. discriminating_screen_2019_21
- data: balloons 2019-21, 1,000 new pairs per lead drawn with seed 51, laws fitted on 2010-18 only
- hours: 1.5
- pass: mr.50's own rule, unchanged: at 6, 12 and 24 h and in both cases u, v and T better than dr.31 / dr.32 with the range below 0, cover .88 to .92, largest 0-5 km wind change not worse clear
- fail: any line missed keeps dr.31 / dr.32 in service; no refit on the same pairs

## Blueprint 2
## 1. id_and_title
- id: depart-every-row
- title: Bank rebuild 2001-2018 with a balloon departure on every row, at a size that keeps the total variance
## 2. target_bottleneck
- target: uneven roughness of T and wind 10-18 km (iss.56), then peak shear 3-12 km (iss.58), raw
- gap: roughness spread of the net 1.653 at 10-18 km against 1.616 in its own target; with every row the target has 1.18. Peak shear CRPS 1.205 of climatology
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
- difference: the open idea itself. Its record allows it only inside the next bank rebuild, on other years, rule first. This is that rebuild: bank and training rows from 2001 on, judged on 1995-2000
## 7. falsifiable_prediction
- metric: roughness spread 10-18 km 1.65 to about 1.2; paired peak shear CRPS .92 to .96
- flight: peak shear between 3 and 12 km sets the bending load near highest dynamic pressure, so members that are too smooth hide the loads that matter
- why: the net copies the roughness spread of its target (1.653 against 1.616); for peaks a target 17.6 % higher gave 11.8 % in the net, and this form lifts the target by 6.3 %
## 8. discriminating_screen_2019_21
- data: b5 stations, balloons 1995-2000 without straight-line wind fills 3-12 km (new tag b5e), raw, arm against its own reference, both seed 101
- hours: 1.4
- pass: roughness spread 10-18 km at most 1.25; paired peak shear CRPS below 1 with a clear range; no Rule S cell more than 1 % worse clear; T above q90 not worse clear; low Ri in four bands at most 5 % above the reference
- fail: roughness line or any harm line missed closes depart-every-row for good; all met: seeds 202 and 303, 3-seed mean decides (D-01)

Checker remarks I left standing: both screens take more than one hour, and Blueprint 2 scores 1995-2000 instead of 2019-21, because the record of the idea asks for other years.

## Block A: `--sized` in `scripts/global/v3_mr50_launch.py` with its test
Opt-in; class `Law` and the `--fields` path keep their text. Checked in a scratch copy: 3 tests pass, the class gives exactly the 6 h numbers above, and `--sized --smoke` runs through all three leads. Not run: the full test suite.

````diff
--- a/scripts/global/v3_mr50_launch.py
+++ b/scripts/global/v3_mr50_launch.py
@@ -10,6 +10,9 @@
 Against: dr.31 as served (its numbers were fitted on 2019-21, so it is favoured here); dr.32 = dr.31, then a linear fill above 3 km fitted to 2018.
 Rule (plan row, balloons of 2019-21, every age, both cases): u, v and T each better than dr.31 / dr.32 with the 95 % range below 0; 90 % cover
 .88-.92; largest wind change 0-5 km not worse (range above 0). With today's lowest 3 km known only the heights above are scored. PASS if one field passes all.
+--sized (task_092): one law for both cases on the served members alone, no net, no dr.31 under it and no widening after it; the size of its left-over
+is fitted per case (class Sized). Same rule. --seed other than 50: other pairs than the ones the first judge and task_092 looked at.
+usage: v3_mr50_launch.py --sized --seed 51 --out O.json
 usage: v3_mr50_launch.py --fields A B --years 2019 2021 --out O.json [--fit 3000] [--cases 1000] [--smoke]     (A.pt, B.pt of v3_sl_step0_checks.py sl03)
 """
 import argparse, os, sys, time
@@ -127,6 +130,32 @@
         return out
 
 
+class Sized(Law):
+    """Law with the size of the left-over fitted per case and group of patterns, from the storm size and the spread the prior itself has there: the prior's
+    spread varies more from day to day than the left-out errors do. Every number from left-out stations of the pairs to 2018, nothing from the judged years"""
+    def __init__(s, d, P, low):
+        super().__init__(d, P, low); Q, mp, b, D, z, s.size = s.see(d), P.mean(1), s.belt(d["lat"]), s.dep(d), s.storm(d), {}
+        for k in s.belts:
+            i = np.ones(len(b), bool) if k == "all" else b == k; r = ridge(Q[i], (d["y"] - mp)[i], d["st"][i], D[i], s.amp)[1]; V = np.stack([s.spread(p, m, s.belts[k][1])[1] for p, m in zip(P[i], mp[i])]); C = []
+            for g in range(9):
+                r2 = (r[:, GR == g] ** 2).mean(1); A = np.c_[np.ones(len(r2)), z[i], np.log(V[:, g])]
+                q = np.linalg.solve(A.T @ A + np.diag([0, 30., 30.]), A.T @ np.log(np.clip(r2, 1e-3 * r2.mean(), None))); q[0] += np.log(r2.mean() / np.exp(A @ q).mean()); C.append(q)
+            s.size[k] = np.array(C)
+
+    def spread(s, p, m, T):
+        """re-shaped departures of one case (N, 132) and their variance per group"""
+        a = s.amp(p - m) @ T; return a, np.array([a[:, GR == g].var(0).mean() for g in range(9)])
+
+    def on(s, d, P):
+        Q, z, b, out = s.see(d), s.storm(d), s.belt(d["lat"]), np.empty_like(P); mp = P.mean(1); D = s.dep(d)
+        for i in range(len(P)):
+            k = int(b[i]) if int(b[i]) in s.belts else "all"; c, T, _, _, w = s.belts[k]; q = s.size[k]; a, V = s.spread(P[i], mp[i], T)
+            a = (Q[i] @ c + a * np.sqrt(np.exp(q[:, 0] + q[:, 1] * z[i, 0] + q[:, 2] * np.log(V)) / V)[GR]) * s.sd; out[i] = mp[i] + w * D[i] + (np.einsum("nvk,vkh->nvh", a.reshape(-1, 3, 44), s.E) / WT).reshape(-1, 132)
+            if s.low:
+                out[i][:, LOW] = d["y"][i][LOW]
+        return out
+
+
 class Fill:
     """dr.32: linear fill above 3 km from today's lowest 3 km, on top of given members"""
     def __init__(s, d, x):
@@ -144,18 +173,20 @@
 
 
 def main():
-    ap = argparse.ArgumentParser(); ap.add_argument("--fields", nargs="+", required=True); ap.add_argument("--years", type=int, nargs=2, default=(2019, 2021)); ap.add_argument("--fit", type=int, default=3000); ap.add_argument("--cases", type=int, default=1000)
+    ap = argparse.ArgumentParser(); ap.add_argument("--fields", nargs="+", default=[]); ap.add_argument("--sized", action="store_true"); ap.add_argument("--seed", type=int, default=50); ap.add_argument("--years", type=int, nargs=2, default=(2019, 2021)); ap.add_argument("--fit", type=int, default=3000); ap.add_argument("--cases", type=int, default=1000)
     ap.add_argument("--out", required=True); ap.add_argument("--smoke", action="store_true"); a = ap.parse_args(); t0 = time.time(); S.years_ok(*a.years)
     if a.years[0] <= 2018:
         raise SystemExit("--years: the laws are fitted to 2018, the first scored year must be 2019 or later")
     if os.path.exists(a.out):
         raise SystemExit(f"{a.out} exists: never overwritten")
+    if bool(a.fields) == a.sized:
+        raise SystemExit("give either --fields or --sized")
     for f in a.fields:
         if not os.path.exists(f + ".pt"):
             raise SystemExit(f"{f}.pt is missing: run v3_sl_step0_checks.py sl03 first")
     import v3_sl_step0_checks as SL
     from tempest.output.global_atmosphere import GlobalAtmosphere
-    ga = GlobalAtmosphere(); rng = np.random.default_rng(50); nf, nc = (60, 40) if a.smoke else (a.fit, a.cases); per = 2 if a.smoke else 12; day = lambda y: int(np.datetime64(f"{y}-01-01", "h").astype(int))
+    ga = GlobalAtmosphere(); rng = np.random.default_rng(a.seed); nf, nc = (60, 40) if a.smoke else (a.fit, a.cases); per = 2 if a.smoke else 12; day = lambda y: int(np.datetime64(f"{y}-01-01", "h").astype(int))
     hrs = np.concatenate([day(2010) + 24 * b + np.arange(0, 72, 6) for b in np.sort(rng.permutation((365 * 9 - 5) // 3)[:300]) * 3]); D = {"fit": M8.balloons(2010, 2018, hrs, 150 if a.smoke else None), "judge": M8.balloons(*a.years, None, 100 if a.smoke else None)}
     print(f"  {len(D['fit'])} stations to 2018, {len(D['judge'])} in {a.years}, {time.time() - t0:.0f} s", flush=True); why = {f: [] for f in a.fields}; both, cells, info = [], {}, {}
     for age in AGES:
@@ -163,11 +194,14 @@
         if min(len(p["fit"]), len(p["judge"])) < 20 or info[f"{age} h"]["judge_places"] < 4:
             both.append(f"{age} h: too few pairs ({len(p['fit'])} to fit, {len(p['judge'])} to score)"); print("  " + both[-1], flush=True); continue
         d, j = cases(p["fit"], ga, 10 ** 6), cases(p["judge"], ga, 2 * 10 ** 6); x31, y31 = dr31(d, age), dr31(j, age); fill = Fill(d, x31); y32 = fill.on(j, y31)
-        for name, low in [("balloon only", False)] + [(f, True) for f in a.fields]:
-            P, Q = (d["X"], j["X"]) if not low else (field(name, d, 1), field(name, j, 2)); x = Law(d, P, low).on(j, Q); ref = y32 if low else y31
+        for name, low in [("balloon only", False)] + [(f, True) for f in a.fields or ["served"]]:
+            P, Q = (d["X"], j["X"]) if a.sized or not low else (field(name, d, 1), field(name, j, 2))
+            if a.sized:
+                P, Q = P.astype(float), Q.astype(float)
+            x = (Sized if a.sized else Law)(d, P, low).on(j, Q); ref = y32 if low else y31
             gate = j["match_old"] < GATE if not low else (j["match_low"] < GATE); x[gate] = ref[gate]; bands = {b: np.where((H >= lo) & (H <= hi) & (~low | (H > 3000)))[0] for b, (lo, hi) in S.BANDS.items()}; bands = {b: k for b, k in bands.items() if len(k)}
-            raw = score(x, j, low)[1]; w, fs = SL.widen_halves(x.reshape(-1, N, 3, 44), j["y"].reshape(-1, 3, 44), j["st"], bands, True); w = w.reshape(-1, N, 132); (qn, cn), (qr, cr) = score(w, j, low), score(ref, j, low)
-            tag = f"{age} h " + (f"lowest 3 km, {os.path.basename(name)}" if low else name); bad = both if not low else why[name]; info[tag] = dict(cover=cn, cover_before_widening=raw, cover_reference=cr, widening=fs, gated=float(gate.mean()))
+            raw = score(x, j, low)[1]; w, fs = (x, None) if a.sized else SL.widen_halves(x.reshape(-1, N, 3, 44), j["y"].reshape(-1, 3, 44), j["st"], bands, True); w = w.reshape(-1, N, 132); (qn, cn), (qr, cr) = score(w, j, low), score(ref, j, low)
+            tag = f"{age} h " + (f"lowest 3 km, {os.path.basename(name)}" if low else name); bad = why[name] if low and not a.sized else both; info[tag] = dict(cover=cn, cover_before_widening=raw, cover_reference=cr, widening=fs, gated=float(gate.mean()))
             for k in qn:
                 c = cells[f"{tag} {k}"] = S.change(qr[k], qn[k], j["st"])
                 if (k in S.VARS and c[2] >= 0) or (k not in S.VARS and c[1] > 0):
@@ -176,7 +210,7 @@
                 bad.append(f"{tag}: cover {cn:.3f}")
             print(f"  {tag}: {len(gate)} pairs, " + ", ".join(f"{k} {cells[f'{tag} {k}'][0]:+.1f} %" for k in qn) + f"; cover {raw:.3f} -> {cn:.3f} (reference {cr:.3f}), gated {gate.mean():.2f}, {time.time() - t0:.0f} s", flush=True)
     ok = [f for f in a.fields if not both and not why[f]]
-    S.finish(a.out, "mr.50", bool(ok), both + sum(why.values(), []), cells, a.smoke, t0, passed_fields=[os.path.basename(f) for f in ok], cases=info)
+    S.finish(a.out, "mr.50", not both if a.sized else bool(ok), both + sum(why.values(), []), cells, a.smoke, t0, passed_fields=[os.path.basename(f) for f in ok], cases=info, sized=a.sized, seed=a.seed)
 
 
 if __name__ == "__main__":
--- /dev/null
+++ b/tests/test_mr50_sized.py
@@ -0,0 +1,36 @@
+"""mr.50 --sized: the left-over's size is fitted per case; Law itself stays as judged."""
+import os, sys
+
+import numpy as np
+import pytest
+
+sys.path[:0] = [os.path.join(os.path.dirname(__file__), "..", "scripts", "global")]
+import v3_mr50_launch as L
+
+
+def pairs(n, seed, m=100):
+    """the prior's spread varies threefold between days, the errors do not"""
+    q = np.random.default_rng(seed); smooth = lambda x: np.apply_along_axis(lambda a: np.convolve(a, np.ones(9) / 3, "same"), -1, x.reshape(*x.shape[:-1], 3, 44)).reshape(x.shape) + .1 * q.standard_normal(x.shape)
+    f = np.exp(q.uniform(-.55, .55, n)); y = smooth(q.standard_normal((n, 132))); X = smooth(q.standard_normal((n, m, 132))) * f[:, None, None]
+    d = dict(st=q.integers(0, 40, n), lat=np.full(n, 45.), y=y, X=X, m0=np.zeros((n, 132)), old=.5 * y + smooth(q.standard_normal((n, 132))))
+    return d, f
+
+
<email>("low", [False, True])
+def test_size_follows_the_errors_not_the_prior(low):
+    d, _ = pairs(600, 1); j, f = pairs(300, 2); k = ~L.LOW if low else np.ones(132, bool); gap = {}
+    for C in (L.Law, L.Sized):
+        x = C(d, d["X"], low).on(j, j["X"]); lo, hi = np.percentile(x, [5, 95], 1); I = ((j["y"] >= lo) & (j["y"] <= hi))[:, k].mean(1); gap[C] = I[f > 1.3].mean() - I[f < .77].mean()
+        if low:
+            assert np.array_equal(x[:, :, L.LOW], np.repeat(j["y"][:, None, L.LOW], x.shape[1], 1))
+        else:
+            mean = x.mean(1)
+            gap.setdefault("mean", mean); assert np.allclose(mean, gap["mean"])   # same centre, only the size differs
+    assert gap[L.Law] > .1 and abs(gap[L.Sized]) < .04
+
+
+def test_needs_exactly_one_of_fields_and_sized(tmp_path, monkeypatch):
+    for more in ([], ["--sized", "--fields", "x"]):
+        monkeypatch.setattr(sys, "argv", ["x", "--out", str(tmp_path / "o.json")] + more)
+        with pytest.raises(SystemExit):
+            L.main()
````

## Rows for `scripts/queue/queue.jsonl`
After Block A. Before it the validator refuses the row, because `--sized` does not exist yet; I have not validated it against the patched file.

```jsonl
{"id": "mr50_sized_s51", "idea_id": "one-launch-update", "plan_row": "mr.50", "priority": "0_NOW", "order": 3, "lane": "cpu_heavy", "threads": 6, "ram_gb": 8, "max_hours": 5, "depends_on": [], "out": "data/kit/v3/q7/mr50_sized_s51", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_mr50_launch.py --sized --seed 51 --years 2019 2021 --fit 9000 --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
```

## 3. What could make it wrong
- The size law was found on the same 1,000 pairs per lead that I report. Seed 51 draws other pairs, but from the same years and mostly the same stations, so it is a weaker test than new years. A registered 2022-23 look would be yours to decide.
- Cover of .882-.884 is close to the line of .88. Other pairs can put it below.
- 6 h gets hardly more fit pairs, and the tropics have only 192 there; they use the law of all belts.
- More fit pairs may flatten out before 24 h u and v clear zero.
- Is the size law hidden inflation? I say no: it is part of the update's own error law, fitted up to 2018, and it narrows as well as widens. But it acts after sampling, so its scores belong in the launch-day table and never in the raw one.
- Part 2: 1995-2000 sondes report fewer levels, so the absolute numbers will differ from 2019-21; only the paired comparison counts. The tropopause climatology up to 2018 includes these years, equally for both arms.
- Memory of `--fit 9000` is an estimate (a few GB), not a measurement.

## 4. Next experiment, with a pass rule written first
**Now, CPU, about 1.5 h: `mr50_sized_s51`.** Rule = mr.50's, unchanged: at 6, 12 and 24 h and in both cases, u, v and T each better than dr.31 / dr.32 with the 95 % range below 0; cover .88-.92; largest wind change 0-5 km not worse with a clear range. Any miss keeps dr.31 / dr.32 in service, with no refit on these pairs. If only 24 h misses, "update up to 12 h only" is a new row with its own rule and its own pairs.

**Then, GPU, about 1.4 h: the rebuild pair, seed 101.** All of these, arm against its own reference on `b5e`:
1. Spread of log roughness of u, v at 10-18 km at most 1.25 times balloons.
2. Paired peak shear CRPS 3-12 km below 1 with a clear range.
3. No Rule S cell more than 1 % worse with a clear range; T above q90 not worse with a clear range.
4. Low Ri at 0-1, 1-3, 3-6 and 6-12 km at most 5 % above the reference.

Any miss closes `depart-every-row` for good. All met: seeds 202 and 303 for both arms, and the 3-seed mean decides (D-01).
