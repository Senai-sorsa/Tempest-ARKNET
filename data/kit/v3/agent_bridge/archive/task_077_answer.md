# Answer to task_077

answered 2026-12-26 16:04; check it before use

## 1. Answer
With `depart_swap` on, about a quarter of the net's low Ri at 3-6 km is still left for this idea (30.3 to 21-23 per 1,000 cases expected; balloon 3.7), well above your 10 % bar, so the patch is written.
It has two switches, `depart_retie` and `tie_pair_weight`, both 0 by default, plus config `dr44_tiepair_s101`, a judge, 4 tests and 7 rows. Queue it only after `dr25_swap_s202` is read.
It narrows the gap, it does not close it: no estimate here reaches the 20 % guard.

## 2. Evidence
**What is left (target level, fit data through 2018, layers with Ri < .25 per 1,000).** "Weak ratio" = wind step size in weakly stable layers over all layers, 3-6 km.

| | 1-3 km | 3-6 km | 6-12 km | weak ratio 3-6 km |
|---|---|---|---|---|
| balloon | | 3.7 | | .86 |
| target today | 76.6 | 42.0 | 60.8 | 1.10 |
| target, swap 15/5 | 55.5 | 29.1 | 42.0 | 1.06 |
| target, retie alone | | 38.2 | | .89 |
| target, swap + retie | 53.9 | 27.1 | 40.1 | .86 |
| net `dr25_swap_s101` | 53.8 | 30.3 | 51.1 | 1.34 |

The target's own frequency moves little (29.1 to 27.1, -7 %). The net loses more, because its rank link between T step and wind step is worse than the link in its target. The swap net's own spreads, with only that link replaced, give at 3-6 km:

| link used | low Ri 3-6 km | change |
|---|---|---|
| own | 30.3 | |
| of the swap target (what the pair score alone could teach) | 24.0 | -21 % |
| of the swap + retie target | 21.4 | -29 % |
| of the balloons | 23.4 | -23 % |

If the net closes .81 of that, expect about 23 (-24 %), and about 25 (-17 %) for the pair score alone. This closure share is an assumption, not a measurement.

**Does the pair score see the tie?** Clean test on balloons 1991-2018, 260 places, 10,736 cases, members from eight distinct days, untied against tied members, in % of the score: 1-3 km +.25 [-.18, +.64], 3-6 km +.44 [+.03, +.82], 6-12 km +.54 [+.22, +.89]. Each quantity scored alone sees nothing (-.08 / -.02 / +.07). This replaces the evidence in answer 071, which came from reshuffled members. The signal is small: four other tied days differ by +.44 / +.14 / +.13 with ranges that touch 0.

**What the switches do**
- `depart_retie` = p (config .25): the wind steps of the added departure at 1-12 km are multiplied by (N2 of row + departure / N2 of row)^p, ratio kept in .1-4. Each layer then gets its batch rms back, and winds at 1, 3, 6, 9 and 12 km stay as they were. T and RH are untouched. It draws no random number. It refuses to run without `depart_bank`, or with the departure options it was not built for.
- `tie_pair_weight` (config .3): CRPS on the sum and the difference of T step and wind step size per layer, each over its own spread in the training targets.

**Checks run**
- New tests: 4 passed. They cover retie against an independent numpy version, the pair score, all 8 on/off combinations with `depart_swap`, the refusals and the judge.
- Old behaviour: 5 toy trainings (default; swap; scale .8 with layer_cross; stab_n2; ss_link with ri) give the same md5 with and without the patch.
- 14 neighbour test files: 135 passed, 1 skipped, **20 failed; the untouched tree fails the same 20 in my scratch copy**, and all 70 golden-hash lines are identical in both. 16 are in the flags_off file and 4 in s25. At least 3 come from `tempest_weather` and `configs/s25/*.toml` missing in the copy. The rest are golden hashes that do not match on this setup, before the patch too. Please run these files once in the real tree.
- Judge on finished nets, weak ratio 3-6 km: balloon .814, lw3 1.391, lw3_b2 1.386, swap_s101 1.341.
- Rows: your validator parses all of the new command lines without an argument mismatch. It flags missing files (`tropo_clim_le2018.npz`, the 1M training file, the base draws) because my copy of the tree lacks them; for the bench row it could not import `tempest_weather`, so that one line was not parsed. It copies the `dr25_swap_s101` bench row.

**How to apply.** `train.py` has Windows line endings and the blocks below have plain ones. Plain `patch` rejects all 9 hunks of `train.py` for that reason alone. This works and gives exactly my tested file (compared byte for byte): save the `train.py` part of block A by itself, add the line ends with `sed 's/$/\r/'`, then `patch -p1 --binary`. The new files apply as they are. I did not try `git apply` (packet rule: no git); your check accepted answer 070, which had the same form. The base was the repo's `train.py` as it is now.

## Block A: apply first (`tempest/generator/train.py`, config)
```diff
--- a/tempest/generator/train.py
+++ b/tempest/generator/train.py
@@ -190,7 +190,9 @@
                 depart_pick_count="",       # file of scripts/global/depart_pick_count.py for this depart_bank
                 depart_swap=0,              # dr.42, opt-in: sweeps in which rows of one batch, cell and size class exchange donors when both sums get nearer to the donors' own low-Ri counts; needs depart_pick_count; 0 = off
                 depart_swap_classes=5,      # dr.42: classes of departure size inside a cell; an exchange stays inside a class, so the spread by place holds; 1 = plain exchange
+                depart_retie=0.0,           # dr.44, opt-in: power p (0 < p <= 1): wind steps of the added departure x (N2 of row + departure / N2 of the row)^p at 1-12 km, size per layer and sums over 1-3, 3-6, 6-9, 9-12 km kept; T untouched; 0 = off
                 depart_cond="",             # dr.14, opt-in: table of scripts/fit_depart_cond.py; rows that take a departure also get its regression on their own ERA5 profile. Needs the residual bank of the same fit as depart_bank; "" = off
+                tie_pair_weight=0.0,        # dr.44, opt-in: weight of the CRPS on the sum and the difference of the T step and the wind step size, each over its spread, per layer at 1-12 km; 0 = off
                 layer_weight=0.0,           # dr.23, opt-in: weight of the CRPS on layer means of the standardised profile (1-5, 5-10, 12.5-17 km, column) and on sums and differences of 5-10 / 1-5 with 12.5-17 km; 0 = off
                 layer_vars=["T"],           # dr.23: profile variables of layer_weight
                 layer_cross_weight=0.0,     # mr.33, opt-in: weight of the CRPS on sums and differences of layer means of two variables (LAYER_CROSS: v-T near the ground, v 1-5 km with T 0-1 km, u 5-12 km with T 1-5 km); 0 = off
@@ -842,6 +844,42 @@
     return out.to(j.device)
 
 
+RETIE_KM = ((1000.0, 3000.0), (3000.0, 6000.0), (6000.0, 9000.0), (9000.0, 12000.0))
+
+
+def retie(t, d, on, tm, ts, p):
+    """dr.44: normalised targets t and departures d (rows, D; scale already in d), on = rows that take one -> d with its wind steps x
+    (N2 of t + d over N2 of t, kept in .1-4)^p per layer at 1-12 km. Then each layer gets its rms over the `on` rows back and each block of RETIE_KM its wind change."""
+    nh, z, d = len(HEIGHTS), torch.as_tensor(np.asarray(HEIGHTS, np.float32), device=t.device), d.float()
+    dz, mid = z[1:] - z[:-1], 0.5 * (z[1:] + z[:-1])
+    cut = lambda v: slice(PROFILE.index(v) * nh, (PROFILE.index(v) + 1) * nh)
+
+    def n2(x):
+        T = (x[:, cut("T")] * ts[cut("T")] + tm[cut("T")]).cumsum(-1)
+        return 9.80665 / (0.5 * (T[:, 1:] + T[:, :-1])) * (T.diff(dim=-1) / dz + 9.80665 / 1004.7)
+    r = (n2(t + d) / n2(t).clamp_min(2e-5)).clamp(0.1, 4.0) ** p
+    out, w = d.clone(), on.to(d.dtype).unsqueeze(1)
+    for v in ("u", "v"):
+        sd = ts[cut(v)][1:]
+        s = d[:, cut(v)][:, 1:] * sd
+        q = s * r
+        q = q * ((s * s * w).sum(0) / (q * q * w).sum(0).clamp_min(1e-12)).sqrt()
+        new = s.clone()
+        for lo, hi in RETIE_KM:
+            k = (mid >= lo) & (mid < hi)
+            new[:, k] = q[:, k] + (s[:, k] - q[:, k]).sum(1, keepdim=True) * dz[k] / dz[k].sum()
+        out[:, cut(v)] = torch.cat([d[:, cut(v)][:, :1], new / sd], 1)
+    return out
+
+
+def tie_pair_steps(p, heights=HEIGHTS, z=(1000.0, 12000.0)):
+    """dr.44: physical profiles p (..., var, height) -> T step and wind step size (..., K) of the K layers whose middle lies in z."""
+    h = torch.as_tensor(heights, dtype=p.dtype, device=p.device)
+    k = ((h[1:] + h[:-1]) / 2 >= z[0]) & ((h[1:] + h[:-1]) / 2 < z[1])
+    T, u, v = (p[..., PROFILE.index(c), :].diff(dim=-1)[..., k] for c in ("T", "u", "v"))
+    return T, (u * u + v * v + 1e-6).sqrt()      # 1e-6: finite gradient at zero shear
+
+
 def stab_adjust(t, tm, ts, ti, nh, n2min, zmin, sweeps=5):
     """V3 s1.44: normalised targets t (rows, D), profile variable index ti (T, K) -> t with T level pairs whose layer
     (mid-height >= zmin, linear fade over the 1 km below) has N^2 = g / T (dT/dz + g / cp) < n2min moved apart symmetrically
@@ -953,7 +991,7 @@
 # mr.05: options that act on profile targets only; without a known profile layout (n_prof = 0) each of them would be skipped silently.
 PROFILE_ONLY = ("airport_hour_mean", "airport_low_boost", "bwind_weight", "conv_c", "derived_weight", "inv_tail_weight", "jump_k", "layer_cross_weight", "layer_weight", "low_weight", "lowrank_k", "noise_local", "patch_es_weight",
                 "rh_censor", "rh_loss_weight", "ri_weight", "shear_tail_weight", "spd_tail_weight", "spec_pow_weight", "spec_weight", "ss_link_weight", "step_strides",
-                "step_weight", "superadiabatic_weight", "trop_z_weight", "wind_vec_weight", "vario_weight", "cross_tie_weight", "cross_vario_weight",
+                "step_weight", "superadiabatic_weight", "tie_pair_weight", "trop_z_weight", "wind_vec_weight", "vario_weight", "cross_tie_weight", "cross_vario_weight",
                 "cross_corr_weight", "cross_low_weight", "ssr_weight", "shear_vec_es_weight", "twes_weight", "sig_weight", "op_mask",
                 "ashl", "chart_loss_weight", "nshear", "stable_law", "joint_es_weight", "joint_slice_weight", "joint_vs_weight",
                 "b101_weight", "film_sa07", "ri_shear", "at_sm_crps_gw", "loc_head_l", "obs_tokens", "dequant_igra")
@@ -1543,6 +1581,16 @@
             raise ValueError("layer_cross_weight cannot be used with ft_anchor_pair (the members carry no data score above the seam)")
         lc_A = torch.tensor(layer_cross_matrix((ph[:, :n_prof] - pm[:n_prof].cpu().numpy()) / ps[:n_prof].cpu().numpy(),
                                                pairs=LAYER_CROSS + (LAYER_CROSS_TURN if cfg["layer_cross_turn"] else ())), dtype=torch.float32, device=device)
+    if cfg["tie_pair_weight"] and n_prof:   # dr.44
+        if cfg["ft_anchor_pair"]:
+            raise ValueError("tie_pair_weight cannot be used with ft_anchor_pair (the members carry no data score above the seam)")
+        tp_sd = [x.std(0).clamp_min(1e-6).to(device) for x in tie_pair_steps(torch.as_tensor(np.asarray(ph[:, :n_prof], np.float32)).view(len(ph), len(PROFILE), len(HEIGHTS)))]
+
+        def tie_pair_loss(s_std, y_std):   # phys_std values
+            def f(x):
+                a, b = (q / sd for q, sd in zip(tie_pair_steps((x[..., :n_prof] * ps[:n_prof] + pm[:n_prof]).reshape(*x.shape[:-1], len(PROFILE), len(HEIGHTS))), tp_sd))
+                return torch.cat([a + b, a - b], -1)
+            return afcrps(f(s_std), f(y_std), cfg["crps_alpha"])
     joint_on = n_prof and (cfg["joint_es_weight"] or cfg["joint_slice_weight"] or cfg["joint_vs_weight"])
     if joint_on:   # PC2 T2
         from tempest.generator.ashl import JointLoss
@@ -1741,6 +1789,9 @@
         if cfg["layer_cross_weight"] and n_prof:   # mr.33 (same target as dr.23)
             yl = x_data.get("y_layer")
             loss = loss + cfg["layer_cross_weight"] * afcrps(s[..., :n_prof] @ lc_A.T, (y if yl is None else yl)[..., :n_prof] @ lc_A.T, cfg["crps_alpha"])
+        if cfg["tie_pair_weight"] and n_prof:   # dr.44 (same target as dr.23)
+            yl = x_data.get("y_layer")
+            loss = loss + cfg["tie_pair_weight"] * tie_pair_loss(s, y if yl is None else yl)
         return loss if cfg["data_weight"] == 1.0 else loss * cfg["data_weight"]      # V4 stack: b101 and the chart loss were divided by it
 
     diag_groups = ([(v, slice(i * len(HEIGHTS), (i + 1) * len(HEIGHTS))) for i, v in enumerate(PROFILE)]
@@ -1832,7 +1883,7 @@
             raise ValueError("ground_swap: one value 0, 1 or 2 per row")
         if not n_prof or cfg["obs_op"] or cfg["pair_weight"] or cfg["fill_mask"] or cfg["distill_teacher"] or cfg["ft_anchor_zmin"]:
             raise ValueError("ground_swap_array is built for the plain profile loss only (no obs_op, pair_weight, fill_mask, anchor, teacher or own-loss arch)")
-        bad = [k for k in ("ri_weight", "ss_link_weight", "inv_tail_weight", "spec_pow_weight", "trop_z_weight", "superadiabatic_weight", "chart_loss_weight",
+        bad = [k for k in ("ri_weight", "ss_link_weight", "tie_pair_weight", "inv_tail_weight", "spec_pow_weight", "trop_z_weight", "superadiabatic_weight", "chart_loss_weight",
                            "cross_corr_weight", "cross_low_weight", "ssr_weight", "twes_weight", "sig_weight", "b101_weight", "vario_weight", "cross_vario_weight",
                            "cross_tie_weight", "joint_vs_weight") if cfg[k]]
         if bad:   # 0xa1: nonlinear in a pair of heights, and no mask for layers with one swapped end
@@ -2066,6 +2117,9 @@
         al = np.abs(np.asarray(cond[tr_idx, names.index("lat")], np.float64))
         log("lat_band_weight " + str(cfg["lat_band_weight"]) + ": draw share tropics / mid / polar " + " / ".join(f"{pw[m].sum():.3f}" for m in (al < 23.5, (al >= 23.5) & (al < 60), al >= 60)))
     dep = None
+    if cfg["depart_retie"] and (not 0 < cfg["depart_retie"] <= 1 or not cfg["depart_bank"] or not {"u", "v", "T"} <= set(cfg["depart_vars"])
+                                or any(cfg[k] for k in ("obs_op", "depart_flow_scale", "depart_cond", "depart_stab_n2"))):   # dr.44
+        raise ValueError("depart_retie: a power above 0 and at most 1, with depart_bank and u, v, T in depart_vars; not together with obs_op, depart_flow_scale, depart_cond or depart_stab_n2")
     if cfg["depart_bank"]:                           # T6a: targets become ERA5 + a sampled balloon departure (representativeness spread)
         if not n_prof:
             raise ValueError("depart_bank needs a profile dataset (u, v, T, RH at the 44 heights)")
@@ -2206,7 +2260,10 @@
                     d = d.float() * (1.0 - Xo[idx].to(device).float().unsqueeze(1) * op_mask)
                 if dcond is not None:                # dr.14: from the row's own ERA5 profile, before the random part is added
                     d = d.float() + depart_cond_shift(t, kk.to(device), dcond, tm_d, ts_d, len(HEIGHTS))
-                t = t + cfg["depart_scale"] * d * on.to(device).unsqueeze(1)
+                if cfg["depart_retie"]:              # dr.44 (no RNG draw)
+                    t = t + retie(t, cfg["depart_scale"] * d, on.to(device), tm_d, ts_d, cfg["depart_retie"]) * on.to(device).unsqueeze(1)
+                else:
+                    t = t + cfg["depart_scale"] * d * on.to(device).unsqueeze(1)
                 if cfg["depart_stab_n2"]:            # V3 s1.44: no statically unstable layers aloft from the random-day departure
                     t_ = stab_adjust(t, tm_d, ts_d, PROFILE.index("T"), len(HEIGHTS), cfg["depart_stab_n2"], cfg["depart_stab_zmin"])
                     t = torch.where(on.to(device).unsqueeze(1), t_, t) if cfg["depart_stab_on_only"] else t_   # dr.25
@@ -2218,7 +2275,7 @@
                     top_b[:, [PROFILE.index(v) for v in (cfg["ft_anchor_vars"] or PROFILE)]] = n_h - 1
             x_data["sgn"] = None if Xh is None else Xh[idx].to(device)   # dr.37
             x_data["y"] = phys_std(t) if cfg["cross_on_data"] and anchor is not None else None   # GX22c (t before the splice)
-            if anchor is not None and (cfg["layer_weight"] or cfg["layer_cross_weight"]):   # dr.23, mr.33
+            if anchor is not None and (cfg["layer_weight"] or cfg["layer_cross_weight"] or cfg["tie_pair_weight"]):   # dr.23, mr.33
                 x_data["y_layer"] = phys_std(t)
             if anchor is not None and cfg["ft_anchor_pair"]:   # dr.24: data targets kept, the heights from the seam up leave the score
                 top_b = pair_top.expand(len(t), -1) if top_b is None else torch.minimum(top_b.long(), pair_top)
--- /dev/null
+++ b/configs/rebuild/dr44_tiepair_s101.toml
@@ -0,0 +1,11 @@
+# V3 dr.44 dr44_tiepair_s101: dr25_swap_s101 plus a departure whose wind steps follow the row's own stability, plus a layer pair score of T step with wind step size
+# Train with --min-year 1991 --max-year 2018; scored raw on 2019-21 (rule S). One part alone: set the other key to 0.
+base = "configs/rebuild/i5e_base.toml"
+depart_bank = "data/train/depart_bank_le2018_siteT10.npz"
+layer_weight = 0.3
+depart_swap = 15
+depart_swap_classes = 5
+depart_pick_count = "data/train/depart_pick_count_le2018_siteT10.npz"
+depart_retie = 0.25
+tie_pair_weight = 0.3
+seed = 101
```

## Block B: judge and tests
```diff
--- /dev/null
+++ b/scripts/global/v3_tie_pair_judge.py
@@ -0,0 +1,87 @@
+"""Lines of the dr.44 rule that no other script prints: raw b5 nets on 2019-21 against balloons and reference nets. Low Ri comes from v3_layerstab_read.
+
+    python scripts/global/v3_tie_pair_judge.py --base b5_A b5_B --arm b5_X --out OUT.json
+
+weak = per layer, shear rms in the least stable tenth of the values over the rms of all, mean over the layers of a band.
+T step sd, shear rms and column mean T: arm against each base, 1-12 km. Peak shear: fair CRPS of the largest layer shear at 3-12 km, on the layers
+the balloon has (at least 80 % of them), paired by case, 95 % range over stations. Writes PASS or MISS per line and base; the low-Ri line and the Rule S cells are not in it."""
+import argparse
+import json
+import os
+import sys
+
+import numpy as np
+import pandas as pd
+
+ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
+BANDS = {"1-3 km": (1000, 3000), "3-6 km": (3000, 6000), "6-12 km": (6000, 12000)}
+
+
+def steps(p, H):
+    """u, v, T (..., height) -> N2 (dry), shear squared, T step per layer"""
+    dz = np.diff(H); u, v, T = (np.asarray(p[k], float) for k in "uvT")
+    n2 = 9.80665 / (.5 * (T[..., 1:] + T[..., :-1])) * (np.diff(T, axis=-1) / dz + 9.80665 / 1004.7)
+    return n2, (np.diff(u, axis=-1) ** 2 + np.diff(v, axis=-1) ** 2) / dz ** 2, np.diff(T, axis=-1)
+
+
+def weak(n2, s2, layers):
+    r = []
+    for i in layers:
+        n, s = n2[..., i].ravel(), s2[..., i].ravel(); f = np.isfinite(n + s); n, s = n[f], s[f]
+        r.append(np.sqrt(s[n <= np.quantile(n, .1)].mean() / s.mean()))
+    return float(np.mean(r))
+
+
+def fair_crps(x, y):
+    """members (case, m), truth (case,)"""
+    m = x.shape[1]; s = np.sort(x, 1)
+    return np.abs(x - y[:, None]).mean(1) - (s * (2 * np.arange(1, m + 1) - m - 1)).sum(1) / (m * (m - 1))
+
+
+def read(X, y, H, st):
+    """X {name: {u, v, T: (case, member, height)}} with the arm last, y {u, v, T: (case, height)} -> dict of all lines"""
+    mid = .5 * (H[1:] + H[:-1]); at = lambda lo, hi: np.flatnonzero((mid >= lo) & (mid < hi)); L, P = at(1000, 12000), at(3000, 12000)
+    on, os2, _ = steps(y, H); w = np.isfinite(on + os2); ok = w[:, P].mean(1) >= .8; hl = (H >= 1000) & (H <= 12000)
+    peak = lambda s2: np.sqrt(np.where(w[:, None, P] if s2.ndim == 3 else w[:, P], s2[..., P], 0.).max(-1))
+    R = {"balloon": {"weak": {b: weak(on, os2, at(*q)) for b, q in BANDS.items()}}, "cases_peak": int(ok.sum())}; C = {}
+    for n, x in X.items():
+        n2, s2, dT = steps(x, H)
+        R[n] = dict(weak={b: weak(n2, s2, at(*q)) for b, q in BANDS.items()}, t_step_sd=dT[..., L].reshape(-1, len(L)).std(0).tolist(),
+                    shear_rms=np.sqrt(s2[..., L].reshape(-1, len(L)).mean(0)).tolist(), t_mean=np.asarray(x["T"], float)[..., hl].reshape(-1, hl.sum()).mean(0).tolist())
+        C[n] = fair_crps(peak(s2)[ok], peak(os2)[ok])
+    arm = list(X)[-1]; u, i = np.unique(st[ok], return_inverse=True); k = np.random.default_rng(3).integers(0, len(u), (2000, len(u))); R["against"] = {}
+    for n in list(X)[:-1]:
+        a, b = (np.bincount(i, C[q], len(u)) for q in (arm, n)); ch = lambda q: 100 * (a[q].sum(-1) / b[q].sum(-1) - 1)
+        rel = lambda key: float(np.mean(np.asarray(R[arm][key]) / np.asarray(R[n][key])))
+        d = dict(weak_36=R[arm]["weak"]["3-6 km"], t_step_sd=rel("t_step_sd"), shear_rms=rel("shear_rms"), t_mean=float(np.mean(np.subtract(R[arm]["t_mean"], R[n]["t_mean"]))),
+                 peak_crps_pct=[float(ch(np.arange(len(u)))), *map(float, np.percentile(ch(k), [2.5, 97.5]))])
+        d["met"] = {"weak 3-6 km <= 1.10": d["weak_36"] <= 1.10, "T step sd within 2 %": abs(d["t_step_sd"] - 1) <= .02, "shear rms within 2 %": abs(d["shear_rms"] - 1) <= .02,
+                    "column mean T within .05 K": abs(d["t_mean"]) <= .05, "peak shear not > 1 % worse clear": not (d["peak_crps_pct"][0] > 1 and d["peak_crps_pct"][1] > 0)}
+        R["against"][n] = d
+    return R
+
+
+def main():
+    p = argparse.ArgumentParser(); p.add_argument("--base", nargs="+", required=True); p.add_argument("--arm", required=True); p.add_argument("--out", required=True); a = p.parse_args()
+    if os.path.exists(a.out):
+        raise SystemExit(f"{a.out} exists")
+    import rebuild_bench as RB
+    import rebuild_exp as RE
+    import v3_screen_score as SS
+    fc, ft = RB.case_files("b5"); c = pd.read_csv(fc); z = np.load(ft)
+    if list(z["case"]) != c.case.tolist() or not c.year.between(*SS.YEARS).all():
+        raise SystemExit("b5 cases: truth order or years are not 2019-21")
+    names = [*a.base, a.arm]
+    R = read(dict(zip(names, SS.load(names, c, np.ones(len(c), bool)))), {k: z[k].astype(float) for k in "uvT"}, np.asarray(RE.H, float), c.station.to_numpy(str))
+    for n in ("balloon", *names):
+        print(f"weak {n:28s} " + "  ".join(f"{b} {q:.3f}" for b, q in R[n]["weak"].items()))
+    for n, d in R["against"].items():
+        q = d["peak_crps_pct"]
+        print(f"against {n}: T step sd {d['t_step_sd']:.3f}, shear rms {d['shear_rms']:.3f}, column mean T {d['t_mean']:+.3f} K, peak shear 3-12 km CRPS {q[0]:+.2f} % [{q[1]:+.2f}, {q[2]:+.2f}]")
+        for k, v in d["met"].items():
+            print(f"  {'PASS' if v else 'MISS'} {k}")
+    json.dump(R, open(a.out, "w"), indent=1)
+
+
+if __name__ == "__main__":
+    main()
--- /dev/null
+++ b/tests/test_dr44_tie_pair.py
@@ -0,0 +1,113 @@
+"""V3 dr.44: depart_retie (departure shear follows the stability of row + departure), tie_pair_weight (T step with wind step size), and their judge"""
+import sys
+from pathlib import Path
+
+import numpy as np
+import pytest
+import torch
+
+from tempest.generator.train import DEFAULTS, PROFILE, file_sha256, retie, tie_pair_steps, train
+from tempest.profiles.to_heights import HEIGHTS
+
+sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "global"))
+H, NH = np.asarray(HEIGHTS, float), len(HEIGHTS)
+NT, DZ, MID = 4 * NH + 3, np.diff(H), .5 * (H[1:] + H[:-1])
+BLOCKS = ((1000, 3000), (3000, 6000), (6000, 9000), (9000, 12001))
+
+
+def rows(n, rng):
+    """physical steps of plausible rows and of departures"""
+    T = np.maximum(290 - .0065 * H, 215) + rng.normal(0, .4, (n, NH)).cumsum(1) * .3
+    t = np.concatenate([np.diff(x, axis=1, prepend=0) for x in (rng.normal(0, 1.5, (n, NH)).cumsum(1), rng.normal(0, 1.5, (n, NH)).cumsum(1), T, np.full((n, NH), .5))] + [np.zeros((n, 3))], 1)
+    d = rng.normal(0, 1, (n, NT)) * np.r_[np.full(2 * NH, 1.5), np.full(NH, .6), np.zeros(NH + 3)]
+    return t, d
+
+
+def n2(T):
+    return 9.80665 / (.5 * (T[:, 1:] + T[:, :-1])) * (np.diff(T, axis=1) / DZ + 9.80665 / 1004.7)
+
+
+def reference(t, d, on, p):
+    x, iT = d.copy(), PROFILE.index("T") * NH
+    T0 = t[:, iT:iT + NH].cumsum(1); r = np.clip(n2(T0 + d[:, iT:iT + NH].cumsum(1)) / np.maximum(n2(T0), 2e-5), .1, 4) ** p
+    for c in (PROFILE.index("u") * NH, PROFILE.index("v") * NH):
+        s = d[:, c + 1:c + NH]; q = s * r; q = q * np.sqrt((s[on] ** 2).mean(0) / (q[on] ** 2).mean(0))
+        for lo, hi in BLOCKS:
+            i = np.flatnonzero((MID >= lo) & (MID < hi)); q[:, i] += (s[:, i] - q[:, i]).sum(1, keepdims=True) * DZ[i] / DZ[i].sum()
+        i = (MID < 1000) | (MID >= 12000); q[:, i] = s[:, i]; x[:, c + 1:c + NH] = q
+    return x
+
+
+def test_retie():
+    rng = np.random.default_rng(0); t, d = rows(1500, rng); on = rng.random(1500) < .7
+    tm, ts = rng.normal(0, .3, NT), rng.uniform(.5, 2, NT); f = lambda x: torch.as_tensor(x, dtype=torch.float32)
+    go = lambda p, o=on: retie(f((t - tm) / ts), f(d / ts).half(), torch.as_tensor(o), f(tm), f(ts), p).double().numpy() * ts
+    d = f(d / ts).half().double().numpy() * ts                                    # the bank is float16
+    out = go(.25)
+    assert abs(out - reference(t, d, on, .25)).max() < 2e-3
+    u, iT = PROFILE.index("u") * NH, PROFILE.index("T") * NH
+    assert (out[:, iT:] == d[:, iT:]).all()                                       # T, RH, surface untouched
+    lev = lambda x: x[:, u:u + NH].cumsum(1)
+    keep = np.isin(H, (1000, 3000, 6000, 9000, 12000)) | (H < 1000) | (H > 12000)
+    assert abs(lev(out) - lev(d))[:, keep].max() < 5e-3 and abs(lev(out) - lev(d))[:, ~keep].max() > .1
+    N = n2((t + d)[:, iT:iT + NH].cumsum(1)); k = (MID >= 1000) & (MID < 12000)
+
+    def tie(x):                                                                   # shear in the least stable tenth over all rows
+        s2 = ((t + x)[:, 1:NH] ** 2 + (t + x)[:, NH + 1:2 * NH] ** 2)[on]
+        return np.mean([np.sqrt(s2[N[on][:, i] <= np.quantile(N[on][:, i], .1), i].mean() / s2[:, i].mean()) for i in np.flatnonzero(k)])
+    assert tie(go(.5)) < tie(out) < tie(d)
+    assert abs(go(1e-9) - d).max() < 2e-3                                         # power to 0 = no change
+    assert np.isfinite(go(.25, np.zeros(1500, bool))).all()                       # a batch with no such row
+
+
+def test_pair_score():
+    p = torch.randn(5, 3, 4, NH, dtype=torch.float64).cumsum(-1).requires_grad_()
+    T, w = tie_pair_steps(p)
+    k = np.flatnonzero((MID >= 1000) & (MID < 12000)); x = np.diff(p.detach().numpy(), axis=-1)[..., k]
+    assert np.allclose(T.detach(), x[:, :, PROFILE.index("T")]) and np.allclose(w.detach(), np.hypot(x[:, :, PROFILE.index("u")], x[:, :, PROFILE.index("v")]), atol=1e-3)
+    tie_pair_steps(p * 0)[1].sum().backward()
+    assert torch.isfinite(p.grad).all()
+
+
+def setup(tmp_path):
+    rng = np.random.default_rng(3); m, n = 2160, 4000
+    np.savez(tmp_path / "b.npz", depart=(rng.normal(size=(m, 4, NH)) * .5).astype(np.float16), lat=np.tile(np.linspace(-85, 85, 30), m // 30).astype(np.float32),
+             month=np.repeat(np.arange(1, 13), m // 12).astype(np.int8), var=np.array(PROFILE), heights=H)
+    np.savez(tmp_path / "n.npz", nlow=rng.integers(0, 9, m).astype(np.int16), heights=H, bank_sha256=file_sha256(tmp_path / "b.npz"), year_max=2018)
+    lat, doy, year = rng.uniform(-60, 60, n), rng.uniform(0, 365, n), np.repeat(np.arange(2000, 2010), n // 10)
+    cond = np.stack([lat, np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25), year], 1).astype(np.float32); target = rows(n, rng)[0].astype(np.float32)
+    meta = dict(cond_names=["lat", "doy_sin", "doy_cos", "year"], target_names=[f"c{i}" for i in range(NT)])
+    cfg = dict(width=16, depth=1, noise_dim=4, batch=256, steps=10, eval_every=5, val_years=2, layer_weight=.3, depart_prob=.7, depart_bank=str(tmp_path / "b.npz"))
+
+    def go(**k):
+        torch.manual_seed(0)
+        return np.asarray(train(cond, target, year, {**cfg, **k}, device="cpu", log=lambda *_: None, meta=meta)["history"], float)
+    return go, dict(depart_swap=3, depart_pick_count=str(tmp_path / "n.npz"))
+
+
+def test_train(tmp_path):
+    assert DEFAULTS["depart_retie"] == 0 and DEFAULTS["tie_pair_weight"] == 0
+    go, swap = setup(tmp_path); A, B = dict(depart_retie=.25), dict(tie_pair_weight=.3)
+    r = [go(**k) for k in ({}, A, B, {**A, **B}, swap, {**swap, **A}, {**swap, **B}, {**swap, **A, **B})]
+    assert (go(depart_retie=0, tie_pair_weight=0) == r[0]).all() and all(np.isfinite(x).all() for x in r)
+    assert all(not np.array_equal(x, y) for i, x in enumerate(r) for y in r[:i])  # every combination does something of its own
+    assert (go(**swap, **A, **B) == r[-1]).all()
+    for bad in (dict(depart_retie=-.1), dict(depart_retie=1.5), dict(depart_retie=.25, depart_bank=""), dict(depart_retie=.25, depart_vars=["u", "v"]),
+                dict(depart_retie=.25, depart_stab_n2=1e-5), dict(depart_retie=.25, depart_flow_scale=.5), dict(tie_pair_weight=.3, ft_anchor_pair=True)):
+        with pytest.raises((ValueError, AssertionError)):
+            go(**bad)
+
+
+def test_judge():
+    import v3_tie_pair_judge as J
+    rng = np.random.default_rng(1); t, _ = rows(400 * 9, rng); st = np.repeat([f"s{i}" for i in range(40)], 10)
+    p = {v: t[:, PROFILE.index(v) * NH:(PROFILE.index(v) + 1) * NH].cumsum(1).reshape(400, 9, NH) for v in "uvT"}
+    y = {v: x[:, 0].copy() for v, x in p.items()}; base = {v: x[:, 1:] for v, x in p.items()}; y["u"][:30, 20:] = np.nan
+    arm = {**base, "u": base["u"] * 3, "v": base["v"] * 3, "T": base["T"] + 1}
+    R = J.read({"base": base, "same": base, "arm": base}, y, H, st)["against"]["same"]
+    assert R["t_step_sd"] == R["shear_rms"] == 1 and R["t_mean"] == 0 and R["peak_crps_pct"] == [0, 0, 0] and all(R["met"].values())
+    R = J.read({"base": base, "arm": arm}, y, H, st); q = R["against"]["base"]
+    assert R["cases_peak"] == 370 and abs(q["shear_rms"] - 3) < 1e-6 and abs(q["t_mean"] - 1) < 1e-6 and q["peak_crps_pct"][1] > 1
+    assert [v for v in q["met"].values()] == [True, True, False, False, False]
+    s = np.random.default_rng(0).normal(size=(4, 6)); w = np.zeros(4)
+    assert np.allclose(J.fair_crps(s, w), abs(s).mean(1) - abs(s[:, :, None] - s[:, None]).sum((1, 2)) / 60)
```

## Rows for `scripts/queue/queue.jsonl` (orders 3.495-3.4956)
```jsonl
{"id": "dr44_tiepair_s101_train", "idea_id": "dr44-tie-pair", "plan_row": "dr.44", "priority": "0_NOW", "order": 3.495, "lane": "gpu", "threads": 6, "ram_gb": 10, "max_hours": 2, "depends_on": [], "out": "data/kit/v3/q7/dr44_tiepair_s101_train", "cmd": ".venv/Scripts/python -W ignore -u -m tempest.generator.train --data data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25_tle2018.npz --out models/rebuild/dr44_tiepair_s101.pt --min-year 1991 --max-year 2018 --config configs/rebuild/dr44_tiepair_s101.toml", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "models/rebuild/dr44_tiepair_s101.pt"}
{"id": "dr44_tiepair_s101_bench", "idea_id": "dr44-tie-pair", "plan_row": "dr.44", "priority": "0_NOW", "order": 3.4951, "lane": "gpu", "threads": 6, "ram_gb": 8, "max_hours": 0.5, "depends_on": ["dr44_tiepair_s101_train"], "out": "data/kit/v3/q7/dr44_tiepair_s101_bench", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/rebuild_bench.py model --tag b5 --pt models/rebuild/dr44_tiepair_s101.pt --raw --ix-fill0 --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --model-out b5_dr44_tiepair_s101", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "data/kit/rebuild/b5_dr44_tiepair_s101.npz"}
{"id": "dr44_tiepair_s101_stab", "idea_id": "dr44-tie-pair", "plan_row": "dr.44", "priority": "0_NOW", "order": 3.4952, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["dr44_tiepair_s101_bench"], "out": "data/kit/v3/q7/dr44_tiepair_s101_stab", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_layerstab_read.py --base b5_dr25_swap_s101 --arm b5_dr44_tiepair_s101 --need-ri36 .15 --guards --swap --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "dr44_tiepair_s101_tie", "idea_id": "dr44-tie-pair", "plan_row": "dr.44", "priority": "0_NOW", "order": 3.4953, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["dr44_tiepair_s101_bench"], "out": "data/kit/v3/q7/dr44_tiepair_s101_tie", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_tie_pair_judge.py --base b5_dr25_swap_s101 b5_mr33_siteT10_lw3 b5_mr33_siteT10_lw3_b2 --arm b5_dr44_tiepair_s101 --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "dr44_tiepair_s101_score", "idea_id": "dr44-tie-pair", "plan_row": "dr.44", "priority": "0_NOW", "order": 3.4954, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["dr44_tiepair_s101_bench"], "out": "data/kit/v3/q7/dr44_tiepair_s101_score", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_screen_score.py --row dr.44 --base b5_dr25_swap_s101 --arm b5_dr44_tiepair_s101 --target 'crps all, shear tail and roughness shown' --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "dr44_tiepair_s101_score_lw3", "idea_id": "dr44-tie-pair", "plan_row": "dr.44", "priority": "0_NOW", "order": 3.4955, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["dr44_tiepair_s101_score"], "out": "data/kit/v3/q7/dr44_tiepair_s101_score_lw3", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_screen_score.py --row dr.44 --base b5_mr33_siteT10_lw3 --arm b5_dr44_tiepair_s101 --target 'crps all, shear tail and roughness shown' --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "dr44_tiepair_s101_score_b2", "idea_id": "dr44-tie-pair", "plan_row": "dr.44", "priority": "0_NOW", "order": 3.4956, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["dr44_tiepair_s101_score_lw3"], "out": "data/kit/v3/q7/dr44_tiepair_s101_score_b2", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_screen_score.py --row dr.44 --base b5_mr33_siteT10_lw3_b2 --arm b5_dr44_tiepair_s101 --target 'crps all, shear tail and roughness shown' --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
```
`dr44_tiepair_s101_train` has no dependency on `dr25_swap_s202`, because that row may carry another name when you add these: hold the block back, or add the dependency yourself.

## 3. What could make it wrong
- Weak ratio at most 1.10 is the hardest line. The net uses one noise size per member for many layers, which itself makes wind steps large in weak layers; neither switch changes that. If only this line fails, dr.43 (`local noise`) is the better lever.
- The -24 % rests on the assumed .81 closure and on one swap seed.
- The pair score's signal is about .5 % of its own size, so training noise can hide it.
- Not tested: training at real size, GPU, run time, ONNX export (the net's structure does not change).
- No layer in the balloon column of the first table was filled in for 1-3 and 6-12 km; blanks mean I did not carry the number over, not that it is 0.

## 4. Next experiment, with a pass rule written first
Run the 7 rows, seed 101 only, raw, 2019-21, against `b5_dr25_swap_s101` (same seed). All lines must hold:
1. low Ri 3-6 km at least 15 % below that base (30.4 to 25.8 or less), paired range below 0;
2. weak ratio 3-6 km at most 1.10;
3. T step sd and shear rms at 1-12 km within 2 % of the base; column mean T within .05 K;
4. peak shear 3-12 km CRPS and every Rule S cell: none more than 1 % worse with a clear range.

Any miss closes it, without a second seed. If all hold: one part alone (other key 0) to trace the gain, then seed 202. If seed 202 closes the swap first, take the three `depart_swap`/`depart_pick_count` lines out of the config and judge against `b5_mr33_siteT10_lw3` with the older line (28.8 or less).
