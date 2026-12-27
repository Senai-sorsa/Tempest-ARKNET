# Answer to task_057

answered 2026-12-26 05:21; check it before use

# task_057: stable law only above 1 km

## 1. Answer
**PASS: keep `dr25_stlaw_s101` as queued, do not cancel or change it.** (1) No kink and no false layer at 1 km, only a jump in the unstable share. (2) The law does make the best raw steps wider and pushes more of them below 0, but it stops at a finite point; the 6-11 km line is the one at risk.
(3) Yes, the law should also start at 300 m, as the second variant after seed 101. Never below 300 m.

Strongest objection: the target still holds 23-52 unstable layers per 1,000 at 3-11 km. The law limits the output; it does not repair the target.

## 2. Evidence
All on 2019-21 b5 balloons (1,538 cases, 40 members, raw), law put on the finished `b5_mr33_siteT10_lw3` without training, unless marked. Margin = dT/dz + 9.76 K/km; below 0 = unstable.

**(1) Seam**

| Layer bottom, m | 500 | 750 | 1000 | 1250 | 1500 | 2000 |
|---|---|---|---|---|---|---|
| unstable per 1,000, balloons | 26.7 | 11.7 | 13.7 | 7.2 | 4.6 | 6.5 |
| base | 122.6 | 86.8 | 62.9 | 49.2 | 28.5 | 29.4 |
| law above 1 km | 122.6 | 86.8 | 25.0 | 21.1 | 15.3 | 15.4 |
| margin sd K/km, balloons | 6.10 | 5.44 | 4.60 | 4.47 | 3.28 | 2.95 |
| base | 5.78 | 4.66 | 4.11 | 3.79 | 2.90 | 2.75 |
| law above 1 km | 5.78 | 4.66 | 3.80 | 3.48 | 2.71 | 2.60 |

- Mean margin at 1000-1250 m: 5.07 -> 5.15 K/km, so no mean kink.
- Steps on both sides of 1 km: correlation .39 -> .40 (balloons .45), rms difference 4.88 -> 4.70 K/km (balloons 5.32). A false layer would raise the second number.
- What is visible: the unstable share drops 87 -> 25 across the seam; balloons are flat there (12 -> 14). The error sits below the seam.
- Cost: the law takes 5-8 % off a margin sd that is already below the balloons at 1-2.5 km. The rule reads T step sd only at 3-6 km (line 4), so read 1-3 km too, report only.

**(2) Raw steps pushed below 0**

- The output is below 0 exactly when the raw margin after closure is below **-2.8 K/km** (d 1, slope .02). So "N2 below 0" of the trained net already is the share of raw steps below -2.8. Nothing far below can hide from line 1.
- The gradient factor is .51 at 0, .066 at -3 and .02 far below. A raw step of -6 gives an output of only -.12 K/km, so the count sees it but its size looks harmless.
- Toy fit: 12,000 ERA5 columns 1991-2018 plus the `siteT10` departures (probability .7, factor 1.4 as in `i5e_base`). For each layer one global distribution (normal, or Student t 4) was fitted to the target margins by CRPS, with and without the law:

| Layer bottom, km | target < 0 per 1,000 | raw < 0: no law -> law | output < 0 with law | raw sd: change | CRPS change |
|---|---|---|---|---|---|
| .3 | 202 | 248 -> 325 | 188 | +24 % | +1.1 % |
| .5 | 157 | 198 -> 260 | 112 | +19 % | +.5 % |
| 1 | 83 | 100 -> 118 | 28 | +6 % | +.2 % |
| 3 | 23 | 12 -> 15 | 0 | +3 % | +.1 % |
| 5 | 24 | 22 -> 32 | 0 | +6 % | 0 |
| 7 | 45 | 58 -> 82 | 2 | +10 % | -.1 % |
| 9 | 52 | 128 -> 190 | 48 | +22 % | -1.1 % |
| 11 | 43 | 145 -> 200 | 85 | +17 % | -1.5 % |

  (normal fit; t gives 8 / 8 / 18 / 62 / 95 output < 0 at 3 / 5 / 7 / 9 / 11 km)
- Reading: the push is real (raw share below 0 grows by a fifth to a half) and finite. At 3-6 km the law wins easily. At 9-11 km it is weakest. The untrained law gave 14.9 at 6-11 km (task_054) against the limit of 19, so there is little room.
- One global distribution is much wider than the net's own per case. Use the table for direction, not as a forecast of the count.

**(3) Start at 300 m** (300 m as an extra block edge for the law only)

| Unstable per 1,000 | 200-300 m | 300-500 m | 500-1000 m |
|---|---|---|---|
| below 0: balloons / base / law from 300 m | 174 / 183 / 183 | 81 / 160 / 117 | 19 / 105 / 96 |
| below -1 K/km: balloons / base / law from 300 m | 64 / 138 / 138 | 24 / 113 / 34 | 4 / 66 / 34 |
| day 11-17 h, below 0 | 349 / 257 / 257 | 214 / 232 / 180 | 43 / 138 / 142 |
| day 11-17 h, below -1 | 167 / 198 / 198 | 79 / 172 / 65 | 7 / 89 / 65 |
| night, below -1 | 8 / 93 / 93 | 0 / 74 / 18 | 2 / 51 / 18 |

- T step CRPS -3.3 % at 300-500 m and -.5 % at 500-1000 m; T level cost at most +.05 %.
- Real afternoon layers stay: 65 strong ones per 1,000 at 300-500 m by day, balloons 79.
- It is not a full cure of iss.16: 500-1000 m keeps 34 strong layers against 4.
- Starting at 200 m costs +.09 % T level CRPS and cuts daytime strong layers at 200-300 m to 62 against 167 real ones. Starting at 10 m raises the count at 10-200 m from 205 to 245, the effect you saw. Strong ones there fall (171 -> 139): the closure spreads the heat over many weakly unstable layers. Your 1 km limit was right for the ground.
- Count below -1 K/km for this block. Below 0 the law leaves many layers at -.01 to -.1 K/km, which inflates that count.

## 3. What could make it wrong
- Every law number is on an untrained transplant. Training can win back spread or push harder.
- The toy fits one layer at a time and ignores the closure, the T step loss and the noise head.
- Day / night uses local solar hour at 44 stations. The day sample is small above 500 m.
- Not checked: other seeds of the 300 m start, the effect on low Ri at 300-1000 m, the masts.

## 4. Next experiment
**A. After `dr25_stlaw_s101`, no new job.** The rule of 0xc0 stays as written. Two report-only reads from the b5 file:
1. Share of margins below -1 K/km at 1-3, 3-6, 6-11 km. The untrained law gives about 1 at 1-3 km.
2. Raw width: invert the law on the members and compare the sd with the same inversion of the law put on the reference. Above 1.3 at 6-11 km = the net pushes around the law (the toy expects at most 1.25).
```python
f = lambda x: .02*x + .98*np.logaddexp(0, x)      # K/km
g = np.linspace(-60, 200, 200001); raw = np.interp(margin, f(g), g)   # contains the closure shift
```
If line 1 misses only at 6-11 km and read 2 is above 1.3, do not tune the slope or d. The cause is then the target, and the next arm is the factor 1.4 or pick 8 together with the law.

**B. `dr25_stlaw300_s101`, only if lines 1 and 2 of A pass.** Same config plus `stable_law_zmin = 300`. Copy the six rows of `dr25_stlaw_s101_*` with new names. About the same GPU time and disk as that arm.

Rule, written before any run (b5 2019-21, raw, against `b5_mr33_siteT10_lw3`):
1. Margin below -1 K/km at most 45 per 1,000 at 300-500 m (base 113) and at most 45 at 500-1000 m (base 66).
2. Real layers kept: by day (11-17 h) at 300-500 m at least 48 per 1,000 below -1 (60 % of the balloons' 79).
3. T step CRPS at 300-500 m at least 1.5 % better, range clear of 0.
4. No Rule S cell more than 1 % worse with a clear range, also against `_b2`.
5. Unstable share at 10-300 m within 10 % of the reference.
6. Lines 1 and 2 of 0xc0 still hold.

All six: seed 202. Line 2 missed: stop, the law eats real layers. Line 1 or 3 missed: stop, iss.16 stays with the target.

**Opt-in patch for B, not applied and not run:**
```diff
--- tempest/generator/ashl.py   (ThermoChart.__init__)
+        self.k = [float(x) for x in HEIGHTS].index(float(kw.get("stable_zmin", 1000.0)))
--- tempest/generator/ashl.py   (ThermoChart.forward, if self.stable)
-                k = self.ix[ANCHORS.index(1000)]
+                k = self.k
-                up = stable_law(..., dz, [i - k for i in self.ix if i >= k]) - GAMMA_D * dz
+                up = stable_law(..., dz, [0] + [i - k for i in self.ix if i > k]) - GAMMA_D * dz
--- tempest/generator/train.py  (defaults, after stable_law)
+                stable_law_zmin=1000.0,     # dr.25: lowest height (m, a model height) the law acts on; an extra block edge
--- tempest/generator/train.py  (after model_kw["chart"]["stable"] = True)
+            if float(cfg["stable_law_zmin"]) != 1000.0:
+                model_kw["chart"]["stable_zmin"] = float(cfg["stable_law_zmin"])
```
With the default the block list is the same as today, so old checkpoints and the golden tests should stay bit-identical. Test to add: `stable_zmin=300` leaves T steps below 300 m equal and keeps the 300-1000 m thickness. A height that is not a model height raises an error by itself (`index`).
