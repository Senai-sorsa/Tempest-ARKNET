# Answer to task_008

answered 2026-12-24 23:16; check it before use

# Part 1: the random wind departure

**1. Answer.** Not needed. Own balloons already carry the full spread. The random part adds 1-6 % width, 11-21 % shear and up to 45 % more low-Ri layers, and buys no CRPS. Run one second arm: dr.40 with `depart_prob = 0.0`.

**2. Evidence**

*What the spread stands for.* The net sees place, date, indices and monthly climatology, never the weather of the day. One balloon at that place and date is therefore already one draw from the wanted distribution, and each place-month has many. The random part is the balloon-minus-ERA5 gap of another balloon, which is needed on ERA5 targets (base) and counted twice on balloon targets (fine-tune).

*Check A, targets as a forecast.* 2,500 balloons of 2019-21; forecast = 24 balloons of 2005-18, same point and month; bank through 2018. Spread/error, own then own + random:

| layer km | u | v | u, 0-30 deg |
|---|---|---|---|
| 0-1 | 1.01 / 1.06 | 1.00 / 1.04 | .93 / 1.03 |
| 1-3 | 1.00 / 1.03 | 1.01 / 1.05 | .95 / 1.01 |
| 3-6 | 1.01 / 1.02 | 1.00 / 1.01 | 1.00 / 1.02 |
| 6-12 | 1.00 / 1.01 | .98 / .99 | .97 / 1.00 |
| 12-18 | .96 / 1.00 | .99 / 1.03 | 1.01 / 1.07 |

The random part helps in two places: tropics below 3 km (.93-.95 to 1.01-1.03) and u at 12-18 km (.96 to 1.00).
CRPS with the random part: u 0-1 km +.31 % [+.09, +.53] worse; all other cells between -.07 and +.07 %, ranges include 0. At each one's own best spread it is +.01 to +.41 % worse. The best factor was 1.05-1.1 for both.

*Check B, forms of the target.* 20,000 rows of 2005-18, own T as in dr.40. Ri < .25 per 1000 layers; tie = v with T, 0-1 km; sd and shear are ratios to "none".

| form | 1-3 | 3-6 | 6-12 | 12-18 km | tie N / S | sd 0-1 | shear 0-1 / 1-3 / 12-18 |
|---|---|---|---|---|---|---|---|
| none | 35 | 10 | 14 | 6 | +.195 / -.310 | 1 | 1 / 1 / 1 |
| full (dr.40) | 51 | 13 | 20 | 10 | +.190 / -.300 | 1.027 | 1.19 / 1.21 / 1.17 |
| half (`depart_scale` .5) | 39 | 10 | 15 | 7 | +.193 / -.306 | 1.007 | 1.05 / 1.06 / 1.04 |
| only above 12 km | 35 | 10 | 14 | 9 | as none | 1 | 1 / 1 / 1.14 |
| only below 1 km | 46 | 10 | 14 | 6 | +.190 / -.300 | 1.027 | 1.19 / 1.10 / 1 |
| smoothed over 1 km (needs code) | 36 | 10 | 14 | 7 | +.190 / -.300 | 1.024 | 1.00-1.01 |
| own departure x1.3 (needs code) | 48 | 15 | 23 | 13 | +.188 / -.295 | 1.027 | 1.21 / 1.20 / 1.24 |

No part earns its place by CRPS. The tie hardly reacts to any form. CRPS was measured for none, half and full only: half is within .08 % of none.

*Check C, nets on b5, 2019-21.* Shear rms ratio to balloons: base net u .80 / .97 / 1.03 / 1.02 (0-1 / 1-3 / 3-6 / 6-12 km); mr16_s100 1.09 / 1.14 [1.09, 1.18] / 1.07 / 1.08. The fine-tune makes the members too rough below 12 km, in the direction of its target. Spread/error of mr16_s100 is .96-1.02 below 12 km and .90 [.87, .94] (u), .93 (v) at 12-18 km. That narrow top comes from the splice to the base net at 11 km, not from this bank.

*History.* This is T59h again (`docs/results/REBUILD_LOCAL_EXPERIMENTS.md:2441` ff.). It was adopted, then the .7 bank (T59j) came in because members were too smooth at 1-3 km. Today they are too rough, so the reason is gone.

**3. What could make it wrong**
- The present net may be rough because of `ssr_weight`, `step_weight` or `shear_tail_weight`; then the arm lowers shear less than predicted.
- Without the bank the net may turn too smooth again, as T59h did. The shear floor of .95 guards this.
- Check A uses 24 members of the same site; a net pools sites.

**4. Next experiment.** Config of two keys: `base = "configs/rebuild/dr40_ownT_s100.toml"` and `depart_prob = 0.0`. Both random draws still happen (`train.py:1712-1717`), so the pairing with dr40_ownT_s100 is exact in batches. I found no check in `train.py` that refuses 0, but did not run it. Start it after dr.40's own verdict. `v3_layerstab_read.py --base b5_dr40_ownT_s100 --arm <new>` gives the shares; leave out `--need-ri36` and judge by the rule below. No script yet gives the shear ratio and miss share: I can read both from the b5 file.


## 1. id_and_title
- id: dr40-no-random-wind
- title: Second arm for dr.40: own balloons only, no random wind departure

## 2. target_bottleneck
- target: too many low-Ri layers at 1-3 and 6-12 km, and too much small-scale wind shear, in the fine-tuned nets below 12 km
- gap: shear rms ratio of mr16_s100 to balloons u 1.14 [1.09, 1.18] and v 1.13 at 1-3 km, 1.08 and 1.07 at 6-12 km (b5, 2019-21); target low-Ri share 51 against 35 per 1000 at 1-3 km

## 3. thinking_move
- move: ASSUMPTION_DELETER

## 4. exact_math_and_mechanism
- equation: today y = o + b*.7*d' with o the row's own balloon wind, d' a balloon-minus-ERA5 anomaly of ANOTHER balloon of the same zone and month, b ~ Bernoulli(.7); arm y = o (b = 0)
- shapes: o, d' (B, 88) u and v at 44 heights; nothing else changes
- fixes: FIXES the training target, no filter on the members. Proof: o already is a draw of "balloon given place and date"; d' is independent of o, so it adds var(d') to every layer and counts the ERA5-to-balloon gap twice

## 5. code_insertion_point_and_shipping
- insertion: no code; config only. tempest/generator/train.py:1716-1717 draws the on/off number, line 1727 multiplies d by it
- flag: depart_prob = 0.0 in a new config with base = "configs/rebuild/dr40_ownT_s100.toml"
- onnx: unchanged graph
- bundle_mb: 0 added (training only)
- latency_ms: 0 added (training only)
- parity: defaults untouched; depart_prob 0 still makes both random draws, so batches and row order equal those of dr40_ownT_s100

## 6. graveyard_clearance
- nearest: T59h (balloon u and v targets, T-only bank): adopted, then replaced by T59j (wind bank x.7) because members were too smooth at 1-3 km
- difference: T59h had no ssr_weight, no cross term and an older schedule. Its net was too smooth; today's fine-tuned nets are too rough (1.14), so the patch now pushes the wrong way

## 7. falsifiable_prediction
- metric: against dr40_ownT_s100, low-Ri share down 15-30 % at 1-3 and 6-12 km; shear ratio 1-3 km from about 1.14 to 1.00-1.07; spread down .5-3 %; wind CRPS within .3 %
- flight: layer shear and turbulence proxies a climbing vehicle meets at 1-12 km
- why: the target itself moves by these amounts (51 to 35, 20 to 14 per 1000; shear 1.21 to 1.00) and the present net copies half to two thirds of the target's excess

## 8. discriminating_screen_2019_21
- data: b5, raw members, 2019-21, paired with dr40_ownT_s100, same seed 100
- hours: 0.5 for bench and scores after the fine-tune (the target screen is already done)
- pass: low-Ri share down by 15 % or more at both 1-3 and 6-12 km with paired station range below 0; no u, v or T CRPS cell over 1 % worse with range clear of 0; shear ratio not under .95 in any layer 1-12 km; share outside 5-95 % up by no more than .02 in any layer
- fail: any of these missed. If only the shear or miss guard fails, one half-strength arm (depart_scale = 0.5); otherwise stop

Cause: a patch for an older, smoother net stayed in the recipe.
Test after the cheap screen: seeds 200 and 300, then the shadow card and new stations b5n.
Ceiling/cost/risks: only small-scale wind is improved, no CRPS gain is promised. Cost equals one dr.40 fine-tune. Main risk: 12-18 km is already narrow (u spread/error .90) and loses up to another 1 %; the anchor sets that layer, not this arm.
Toy check: checks A and B in the answer (analog ensembles, target forms).
Not checked: no net was trained; the prediction for the net assumes it follows its target as mr16_s100 does.


# Part 2: crucible on `layer-cross-score`

**1. Answer.** The design changes: **drop g(lat)**. The score needs no latitude and no sign, and it cannot push a false tie. No conflict with `lw3`. The fine-tune target already holds the full tie, with or without own T.

**2. Evidence**

*(1) Is g a problem?* The term is a fair CRPS of fixed linear sums, so its minimum is the true distribution for any g. A wrong g only makes it less sensitive. A sign flip just swaps the sum with the difference. Tie of the ERA5 base target (60,000 rows 1991-2018, about 10-degree x month means), v 0-1 with T 0-1, DJF / JJA:

| 60-90S | 40-60S | 25-40S | 10-25S | 10S-10N | 10-25N | 25-40N | 40-60N | 60-90N |
|---|---|---|---|---|---|---|---|---|
| -.16/-.32 | -.34/-.46 | -.28/-.22 | -.12/+.03 | -.12/-.02 | +.04/+.03 | +.05/+.05 | +.33/+.10 | +.23/+.19 |

So g was a poor shape: it says full tie at 25-40N, where the target has +.05. With g = 1 everywhere:
- Linear generator, two hemispheres, 120 small CPU steps, start = members of mr16_base2: gradients with and without the sign have cosine .996; end ties are equal within .01 (N +.16 / +.16, S -.28 / -.28; target +.14 / -.29).
- Target with the tie removed (T shuffled within the hemisphere): the term leaves ties of -.03 to +.04. No false tie.

*(2) Tie in the fine-tune target.* Signed v-T 0-1 km poleward of 25 deg: +.207 with today's T, +.207 with own T (ERA5 base target +.190). v 1-5 with T 0-1: +.207 and +.207. dr.40 will neither help nor harm it. The nets do not learn it, on b5 poleward of 25 deg:

| v 0-1 with T 0-1 | north | south |
|---|---|---|
| mr16_base / base2 | +.07 / +.08 | -.03 / -.03 |
| mr16_s100 / s200 | +.10 / +.08 | -.05 / -.00 |
| lw3 / siteT10_lw3 | +.09 / +.08 | +.08 / +.02 |

The south is the gap. `lw3` does not close it.

*(3) Conflict with `lw3`?* Gradient cosine lw3 : cross = **+.20** (T part +.29), level CRPS : cross +.44, level : lw3 +.66. In the short run, both together reach the same v-T ties as cross alone and the same T links as lw3 alone. One warning, from lw3 and not from the cross term: in the south the T 5-10 / 12.5-17 link goes to -.22 against -.06 in the target.

*(4) Lines for `tempest/generator/train.py`.*

After `layer_score` (l.496):
```python
LAYER_CROSS = (("v", 0, 1000, "T", 0, 1000), ("v", 1000, 5000, "T", 0, 1000), ("u", 5000, 12000, "T", 1000, 5000))


def layer_cross_matrix(z, heights=HEIGHTS):
    """(6, n_prof) rows on standardised profiles: per pair a + b and a - b, each layer mean / its std in z (N, n_prof).
    The variances of sum and difference together fix the covariance, so no latitude or sign is needed."""
    h, n = np.asarray(heights, np.float64), len(heights); rows = []
    for va, a0, a1, vb, b0, b1 in LAYER_CROSS:
        r = np.zeros((2, z.shape[1]))
        for k, (v, lo, hi) in enumerate(((va, a0, a1), (vb, b0, b1))):
            w = (h >= lo) & (h <= hi); i = PROFILE.index(v) * n; r[k, i:i + n] = w / w.sum()
            r[k] /= (z @ r[k]).std()
        rows += [r[0] + r[1], r[0] - r[1]]
    return np.stack(rows)
```
Defaults, beside `layer_weight` (l.184): `layer_cross_weight=0.0,`. Add `"layer_cross_weight"` to `PROFILE_ONLY` (l.775).

Set-up, before `del ph, tref`:
```python
    if cfg["layer_cross_weight"] and n_prof:
        if cfg["ft_anchor_pair"]:
            raise ValueError("layer_cross_weight cannot be used with ft_anchor_pair")
        lc_A = torch.tensor(layer_cross_matrix((ph[:, :n_prof] - pm[:n_prof].cpu().numpy()) / ps[:n_prof].cpu().numpy()), dtype=torch.float32, device=device)
```
Loss, after the `layer_weight` block (l.1344):
```python
        if cfg["layer_cross_weight"] and n_prof:
            yl = x_data.get("y_layer"); yl = y if yl is None else yl
            loss = loss + cfg["layer_cross_weight"] * afcrps(s[..., :n_prof] @ lc_A.T, yl[..., :n_prof] @ lc_A.T, cfg["crps_alpha"])
```
l.1739: `if anchor is not None and (cfg["layer_weight"] or cfg["layer_cross_weight"]):`

Weight **.6**: this mean runs over 6 rows, so .6 equals the .3 of my first formula (.3 x (plus + minus)). The pooled layer sd (T .43 within a cell against 1.00 pooled) costs little: end ties south -.20 pooled, -.23 with within-cell sd, target -.27.

Test (fails if a row, a sign or the pairing is wrong):
```python
def test_layer_cross_prefers_the_true_tie():
    n = len(HEIGHTS)
    def draw(shape, rho):
        a = torch.randn(*shape, 1); x = torch.zeros(*shape, 4 * n)
        x[..., n:2 * n] = a; x[..., 2 * n:3 * n] = rho * a + (1 - rho ** 2) ** .5 * torch.randn(*shape, 1); return x
    A = torch.tensor(layer_cross_matrix(np.random.default_rng(0).standard_normal((500, 1)) * np.ones(4 * n)), dtype=torch.float32)[:4]   # the two v-T pairs
    for rho in (.5, -.5):
        torch.manual_seed(0); y = draw((20000,), rho) @ A.T
        L = {r: float(afcrps(draw((20000, 4), r) @ A.T, y, 1.0)) for r in (-.5, 0.0, .5)}
        assert min(L, key=L.get) == rho and L[0.0] > L[rho] + .005
```
I ran the matrix function and this check inline with one shared generator: tie +.5 scores .8148 / .7788 / **.7605**, tie -.5 scores **.7629** / .7767 / .814 (members at -.5 / 0 / +.5). Level CRPS alone gives .283 / .281 / .282, so it is blind to the tie. The test file, the set-up lines and the loss lines have not been run in `train.py`. Bit for bit at the default follows from the `if` guards; `tests/test_v3_resume.py` should confirm it.

**3. What could make it wrong.** A linear generator with 32 numbers learns a tie easily; the real net has not learned it from a fine-tune target that holds it, so a weak response is possible. dr.37 (tie term) closed only a third in the fine-tune; this one belongs in the base from step 0.

**4. Next experiment.** `mr33_siteT10_lw3` + `layer_cross_weight = 0.6`, base seed 1, rule as in task_007: signed tie up by .10 or more with range above 0; each hemisphere up, south by .05 or more; T links not weaker by over .05; no other cell over 1 % worse with range clear of 0. Then the second base seed. After a FAIL do not raise the weight; go to sl.02.

# Part 3: two leftovers

**1. Answer.** (1) 15-18 km link: about half the target (ERA5 is too tied), half the net, and the anchor then locks it. A split top layer can fix only the net's half. (2) Calm at 10 m: place, not rounding and not loss. Retire it as a net cell.

**2. Evidence**

*(1) T link within 30 deg.* Targets: 40,000 rows 2005-18, point x month anomalies. Nets: b5, 16 stations, spread within the case.

| | 15 with 18 km | 14 with 17 km | 12.5-16 with 16.5-18 |
|---|---|---|---|
| ERA5 at the sites | +.54 | +.14 | +.42 |
| ERA5 + today's bank, base recipe | +.19 | +.07 | +.24 |
| ERA5 + siteT10 bank, base recipe (= base target) | +.24 [.22, .26] | +.07 | +.30 |
| own balloon T | **+.08** [.05, .11] | +.03 | +.18 |
| siteT10_lw3 / second seed | +.41 / +.38 | +.21 / +.29 | +.41 / +.42 |
| mr16_s100 / s200 (fine-tuned) | +.46 / +.52 | +.53 / +.53 | +.60 / +.59 |

- Target: base target +.24 against balloons +.08, a gap of .16 that no loss can close.
- Net: +.38 to +.41 against its target +.24, a gap of about .14-.17. A split layer (12.5-16, 16.5-18, sum and difference) acts here only, and only in the base.
- Anchor: above 11 km the fine-tune copies a base member, so it cannot learn the balloon value.
- The balloon value depends on the reference: +.08 here, +.03 on b5 about station means, +.21 in `v3_tlink_read.py`. Read the direction, not the last digit.

*(2) Calm share (< 2 m/s, b5).* Balloons .281, mr16_s100 .216.
- Rounding: speeds are not on a coarse grid (commonest value 1.2 % of cases, exact zero .7 %). Rounding the members lowers their calm share: whole m/s .134, whole knots .182. So rounding would hide calm, not create it.
- Without the seven known stations: balloons .198, members .187 (stations with 10 or more cases). Most of the gap is those seven.
- The data hold it: the fine-tune targets near those stations are calm in .73, .75, .72, .62, .47, .22, .80 of rows (order KSM00047155, INM00042182, CIM00085586, USM00072233, USM00070361, SAM00040394, RSM00024688). The net gives .36, .46, .43, .30, .28, .26, .49 there, up from .28, .42, .37, .21, .22, .27, .51 in the base.
- Reading: `ignore_inputs` hides lat and lon, so the net cannot single out a sheltered valley site and answers with the mean of similar places.

**3. What could make it wrong.** 16 tropical stations only. The base target is rebuilt at balloon sites with the base recipe for T (x1.4, probability .7, `configs/rebuild/i5e_base.toml:50-60`); the base trains on points everywhere, so its own link may differ. The nearest training point lies .05-.13 deg from each calm station. That the net lacks the site information is my inference from the pattern, not a test.

**4. Next experiments**
- *T link:* no split-layer run now; its ceiling is about .15, and the anchor question decides more. If dr.40 passes, test the anchor instead: dr.40 config with `ft_anchor_vars = ["u", "v"]`, so own T teaches the top. No config in `configs/rebuild` has tried this. Rule: 15-18 km link within 30 deg down by .15 or more with paired station range below 0; no T cell over 1 % worse with range clear of 0, polar T 12-18 km named apart (the anchor came in for the upper tails); p18/p1 error over spread not further from 1 by over .05. Fail = keep the anchor on T.
- *Calm:* no run. Report the cell with and without the seven stations and send the repair to the site blend (s1.209), which knows the site's past.

# Not checked
No net was trained and no repo script was run. 2022-23 was not touched. Check A's belts use few tropical sites. The toy runs are linear and short.
