# Answer to task_054

answered 2026-12-26 04:05; check it before use

## 1. Answer
The unstable layers come from the net's additive noise head, already in the base. A one-sided output law inside the net, closed between anchors, cuts N2<0 by 50-83 % in an untrained check at almost no T cost.
It does **not** cure the link: low Ri at 3-6 km goes 42 -> 31 (balloons 9). "The link has no live cure" stands; "unstable layers have no live cure" does not.
Worth one base run at seed 101 (about 0.7 h).

## 2. Evidence
All counts are per 1,000 layers, years 2019-21, no locked station, raw nets.

**Where (b5, 875 columns, N2<0)**

| km | balloons | base `mr33_siteT10_lw3` | arm I s100 | arm I s200 | pick 8 |
|---|---|---|---|---|---|
| 0.3-1 | 34.3 | 119.6 | 130.8 | 132.0 | 126.5 |
| 1-3 | 6.2 | 37.5 | 34.9 | 35.2 | 25.1 |
| 3-6 | 3.8 | 17.0 | 14.1 | 14.3 | 11.3 |
| 6-11 | 3.1 | 38.3 | 36.2 | 36.2 | 23.3 |
| 11-18 | 0.4 | 19.4 | 11.4 | 11.3 | 21.7 |

- The base has it already; the fine-tune adds nothing above 1 km.
- Arm I is worst at 30-60 degrees (50.1 at 6-11 km; balloons 3.1) and in DJF (39.5; JJA 34.0). Day and night are close (35.2 / 37.0).
- Mostly single layers: .40 of arm I's unstable layers touch another one (base .36, balloons .25).

**From what**

| Suspect | Test | Result |
|---|---|---|
| float path | float64 against float32 | step change at most 4e-5 K, no sign flip |
| sampling steps | - | the net is one-shot, it has none |
| heavy noise law | Student t replaced by normal numbers | slightly more: arm I 20.9 -> 23.0 at 3-6 km |
| one bad net of four | each net alone | 34.0-35.2 at 3-11 km, all alike |
| **additive noise head** (`tempest/generator/model.py:345-347`) | head off | base 54.3 / 25.1 / 46.7 -> 5.7 / .1 / 2.9; arm I 46.5 / 20.9 / 42.5 -> 5.7 / 0 / 3.5 (1-3 / 3-6 / 6-11 km) |

Head off is no cure: it carries most of the sharp T detail (step sd at 3-6 km 1.88 -> .85 K/km).
Reason: the head adds `t_k * g_k` in kelvin. A push past neutral is as likely as a push away from it. Balloon margins are one-sided: skew +2.60 / +1.28 / +.64, arm I +.89 / +.51 / +.27.

**Two cures checked, both untrained (put on finished nets), 1,198 launches, balloon T scored by fair CRPS**

| Net, law | N2<0 1-3 / 3-6 / 6-11 | low Ri 1-3 / 3-6 / 6-11 | T level CRPS % | T step CRPS % |
|---|---|---|---|---|
| balloons | 9.2 / 3.6 / 3.1 | 20.2 / 8.6 / 8.8 | | |
| base as it is | 53.5 / 25.5 / 48.5 | 71.6 / 41.9 / 74.1 | | |
| base, **closed law** (d 1 K/km, slope .02) | 26.9 / 6.2 / 14.9 | 61.3 / 31.4 / 54.9 | 0 / 0 / +.10 | -.60 / -.22 / -.71 |
| pick 8 as it is | 34.0 / 17.7 / 29.5 | 50.5 / 33.6 / 52.1 | | |
| pick 8, closed law | 14.8 / 3.0 / 7.6 | 40.5 / 24.7 / 37.4 | 0 / 0 / +.13 | -.23 / 0 / -.34 |
| arm I as it is | 47.1 / 21.2 / 44.5 | 76.4 / 38.5 / 71.6 | | |
| arm I, closed law | 22.0 / 4.4 / 13.2 | 67.6 / 28.2 / 52.6 | 0 / 0 / +.08 | -.50 / -.15 / -.62 |
| arm I, noise moved into the log margin | 13.9 / .6 / 8.8 | 47.0 / 15.0 / 38.6 | +13.8 / +16.6 / +18.6 | +1.4 / +1.9 / +1.5 |

- Step gains of the closed law are clear of 0 except pick 8 at 3-6 km. The T level cost at 6-11 km (.08-.13 %) is clear too, but tiny.
- **Dropped: noise inside the log margin.** Lowest low Ri, but it breaks the cancelling of steps (level spread x1.7) and the shear-stability link stays at 0 to .03. Training could repair part of that; I would not spend a run on it first.
- Without the closure the same law costs 1.7-5.3 % in T level CRPS (d .5 and 1, slope .1). The closure is what makes it cheap.
- The two finished base seeds agree (low Ri 41.9 and 42.0 at 3-6 km), so these drops are not seed noise.
- Tested settings: (d 1, slope .1), (d 2, slope .1), (d 1, slope .02). d 2 gives lower low Ri (base 24.3) but T steps at 3-6 km get worse (+.34 to +.77 %, clear). I picked the third after seeing these numbers.

### Blueprint (passes `check-blueprint`)
#### 1. id_and_title
- id: closed-stable-output-law
- title: One-sided output law for the layer margin inside the generator, closed between anchors

#### 2. target_bottleneck
- target: layers with N2 below 0 and low-Ri layers, 1-11 km
- gap: N2<0 per 1,000 at 1-3 / 3-6 / 6-11 km: balloons 9.2 / 3.6 / 3.1, base 53.5 / 25.5 / 48.5; low Ri 20.2 / 8.6 / 8.8 against 71.6 / 41.9 / 74.1 (1,198 launches 2019-21)

#### 3. thinking_move
- move: ASSUMPTION_DELETER: the net adds its noise in kelvin, so a push past neutral costs the same as a push away from it. Delete that: the real margin is one-sided.

#### 4. exact_math_and_mechanism
- equation: D = dT + G*dz, z = 1000*D/dz (K/km); f(x) = a*x + (1-a)*d*softplus(x/d), d = 1, a = 0.02; D_new = f(z + lam_B)*dz/1000, with one lam_B per anchor block B so that sum_B D_new = sum_B D (8 Newton steps, all differentiable)
- shapes: D (B, m, 43); lam (B, m, 8 blocks); no new weights
- fixes: FIXES the raw law: the map is the last layer of the net, on in training and in use, and every loss sees its output. The slope a keeps real unstable layers possible.

#### 5. code_insertion_point_and_shipping
- insertion: tempest/generator/ashl.py:144
- flag: stable_law = false (opt-in; off is today's net bit for bit)
- onnx: Softplus, Sigmoid, ReduceSum, Concat; exported at opset 17 in memory
- bundle_mb: 0.2
- latency_ms: 11
- parity: torch against ONNX at most 7e-7 K on 1,000 random columns

#### 6. graveyard_clearance
- nearest: m5-hard-ri-cone, ilr-theta, ashl-chart, film-ri-shear (0xb4), the 0x7d pairing loss, low_ri_weight
- difference: no cone and no cut of shear (winds untouched); N2<0 stays allowed, unlike ilr-theta; ashl-chart adds a learned correction and has no one-sided law; 0x7d and low_ri_weight are losses, 0xb4 scales wind

#### 7. falsifiable_prediction
- metric: N2<0 per 1,000 on b5 at 3-6 and 6-11 km falls to half of the reference or less; low Ri at 3-6 km falls by 15-25 %
- flight: fewer false turbulent layers in the climb and the cruise part of a column
- why: the additive noise head makes nearly all of these layers; the law bends exactly that tail

#### 8. discriminating_screen_2019_21
- data: train to 2018 only, b5 cases 2019-21, reference mr33_siteT10_lw3, seed 101 first
- hours: 0.7
- pass: all five lines of the pass rule in part 4 of the packet answer
- fail: any one of them missed

### Patch text (tested alone in memory, not inside `ThermoChart` and not in a training run)
```python
# tempest/generator/ashl.py, module level
def stable_law(D, dz, ix, d=1.0, a=0.02, n=8):
    """One-sided law of the layer margin D (K): slope a below neutral, 1 well above; each anchor block keeps its thickness."""
    z = 1000 * D / dz
    f = lambda x: a * x + (1 - a) * d * F.softplus(x / d)
    lam = torch.zeros_like(z)
    for _ in range(n):
        x = z + lam
        r, g = (z - f(x)) * dz, (a + (1 - a) * torch.sigmoid(x / d)) * dz
        lam = lam + torch.cat([(r[..., i:j].sum(-1, keepdim=True) / g[..., i:j].sum(-1, keepdim=True)).expand(*z.shape[:-1], j - i)
                               for i, j in zip(ix[:-1], ix[1:])], -1)
    return f(z + lam) * dz / 1000

# ThermoChart.forward, just before `if self.nshear:` (line 144)
            if self.stable:
                dz = torch.diff(self.z)
                T = torch.cat([T[..., :1], stable_law(T[..., 1:] + GAMMA_D * dz, dz, self.ix) - GAMMA_D * dz], -1)
                new[iT] = (T - t_) / s_
```
Also needed:
- `ThermoChart.__init__`: `self.stable = bool(kw.get("stable"))`, and let it pass the check at line 100. Import `torch.nn.functional as F` if it is missing.
- `train.py`: default `stable_law=False` (near 207), the config-key list (915), the condition at 1210, and `model_kw["chart"]["stable"] = True`. There are no weights, so `with_chart` (1825) needs no change.
- One test: flag off gives the same output bits; block sums equal within 1e-5 K; a 6 K/km stable column is unchanged.

In-memory result: block error at most 5e-6 K, gradients finite, a stable column moves 6e-7 K/km, ONNX equals torch within 7e-7 K, 11 ms for 1,000 members on 4 threads.

### Crucible
PASS. Strongest objection: "this is a post step", because it already works on finished nets. It is legal only as the net's own last layer, trained with it on. **Do not ship it bolted onto a finished net.**

### Pick 8
You recorded its verdict (0xba) and `task_056` asks for the post-mortem, so I leave it there.

## 3. What could make it wrong
- The gain is measured on untrained transplants. In training the T targets still hold unstable layers from the departures (dr.25), so the net may push `z` far below 0 to reach them.
- T step spread shrinks: base 1.93 -> 1.75 K/km at 3-6 km, balloons 1.90. If training does not win it back, this is lost detail, and the pass rule fails it.
- Where a whole anchor block has a margin near or below 0, the closure can make **more** unstable layers. Seen only on random columns with an unreal spread of 15 K/km (.41 -> .56).
- Counts here (1,198 launches) are higher than on b5; compare each only with its own reference.
- Below 1 km was not checked for the law. Real afternoon layers there are unstable (balloons 34), so watch it.
- Not checked: the shear cells and v-T links after training, RH, other seeds of the law, 2022-23 (not touched).

## 4. Next experiment
Base arm `stable_law`, otherwise `mr33_siteT10_lw3` line for line, seed 101; same train, bench, score, stab and tlink rows as `dr25_pick8`. About .7 h GPU, one checkpoint and one draw file. Not the fine-tune, and not stacked on pick 8 in the first run.

**Pass rule, written first (b5, raw, against `mr33_siteT10_lw3`; line 3 must also hold against `_b2`):**
1. N2<0 at 3-6 km at most 8.5 and at 6-11 km at most 19 (half of 17.0 and 38.3).
2. Low Ri at 3-6 km falls by at least 15 % (34.0 -> 28.9 or less), 95 % range clear of 0.
3. No Rule S cell more than 1 % worse with a clear range.
4. T step sd at 3-6 km at least .95 of the reference; shear guards for u and v at 1-3 km at least .97 of the reference.
5. N2<0 at .3-1 km not above the reference.

All five: seed 202. Line 1 or 2 missed: stop. Only line 4 missed: one run with d .5, then stop.

**What closes the question for good**
- Line 1 passes and low Ri at 3-6 km stays at 24 or more: the margin side is used up and the rest is the missing link. Record the ceiling: about 24 per 1,000 (balloons 7.8 on the same count), and accept it until the wind and T noise share a new source.
- Line 1 misses: the trained net pushes around the law, so unstable layers come from the target. Then only the target (own T, dr.40) is left; its floor in the finished nets is 9-10 at 3-6 km and 16-18 at 6-11 km.

Order: after the seed-101 runs already queued. It must not displace `v4_ftK`. If `v4_ftK` passes, still run this one: it acts on a different part.
