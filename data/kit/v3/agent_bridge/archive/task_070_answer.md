# Answer to task_070

answered 2026-12-26 11:01; check it before use

## 1. Answer
The patch is ready: `git apply --check` accepts it against HEAD 5402e68a, and with both flags off it trains bit for bit as HEAD. It is two hunk sets, 070 (both ideas) and then 068 (donor swap).
I expect the fifth dr43 line (low Ri 6-12 km at most +2 per 1,000) to hold: dr.41's rise came from its temperature, which dr43's noise does not touch.
Two extra findings: the crash of `q7_lso_ftI_s100_score` is a race between two score jobs (fix below), and the number it hid puts the leave-stations-out result under "mostly recall" in the rule of 0xb8.

## 2. Evidence
**What I ran** (CPU, 4 threads, copy in scratch; "both" = HEAD + 070 + 068)

| check | result |
|---|---|
| flags off, `mr44_swap_aw10`, 7,491 real rows 1991-2018, 20 steps | same weights hash (6d39e43bccac2295) and same history hash (bf36c9c251c952cd) on HEAD and on both |
| flags off, tiny run of `tests/test_flags_off.py` | HEAD and both agree in every number and hash, at 4 threads and at 1 |
| `noise_local` on, its 70 numbers at 0 | output equal to the off net; all other start weights and later draws equal |
| below 1 km | no level at or below 1 km moves; only the 70 wind-step columns change |
| `airport_hour_mean`, members equal to the truth | term = 0; right climate but other days: under .002 |
| 20-step train `dr43_locnoise_s101` | finite, logs "70 free noise numbers" |
| 20-step train `mr44_swap_hm` | finite; the term is printed at each validation (.63, then .72 m/s rms per 3-hour bin, 167 rows) and is not in val |
| 20-step train `dr25_swap_s101` | finite, 15 sweeps, 5 classes |
| export of the 20-step dr43 net | ONNX and INT8 gates pass; about +.02 MB per net; 4.9 against 4.5 ms per 100 members |
| new tests | `test_dr43_mr44.py` 4 passed; with `test_depart_bank.py` 28 passed |

**Wider tests on the final code:** 15 test files, 183 passed, 27 failed, 10 skipped. None of the 27 points at the patch:
- 16 in `test_flags_off.py` and 1 in `test_s25.py` compare with stored numbers that depend on the thread count (next paragraph).
- 10 in `test_v3_corridor.py`, `test_s25.py` and `test_global_stages.py` need packages or the served bundle that my scratch copy does not hold.
- The failures in those last three files are the same tests on unpatched HEAD. Run them once in the real tree.

**`tests/test_flags_off.py` fails 16 of 20 in my runs, and the patch is not the reason.** Its stored numbers depend on the thread count: unpatched HEAD misses them as well at 4 threads and at 1 (differences around 1e-6). I may not use more than 4 threads, so run this test once in your own setting after applying.

**A fault I found in my first version.** It added the noise with `index_add`; the exported graph then ran only at the batch size it was traced with. It now uses pad and index, and a test exports with 2 rows and runs 7.

**Files that read the eps width.** Only `model.py` and `train.py` change; the others take `noise_dim` from the model or the bundle, which now includes the 70.
- `tempest/generator/sample.py:138, :177`; `tempest/export_onnx.py:44, :64, :169, :249, :253`
- `tempest/output/global_atmosphere.py:223, :301, :404, :427`; `tempest/output/keyed_memory.py:102-104`
- `tempest_arknet/certify.py`; `tempest_arknet/corridor.py:149`
- `scripts/global/`: `h9a_lag_pairs.py`, `v3_20_corridor.py:109-112`, `v3_21b_dim_tau.py:96`, `v3_24_export_determinism.py:82`, `v3_mr15_latency.py:80`, `v3_screen_score.py:185-188`
- `rebuild_bench.py` and `v3_mr18_lowlevel_judge.py` go through `Sampler`. `tempest/export_tool.py:46` refuses nets with extra model arguments, as before.
- I read these; I ran only `Sampler`, the ONNX export and training.

**Fifth line, low Ri 6-12 km** (b5 2019-21, layers with Ri < .25 per 1,000; balloons 8.5, reference 59.1)

| ensemble | change against the reference |
|---|---|
| dr.41 | +5.7 [4.1, 7.3] |
| reference wind with dr.41 temperature | +5.0 [3.6, 6.6] |
| dr.41 wind with reference temperature | -.9 [-1.5, -.3] |
| 25 / 50 / 75 % of the wind-step variance above 1 km moved to free numbers, total unchanged | -1.5 / -2.9 / -3.9, all clear |
| second seed of the reference | +.1 [-.7, .9] |

My forecast for dr43 is -3 to +1. The level itself stays about 7 times the balloons'; dr43 does not repair that (task_071).

**The crash (digest, 10:43).** `q7_lso_ftI_s100_score` and `q7_lso_ftI_s100_vs_base_score` share one arm and one dependency, so they ran side by side. Both found no card, and the second to write hit `FileExistsError` (`v3_shadow_card.py:228`, called at `v3_screen_score.py:282`). The net and its bench are fine. The dr43 rows and the dr25_swap rows had the same pattern, so in both sets `score_b2` must wait for `score` (done below for dr43; for dr25_swap set `"depends_on": ["dr25_swap_s101_score"]` in task_068's last row). Seed-3 score and pool jobs of one arm can collide too, hence the small fix in block C.

**The hidden number: leave-stations-out, rule of 0xb8.** Computed with the scorer's own functions, printed only, 494 cases at 15 left-out stations, raw, 2019-21, mean CRPS change of u, v, T at 0-1 km:

| comparison | change |
|---|---|
| P: left-out net against arm I | +2.04 % [+.66, +3.85] |
| G: left-out net against the base | -.45 % [-1.53, +.65] (equal to the digest line) |
| arm I against the base, same stations | -2.44 % [-4.32, -.73] |

P is above +1.1 % with a range above 0, so the registered verdict is **mostly recall**: about four fifths of arm I's low-level gain at these stations goes away when it has not trained on them. Cover .864 against .872 stays inside the .02 line. One seed and 15 stations, so the size is loose, but the rule asks for no second seed. Consequence: state arm I's 0-1 km gain as "at stations it was trained on"; away from them no gain is shown yet. The task_069 parking of gap fill stands.

## Block A: apply first (dr43 and hour-mean, with configs and tests)
```diff
--- /dev/null
+++ b/configs/rebuild/dr43_locnoise_s101.toml
@@ -0,0 +1,7 @@
+# V3 dr.43 state-sized-layer-noise: mr33_siteT10_lw3 with one free, input-sized noise number per wind layer above 1 km; seed 101.
+# Train with --min-year 1991 --max-year 2018; scored raw on 2019-21 (rule S).
+base = "configs/rebuild/i5e_base.toml"
+depart_bank = "data/train/depart_bank_le2018_siteT10.npz"
+layer_weight = 0.3
+noise_local = true
+seed = 101
--- /dev/null
+++ b/configs/rebuild/mr44_swap_hm.toml
@@ -0,0 +1,9 @@
+# V3 mr.44 mr44_swap_hm (idea airport-hour-mean): mr44_swap_aw10 with the hour-of-day mean term on the 10 m wind of the airport rows
+# Train with --min-year 1991 --max-year 2018; scored raw on 2019-21 (rule S) and with the mr.18 low-level judge.
+base = "configs/rebuild/i5e_base.toml"
+depart_bank = "data/train/depart_bank_le2018_siteT10.npz"
+layer_weight = 0.3
+depart_skip_array = "depart_skip"
+ground_swap_array = "ground_swap"
+airport_low_boost = 9.0
+airport_hour_mean = 1.0
--- a/tempest/generator/model.py
+++ b/tempest/generator/model.py
@@ -83,7 +83,7 @@
                  ctx_sep: bool = False, noise_t: dict | None = None, jump: dict | None = None, conv: dict | None = None,
                  nest: dict | None = None, anom: dict | None = None, lowrank: dict | None = None, obs_head: dict | None = None, ddm: dict | None = None,
                  regime: dict | None = None, chart: dict | None = None, film_sa07: dict | None = None,
-                 ri_shear: dict | None = None, loc_head: dict | None = None, obs_tok: dict | None = None):
+                 ri_shear: dict | None = None, loc_head: dict | None = None, obs_tok: dict | None = None, noise_local: dict | None = None):
         """Loop-3 options, all off by default (= the adopted network, same parameters and outputs):
         geo = dict(cols=[lat, lon positions], mu=[..], sd=[..], L=10, siren=0): spherical harmonics of the real
           lat/lon (un-normalised with mu/sd) replace the two raw columns; siren > 0 passes them through a 2-layer
@@ -124,7 +124,9 @@
           out += p * regime_out(state), so members can split into two profile shapes (surface inversion vs mixed layer) instead of
           averaging them; gate and regime_out start at zero (p = 0.5, no effect), so the network starts as without it.
         chart = dict(cols, tm, ts, elev, ashl, nshear) (PC2, ashl.ThermoChart): the last step reads the T outputs as an ASH-L chart, corrects it
-          and closes it between the anchors, and / or scales the wind steps with the layer stability; starts as without it."""
+          and closes it between the anchors, and / or scales the wind steps with the layer stability; starts as without it.
+        noise_local = dict(cols=[output columns]) (V3 dr.43): one more N(0, 1) number per listed output, out[j] += g_j * softplus(net(inputs))[j]. The size
+          sees the inputs only, never the member's own noise. noise_dim grows by len(cols); the trunk still reads the first ones only."""
         super().__init__()
         self.linear_cols = list(linear_cols or [])
         self.geo = dict(geo) if geo else None
@@ -270,6 +272,16 @@
             self.slope = nn.Sequential(nn.Linear(n_cond if interactions else n_slope, 128), nn.SiLU(), nn.Linear(128, n_out * (len(self.linear_cols) + len(self.product_pairs))))
             nn.init.zeros_(self.slope[-1].weight)  # start with no effect; training adds what the data supports
             nn.init.zeros_(self.slope[-1].bias)
+        self.noise_local = dict(noise_local) if noise_local else None
+        if self.noise_local:
+            cols = [int(i) for i in self.noise_local["cols"]]
+            assert cols and len(set(cols)) == len(cols) and 0 <= min(cols) and max(cols) < n_out
+            with torch.random.fork_rng(devices=[]):      # every other weight and later draw stays as without it
+                self.nl_net = nn.Sequential(nn.Linear(n_cond, 64), nn.SiLU(), nn.Linear(64, len(cols)))
+            nn.init.zeros_(self.nl_net[-1].weight)
+            nn.init.constant_(self.nl_net[-1].bias, math.log(math.expm1(0.1)))   # size .1 at the start: at 0 the fair CRPS has no slope in the size
+            self.nl_ix = [cols.index(j) if j in cols else len(cols) for j in range(n_out)]   # per output its number, else the zero column put after them
+            self.noise_dim = noise_dim + len(cols)       # what callers must draw
 
     def _terrain(self, th_in):
         """Terrain head offset (B, n_out), normalised. Default: exp(-h/H) on each output (height differences decay, so the
@@ -312,6 +324,9 @@
             eps = torch.randn(*c.shape[:2], self.noise_dim, device=cond.device, dtype=cond.dtype)
         else:
             eps = eps.to(device=cond.device, dtype=cond.dtype).view(*c.shape[:2], self.noise_dim)
+        if self.noise_local:
+            n_nl = len(self.noise_local["cols"])
+            eps, e_nl = eps[..., :-n_nl], eps[..., -n_nl:]
         if self.noise_t:
             d, nu = int(self.noise_t["dims"]), float(self.noise_t["nu"])
             if chi is None:
@@ -345,6 +360,9 @@
         if self.noise_t and self.noise_t.get("head"):
             K = int(self.noise_t["head"])
             out = out + torch.einsum("bmk,bmkd->bmd", eps[..., :K], self.tail(hn).view(*hn.shape[:-1], K, -1))
+        if self.noise_local:   # dr.43
+            add = e_nl * nn.functional.softplus(self.nl_net(full)).unsqueeze(1)
+            out = out + nn.functional.pad(add, (0, 1))[..., self.nl_ix].to(out.dtype)      # not index_add: its ONNX graph keeps the batch size of the trace
         if self.regime:   # BR16: per-member switch between two profile shapes
             out = out + torch.sigmoid(float(self.regime.get("tau", 4.0)) * self.regime_gate(hn)) * self.regime_out(hn)
         if self.jump:
--- a/tempest/generator/train.py
+++ b/tempest/generator/train.py
@@ -95,6 +95,7 @@
                 terrain_head_only=False,    # I5o, opt-in: the terrain head's inputs are hidden from the trunk (seen as 0), so they shape only low levels
                 noise_t_dims=0, noise_t_nu=4.0,   # Gemini idea 1: this many noise numbers are Student-t (model noise_t)
                 noise_t_head=0, noise_t_clip=8.0,                   # Gemini idea 1b: the first K t numbers also scale a zero-init output head (past the layer norms)
+                noise_local=False,          # V3 dr.43, opt-in: one free noise number per u and v step of the layers with a base at or above 1 km, sized by the inputs only (model noise_local); False = off (as before)
                 jump_k=0, jump_top=3000.0,
                 conv_c=0, conv_layers=3, conv_k=5, conv_attn=0,   # BR4: conv_attn heads > 0 = attention over the height tokens instead of convolutions
                 lowrank_k=0, lowrank_l=12, lowrank_inv_ts=False,  # REBUILD T3: K extra noise numbers each scaling a smooth (L cosine modes) vertical pattern; 0 = off
@@ -161,6 +162,7 @@
                 ground_swap_array=None,     # V3 mr.44, opt-in: name of an int8 dataset array: heights whose ERA5 value must not teach the row's score (0 none, 1 u, v at 10 m, 2 u, v, T, RH from 100 m up);
                                             # there every member takes the target's value in level space, see ground_swap_apply; None = off (as before)
                 airport_low_boost=0.0,      # V3 mr.44, opt-in: extra weight of the CRPS of u, v at 10 m on the airport rows only (ground_swap_array kind 2); 9 = x10 there; 0 = off (as before)
+                airport_hour_mean=0.0,      # V3 mr.44, opt-in: weight of the squared error of the mean 10 m speed per 3-hour solar bin, airport rows only (hour_mean_term); training loss only, never in val; 0 = off (as before)
                 row_weight_file=None,       # V3 s1.97d, opt-in: .npy of one draw weight per data-file row (OHEM); multiplies the balance / lat-band draw probability; None = off (as before)
                 cond_jitter_std=0.0,        # V3 s1.97e, opt-in: Gaussian noise of this sd (standardised units) added to every training batch's conditioning inputs (not validation); 0 = off (as before)
                 snapshot_steps=[],          # T15: also save the networks at these eval steps as <out stem>_step<N>.pt (for balloon-scored selection); [] = off
@@ -909,7 +911,7 @@
 
 
 # mr.05: options that act on profile targets only; without a known profile layout (n_prof = 0) each of them would be skipped silently.
-PROFILE_ONLY = ("airport_low_boost", "bwind_weight", "conv_c", "derived_weight", "inv_tail_weight", "jump_k", "layer_cross_weight", "layer_weight", "low_weight", "lowrank_k", "patch_es_weight",
+PROFILE_ONLY = ("airport_hour_mean", "airport_low_boost", "bwind_weight", "conv_c", "derived_weight", "inv_tail_weight", "jump_k", "layer_cross_weight", "layer_weight", "low_weight", "lowrank_k", "noise_local", "patch_es_weight",
                 "rh_censor", "rh_loss_weight", "ri_weight", "shear_tail_weight", "spd_tail_weight", "spec_pow_weight", "spec_weight", "ss_link_weight", "step_strides",
                 "step_weight", "superadiabatic_weight", "trop_z_weight", "wind_vec_weight", "vario_weight", "cross_tie_weight", "cross_vario_weight",
                 "cross_corr_weight", "cross_low_weight", "ssr_weight", "shear_vec_es_weight", "twes_weight", "sig_weight", "op_mask",
@@ -917,6 +919,22 @@
                 "b101_weight", "film_sa07", "ri_shear", "at_sm_crps_gw", "loc_head_l", "obs_tokens", "dequant_igra")
 
 
+def solar_bin3(hour_sin, hour_cos):
+    """mr.44: raw hour_sin, hour_cos -> 3-hour solar bin 0..7"""
+    return np.floor(np.mod(np.arctan2(hour_sin, hour_cos), 2 * np.pi) * 4 / np.pi).astype(np.int64) % 8
+
+
+def hour_mean_term(uv, uv_t, hbin):
+    """mr.44 airport_hour_mean: members uv (B, m, 2) and truth uv_t (B, 2), m/s at 10 m; hbin (B,) 0..7, -1 = row not used -> squared error of the
+    mean speed per bin, in units of 3 m/s, averaged over the rows. Products of two different rows only, so day-to-day scatter does not enter it.
+    Speeds below 1.5 m/s count as 1.5 (airports report calm there)."""
+    k = hbin >= 0
+    spd = lambda x: (x.square().sum(-1) + 1e-6).sqrt().clamp_min(1.5)
+    d = (spd(uv[k]).mean(1) - spd(uv_t[k])) / 3.0
+    n, a, b = (d.new_zeros(8).index_add(0, hbin[k], x) for x in (torch.ones_like(d), d, d * d))
+    return ((a * a - b) / (n - 1).clamp_min(1)).sum() / n.sum().clamp_min(1)
+
+
 def dequantise_levels(t, half, ts, n_prof, n_h, rows=None):
     """B3-01: uniform noise in (-half, half) on every u, v and T level (K, m/s) of normalised height-step targets; RH and the surface columns stay.
     rows (B,) bool: the sonde rows, None = all."""
@@ -1194,6 +1212,11 @@
 
     if cfg["noise_t_dims"]:
         model_kw["noise_t"] = dict(dims=int(cfg["noise_t_dims"]), nu=float(cfg["noise_t_nu"]), clip=float(cfg["noise_t_clip"]), **({"head": int(cfg["noise_t_head"])} if cfg["noise_t_head"] else {}))
+    if cfg["noise_local"]:                            # dr.43
+        if cfg["arch"] != "mlp":
+            raise ValueError("noise_local is built for arch mlp only")
+        model_kw["noise_local"] = dict(cols=[PROFILE.index(v_) * len(HEIGHTS) + i for v_ in ("u", "v") for i in range(1, len(HEIGHTS)) if HEIGHTS[i - 1] >= 1000])
+        log(f"noise_local: {len(model_kw['noise_local']['cols'])} free noise numbers on the u, v steps from 1 km up")
     if cfg["jump_k"] and n_prof:
         model_kw["jump"] = dict(K=int(cfg["jump_k"]), top=float(cfg["jump_top"]), height=[float(x) for x in HEIGHTS], n_var=len(PROFILE),
                                 inv_ts=(1.0 / np.asarray(norm["ts"][:N_PROF], float)).tolist())   # model adds raw-unit jumps in normalised-target space
@@ -1757,6 +1780,12 @@
     Xg = vg = None
     if cfg["airport_low_boost"] and ground_swap is None:
         raise ValueError("airport_low_boost needs ground_swap_array (it weights the rows of kind 2)")
+    Xhb = vhb = None
+    if cfg["airport_hour_mean"]:                      # V3 mr.44: 3-hour solar bin of the airport rows, -1 on every other row
+        if ground_swap is None or not {"hour_sin", "hour_cos"} <= set(names):
+            raise ValueError("airport_hour_mean needs ground_swap_array (it acts on the rows of kind 2) and the inputs hour_sin, hour_cos")
+        Xhb, vhb = (torch.from_numpy(np.where(np.asarray(ground_swap)[i_] == 2, solar_bin3(*(np.asarray(cond[i_, names.index(k_)]) for k_ in ("hour_sin", "hour_cos"))), -1)).to(d_)
+                    for i_, d_ in ((tr_idx, store_dev), (va_idx, device)))
     if ground_swap is not None:                       # V3 mr.44
         gs_ = np.asarray(ground_swap)
         if len(gs_) != len(target) or not np.isin(gs_, (0, 1, 2)).all():
@@ -2203,6 +2232,8 @@
                     mx = None if Xg is None else ground_swap_mixed(Xg[idx].to(device))
                     ap = Xg[idx].to(device) == 2 if cfg["airport_low_boost"] else None
                     loss = score(sw(s.float()), t, top_b, None if Xa is None else Xa[idx].to(device), mx, ap)
+                    if Xhb is not None:          # mr.44
+                        loss = loss + cfg["airport_hour_mean"] * hour_mean_term(*(x[..., ap_cols] * ts_d[ap_cols] + tm_d[ap_cols] for x in (s.float(), t)), Xhb[idx].to(device))
                     if M["aux"] is not None:     # GX17: the same score on each intermediate block's own head
                         loss = loss + cfg["deep_sup_weight"] * sum(score(sw(hd_(M["aux_h"][i_].float())), t, top_b, None if Xa is None else Xa[idx].to(device), mx, ap) for i_, hd_ in enumerate(M["aux"])) / len(M["aux"])
                 if anchor is not None and cfg["ft_anchor_pair"]:   # dr.24
@@ -2273,10 +2304,16 @@
                                   * len(vc[i:i + vb])
                                   for i in range(0, len(vc), vb)) / len(vc))
                     d = diagnose(model, vc[:vb // 2 if vb < 8192 else 4096], vt[:vb // 2 if vb < 8192 else 4096])
+                    hm = None
+                    if vhb is not None:          # mr.44: printed only, after v and d, so both keep their draws
+                        r_ = (vhb >= 0).nonzero()[:vb, 0]
+                        hm = float(hour_mean_term(*(x[..., ap_cols] * ts_d[ap_cols] + tm_d[ap_cols] for x in (model(vc[r_], cfg["m"]).float(), vt[r_])), vhb[r_]))
                 tag = f"member {k + 1}  " if members > 1 else ""
                 log(f"{tag}step {step:6d}  train {loss.item():.4f}  val {v:.4f}  lr {M['sched'].get_last_lr()[0]:.2e}  "
                     f"grad {gnorm.item():.3f}  {time.time() - t0:.0f}s")
                 log(f"    val by var (standardised; ss = spread/skill, 1 ideal): {d}")
+                if hm is not None:
+                    log(f"    airport_hour_mean on {len(r_)} val rows (not in val): {hm:.5f} = {3 * max(hm, 0) ** .5:.2f} m/s rms per 3-hour bin")
                 if getattr(model, "chart", None) is not None and model.chart.lam_sd is not None:
                     log(f"    chart: closure shift sd {float(model.chart.lam_sd):.3f} (target < 0.2)")
                 if M["logsig"] is not None:
--- /dev/null
+++ b/tests/test_dr43_mr44.py
@@ -0,0 +1,112 @@
+"""V3 dr.43 noise_local (free, input-sized noise on the wind steps above 1 km) and mr.44 airport_hour_mean (mean 10 m speed per 3-hour bin)"""
+import numpy as np
+import pytest
+import torch
+
+from tempest.export_onnx import Wrapped, export
+from tempest.generator.model import Generator
+from tempest.generator.sample import Sampler
+from tempest.generator.train import DEFAULTS, hour_mean_term, solar_bin3, train
+from tempest.profiles.to_heights import HEIGHTS
+
+NH, NT = len(HEIGHTS), 4 * len(HEIGHTS) + 3
+COLS = [v * NH + i for v in (0, 1) for i in range(1, NH) if HEIGHTS[i - 1] >= 1000]
+KW = dict(noise_dim=6, width=32, depth=2, linear_cols=[3], noise_t=dict(dims=3, nu=4.0, head=2))
+
+
+def pair():
+    torch.manual_seed(0)
+    a = Generator(9, NT, **KW)
+    ra = torch.rand(3)
+    torch.manual_seed(0)
+    b = Generator(9, NT, **KW, noise_local=dict(cols=COLS))
+    assert torch.equal(ra, torch.rand(3))                                        # the draws after the init are the same too
+    torch.nn.init.normal_(b.nl_net[-1].weight, std=.3)
+    return a, b
+
+
+def test_model():
+    assert len(COLS) == 70
+    a, b = pair()
+    sa, sb = a.state_dict(), b.state_dict()
+    assert set(sb) - set(sa) == {f"nl_net.{i}.{k}" for i in (0, 2) for k in ("weight", "bias")} and all(torch.equal(sa[k], sb[k]) for k in sa)
+    assert b.noise_dim == 6 + 70
+    c, e, g, chi = torch.randn(50, 9), torch.randn(50 * 8, 6), torch.randn(50 * 8, 70), torch.rand(50 * 8, 3) * 4 + .5
+    ref = a(c, 8, eps=e, chi=chi)
+    assert torch.equal(ref, b(c, 8, eps=torch.cat([e, 0 * g], 1), chi=chi))      # its numbers at 0 = the net without it
+    d = b(c, 8, eps=torch.cat([e, g], 1), chi=chi) - ref
+    rest = [i for i in range(NT) if i not in COLS]
+    assert (d[..., rest] == 0).all() and (d[..., COLS] != 0).any()
+    lev = d[..., :4 * NH].reshape(50, 8, 4, NH).cumsum(-1)
+    assert (lev[..., np.asarray(HEIGHTS) <= 1000] == 0).all()                    # no level at or below 1 km moves
+    size = d[..., COLS] / g.view(50, 8, 70)
+    assert (size.std(1) < 1e-3).all() and size.mean(1).std() > .01               # one size per state, whatever the member's own noise
+    assert b(c, 2).shape == (50, 2, NT)
+    with pytest.raises(RuntimeError):
+        b(c, 8, eps=e, chi=chi)                                                  # a caller that still draws the old width stops
+
+
+def test_hour_term():
+    h = np.arange(0, 24, .5) + .25
+    assert (solar_bin3(np.sin(h * np.pi / 12), np.cos(h * np.pi / 12)) == h // 3).all()
+    g = torch.Generator().manual_seed(0)
+    y, hb = torch.randn(6000, 2, generator=g) * 4, torch.randint(-1, 8, (6000,), generator=g)
+    assert float(hour_mean_term(y[:, None].expand(-1, 4, -1), y, hb)) == 0       # members equal to the truth
+    own = torch.randn(6000, 4, 2, generator=g) * 4
+    assert abs(float(hour_mean_term(own, y, hb))) < .002                         # the right climate, other days: no bias from scatter
+    assert float(hour_mean_term(own * 1.3, y, hb)) > .1
+    x = own.clone().requires_grad_()
+    hour_mean_term(x, y, hb).backward()
+    assert torch.isfinite(x.grad).all() and (x.grad[hb < 0] == 0).all() and (x.grad[hb >= 0] != 0).any()
+    assert float(hour_mean_term(own[:5], y[:5], torch.full((5,), -1))) == 0      # a batch with no airport row
+    z = torch.zeros(4, 2, 2, requires_grad=True)
+    hour_mean_term(z, y[:4], torch.zeros(4, dtype=torch.long)).backward()
+    assert torch.isfinite(z.grad).all()                                          # calm member
+
+
+CFG = dict(width=16, depth=1, noise_dim=4, batch=256, steps=20, eval_every=10, val_years=2, layer_weight=.3, noise_t_dims=2, noise_t_head=1)
+
+
+def go(kind=None, n=4000, **k):
+    rng = np.random.default_rng(1)
+    year, doy, hr = np.repeat(np.arange(2000, 2010), n // 10), rng.uniform(0, 365, n), rng.uniform(0, 2 * np.pi, n)
+    cond = np.stack([rng.uniform(-60, 60, n), np.sin(2 * np.pi * doy / 365.25), np.cos(2 * np.pi * doy / 365.25), np.sin(hr), np.cos(hr), year], 1).astype(np.float32)
+    meta = dict(cond_names=["lat", "x", "doy_cos", "hour_sin", "hour_cos", "year"], target_names=[f"c{i}" for i in range(NT)])
+    logs = []
+    torch.manual_seed(0)
+    r = train(cond, rng.normal(size=(n, NT)).astype(np.float32), year, {**CFG, **k}, device="cpu", log=lambda *x: logs.append(" ".join(map(str, x))), meta=meta, ground_swap=kind)
+    return r, np.asarray(r["history"], float), logs
+
+
+def test_train_noise_local(tmp_path):
+    assert DEFAULTS["noise_local"] is False
+    r, h, logs = go(noise_local=True)
+    assert np.isfinite(h).all() and any("noise_local: 70 free" in x for x in logs)
+    assert r["state"]["nl_net.2.weight"].abs().max() > 0                         # it learns
+    assert not np.array_equal(h, go()[1])
+    torch.save(r, tmp_path / "m.pt")
+    s = Sampler(str(tmp_path / "m.pt"), "cpu")
+    w = Wrapped(str(tmp_path / "m.pt"))
+    assert s.members[0][0].noise_dim == w.noise_dim == 74                        # sampler and export find the width in the checkpoint
+    assert torch.isfinite(w(torch.randn(4, 6), torch.randn(4, 74), torch.ones(4, w.chi_dims))).all()
+    ort = pytest.importorskip("onnxruntime")
+    w, f = export(str(tmp_path / "m.pt"), str(tmp_path / "x"), 6)
+    c, e, chi = torch.randn(7, 6), torch.randn(7, 74), torch.rand(7, w.chi_dims) * 4 + .5      # 7 rows, the trace had 2
+    y = ort.InferenceSession(f, providers=["CPUExecutionProvider"]).run(None, dict(cond=c.numpy(), eps=e.numpy(), chi=chi.numpy()))[0]
+    with torch.no_grad():
+        assert np.abs(y - w(c, e, chi).numpy()).max() < 1e-4
+    with pytest.raises(ValueError, match="arch mlp"):
+        go(noise_local=True, arch="tokens")
+
+
+def test_train_hour_mean():
+    assert DEFAULTS["airport_hour_mean"] == 0.0
+    kind = (np.arange(4000) % 3).astype(np.int8)
+    (a, ha, la), (b, hb, lb) = go(kind, airport_low_boost=9.0), go(kind, airport_low_boost=9.0, airport_hour_mean=1e-30)
+    # a weight too small to act: same weights, same train loss, same val; so the printed term is not in val and takes no draw from it
+    assert np.array_equal(ha, hb) and all(torch.equal(a["state"][k], b["state"][k]) for k in a["state"])
+    assert sum("airport_hour_mean on" in x for x in lb) == 2 and not any("airport_hour_mean on" in x for x in la)
+    r, h, _ = go(kind, airport_low_boost=9.0, airport_hour_mean=1.0)
+    assert np.isfinite(h).all() and any(not torch.equal(a["state"][k], r["state"][k]) for k in a["state"])
+    with pytest.raises(ValueError, match="needs ground_swap_array"):
+        go(airport_hour_mean=1.0)
```

## Block B: apply second (donor swap, dr.42)
The `stable` hunks of task_068 are left out because that law is closed (0xcf).
```diff
--- /dev/null
+++ b/configs/rebuild/dr25_swap_s101.toml
@@ -0,0 +1,9 @@
+# V3 dr.42 dr25_swap_s101: donors swapped inside cell and size class toward their own low-Ri counts
+# Train with --min-year 1991 --max-year 2018; scored raw on 2019-21 (rule S).
+base = "configs/rebuild/i5e_base.toml"
+depart_bank = "data/train/depart_bank_le2018_siteT10.npz"
+layer_weight = 0.3
+depart_swap = 15
+depart_swap_classes = 5
+depart_pick_count = "data/train/depart_pick_count_le2018_siteT10.npz"
+seed = 101
--- a/tempest/generator/train.py
+++ b/tempest/generator/train.py
@@ -186,6 +186,8 @@
                 depart_stab_on_only=False,  # dr.25, opt-in: depart_stab_n2 changes only the rows that took a departure this step (the others keep their real layers); False = every row (as before)
                 depart_pick=0,              # dr.25, opt-in: K >= 2: of K departures drawn for a row keep the one whose sum with the row has as many low-Ri layers at 1-12 km as the donor's own balloon had; needs depart_pick_count; 0 = off
                 depart_pick_count="",       # file of scripts/global/depart_pick_count.py for this depart_bank
+                depart_swap=0,              # dr.42, opt-in: sweeps in which rows of one batch, cell and size class exchange donors when both sums get nearer to the donors' own low-Ri counts; needs depart_pick_count; 0 = off
+                depart_swap_classes=5,      # dr.42: classes of departure size inside a cell; an exchange stays inside a class, so the spread by place holds; 1 = plain exchange
                 depart_cond="",             # dr.14, opt-in: table of scripts/fit_depart_cond.py; rows that take a departure also get its regression on their own ERA5 profile. Needs the residual bank of the same fit as depart_bank; "" = off
                 layer_weight=0.0,           # dr.23, opt-in: weight of the CRPS on layer means of the standardised profile (1-5, 5-10, 12.5-17 km, column) and on sums and differences of 5-10 / 1-5 with 12.5-17 km; 0 = off
                 layer_vars=["T"],           # dr.23: profile variables of layer_weight
@@ -800,6 +802,44 @@
     return (((n2 < 0.25 * s2) | (n2 <= 0)) & (mid >= 1000) & (mid < 12000)).sum(-1)
 
 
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
     """V3 s1.44: normalised targets t (rows, D), profile variable index ti (T, K) -> t with T level pairs whose layer
     (mid-height >= zmin, linear fade over the 1 km below) has N^2 = g / T (dT/dz + g / cp) < n2min moved apart symmetrically
@@ -2014,17 +2054,26 @@
             dcond = {k: torch.as_tensor(v, dtype=torch.float32, device=device) for k, v in load_depart_cond(cfg["depart_cond"], cfg["depart_bank"]).items() if k in ("mu", "sd", "P", "cmean", "W")}
             log(f"depart_cond: {cfg['depart_cond']}, {len(dcond['P'])} profile patterns")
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
                    cnt=torch.from_numpy(dep["cnt"]).to(store_dev), bank=torch.from_numpy(dep["bank"]).to(device))
         if pick is not None:
             dep["nlow"] = torch.from_numpy(pick).to(device)
+        if size is not None:
+            dep["size"] = torch.from_numpy(size).to(store_dev)
         if cfg["depart_flow_scale"]:                 # T47: per-row wind-departure factor from the row's own ERA5 low-level speed
             nh = len(HEIGHTS)
             lo = np.asarray(HEIGHTS) <= 3000
@@ -2112,12 +2161,15 @@
                     on = on & (torch.rand(len(idx), device=store_dev, generator=M["g"]) < cfg["depart_prob"])
                 if Xs is not None:                   # V3 s1.101b (no RNG draw, so the stream is unchanged)
                     on = on & ~Xs[idx]
-                if "nlow" in dep:                    # dr.25 (no RNG draw when off)
+                if cfg["depart_pick"] > 1:           # dr.25 (no RNG draw when off)
                     r = torch.rand((2, len(idx), cfg["depart_pick"]), device=store_dev, generator=M["g"])
                     jj = (dep["start"][kk][:, None] + torch.minimum((r[0] * cnt[:, None]).long(), (cnt[:, None] - 1).clamp_min(0))).clamp_max(len(dep["bank"]) - 1).to(device)
                     t0_ = t if dcond is None else t + cfg["depart_scale"] * depart_cond_shift(t, kk.to(device), dcond, tm_d, ts_d, len(HEIGHTS))
                     miss = (low_ri_count(t0_[:, None] + cfg["depart_scale"] * dep["bank"][jj].float(), tm_d, ts_d, len(HEIGHTS)) - dep["nlow"][jj]).abs()
                     j = jj.gather(1, (miss + 0.5 * r[1].to(device)).argmin(1, keepdim=True))[:, 0]
+                if cfg["depart_swap"]:               # dr.42 (no RNG draw when off)
+                    w = on.nonzero()[:, 0]
+                    j[w] = swap_donors(t[w.to(device)], j[w], kk[w] * cfg["depart_swap_classes"] + dep["size"][j[w]], dep, cfg["depart_swap"], cfg["depart_scale"], tm_d, ts_d, M["g"])
                 d = dep["bank"][j.clamp_max(len(dep["bank"]) - 1).to(device)]   # audit S6-001: an empty trailing cell has start == len(bank); its row is masked by `on` anyway
                 if "flow" in dep:                    # T47: wind columns x the row's flow factor
                     d = d.float() * (1.0 + (dep["flow"][idx].to(device).unsqueeze(1) - 1.0) * dep["wmask"])
--- a/tests/test_depart_bank.py
+++ b/tests/test_depart_bank.py
@@ -503,3 +503,50 @@
     df = (a["bank"].astype(float) - b["bank"].astype(float)).reshape(900, 4, nh)
     assert abs(df[:, [0, 1, 3]]).max() == 0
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
```

## Block C: card race, independent of A and B
Checked with a forced `FileExistsError`: the job goes on with its own numbers. It covers one-arm cards; the pooled card at `v3_screen_score.py:354` has the same pattern, but only one pool job per arm writes it.
```diff
--- a/scripts/global/v3_screen_score.py
+++ b/scripts/global/v3_screen_score.py
@@ -279,7 +279,11 @@
     name = arm + tag; dig = SC.digest(SC.VERSION, *files, tag, len(c)); d, path = SC.cached(name, dig)
     if d is None:
         r = SC.part_a(x, y, c)
-        d = SC.save(path, dict(card=SC.VERSION, arm=name, digest=dig, data=f"2019-21 balloons, n {len(c)}", report_only=True, part_a=r, lines=SC.lines_a(r)))
+        d = dict(card=SC.VERSION, arm=name, digest=dig, data=f"2019-21 balloons, n {len(c)}", report_only=True, part_a=r, lines=SC.lines_a(r))
+        try:
+            d = SC.save(path, d)
+        except FileExistsError:             # a score job running beside this one saved the same card first
+            d = SC._round(d)
     return d
 
 
```

## Rows for dr43 (orders 3.47-3.476)
```
{"id": "dr43_locnoise_s101_train", "idea_id": "state-sized-layer-noise", "plan_row": "dr.43", "priority": "0_NOW", "order": 3.47, "lane": "gpu", "threads": 6, "ram_gb": 10, "max_hours": 2, "depends_on": [], "out": "data/kit/v3/q7/dr43_locnoise_s101_train", "cmd": ".venv/Scripts/python -W ignore -u -m tempest.generator.train --data data/train/rebuild_g4v3_1M_vfad_tf_ee_tfd25_tle2018.npz --out models/rebuild/dr43_locnoise_s101.pt --min-year 1991 --max-year 2018 --config configs/rebuild/dr43_locnoise_s101.toml", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "models/rebuild/dr43_locnoise_s101.pt"}
{"id": "dr43_locnoise_s101_bench", "idea_id": "state-sized-layer-noise", "plan_row": "dr.43", "priority": "0_NOW", "order": 3.471, "lane": "gpu", "threads": 6, "ram_gb": 8, "max_hours": 0.5, "depends_on": ["dr43_locnoise_s101_train"], "out": "data/kit/v3/q7/dr43_locnoise_s101_bench", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/rebuild_bench.py model --tag b5 --pt models/rebuild/dr43_locnoise_s101.pt --raw --ix-fill0 --ztrop data/kit/v3/q7/tropo_clim_le2018.npz --model-out b5_dr43_locnoise_s101", "env": {"CUDA_VISIBLE_DEVICES": "0"}, "artifact": "data/kit/rebuild/b5_dr43_locnoise_s101.npz"}
{"id": "dr43_locnoise_s101_score", "idea_id": "state-sized-layer-noise", "plan_row": "dr.43", "priority": "0_NOW", "order": 3.472, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["dr43_locnoise_s101_bench"], "out": "data/kit/v3/q7/dr43_locnoise_s101_score", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_screen_score.py --row dr.43 --base b5_mr33_siteT10_lw3 --arm b5_dr43_locnoise_s101 --target 'crps all, shear tail and roughness shown' --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "dr43_locnoise_s101_stab", "idea_id": "state-sized-layer-noise", "plan_row": "dr.43", "priority": "0_NOW", "order": 3.473, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["dr43_locnoise_s101_bench"], "out": "data/kit/v3/q7/dr43_locnoise_s101_stab", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_layerstab_read.py --base b5_mr33_siteT10_lw3 --arm b5_dr43_locnoise_s101 --guards --swap --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "dr43_locnoise_s101_tlinks", "idea_id": "state-sized-layer-noise", "plan_row": "dr.43", "priority": "0_NOW", "order": 3.474, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["dr43_locnoise_s101_bench"], "out": "data/kit/v3/q7/dr43_locnoise_s101_tlinks", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_tlink_read.py --names b5_mr33_siteT10_lw3 b5_dr43_locnoise_s101 --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "dr43_locnoise_s101_score_b2", "idea_id": "state-sized-layer-noise", "plan_row": "dr.43", "priority": "0_NOW", "order": 3.475, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["dr43_locnoise_s101_score"], "out": "data/kit/v3/q7/dr43_locnoise_s101_score_b2", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_screen_score.py --row dr.43 --base b5_mr33_siteT10_lw3_b2 --arm b5_dr43_locnoise_s101 --target 'crps all, shear tail and roughness shown' --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "dr43_locnoise_s101_goal2", "idea_id": "state-sized-layer-noise", "plan_row": "dr.43", "priority": "0_NOW", "order": 3.476, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": ["dr43_locnoise_s101_bench"], "out": "data/kit/v3/q7/dr43_locnoise_s101_goal2", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_goal2_table.py --arm mr33_siteT10_lw3 dr43_locnoise_s101 --ref clim_le2018 --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
```
`validate_queue.check` on queue plus rows had one complaint: the dr43 config is not in the repo until block A is applied. The hour-mean rows (3.46-3.466) are in `archive/task_064_answer.md:97-103`, the swap rows (3.45-3.455) in task_068.

Re-run of the crashed score, needed only for the file on record (a crashed id cannot run again): copy its row with id `q7_lso_ftI_s100_score_r2` and out `data/kit/v3/q7/q7_lso_ftI_s100_score_r2`. About 1 minute, no GPU.

## 3. What could make it wrong
- **Apply between trainings.** The resume fingerprint hashes the config, so a run paused before the patch cannot resume after it. `q7_v10_s100_train` was running at 10:50.
- The low-Ri estimate reshapes finished members. A retrained net may also change its temperature or raise its wind-step spread, which this cannot show.
- With `noise_local` on, the random draw is wider, so members differ from the off net even at the same seed. A fine-tune from a dr43 base must carry the same flag.
- Bit-for-bit equality is shown on CPU only; I did not run on GPU or with mixed precision.
- Separate gap, not in the patch: `scripts/global/v3_mr05_configs.py` `fit()` builds its arguments without `lso`, which `train._main` reads (`train.py:2474`). By reading, it would stop with an AttributeError; `lso=False` repairs it.

## 4. Next experiment, with a pass rule written first
Order: apply A, B and C between two trainings, run the new tests and `test_flags_off.py`, then one seed-101 run each for dr43, the hour mean and the swap. dr43 needs about 170 MB; free disk was 20 GB against the 15 GB floor.

**dr43 against `mr33_siteT10_lw3`, raw, 2019-21. All five must hold; one miss closes it with no second seed.**
1. Paired peak shear 3-12 km at most .90, with the range below 1.
2. Mean peak at least 12.7 (1e-3 per s), link at most .35.
3. No other rule S cell more than 1 % worse with a clear range, also against `_b2`.
4. Low Ri 3-6 km not above the reference with a clear range.
5. Low Ri 6-12 km at most +2 per 1,000 above the reference.

Forecast from task_067: ratio .84-.90, peak 12.7-13.4, link .24-.36. The hour-mean rule is in task_064 and the swap rule in task_068, both unchanged.
