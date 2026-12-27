# Answer to task_010

answered 2026-12-25 01:35; check it before use

# Answer to task_010

## 1. Answer
**1.** Your attack (a) is right: over 95 % of what the index term gains in the net is shrinkage, and the band-mean form does not cure it. Do not run either. I send another form, `ss_link_weight` (the within-case link of shear and N2); it re-pairs and does not shrink shear, but I expect it to miss the -15 % line alone.
**2.** mr.35, mr.39 and mr.40 stay cancelled.
**3.** Largest other gaps: night 10 m wind and 10 m T do not go with the 1 km wind as in balloons; the nets tie the low jet to the inversion where balloons do not; the shear and N2 gap goes on at 12-16 km.

## 2. Evidence

### 2.1a Does the index term push shear down?
Two measures; they disagree, and the second one decides.

- *Gradient on b5 draws* (mr16_s100, 2019-21, 1304 full cases): the common-scaling share of the gradient (net over absolute, log S2) is .32 / .26 / .46 at 1-3 / 3-6 / 6-12 km. Under half. But it only sees one common factor, not a thinner tail.
- *Trial step through the real net* (mr16_s100 net 0, in memory, nothing saved, held-out training rows up to 2018, same noise). I split the change in low Ri by exchanging ranks: "marginals" = the distributions of S2 and N2 moved, "pairing" = who goes with whom moved.

| form | low Ri % (1-3 / 3-6 / 6-12 km) | by marginals | by pairing | S2 % | N2 variance % | CRPS % |
|---|---|---|---|---|---|---|
| index, plain | -54 / -34 / -48 | -54 / -34 / -47 | -.6 / -.6 / -.6 | -10 / -12 / -10 | -15 / -14 / -17 | +1.75 |
| index, S2 and N2 over own band mean | -52 / -31 / -47 | (rest) | -.6 / -.9 / -.9 | -3 / -6 / -5 | -18 / -14 / -19 | +1.57 |
| link of shear and N2 | -4.5 / -8.9 / -3.3 | (rest) | -2.9 / -4.3 / -1.6 | +1.6 / +1.6 / +.9 | not the driver | +.48 |

The index forms would look like a PASS on low Ri and be a HIDES. The toy check had missed it: it charged a cheat only for one common factor.

*Same step on arm B* (`dr40_ownTraw_nw_s100` net 0, link term, its own data; low Ri per 1000: members 59 / 25 / 43, clean target 34 / 11 / 14):

| step size | low Ri % | by pairing | by marginals | S2 % | link loss (start .0157) | CRPS % |
|---|---|---|---|---|---|---|
| .1 | -.7 / -3.3 / -2.4 | -1.2 / -1.6 / -1.5 | +.6 / -1.9 / -1.2 | +.6 / +.7 / +.3 | .0111 | 0.00 |
| .3 | -.4 / -8.4 / -6.9 | -2.9 / -4.4 / -4.3 | +2.4 / -4.3 / -1.6 | +2.2 / +2.6 / +1.1 | .0046 | +.15 |
| .6 | +1.9 / -15.0 / -6.0 | -5.3 / -8.1 / -9.4 | +7.2 / -5.0 / +3.2 | +5.9 / +6.8 / +2.8 | .0014 | +.81 |
| 1.0 | +7.1 / -18.8 / +5.5 | -9.6 / -13.7 / -12.6 | +18.3 / -1.4 / +18.8 | +13 / +15 / +6 | .0060 | +2.47 |

Read this against the term as well as for it. At step .6 about 70 % of the link gap is closed (root of the loss), yet pairing gives only -5 / -8 / -9 %. **The mean correlation is a weak handle on the rare pairs.** The side effect is more shear, not less, and it costs low Ri at 1-3 km. The step size is arbitrary: this is a direction, not a forecast of a full fine-tune.

*Ceiling on b5* (exchange ranks with balloons, station ranges, change in low Ri %):

| net (low Ri per 1000; balloons 21 / 8 / 9) | balloon pairing | balloon marginals |
|---|---|---|
| mr16_s100 (66 / 31 / 58) | -16 [-32, 3] / -35 [-50, -18] / -23 [-32, -13] | -36 [-39, -33] / -28 [-32, -24] / -47 [-50, -44] |
| arm B (45 / 23 / 42) | -23 [-42, -1] / -38 [-54, -18] / -31 [-40, -20] | -10 / -5 [-9, -2] / -28 |
| siteT10_lw3 (57 / 33 / 59) | -16 / -34 [-48, -18] / -24 | -21 / -28 / -45 |
| arm C (65 / 29 / 55) | -18 / -40 [-56, -22] / -26 | -33 / -22 / -44 |

So perfect pairing is worth about -35 to -40 % at 3-6 km. In mr16 at 6-12 km the N2 spread is the larger part (N2 alone -38 %, S2 alone -7 %): members have N2 < 0 in 35 / 15 / 33 of 1000 layers, balloons in 6 / 4 / 3.

*Where the low Ri comes from.* On training batches, low Ri per 1000 is 23 / 4 / 6 in the clean target, **87 / 34 / 56 after the random departure is added**, 84 / 39 / 62 in the members. mr16 reproduces the target it is given. The term therefore belongs on arm B data (`depart_prob = 0.0`); with the departure on, the other terms teach the opposite.

*A line in the rule to correct:* "shear ratio .95-1.10 in every band" is already failed by mr16_s100 itself (1.16 at 1-3 km). Take that band relative to the reference.

### 2.1b Gradient noise at batch 4096, 4 members
Noise over signal, parameter gradient: index plain .27, index band-mean .41, link .29 (mr16_s100) and .31 (arm B, 6 batches). CRPS itself: 3.0 with the departure (mr16_s100), 5.2 on arm B. Noise is not the problem for any form.

### 2.1c Weight
**`ss_link_weight = 0.05`.** Measured on arm B net 0 and its data: rms over 6 batches of 4096 of the parameter-gradient norm, CRPS .0514 (target spliced above 11 km), link .0952, so 10 % = **.054**. On mr16_s100 the same ratio gave .046 with the departure and .079 on clean targets.
Two warnings. (i) CRPS gradients near the optimum are mostly noise; against the steady part of the CRPS gradient (about .010) this weight is about half, not a tenth. (ii) By the gradient at the outputs, 10 % would be .32. The CRPS here is my per-output standardised copy, not the full training loss of `score`. The cosine between the two gradients is .02: they do not fight.

### 2.1d The patch
The key is `ss_link_weight`, not `low_ri_weight`, because it does not act on low Ri directly. It reuses `cross_corr_loss` (s25_losses.py:118). Default 0; no random draw; `y_layer` handling unchanged; the target is the clean one, taken before departure and splice.
Checked, all in memory: `git apply --check` returns 0 against the working tree (`train.py` has no local change); all 4 tests pass on the patched source; the default gives the same weights as HEAD, bit for bit, on a 6-step CPU fit. Not checked: the full test suite, a GPU run, mixed precision, `torch.compile`, resume with the term on.
My lock lets me write only through `bridge.py`, so both files are code blocks here. Take the blocks out as they are.

```diff
--- a/tempest/generator/train.py
+++ b/tempest/generator/train.py
@@ -35,7 +35,7 @@
 import torch
 
 from tempest.generator.model import ANOM_COLS, Generator, afcrps, anom_basis, energy_score, fit_anom_table, make_generator, set_pair_mask
-from tempest.generator.s25_losses import energy_distance, energy_score_beta
+from tempest.generator.s25_losses import cross_corr_loss, energy_distance, energy_score_beta
 from tempest.generator.sample import standard_pressure
 from tempest.profiles.thermo import CP
 from tempest.profiles.to_heights import HEIGHTS, PROFILE
@@ -71,6 +71,7 @@
                 ri_weight=0.0,              # BR5, opt-in: fair CRPS of asinh(Ri) per layer (Ri = N^2 / (S^2 + 1e-6 s^-2), a smooth signed log-Ri) in layers whose top is <= ri_top; 0 = off
                 ri_top=3000.0,              # BR5: top height (m) of the layers that term covers
                 ri_wind_only=False,         # BR5c, opt-in: the Ri term's gradient reaches only u / v (T detached), so it shapes shear without shifting near-surface T (BR5 / BR5b ran +0.5..+0.7 K warm at 10 m)
+                ss_link_weight=0.0,         # dr.40, opt-in: cross_corr loss on (shear, N2) of the same layer, 1-12 km, against the clean balloon target; a within-case correlation, so shrinking either one earns nothing; 0 = off
                 ddm_p=0.0,                  # BR2, opt-in: share of training rows given a bridge state of the target, s ~ U(0, 1); the rest get s = 1 (state 0, as at inference); 0 = off
                 ignore_inputs=[],           # L3: input columns the network must not see (e.g. ["lat", "lon"]); they stay in the data for scoring
                 holdout_fold=None,          # N1 (New_Plan 10.4): 0..3 = validation rows are this fold's 4 held-out years (holdout_years) and the network after the last step is kept (fixed step count). None = as before
@@ -479,6 +480,15 @@
     return r.abs().mean()
 
 
+def shear_n2(p, heights=HEIGHTS, z=(1000.0, 12000.0)):
+    """dr.40: physical profiles p (..., var, height) -> (..., 2 K): shear (1e-2 /s) then N2 (1e-4 /s2) of the K layers whose middle lies in z."""
+    h = torch.as_tensor(heights, dtype=p.dtype, device=p.device)
+    dz, k = h.diff(), ((h[1:] + h[:-1]) / 2 >= z[0]) & ((h[1:] + h[:-1]) / 2 < z[1])
+    T, du, dv = p[..., PROFILE.index("T"), :], *(p[..., PROFILE.index(c), :].diff(dim=-1) / dz for c in ("u", "v"))
+    n2 = 9.80665 / (0.5 * (T[..., 1:] + T[..., :-1])) * (T.diff(dim=-1) / dz + 9.80665 / CP)
+    return torch.cat([1e2 * (du * du + dv * dv + 1e-6).sqrt()[..., k], 1e4 * n2[..., k]], -1)   # 1e-6: finite gradient at zero shear
+
+
 def layer_matrix(heights=HEIGHTS):
     """dr.23: (8, n_h) rows acting on one variable's standardised levels: means of 1-5, 5-10, 12.5-17 km and of the whole column, then
     (5-10) + (12.5-17), (5-10) - (12.5-17), (1-5) + (12.5-17), (1-5) - (12.5-17). Both a sum and a difference per pair: their two
@@ -773,7 +783,7 @@
 
 # mr.05: options that act on profile targets only; without a known profile layout (n_prof = 0) each of them would be skipped silently.
 PROFILE_ONLY = ("bwind_weight", "conv_c", "derived_weight", "inv_tail_weight", "jump_k", "layer_weight", "low_weight", "lowrank_k", "patch_es_weight",
-                "rh_censor", "rh_loss_weight", "ri_weight", "shear_tail_weight", "spd_tail_weight", "spec_pow_weight", "spec_weight", "step_strides",
+                "rh_censor", "rh_loss_weight", "ri_weight", "shear_tail_weight", "spd_tail_weight", "spec_pow_weight", "spec_weight", "ss_link_weight", "step_strides",
                 "step_weight", "superadiabatic_weight", "trop_z_weight", "wind_vec_weight", "vario_weight", "cross_tie_weight", "cross_vario_weight",
                 "cross_corr_weight", "cross_low_weight", "ssr_weight", "shear_vec_es_weight", "twes_weight", "sig_weight", "op_mask")
 
@@ -1239,6 +1249,11 @@
             return torch.asinh(n2 / ((du * du + dv * dv) / (dz_m * dz_m) + 1e-6))[..., ri_low]
         return afcrps(f(samples), f(t), cfg["crps_alpha"])
 
+    def ss_link_loss(samples, t):  # dr.40
+        s, y = (shear_n2(physical(x * ts_d + tm_d)[..., :n_prof].reshape(*x.shape[:-1], n_v, n_h)) for x in (samples, t))
+        k = torch.arange(s.shape[-1] // 2, device=s.device)
+        return cross_corr_loss(s, y, k, k + len(k))
+
     def shear_tail_loss(samples, t):  # threshold-weighted CRPS of |vector shear| (m/s per km): only the excess over the threshold counts
         def f(x):
             d = (x[..., :n_prof] * ts_d[:n_prof] + tm_d[:n_prof]).reshape(*x.shape[:-1], n_v, n_h)[..., 1:]
@@ -1310,6 +1325,9 @@
             loss = loss + cfg["inv_tail_weight"] * inv_tail_loss(samples, t)
         if cfg["ri_weight"] and n_prof:
             loss = loss + cfg["ri_weight"] * ri_loss(samples, t)
+        if cfg["ss_link_weight"] and n_prof:
+            tc = x_data.get("t_clean")
+            loss = loss + cfg["ss_link_weight"] * ss_link_loss(samples, t if tc is None else tc)
         if cfg["derived_weight"] and n_prof:
             loss = loss + cfg["derived_weight"] * derived_loss(samples, t)
         if cfg["trop_z_weight"] and n_prof:
@@ -1705,6 +1723,7 @@
             if cfg["cond_jitter_std"]:         # V3 s1.97e (no RNG draw at the default)
                 c = c + cfg["cond_jitter_std"] * torch.randn_like(c)
             t = Xt[idx].to(device).float()
+            x_data["t_clean"] = t if cfg["ss_link_weight"] else None   # dr.40: before the departure and the splice
             if Xm is not None:                       # mr.30: gaps are found in the data as reported, before a departure is added
                 fop = fill_operator(fill_flags((t[:, :n_prof] * ts_d[:n_prof] + tm_d[:n_prof]).view(len(t), len(PROFILE), n_h).cumsum(-1),
                                                cfg["ft_anchor_zmin"] if anchor is not None else None))
@@ -1818,7 +1837,7 @@
                 Y_ = torch.cat([phys_std(ta_), phys_std(tb_)], -1)
                 loss = loss + cfg["pair_weight"] * energy_score(S_, Y_) / math.sqrt(Y_.shape[-1])
                 M["tau_opt"].zero_grad(set_to_none=True)
-            x_data["y_layer"] = None                 # dr.23
+            x_data["y_layer"] = x_data["t_clean"] = None   # dr.23, dr.40
             x_data["sgn"] = None                     # dr.37: the tie term is off outside training batches
             x_data["y"] = None                       # GX22c: validation and other calls score against their own targets
             M["opt"].zero_grad(set_to_none=True)
```

New file `tests/test_v3_ss_link.py`:

```python
"""dr.40 ss_link_weight (train.py, opt-in): off = the same weights; shear and N2 as computed by hand; finite gradients; blind to scaling."""
import numpy as np
import torch

from tempest.generator import train as T
from tempest.generator.build_dataset import target_names
from tempest.generator.features import FEATURES
from tempest.generator.s25_losses import cross_corr_loss
from tempest.profiles.thermo import CP
from test_v3_resume import data

CFG = dict(width=16, depth=2, noise_dim=12, noise_t_dims=4, noise_t_nu=4.0, batch=128, steps=6, eval_every=3, val_years=2, lr=2e-3, val_rows=500, m=4)
H = [1000.0, 2000.0, 3000.0]


def fit(**extra):
    torch.manual_seed(0)
    c, base, year = data()
    return T.train(c, base, year, dict(CFG, **extra), out=None, device="cpu", log=lambda *_: None, members=1,
                   meta=dict(cond_names=list(FEATURES), target_names=target_names()))


def state(ck):
    return ck.get("members", [ck])[0]["state"]


def same(a, b):
    return all(torch.equal(state(a)[k], state(b)[k]) for k in state(a))


def prof(u, v, t):
    p = torch.zeros(len(T.PROFILE), 3, dtype=torch.float64)
    for name, x in (("u", u), ("v", v), ("T", t)):
        p[T.PROFILE.index(name)] = torch.tensor(x, dtype=torch.float64)
    return p


def test_off_is_bit_for_bit_and_on_changes():
    ref = fit()
    assert same(ref, fit(ss_link_weight=0.0))
    on = fit(ss_link_weight=0.1)
    assert not same(ref, on)
    assert all(torch.isfinite(x).all() for x in state(on).values() if x.is_floating_point())


def test_shear_and_n2_by_hand():
    f = T.shear_n2(prof([0, 3, 3], [0, 4, 4], [280, 270, 270]), H)          # shear 5 m/s per km, then 0; lapse 10 K/km, then 0
    n2 = [9.80665 / 275 * (-0.01 + 9.80665 / CP), 9.80665 / 270 * (9.80665 / CP)]
    np.testing.assert_allclose(f, [1e2 * np.sqrt(25e-6 + 1e-6), 1e2 * 1e-3, 1e4 * n2[0], 1e4 * n2[1]], rtol=1e-9)
    assert f[2] < 0                                                          # 10 K/km is unstable


def test_gradient_is_finite_at_zero_shear_and_unstable_layers():
    g = torch.Generator().manual_seed(0)
    p = prof([5, 5, 5], [0, 0, 0], [280, 268, 256]).expand(6, 4, -1, -1).clone()       # zero shear, 12 K/km
    y = p[:, 0] + torch.randn(p[:, 0].shape, generator=g, dtype=p.dtype)
    p[:, 1:] += torch.randn(p[:, 1:].shape, generator=g, dtype=p.dtype)               # member 0 keeps exactly zero shear
    p.requires_grad_()
    k = torch.arange(2)
    cross_corr_loss(T.shear_n2(p, H), T.shear_n2(y, H), k, k + 2).backward()
    assert torch.isfinite(p.grad).all() and p.grad.abs().sum() > 0


def test_scaling_earns_nothing_and_pairing_does():
    g = torch.Generator().manual_seed(0)
    a = torch.randn(4000, 4, 2, generator=g)
    y = torch.randn(4000, 1, generator=g).expand(-1, 2)
    loss = lambda s: float(cross_corr_loss(s, y, torch.tensor([0]), torch.tensor([1])))
    mu = a.mean(1, keepdim=True)
    np.testing.assert_allclose(loss(mu + (a - mu) * torch.tensor([0.6, 1.4])), loss(a), rtol=1e-3)
    assert loss(torch.stack([a[..., 0], a[..., 0] + a[..., 1]], -1)) < loss(a) - 0.1
```

If all members of all cases in a batch are identical the gradient is not finite (0 / 0 in `cross_corr_loss`, already so for `cross_corr_weight`). My first version of the gradient test did that; it cannot happen with a live noise input, so I changed the test, not the shared function.

### 2.2 The three pruned rows

| row | for | against | ceiling | verdict |
|---|---|---|---|---|
| mr.35 (v10tie, v03) | the tie term does close tie gaps (.23 to .15, .19 to .13, .26 to .18 at w .3) | dr.37 w .3 FAIL (T<q10 1-5 km +1.0 %, spd>q90 0-1 km +.4 %); w 1.0 saturates (.13 / .13 / .18) and costs spd>q90 +.7 %. Variogram v01, v03, v10 and wind-only FAIL (vario u, v -.6 to -1.2 %, T CRPS 1-12 km +.6 to +1.5 %). Of 12 variogram runs 7 fail, 3 pass | not computed | stay cancelled. v03 returns only if the 3-seed v10 pool, still queued, passes |
| mr.39 (lw25, lw15, lw40) | `gxs_loww_s100` (low_weight 2.5 with wind_vec .2): spd>q90 0-1 km -1.6 %, T<q10 12-18 km -1.2 %, BLH CRPS -.8 % | same run: 0-1 km CRPS u -.4, v -.4, T -.5 %, all ties; spd>q90 5-12 km +.8 % worse; inversion share .207 against .209 (truth .264); FAIL | about .4 to .5 % at 0-1 km for both terms together, equal to the seed noise (.23 to .45 %) | stay cancelled |
| mr.40 (wv20, wv10, wv40) | none of its own | same run; low bulk wind u -.5, v -.2 ties; vario u +.2 worse | as above | stay cancelled |

`gxs_loww_s100` is one seed, an older recipe, and mixes the two terms. If one arm ever returns, take lw25 alone; two seeds cannot see less than .41 %, so it needs three.

### 2.3 Other missing pairs
Rank correlation of residuals within station and season, b5, 2019-21, station ranges. Ranked by my judgement of flight effect.

| rank | pair | balloons | mr16_s100 minus balloons | siteT10_lw3 minus balloons | n |
|---|---|---|---|---|---|
| 1 | 10 m / 1 km wind ratio with 0-1 km stability, night | .19 [.10, .29] | -.21 [-.31, -.12] | -.18 [-.28, -.08] | 576 |
| | same, day | .00 | no gap | no gap | |
| 2 | low jet excess with inversion, night | -.08 [-.17, .01] | +.20 [.10, .30] | +.21 | |
| | same, all hours | -.03 | +.14 [.07, .21] | +.17 | |
| 3 | 1 km wind with 10 m T, night | .16 [.06, .25] | -.18 [-.28, -.07] | -.21 [-.32, -.09] | |
| | same, day | .08 | -.12 [-.20, -.04] | -.16 [-.24, -.08] | |
| 4 | shear with N2, 12-16 km | .21 [.14, .26] | -.16 [-.22, -.11] | -.18 [-.24, -.11] | 1095 |
| 5 | jet speed 9-12 km with tropopause T step | .01 | no gap | no gap | |
| 6 | speed with T, 9-12 km (density at max q) | .00 | -.04 [-.09, .01] | no gap | |

- 1 and 3 set wind at the pad when wind aloft is known; 2 is a false link the nets invented; 4 is the dr.40 gap one band higher, outside the 1-12 km range of the patch.
- 5 and 6 are good news: nothing to repair at max q.
- RH with lapse: not testable, the bench keeps u, v and T only.

## 3. What could make it wrong
- Trial steps use net 0 of 4 and one Adam-like metric. A real fine-tune has every other loss pulling back; the shares may differ.
- The link may be closed through ordinary cases while the rare pairs stay as they are. The arm B table already points that way.
- The term raises S2. Arm B has shear v too weak, so there is room, but at 1-3 km more shear means more low Ri.
- The clean target has ERA5 T in part of its rows; I did not split the link by T source.
- 2.3: hour of day is only split into day and night; 30 members; the two nets are a fine-tune and a base net. Several pairs were tried, with no correction for that. Forecast skill of the pairs was not looked at.

## 4. Next experiment
**One arm:** the config of arm B (`dr40_ownTraw_nw_s100`) with `ss_link_weight = 0.05`, seed 100, read against arm B (weight 0, same seed).
**Pass rule, all five (2019-21):**
1. low Ri at 3-6 km down at least 15 % against arm B, station range below 0; 1-3 and 6-12 km not worse;
2. shear ratio .95-1.10 in every band; at 1-3 km not further from 1 than arm B if arm B is outside;
3. no cell over 1 % worse with its range clear of 0;
4. swapped shear raises the net's low Ri at 3-6 km by at least 15 %;
5. at least half of the 3-6 km fall comes from pairing by rank exchange (guards against the shrinkage above).

Then seed 200, same rule.
**Forecast:** low Ri at 3-6 km -5 to -15 %, about one chance in four to pass line 1. Line 4 is the likelier pass.
**Stop rule:** if line 4 passes and line 1 fails, the correlation form is closed. Do not raise the weight; the rest is N2 spread, not pairing.
**Priority:** below arms D and E. It costs one fine-tune, and its odds are modest.
