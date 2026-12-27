# Answer to task_058

answered 2026-12-26 05:41; check it before use

# task_058: one-sided link between temperature steps and wind steps

## 1. Answer in 3 lines or less
PASS as a design, to be queued behind `dr25_stlaw_s101`: scale each member's wind-step deviation by a frozen one-sided curve of its own N², and keep the winds at 1, 3, 6, 9 and 12 km.
On held-out 2019-21 members with the stable law, low Ri at 3-6 km falls from 26.1 to 15.7 per 1000 (balloons 8.2), with no level or step CRPS cell clearly worse.
It does **not** replace `subgrid-wind-stability-gate`: that gate works between model heights and is zero at every model height.

## 2. Evidence

**The nets' link has the wrong shape.** Mean S² divided by the band mean, by N² bin (1e-4 s⁻²), 3-6 km:

| | <0 | 0-.25 | .25-.5 | .5-1 | 1-1.5 | 1.5-2 | 2-3 | >3 |
|---|---|---|---|---|---|---|---|---|
| balloons 2005-18 (60,000 rows) | 1.52 | .69 | .70 | .75 | .83 | 1.00 | 1.67 | 3.52 |
| balloons, b5 2019-21 | 1.44 | .59 | .64 | .69 | .79 | 1.02 | 1.72 | 3.28 |
| mr33_siteT10_lw3 | 3.88 | 2.17 | 1.52 | .95 | .67 | .77 | 1.43 | 3.72 |
| arm I s100 | 3.58 | 2.06 | 1.55 | .99 | .72 | .81 | 1.38 | 3.41 |

- The stable end is right. The weak end carries 2-3 times too much shear.
- By height, first four bins: 1-3 km balloons .74 .61 .73 .79, siteT10 2.54 1.40 1.26 .96, arm I 2.41 1.46 1.18 (fourth not noted). 6-12 km balloons .81 .54 .57 .65, siteT10 2.57 1.34 1.01 .75, arm I 2.42 1.30 1.01 (fourth not noted).
- By belt, balloons 3-6 km, bins 2 to 8: under 30° .69 .84 .92 .86 .88 1.47 2.89; 30-60° .68 .65 .70 .82 1.09 1.83 3.97; over 60° .66 .76 .69 .78 1.06 1.65 3.32. At 6-12 km: .64 .72 .78 .93 1.32 2.13 3.76; .48 .46 .55 .77 1.12 1.51 1.60; .53 .51 .56 .69 .93 1.13 1.28. The one-sided shape holds in all three belts, so one curve per height band is enough to start. The nets were not split by belt.
- Likely cause, not proven: the K additive noises and the Student-t inputs are shared by u, v and T (`tempest/generator/model.py:311-347`). A large draw makes a large T step of either sign and a large wind step together. That sharing gives a V, never a one-sided curve.

**Ceiling and paper check** (b5, 30 members, low Ri per 1000 at 1-3 / 3-6 / 6-12 km; balloons 21.5 / 8.2 / 8.6):

| | siteT10_lw3 | siteT10_lw3 + law | arm I + law |
|---|---|---|---|
| as drawn | 58.1 / 33.9 / 59.3 | 49.5 / 26.1 / 45.0 | 60.8 / 23.8 / 44.6 |
| pairing shuffled inside the case | 57.7 / 31.3 / 59.5 | 45.6 / 19.6 / 40.3 | 59.6 / 18.1 / 41.5 |
| best possible, both margins kept (S² sorted with N²) | 41.2 / 18.4 / 36.8 | 21.7 / 5.0 / 12.4 | 22.3 / 3.7 / 11.5 |
| **this design, anchors kept** | not run | **42.3 / 15.7 / 33.1** | **53.6 / 14.2 / 33.0** |
| same, anchors free | not run | 40.4 / 14.3 / 30.8 | 51.7 / 12.9 / 30.6 |

- Without the law, a similar gate (anchors free, curve fitted on the b5 cases themselves) gives 26.7 at 3-6 km (-21 %). The law must come first: N² < 0 alone is 17.6 per 1000 there, and no wind gate can cure it.
- The curve was fitted on half of 1,600 launches of 2005-18 and then used unchanged on 2019-21.
- CRPS, siteT10_lw3 + law, anchors kept: u levels +.02 / -.03 / -.01 / -.00 % (1-3, 3-6, 6-11, 11-18 km), v levels -.01 / +.03 / -.04 / -.01 %, u steps -.08 / -.06 / -.08 %, v steps -.20 / -.10 / -.03 % (1-3, 3-6, 6-12 km). No range is clear of 0 on the worse side, for either net.
- Shear rms ratio 1.002 / .994 / 1.000. The spread at 18 km is unchanged. With free anchors it grows by 6 %, which is why I chose the kept anchors.
- Swap test after the change: +3 / +14 / +13 % (siteT10_lw3 + law). Before it: -5 / -22 / -8 % (measured on the 2005-18 launches).

**Zero-noise centre.** The net has no member mean at m = 1. One extra pass with eps = 0 stands in for it. In the real checkpoint it differs from the case mean by .31 sd of a step, and gives the same low Ri (2.0 % either way at 3-6 km, 800 launches, 24 members, anchors free).

**Blueprint** (passes `check-blueprint`):

### 1. id_and_title
- id: one-sided-shear-link
- title: One-sided link between the drawn stability and the member's wind steps

### 2. target_bottleneck
- target: low-Ri share of model layers at 3-6 km (per 1000), and the swap test sign
- gap: balloons 8.2; mr33_siteT10_lw3 33.9; same members with the stable law 26.1. Balloons gain low Ri when T and wind are re-paired, the net loses it (-22 % at 3-6 km), so its pairing is worse than chance

### 3. thinking_move
- move: EQUATION_IMPORTER: the wind-step deviation of a member gets a size set by that member's own N2, with the one-sided curve measured in balloons through 2018

### 4. exact_math_and_mechanism
- equation: d = step - step(zero noise); d1 = g(N2) d; d2 = d1 + w (sum_block d - sum_block d1), w = g dz / sum_block(g dz); step' = step(zero noise) + d2. g is piecewise linear in N2 (8 nodes x 3 height bands, frozen); blocks 1-3, 3-6, 6-9, 9-12 km
- shapes: wind steps (B, m, 43) for u and v, N2 (B, m, 43) detached, table (43, 8); T, RH, surface, layers below 1 km and above 12 km unchanged
- fixes: FIXES. The raw net shares its noise size between T steps and wind steps, so shear is large at both ends of the stability range. The map sits in the last layer and the net trains through it; no inflation, blend or per-case fit

### 5. code_insertion_point_and_shipping
- insertion: tempest/generator/ashl.py:167 (ThermoChart.forward, after the stable law); one zero-noise pass at tempest/generator/model.py:370 (Generator.forward); one flag at tempest/generator/train.py:215
- flag: shear_link = false (default, output unchanged)
- onnx: cumsum, clamp, minimum, division, sum; no random op; not exported yet
- bundle_mb: 72.4
- latency_ms: 160 (estimate: 131 measured at P95 for the served bundle, plus one more net pass per row)
- parity: table of ones equals the law alone to 4e-6 normalised units; T and RH differ by 0

### 6. graveyard_clearance
- nearest: film-ri-shear (KILL_SLOP, 0xb4); pairing loss 0x7d; low_ri_weight; subgrid-wind-stability-gate
- difference: film-ri-shear scaled the whole wind step, mean included, with a learned strength that no loss teaches. This keeps the zero-noise step and the anchor winds, uses a frozen one-sided curve, and meets its reopen_if (mean kept, -15 % low Ri on paper): -40 % on the law's members. It is no loss (0x7d, low_ri_weight) and works at model heights, not on sub-grid detail

### 7. falsifiable_prediction
- metric: low Ri 3-6 km falls from about 26 to 14-18 per 1000 against dr25_stlaw_s101; swap test at 3-6 km turns positive; level CRPS of u and v moves by less than 0.2 %
- flight: layers where a vehicle meets strong shear become the stable ones, as in balloons, so the density gradient and the wind gradient arrive together
- why: re-pairing at random already gives 19.6 per 1000, so most of the gain comes from removing a wrong link and the rest from adding the balloon one

### 8. discriminating_screen_2019_21
- data: b5 members of mr33_siteT10_lw3 and arm I, 2019-21, 30 members, table fitted on 2005-18 only
- hours: 0.05
- pass: low Ri 3-6 km at least 15 % lower, shear rms within 3 %, no u or v level or step cell worse with a range clear of 0
- fail: any of the three missed

**Code diff (opt-in, run in memory on one net of the real checkpoint, not applied).**

`ashl.py`, module level:
```python
LINK_X = (0, .125, .375, .75, 1.25, 1.75, 2.5, 4.0)            # N^2, 1e-4 s^-2
LINK_G = {(1000, 3000): (.46, .60, .81, .98, 1.10, 1.08, 1.17, 1.06),   # sqrt(balloon / net + law) of relative S^2, launches 2005-18
          (3000, 6000): (.27, .45, .65, .94, 1.11, 1.14, 1.08, 1.04),
          (6000, 12000): (.40, .52, .71, .98, 1.07, 1.13, 1.20, 1.14)}

def shear_link(d, n2_, z, X, G, blocks):
    """d: list of wind-step deviations (..., H - 1), raw units. Scales them by g(N^2); each block keeps its summed deviation."""
    n = (n2_ * 1e4)[..., None]
    g = G[:, 0] + ((n - X[:-1]).clamp_min(0).minimum(X.diff()) * (G.diff(dim=-1) / X.diff())).sum(-1)
    dz, out = torch.diff(z), []
    for a in d:
        b = a * g
        parts = [b[..., :blocks[0]]]
        for lo, hi in zip(blocks[:-1], blocks[1:]):
            w = g[..., lo:hi] * dz[lo:hi]
            parts.append(b[..., lo:hi] + w / w.sum(-1, keepdim=True) * (a[..., lo:hi] - b[..., lo:hi]).sum(-1, keepdim=True))
        out.append(torch.cat(parts + [b[..., blocks[-1]:]], -1))
    return out
```
`ThermoChart.__init__`: `self.link = bool(kw.get("link"))`; add `self.link` to the "needs" check; then
```python
if self.link:
    G = torch.ones(self.H - 1, len(LINK_X))
    for (lo, hi), v in LINK_G.items():
        G[[i for i, h in enumerate(HEIGHTS[:-1]) if lo <= h < hi]] = torch.tensor(v)
    buf("link_x", LINK_X); buf("link_g", G)
    self.link_ix = [i for i, a in zip(self.ix, ANCHORS) if 1000 <= a <= 12000]
```
`ThermoChart.forward(self, out, hn, cond, centre=None)`, after the `stable` block:
```python
if self.link:
    lev = T.detach().cumsum(-1).clamp(150, 350)
    n = n2(lev[..., :-1], lev[..., 1:], T[..., 1:].detach(), torch.diff(self.z))
    c = [centre.float()[..., i + 1:i + H] for i in (iu, iv)]
    s = [self.ts[i + 1:i + H] for i in (iu, iv)]
    d = shear_link([(out[..., i + 1:i + H] - c_) * s_ for i, c_, s_ in zip((iu, iv), c, s)], n, self.z, self.link_x, self.link_g, self.link_ix)
    for i, c_, s_, d_ in zip((iu, iv), c, s, d):
        new[i] = torch.cat([out[..., i:i + 1], c_ + d_ / s_], -1)
```
`model.py`, `Generator.forward`: add `_centre=False` to the arguments, and replace the chart lines with
```python
if self.chart is not None:
    if _centre:
        return out
    centre = None
    if getattr(self.chart, "link", False):      # zero-noise pass; .detach(), not no_grad: under autocast no_grad would cache casts without gradient
        k = {"chi": raw.new_full((len(raw), int(self.noise_t["dims"])), float(self.noise_t["nu"]))} if self.noise_t else {}
        centre = self.forward(raw, 1, eps=raw.new_zeros(len(raw), self.noise_dim), xs=xs, _centre=True, **k).detach()
    out = self.chart(out, hn, full, centre)
```
`train.py`: default `shear_link=False`; add it to the PROFILE_ONLY list (line 916) and to the condition at line 1211; `if cfg["shear_link"]: model_kw["chart"]["link"] = True`; refuse it beside `nshear` or `ri_shear`.

What I ran was an equivalent wrapper around the same `shear_link`, not these exact lines in place. Results: a table of ones equals the law alone (4e-6 normalised units), T and RH differ by 0, u at the anchors differs by at most 8e-6 m/s, gradients are finite. Low Ri of that net, raw / law / law + link: 80.1 / 67.3 / 56.8 (1-3 km), 47.2 / 36.9 / 20.9 (3-6 km), 73.6 / 57.4 / 42.8 (6-12 km). Turn the first two and the anchor check into the unit test.

**Verdict for `subgrid-wind-stability-gate`** (task_044): keep it as a separate, later item. It scales only the detail between model heights (2-10 km, `tempest_arknet/subgrid.py:201`), and cured 1.26 points of low Ri in the 100 m layers. This design acts only on the model-height steps. Refit its two constants after this link is settled, because the coarse shear it sits on will change. Then do the one judged half-2019 read planned in task_044.

## 3. What could make it wrong
- **Strongest objection:** the frozen curve is a ratio of balloons to this net. If training bends the raw wind steps back, or changes their V shape, the curve no longer fits. No loss teaches the link (task_047), so I expect little drift, but only a run shows it. A reader may also call a frozen table calibration. It ships inside the net and is trained through, as the stable law is, but that ruling is yours.
- The largest shear between 3 and 12 km in a member grows by 4.5 % on average and 5 % at its q99. If the net's peaks are already too high, this makes them worse. Goal 2 (task_060) must be read on this arm.
- One wind between two anchors moved by 16 m/s in 6,400 profiles. This is the extreme, not typical, but look at the tail read.
- At 6-12 km the result stays near four times the balloons (33 against 8.6). The link is not the main fault there: even perfect pairing gives 12.4.
- The members used have the law applied after sampling. The trained law net may differ.
- The CRPS check uses 30 of 100 members, and the ranges resample the 44 stations.

## 4. Next experiment
One run, seed 101, **only if `dr25_stlaw_s101` passes its lines on N² < 0 and on Rule S**. New config `configs/rebuild/dr25_link_s101.toml`: a copy of `dr25_stlaw_s101.toml` plus `shear_link = true`.

**Pass rule, written before the run** (paired with `b5_dr25_stlaw_s101`, 2019-21, raw):
1. Low Ri 3-6 km at least 15 % lower, with the range clear of 0.
2. Swap test at 3-6 km above 0 for the arm.
3. No Rule S cell more than 1 % worse with a clear range; u and v at 11-18 km read separately.
4. Shear rms at least .97 of the base at 1-3 km; T step sd at 3-6 km at least .95.
5. Mean of the largest shear at 3-12 km not above 1.08 of the base.

- All five met: seeds 202 and 303.
- Line 1 met and line 3 or 5 missed: one second variant, the square root of the table. With free anchors that gave 20.4 at 3-6 km on paper, about half the gain.
- Line 1 missed: close the idea. The net has undone the link.
- Line 5 is not printed by the present readers; it needs one short read of the two b5 files.

Cost: about 30-35 min of training (the base run took 29 min), 6 rows, about .2 GB on disk by the size of the base files. `validate_queue.check` accepts the rows except for the config file, which does not exist yet. Orders 3.41-3.415 are free.

Copy the six `dr25_stlaw_s101_*` rows (orders 3.4-3.405) with these changes:
- `dr25_stlaw_s101` becomes `dr25_link_s101`, `idea_id` becomes `one-sided-shear-link`, order + .01.
- `_train`: `depends_on` = `["dr25_stlaw_s101_stab"]`.
- `_score`, `_stab`: `--base b5_dr25_stlaw_s101`. `_tlinks`: `--names b5_dr25_stlaw_s101 b5_dr25_link_s101`.
- `_score_b2` becomes `_score_ref` with `--base b5_mr33_siteT10_lw3`.

**Not checked:** training through the map, ONNX export, latency (160 ms is an estimate), the nets by belt, density and range effects, and the cause of the V shape. 2022-23 was not read.
