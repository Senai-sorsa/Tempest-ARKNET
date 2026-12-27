# Answer to task_082

answered 2026-12-26 15:23; check it before use

## 1. Answer
(A) passes the limit too often because real roughness changes from sounding to sounding and layer to layer, and a table with one fixed size cannot do that. No Gaussian version reaches 10 % (best .11 to .19, even with the spread of fc.03 added).
fc.03 is not needed for it. (A) plus a random size per height block ("patches") gives .056 (0-12 km) and .076 (0-18 km) in a dry run on four months of 2021 through the real `sample()`, with shear CRPS 16 % and 34 % better. It is a changed candidate, so it needs its own registered row.
Patch, judge, 3 queue rows and tests are ready: peak 0.46 GB for the judge, 1.07 GB for the fit, about 1 h per year. No score on 2022 was made.

## 2. Evidence

**Why (A) passes the limit (step 1).** 2021 balloons, two halves of the stations in turn (a table never sees the stations it is tested on), u and v only, 100 members, 4,000 soundings. Share above the members' 95 % limit, 0-12 km / 0-18 km:

| version | day 5 | day 8 | day 10 |
|---|---|---|---|
| served | .360 / .512 | .324 / .466 | .260 / .400 |
| A: balloon table per zone | .182 / .214 | .221 / .264 | .167 / .195 |
| A + mean error removed | .181 / .213 | .219 / .262 | .165 / .190 |
| A + spread corrected (what fc.03 would add) | .142 / .162 | .161 / .188 | .113 / .126 |
| A + both | .141 / .162 | .160 / .187 | .110 / .123 |
| real error profiles of other stations, served spread | .079 / .096 | .090 / .112 | .057 / .072 |
| the same, spread corrected | .054 / .062 | .055 / .063 | .034 / .036 |
| **A + patches** (3,000 soundings) | **.079 / .098** | **.094 / .126** | **.065 / .080** |

- Missing roughness: repaired by the table. It takes the largest single part (served to A).
- Mean error: nothing (.001 to .005).
- Too small spread: .04 to .08. **Without a change of shape, fc.02 with fc.03 still misses 10 %.**
- Tails: .08 to .15, the largest part of what is left. Kurtosis of the height steps is 5 to 17 (a Gaussian has 3). The log size of the steps differs with sd .4 to .7 between layers, and layers of one sounding are tied (.1 to .47).
- Place: 8 to 16 % of the variance of a sounding's log roughness lies between stations. Not the main cause.

**Dry run of the judge** through the real `sample()` with the served balloon layers on. Fit 2016-2020 on half of the stations, judged on the other half (511 stations), January, April, July, October 2021, days 5, 8, 10 for the scores, 10 dates, about 6,000 soundings. Change in fair CRPS against served, 95 % range:

| arm | shear 0-12 km | above limit | shear 0-18 km | above limit | worst layer mean or strongest wind |
|---|---|---|---|---|---|
| served | 0 | .321 | 0 | .451 | |
| A | -12.4 % [-14.7, -10.1] | .173 | -31.3 % [-33.1, -29.7] | .202 | +.11 % |
| B | -12.7 % [-15.1, -10.4] | .168 | -23.5 % [-25.3, -21.8] | .272 | +.03 % |
| mirror | -.2 % | .319 | -2.0 % | .438 | +.03 % |
| A + mirror | -11.9 % [-14.2, -9.7] | .174 | -30.8 % [-32.5, -29.1] | .204 | +.11 % |
| B + mirror | -12.7 % [-15.1, -10.1] | .165 | -23.9 % [-25.7, -22.0] | .257 | +.04 % |
| **A + mirror + patches** | **-16.5 % [-18.5, -14.2]** | **.056** | **-34.1 % [-35.6, -32.5]** | **.076** | +.34 % |
| B + mirror + patches | -17.8 % [-19.9, -15.8] | .050 | -29.5 % [-31.2, -27.5] | .107 | +.48 % |

Only A + mirror + patches meets all three lines of fc.02. A and B as registered meet the CRPS and harm lines and miss the limit. Patches also mend the lower side: soundings below the members' 5 % limit go from .18 (A) to .06.

**fc.06, v-T tie at 0-2 km** (balloon / served / mirror / A + mirror / A + mirror + patches):

| | cases | balloon | served | mirror | A + mirror | + patches |
|---|---|---|---|---|---|---|
| days 1-3 north | 1,529 | .115 | -.011 | .068 | .089 | .091 |
| days 1-3 south | 156 | .174 | .005 | .074 | .094 | .099 |
| days 4-6 north | 1,529 | .285 | -.012 | .218 | .244 | .245 |
| days 4-6 south | 156 | .195 | -.003 | .214 | .239 | .237 |
| days 7-10 north | 3,058 | .324 | .000 | .312 | .324 | .324 |
| days 7-10 south | 312 | .336 | -.005 | .312 | .324 | .329 |

The mirror repairs the tie. The .5 % harm line is met by every arm. **The .05 line depends on how it is read, and the plan does not say.** The judge takes the strict reading (every lead group in each hemisphere) and all arms miss it (mirror by .017 at days 4-6 north; the south has only 156 cases there, so its tie is uncertain by about .08). Averaged over leads, weighted by cases, mirror is .03 off in both hemispheres and A + mirror + patches .02, which would pass. Please fix the reading in the plan **before** the full-year rows run; the JSON holds all six numbers and the case counts.

**The patch.** `set_ties(table, rough=None|"A"|"B", mirror=False, patches=False)`; each switch works alone, and all are off by default.
- Off: output bit for bit as before (tested). On: `sample()` adds the flag `modeF-ties-<name>`. RH keeps its bits in every arm (checked over all 68,096 calls).
- The new u, v, T noise is rotated to stay as close as possible to the served noise, because RH is tied to it. Without the rotation the T-RH tie at one height changes by .14 to .18, with it by about .04.
- Tables carry their fit years and the bundle's hash. A table from another bundle, mix bundles, and "B" without the reported spread are refused.
- `sample_places()` of the fc.01 patch works together with it.

**Cost, measured.** Judge: 133 to 180 s per month with 4 leads, 0.46 GB. With 6 leads and 12 months about 50 min (estimate). Fit 2016-2020: 4 to 6 s per month of data, 1.07 GB. All on 4 CPU threads, so it fits beside a GPU training.

**Checks.** Both blocks apply cleanly with `patch -p1` on a fresh LF copy of the tree that already has the fc.01 patch. 31 tests pass there (new file, fc.01 tests, `test_global_forecast.py`). The 3 rows pass `validate_queue.py`. The working file may have CRLF line ends: use `git apply --ignore-whitespace` (not run by me).

## Block A: apply first (`tempest/output/global_forecast.py`)

```diff
--- a/tempest/output/global_forecast.py
+++ b/tempest/output/global_forecast.py
@@ -74,6 +74,52 @@
     return R
 
 
+# V3 fc.02 + fc.06 (opt-in, GlobalForecast.set_ties): the ties of u, v, T inside a column, from a table file written by
+# scripts/global/v3_fc02_rough_judge.py fit (balloons minus forecast, fit years and fit stations inside the file). RH is never touched.
+NT = 3 * NH                                     # the columns u, v, T
+TROPICS = 23.5                                  # deg; zones of the tables: 0 tropics, 1 north, 2 south, 3 = 1 and 2 together with poleward v
+
+
+def tie_zone(lat):
+    return 0 if abs(lat) < TROPICS else 1 if lat > 0 else 2
+
+
+def nearest_corr(c):
+    """Symmetric (k, k) with a few bad ties -> a positive definite correlation matrix (small eigenvalues raised to 1e-4)."""
+    w, q = np.linalg.eigh((c + c.T) / 2)
+    c = (q * np.maximum(w, 1e-4)) @ q.T
+    d = np.sqrt(np.diag(c))
+    return c / d[:, None] / d
+
+
+def size_normals(seed, shape):
+    """The extra N(0, 1) numbers of the patches, on their own stream, so that the seed's other numbers stay the same."""
+    return np.random.default_rng(None if seed is None else [*np.atleast_1d(seed).tolist(), 2]).standard_normal(shape)
+
+
+def column_ties(table, served, group, lat, rough=None, mirror=False, noise_share=None):
+    """V3 fc.02 / fc.06: correlation (NT, NT) of u, v, T for one place. served = the bundle's (D, D) for this lead bin, group = lead group 0-2.
+    rough "A": balloon residuals of this lead group and zone. "B": forecast error with the served ties plus balloon noise with its own ties,
+    noise_share (NT,) = noise sd / total sd. None: the served ties. mirror (fc.06): outside the tropics the ties of v come from both hemispheres
+    pooled on poleward v and change sign in the south; for "A" the whole table is that pooled one."""
+    z, iv = tie_zone(lat), slice(NH, 2 * NH)
+    pole = np.ones(NT); pole[iv] = -1.0 if z == 2 else 1.0
+    pooled = table["ties"][group, 3] * pole[:, None] * pole
+    if rough == "A":
+        return pooled if mirror and z else np.asarray(table["ties"][group, z], float)
+    c = np.array(served[:NT, :NT], float)
+    if mirror and z:
+        own = c[iv, iv].copy()
+        c[iv], c[:, iv] = pooled[iv], pooled[:, iv]
+        c[iv, iv] = own                          # v with itself has no sign: as served
+        c = nearest_corr(c)
+    if rough == "B":
+        w = np.clip(np.asarray(noise_share, float), 0, 1)
+        a = np.sqrt(1 - w ** 2)
+        c = c * a[:, None] * a + table["noise"] * w[:, None] * w
+    return c
+
+
 def _utc(t):
     if isinstance(t, str):
         t = datetime.fromisoformat(t)
@@ -204,6 +250,8 @@
 
 
 class GlobalForecast:
+    ties = None   # V3 fc.02 + fc.06, opt-in: set_ties()
+
     def __init__(self, bundle="models/global/modeF_v1", override=False):
         import onnxruntime as ort
         j = lambda f: os.path.join(bundle, f)
@@ -239,6 +287,48 @@
         if self.mix and (self.s150 is not None or self.t10e is not None or self.gx1):
             raise SystemExit(f"{bundle}: the 0ot layers are not defined for mix bundles")
 
+    def set_ties(self, table=None, rough=None, mirror=False, patches=False):
+        """V3 fc.02 + fc.06 (opt-in): ties of u, v, T inside a column, see column_ties(); mean, spread and RH stay as served, bit for bit.
+        table: npz of v3_fc02_rough_judge.py fit. rough: None, "A" or "B". mirror: fc.06. patches: the noise gets a random size per member that
+        varies with height (rough and smooth layers, mean square 1, so every tie and spread stays the same). All off = served, bit for bit."""
+        if rough not in (None, "A", "B"):
+            raise ValueError(f"rough {rough!r}: None, 'A' or 'B'")
+        if not (rough or mirror or patches):
+            self.ties = None
+            return self
+        if self.mix:
+            raise SystemExit("set_ties is not defined for mix bundles")
+        if rough == "B" and self.rep_sd is None:
+            raise ValueError("rough 'B' needs a bundle with rep_sd (the balloon noise)")
+        if isinstance(table, (str, os.PathLike)):
+            with np.load(table) as t:
+                table = {k: t[k] for k in t.files}
+        if table is None or table["ties"].shape != (3, 4, NT, NT) or table["noise"].shape != (NT, NT) or table["size"].shape != (3, 4, NH, NH):
+            raise ValueError("set_ties needs a table file of v3_fc02_rough_judge.py fit")
+        if str(table["bundle_sha256"]) != self.sha256:
+            raise ValueError("this table was fitted for another bundle (its residuals are in units of that bundle's spread)")
+        self.ties = dict(table=table, rough=rough, mirror=bool(mirror), patches=bool(patches), chol={})
+        self.ties["name"] = "+".join([f"fc02{rough}"] * bool(rough) + ["fc06-mirror"] * bool(mirror) + ["fc02-patches"] * bool(patches)) + f"-fit{table['years']}"
+        return self
+
+    def _column_noise(self, e, size, b, lat, sd):
+        """(n, NT) noise of u, v, T with the ties of set_ties(); e (n, NT) and size (n, NH) independent N(0, 1), sd (D,) from correct()."""
+        t, g, zone = self.ties, max(b - 1, 0), tie_zone(lat)
+        L, Q = t["chol"].get((b, zone), (None, None))
+        if L is None:
+            share = self.rep_sd[:NT] / sd[:NT] if t["rough"] == "B" else None
+            L = np.linalg.cholesky(column_ties(t["table"], self.C[b], g, lat, t["rough"], t["mirror"], share) + 1e-6 * np.eye(NT))
+            U, _, V = np.linalg.svd(L.T @ self.chol[b][:NT, :NT])   # the rotation of e that brings the new normals closest to the served ones,
+            Q = U @ V                                               # so that RH, which keeps its numbers, also keeps its tie with T and wind
+            if share is None:                    # "B" depends on the case
+                t["chol"][b, zone] = L, Q
+        e = e @ Q.T
+        if t["patches"]:                         # log-normal size with E size^2 = 1, the same for u and v; T stays Gaussian
+            K = np.asarray(t["table"]["size"][g, 3 if t["mirror"] and zone else zone], float)
+            s = np.exp(size @ np.linalg.cholesky(K + 1e-6 * np.eye(NH)).T - np.diag(K) - 1e-6)
+            e[:, :NH] *= s; e[:, NH:2 * NH] *= s
+        return e @ L.T
+
     def correct(self, fc, lat, lon, oro, valid, lead_h):
         """fc (D,) -> mu, sd (D,) of the residual (truth - forecast), the training input recipe."""
         r = dict(fc=fc[None], lat=np.array([lat]), lon=np.array([lon]), oro=np.array([oro]),
@@ -278,7 +368,8 @@
         a bundle without gx1, leaves the output as before.
         daci (V3-07, opt-in): a tempest.calibrate.daci.DelayedACI; u, v, T members are scaled about their mean by its scale
         for this lead bin and run start (outcomes known by then). info["daci_lead_bin"] is the bin to observe() under.
-        eps (V3 fc.01, for sample_places): (n, D) independent N(0, 1) numbers to use instead of the seed's own."""
+        eps (V3 fc.01, for sample_places): (n, D) independent N(0, 1) numbers to use instead of the seed's own; (n, D + NH) with the patches
+        of set_ties() on."""
         from tempest.geo.statics import statics
         from tempest.forecast.modeF_global_eval import lead_bin_index
         t = _utc(when)
@@ -306,7 +397,12 @@
         mu, sd = self.correct(fc, lat, lon, oro, np.datetime64(t_hr, "h"), lead_h)
         rng = np.random.default_rng(seed)
         b = int(lead_bin_index(np.array([round(lead_h / 24)]))[0])
-        z = (rng.standard_normal((n, D)) if eps is None else eps) @ self.chol[b].T
+        e = rng.standard_normal((n, D)) if eps is None else eps[:, :D]
+        z = e @ self.chol[b].T
+        if self.ties:                            # fc.02 / fc.06: u, v, T only; RH keeps its served numbers
+            size = eps[:, D:] if eps is not None else size_normals(seed, (n, NH)) if self.ties["patches"] else None
+            z[:, :NT] = self._column_noise(e[:, :NT], size, b, lat, sd)
+            flags.append("modeF-ties-" + self.ties["name"])
         if self.mix:   # 0nx: per-column arm choice (seeded), same copula normals
             w = self.mix_w if "lead_hi" not in self.mix else self.mix_w[int(np.searchsorted(self.mix["lead_hi"], lead_h))]   # served <= 240 <= last edge
             x = (fc + mf.mix_draw([(m_[None], s_[None]) for m_, s_ in self.arms(fc, lat, lon, oro, np.datetime64(t_hr, "h"), lead_h)], w, m=n, seed=(seed, 1),
@@ -371,6 +467,8 @@
         order = np.argsort(first)                                                     # unique places in the order given
         first, back = first[order], np.argsort(order)[back.ravel()]
         e = np.random.default_rng(seed).standard_normal((len(first), n, D))           # block 0 = the numbers sample(seed) draws
+        if self.ties and self.ties["patches"]:                                        # the patch sizes are tied between places like the noise
+            e = np.concatenate([e, size_normals(seed, (len(first), n, NH))], -1)
         i0 = first[0]
         got = [self.sample(lats[i0], lons[i0], when, n=n, seed=seed, now=now, fetch=fetch, eps=e[0])]
         b = max(int(lead_bin_index(np.array([round(got[0][1]["lead_h"] / 24)]))[0]) - 1, 0)
```

## Block B: judge and tests (two new files)

```diff
--- /dev/null
+++ b/scripts/global/v3_fc02_rough_judge.py
@@ -0,0 +1,342 @@
+"""V3 fc.02 with fc.06: ties of u, v, T inside a forecast column (GlobalForecast.set_ties), fit of the table files and the judge with balloons. CPU.
+
+  fit    balloons minus the served mean, in units of the served spread, at half of the stations (crc32 of the id even), days 1-10, 2016..until ->
+         one npz per --until year: ties (lead group, zone, 132, 132), noise (balloon minus ERA5), size (how rough and smooth layers alternate).
+  judge  the real GlobalForecast.sample() (served balloon layers on) at the other half of the stations, days 4-10, one arm per switch setting.
+         --year 2022 needs the table fitted through 2021, --year 2021 the one fitted through 2020.
+RULES (V3_SPRINT_PLAN "Forecast-mode research", unchanged)
+  fc.02  largest 1 km shear, 0-12 and 0-18 km: CRPS >= 5 % better; 95 % limit passed in <= 10 % of soundings; no layer mean and no strongest wind
+         worse by > 1 %.
+  fc.06  v-T correlation (0-2 km, poleward v) within .05 of balloons in both hemispheres, days 1-3, 4-6, 7-10; no layer mean or shear worse than .5 %.
+"Worse" = centre above the limit. Intervals: whole valid times resampled. A pass needs the same sign on 2021 and 2022.
+  python scripts/global/v3_fc02_rough_judge.py fit --until 2020 2021 --tables DIR --out OUT.json
+  python scripts/global/v3_fc02_rough_judge.py judge --year 2021 --tables DIR --out OUT.json"""
+import argparse
+import json
+import os
+import sys
+import time
+import zlib
+
+import numpy as np
+
+sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
+sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
+import v3_fc01_places_judge as J                              # noqa: E402  (stores, balloons, document, CRPS: one copy)
+from tempest.forecast import modeF_global as mf               # noqa: E402
+from tempest.geo import global_store as gs                    # noqa: E402
+from tempest.output import global_forecast as G               # noqa: E402
+
+H, NH, NT = J.H, G.NH, G.NT
+J.LOW = np.arange(NH)                                         # all 44 heights here
+J.COL = {v: J.PROFILE.index(v) * NH + J.LOW for v in J.V}
+ARMS = {                                                      # name -> set_ties(...)
+    "served": {}, "A": dict(rough="A"), "B": dict(rough="B"), "mirror": dict(mirror=True), "A+mirror": dict(rough="A", mirror=True),
+    "B+mirror": dict(rough="B", mirror=True), "A+mirror+patches": dict(rough="A", mirror=True, patches=True), "B+mirror+patches": dict(rough="B", mirror=True, patches=True)}
+KM, TOP = [], []                                              # wind 1 km higher minus wind here
+for i_, h_ in enumerate(H):
+    if h_ + 1000 <= H[-1]:
+        j_ = int(np.searchsorted(H, h_ + 1000)); a_ = (h_ + 1000 - H[j_ - 1]) / (H[j_] - H[j_ - 1])
+        r_ = np.zeros(NH); r_[j_] += a_; r_[j_ - 1] += 1 - a_; r_[i_] -= 1
+        KM.append(r_); TOP.append(h_ + 1000)
+KM, TOP = np.array(KM), np.array(TOP)
+BANDS = {"0-2": (0, 2000), "2-6": (2000, 6000), "6-12": (6000, 12000), "12-18": (12000, 18000)}
+
+
+def fit_station(s):
+    return zlib.crc32(s.encode()) % 2 == 0
+
+
+def table_path(folder, until):
+    return os.path.join(folder, f"fc02_ties_2016_{until}.npz")
+
+
+def pair_corr(z):
+    """Correlation (k, k) of (n, k) with gaps: each pair from the rows that have both, then made positive definite."""
+    f = np.isfinite(z)
+    x, f = np.where(f, z, 0).astype(float), f.astype(float)
+    n = np.maximum(f.T @ f, 1)
+    m = (x.T @ f) / n                                         # mean of column i over the rows that have j
+    m2 = ((x ** 2).T @ f) / n
+    s = np.sqrt(np.maximum(m2 - m ** 2, 1e-12))
+    return G.nearest_corr(((x.T @ x) / n - m * m.T) / (s * s.T))
+
+
+def size_law(z, C):
+    """Covariance (NH, NH) of the log size of the noise in u, v, from the squares of the part of each height that the heights before it do not
+    explain: for a log-normal size with mean square 1, E[a^2 b^2] = exp(4 K). One number per distance in height steps. Heights 150 m to 16 km."""
+    k = np.arange(3, 40); c = np.r_[k, NH + k]
+    x = z[:, c]; x = x[np.isfinite(x).all(1)].astype(float)
+    y = np.linalg.solve(np.linalg.cholesky(C[np.ix_(c, c)] + 1e-6 * np.eye(len(c))), ((x - x.mean(0)) / x.std(0)).T).T
+    y = np.clip(y / y.std(0), -6, 6); y /= y.std(0)           # a few bad records must not set the law
+    e = (y ** 2).reshape(len(y), 2, len(k))
+    q = np.einsum("nai,nbj->ij", e, e) / len(e) / 4
+    q[np.diag_indices(len(k))] = (e[:, 0] * e[:, 1]).mean(0)  # same height: u with v, not u with itself
+    lag = np.abs(np.subtract.outer(k, k)); L = np.log(np.maximum(q, 1)) / 4
+    f = np.array([L[lag == d].mean() for d in range(30)]); f = np.r_[f, np.full(NH - 30, f[-1])]
+    w, v = np.linalg.eigh(f[np.abs(np.subtract.outer(np.arange(NH), np.arange(NH)))])
+    return (v * np.maximum(w, 0)) @ v.T, len(x)
+
+
+def served_stats(gf, fc, pts, oro, valid, lead):
+    """Served mean and sd (place, D) for many places: correct() + the balloon layers of apply_layers(), vectorised."""
+    X = mf.inputs(dict(fc=np.nan_to_num(fc), lat=pts["lat"], lon=pts["lon"], oro=oro, valid=np.full(len(fc), valid), lead_h=np.full(len(fc), lead)))
+    x = ((X - gf.xm) / gf.xs).astype(np.float32)
+    o = np.stack([s.run(None, {"x": x})[0] for s in [gf.sess, *gf.members]])
+    mu, sd = o[..., :mf.D] * gf.ys, np.exp(np.clip(o[..., mf.D:], -7, 5)) * gf.ys
+    mu, sd = mu.mean(0) + gf.rep_bias, np.sqrt((sd ** 2).mean(0) + mu.var(0) + gf.rep_sd ** 2)
+    zero, one = np.zeros((1, mf.D)), np.ones((1, mf.D))
+    m = np.stack([G.apply_layers(fc[p] + mu[p], sd[p], zero, gf.s150, gf.t10e)[0] for p in range(len(fc))])
+    return m, np.stack([G.apply_layers(zero[0], sd[p], one, gf.s150, None)[0] * (1 if gf.t10e is None else np.r_[np.ones(2 * NH), np.exp(gf.t10e[1]), np.ones(NH)]) for p in range(len(fc))])
+
+
+def fit_step(a, gf):
+    from tempest.geo.statics import statics
+    pts, idx, ids = J.places()
+    k = np.array([fit_station(s) for s in ids])
+    pts, idx, ids = {q: v[k] for q, v in pts.items()}, idx[k], ids[k]
+    oro = statics(pts["lat"], pts["lon"])["oro_m"]
+    zone = np.array([G.tie_zone(x) for x in pts["lat"]])
+    Z, N = [], []                                             # (year, group, zone per row, z), (year, noise)
+    for y in range(a.first, max(a.until) + 1):
+        bank = J.read_balloons(ids, y)
+        for mo in a.months:
+            ym, t0 = f"{y}{mo:02d}", time.time()
+            h = J.hres(ym, idx)
+            m, _ = mf.hres_month(h, pts, gf.r_mixed)
+            valid = np.asarray(h["valid"], "datetime64[h]")
+            t = np.unique(valid); t = t[np.isin(t.astype(int) % 24, (0, 12))]
+            if not len(t):
+                continue
+            era = J.era5(ym, pts, idx, oro, t)
+            ob = J.balloons(bank, oro, t, era).reshape(len(t), len(idx), NT)
+            use = np.isfinite(ob).sum(-1) >= 60
+            N.append((y, ((ob - era[..., :NT]) / gf.rep_sd[:NT])[use].astype(np.float32)))
+            top = h["z"][:, np.argmin(h["level"])] / 9.80665 - oro
+            for r in range(len(valid)):
+                L, i = int(h["lead_h"][r]), np.flatnonzero(t == valid[r])
+                g = [n for n, (lo, hi) in enumerate(J.GROUPS.values()) if lo <= round(L / 24) <= hi]
+                if not len(i) or not g or L % 24:
+                    continue
+                fc, _ = gs.profiles(m, pts, t=slice(r, r + 1), oro_m=oro)
+                fc = np.concatenate([fc[v][0] for v in J.PROFILE], -1).astype(np.float32)
+                p = np.flatnonzero(use[i[0]] & np.isfinite(fc).all(1) & (top[r] > H[-1]))
+                if len(p):
+                    mm, ss = served_stats(gf, fc[p], {q: v[p] for q, v in pts.items()}, oro[p], valid[r], L)
+                    Z.append((y, g[0], zone[p], ((ob[i[0]][p] - mm[:, :NT]) / ss[:, :NT]).astype(np.float32)))
+            print(ym, f"{time.time() - t0:.1f} s, peak {J.peak_gb():.2f} GB", flush=True)
+    os.makedirs(a.tables, exist_ok=True)
+    out = {}
+    pole = np.ones(NT, np.float32); pole[NH:2 * NH] = -1
+    for u in a.until:
+        ties, size, count = np.zeros((3, 4, NT, NT), np.float32), np.zeros((3, 4, NH, NH), np.float32), np.zeros((3, 4), int)
+        for g in range(3):
+            q = [r for r in Z if r[0] <= u and r[1] == g]
+            zn, z = np.concatenate([r[2] for r in q]), np.concatenate([r[3] for r in q])
+            for k in range(4):
+                x = z[zn == k] if k < 3 else np.concatenate([z[zn == 1], z[zn == 2] * pole])
+                C = pair_corr(x)
+                ties[g, k], count[g, k] = C, len(x)
+                size[g, k], used = size_law(x, C)
+                print(f"2016-{u} group {g} zone {k}: {len(x)} rows, {used} complete, size covariance at 0, 1, 2, 4, 8, 16 steps {size[g, k][10, [10, 11, 12, 14, 18, 26]].round(3)}", flush=True)
+        n = np.concatenate([r[1] for r in N if r[0] <= u])
+        path = table_path(a.tables, u)
+        if os.path.exists(path):
+            raise SystemExit(f"{path} exists, not overwritten")
+        np.savez_compressed(path, ties=ties, noise=pair_corr(n).astype(np.float32), size=size, rows=count, stations=ids, years=f"{a.first}-{u}", bundle_sha256=gf.sha256)
+        out[f"{a.first}-{u}"] = dict(file=path, rows=count.tolist(), noise_rows=len(n), stations=len(ids))
+    return dict(step="fit", months=a.months, tables=out)
+
+
+# ------------------------------------------------------------------------------------------------------------------- judge
+
+def outputs(x, f):
+    """x (..., NT), f (NT,) heights the balloon has -> {name: (...)}, only names the sounding covers to 80 %."""
+    u, v, T = x[..., :NH], x[..., NH:2 * NH], x[..., 2 * NH:]
+    fw = f[:NH] & f[NH:2 * NH]
+    out = {}
+    have = np.array([fw[np.abs(k) > 0].all() for k in KM])
+    sh = np.hypot(u @ KM.T, v @ KM.T)
+    for nm, top in (("shear 0-12", 12000), ("shear 0-18", 18000)):
+        if (have & (TOP <= top)).sum() >= .8 * (TOP <= top).sum():
+            out[nm] = sh[..., have & (TOP <= top)].max(-1)
+    for nm, top in (("strongest wind 0-12", 12000), ("strongest wind 0-18", 18000)):
+        if (fw & (H <= top)).sum() >= .8 * (H <= top).sum():
+            out[nm] = np.hypot(u, v)[..., fw & (H <= top)].max(-1)
+    gw = np.gradient(H)
+    for nm, (lo, hi) in {"0-12": (0, 12000), **BANDS}.items():
+        b = (H >= lo) & (H <= hi)
+        for c, q, ff in (("u", u, f[:NH]), ("v", v, f[NH:2 * NH]), ("T", T, f[2 * NH:])):
+            if (gw * (b & ff)).sum() >= .8 * (gw * b).sum():
+                w = gw * (b & ff)
+                out[f"mean {c} {nm}"] = q @ (w / w.sum())
+    return out
+
+
+def vt_pair(z, f, lat):
+    """0-2 km means of poleward v and of T, both in units of the served spread (NaN when the balloon lacks a third of the heights)."""
+    b = H <= 2000
+    r = []
+    for o in (NH, 2 * NH):
+        k = o + np.flatnonzero(b & f[o:o + NH])
+        r.append(z[..., k].mean(-1) if len(k) >= 2 / 3 * b.sum() else np.full(z.shape[:-1], np.nan))
+    return np.stack([r[0] * (1 if lat >= 0 else -1), r[1]], -1)
+
+
+def judge_step(a, gf):
+    from tempest.geo.statics import statics
+    path = table_path(a.tables, a.year - 1)
+    with np.load(path) as t:
+        table = {k: t[k] for k in t.files}
+    if str(table["years"]) != f"2016-{a.year - 1}":
+        raise SystemExit(f"{path}: fit years {table['years']}, needs 2016-{a.year - 1}")
+    pts, idx, ids = J.places()
+    k = ~np.isin(ids, table["stations"].astype(str))
+    pts, idx, ids = {q: v[k] for q, v in pts.items()}, idx[k], ids[k]
+    if any(fit_station(s) for s in ids):
+        raise SystemExit("a station of the fit half is missing from the table")
+    oro = statics(pts["lat"], pts["lon"])["oro_m"]
+    lat, lon = pts["lat"], pts["lon"]
+    box = {}
+    G._cached = lambda la, lo, day, el, now, fetch: (box["doc"], None)          # the archive document instead of network and disk
+    real, memo = G.profile_from_doc, {}
+
+    def once(doc, *q):                                                          # the arms read the same document: convert it once
+        if id(doc) not in memo:
+            memo[id(doc)] = real(doc, *q)
+        return memo[id(doc)]
+    G.profile_from_doc = once
+    stats, seen = gf.correct, {}
+
+    def correct_once(*q):
+        if "c" not in seen:
+            seen["c"] = stats(*q)
+        return seen["c"]
+    gf.correct = correct_once
+    arms = {n: ARMS[n] for n in a.arms}
+    ties = {n: gf.set_ties(table, **kw).ties for n, kw in arms.items()}         # built once, so that the factors are kept
+    bank = J.read_balloons(ids, a.year)
+    R, P, rh_same, layers, runs, calls = {}, {n: [] for n in ["balloon", *arms]}, True, 0.0, {}, 0
+    for mo in a.months:
+        ym, t0 = f"{a.year}{mo:02d}", time.time()
+        h = J.hres(ym, idx)
+        valid = np.asarray(h["valid"], "datetime64[h]")
+        t = np.unique(valid); t = t[np.isin(t.astype(int) % 24, (0, 12))]
+        if not len(t):
+            continue
+        era = J.era5(ym, pts, idx, oro, t)
+        ob = J.balloons(bank, oro, t, era).reshape(len(t), len(idx), NT)
+        for r in range(len(valid)):
+            L, i = int(h["lead_h"][r]), np.flatnonzero(t == valid[r])
+            if not len(i) or L not in a.leads:
+                continue
+            o = ob[i[0]]
+            top = h["z"][r, np.argmin(h["level"])] / 9.80665 - oro
+            for p in np.flatnonzero((np.isfinite(o).sum(1) >= 60) & (top > H[-1])):
+                f = np.isfinite(o[p])
+                y = outputs(np.where(f, o[p], 0.0), f)
+                box["doc"] = J.doc_of(h, r, p, gf.r_mixed); memo.clear(); seen.clear()
+                when, seed = str(valid[r]) + ":00", [int(valid[r].astype(int)), L, int(idx[p])]
+                day, key, z0 = round(L / 24), (int(valid[r].astype(int)), int(p), L), None
+                for n in arms:
+                    gf.ties = ties[n]
+                    x = gf.sample(lat[p], lon[p], when, n=a.n, seed=seed, now=when)[0].astype(np.float64)
+                    calls += 1
+                    if n == "served":
+                        rh0 = x[:, NT:4 * NH]
+                    else:
+                        rh_same &= np.array_equal(x[:, NT:4 * NH], rh0)
+                    if day >= 4:
+                        q = outputs(np.where(f, x[:, :NT], 0.0), f)
+                        nm = list(y)
+                        X, Y = np.stack([q[s] for s in nm]), np.array([y[s] for s in nm])
+                        cr, hi, lo = J.fair_crps(X, Y), Y > np.quantile(X, .95, 1), Y < np.quantile(X, .05, 1)
+                        for s, c_, h_, l_ in zip(nm, cr, hi, lo):
+                            R.setdefault((s, n), []).append((*key, c_, h_, l_))
+                    if z0 is None:                                              # served mean and spread of this case, the units of the v-T tie
+                        m0, s0 = served_stats(gf, memo[id(box["doc"])][0][None], {q_: v_[p:p + 1] for q_, v_ in pts.items()}, oro[p:p + 1], valid[r], L)
+                        z0 = lambda q_: (q_ - m0[0, :NT]) / s0[0, :NT]
+                        P["balloon"].append((*key, *vt_pair(z0(o[p]), f, lat[p])))
+                    zz = vt_pair(z0(x[:, :NT]), f, lat[p])
+                    P[n].append((*key, *zz.mean(0), *np.cov(zz.T, bias=True)[[0, 1, 0], [0, 1, 1]]))
+        runs[ym] = round(time.time() - t0, 1)
+        print(ym, f"{runs[ym]} s, {calls} sample() calls so far, peak {J.peak_gb():.2f} GB", flush=True)
+    rng = np.random.default_rng(0)
+    out, zone = {}, np.array([G.tie_zone(x) for x in lat])
+    for (s, n), rows in R.items():
+        q, b = np.array(rows, float), np.array(R[(s, "served")], float)
+        tu, ti = np.unique(q[:, 0], return_inverse=True)
+        num, den = np.bincount(ti, q[:, 3]), np.bincount(ti, b[:, 3])
+        w = rng.integers(len(tu), size=(1000, len(tu)))
+        bs = num[w].sum(1) / den[w].sum(1)
+        z_ = zone[q[:, 1].astype(int)]
+        out.setdefault(s, {})[n] = dict(cases=len(q), dates=len(tu), crps=round(q[:, 3].mean(), 4), pct=round(100 * (num.sum() / den.sum() - 1), 2),
+                                        ci=(100 * (np.quantile(bs, [.025, .975]) - 1)).round(2).tolist(), above95=round(q[:, 4].mean(), 4), below5=round(q[:, 5].mean(), 4),
+                                        above95_by_zone=[round(float(q[z_ == j, 4].mean()), 3) if (z_ == j).any() else None for j in range(3)],
+                                        above95_by_day={int(d): round(float(q[np.round(q[:, 2] / 24) == d, 4].mean()), 3) for d in np.unique(np.round(q[:, 2] / 24))})
+    tie = {}
+    for g, (lo, hi) in J.GROUPS.items():
+        for j, nm in ((1, "north"), (2, "south")):
+            for n, rows in P.items():
+                q = np.array(rows, float)
+                d = np.round(q[:, 2] / 24)
+                q = q[(d >= lo) & (d <= hi) & (zone[q[:, 1].astype(int)] == j) & np.isfinite(q[:, 3:]).all(1)]
+                if len(q) < 50:
+                    continue
+                if n == "balloon":
+                    c = np.corrcoef(q[:, 3:5].T)[0, 1]
+                else:                                                           # every member counts as one state: spread inside a case plus the case means
+                    m_ = q[:, 3:5] - q[:, 3:5].mean(0)
+                    vv, tt, vt = q[:, 5].mean() + (m_[:, 0] ** 2).mean(), q[:, 6].mean() + (m_[:, 1] ** 2).mean(), q[:, 7].mean() + (m_[:, 0] * m_[:, 1]).mean()
+                    c = vt / np.sqrt(vv * tt)
+                tie.setdefault(f"{g} {nm}", {})[n] = round(float(c), 3)
+                tie[f"{g} {nm}"]["cases"] = len(q)
+    verdict = {}
+    for n in arms:
+        if n == "served":
+            continue
+        sh = [out[s][n] for s in ("shear 0-12", "shear 0-18")]
+        rest = {s: out[s][n]["pct"] for s in out if not s.startswith("shear")}
+        gap = max(abs(t_[n] - t_["balloon"]) for t_ in tie.values()) if tie else None
+        l2 = dict(crps_5pct=all(c["pct"] <= -5 and c["ci"][1] < 0 for c in sh), limit_10pct=all(c["above95"] <= .10 for c in sh), harm_1pct=max(rest.values()) <= 1.0)
+        l6 = dict(tie_05=gap is not None and gap <= .05, harm_half_pct=max(v for s, v in rest.items() if s.startswith("mean")) <= .5 and max(c["pct"] for c in sh) <= .5)
+        verdict[n] = dict(fc02=l2, fc02_pass=all(l2.values()), fc06=l6, fc06_pass=all(l6.values()), worst=max(rest, key=rest.get), worst_pct=max(rest.values()), largest_tie_gap=gap)
+    for s in out:
+        for n, c in out[s].items():
+            print(f"{s:20s} {n:17s} n {c['cases']:6d} | vs served {c['pct']:+6.2f} % {c['ci']} | above 95 % limit {c['above95']:.3f} below 5 % {c['below5']:.3f}")
+    for s, c in tie.items():
+        print("v-T tie", s, c)
+    for n, v in verdict.items():
+        print(n, v)
+    print("RH members equal bit for bit in all arms:", bool(rh_same))
+    return dict(step="judge", year=a.year, table=path, fit_years=str(table["years"]), n=a.n, leads=a.leads, stations=len(ids), sample_calls=calls, scores=out, vt_tie=tie,
+                verdict=verdict, rh_bits=bool(rh_same), seconds=runs)
+
+
+def main():
+    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
+    ap.add_argument("step", choices=("fit", "judge"))
+    ap.add_argument("--tables", required=True, help="folder of the table files")
+    ap.add_argument("--year", type=int, choices=(2021, 2022))
+    ap.add_argument("--until", type=int, nargs="+", default=[2020, 2021], choices=range(2016, 2022))
+    ap.add_argument("--first", type=int, default=2016, choices=range(2016, 2022))
+    ap.add_argument("--months", type=int, nargs="+", default=list(range(1, 13)))
+    ap.add_argument("--leads", type=int, nargs="+", default=[48, 96, 120, 144, 192, 240])
+    ap.add_argument("--arms", nargs="+", default=list(ARMS), choices=list(ARMS))
+    ap.add_argument("--n", type=int, default=100)
+    ap.add_argument("--out", required=True)
+    a = ap.parse_args()
+    if a.step == "judge" and (a.year is None or a.arms[0] != "served"):
+        ap.error("judge needs --year, and served as the first arm")
+    if os.path.exists(a.out):
+        raise SystemExit(f"{a.out} exists, not overwritten")
+    gf = G.GlobalForecast(J.BUNDLE)
+    res = fit_step(a, gf) if a.step == "fit" else judge_step(a, gf)
+    res.update(bundle_sha256=gf.sha256, peak_gb=round(J.peak_gb(), 2))
+    with open(a.out, "w", encoding="utf-8") as f:
+        json.dump(res, f, indent=1, default=lambda o: o.item())    # numpy numbers
+    print("wrote", a.out, "| peak", res["peak_gb"], "GB")
+
+
+if __name__ == "__main__":
+    main()
--- /dev/null
+++ b/tests/test_v3_fc02_ties.py
@@ -0,0 +1,124 @@
+"""V3 fc.02 + fc.06: ties of u, v, T inside a forecast column (GlobalForecast.set_ties) and the fit of the table."""
+import importlib
+import sys
+from pathlib import Path
+
+import numpy as np
+import pytest
+
+from tempest.forecast import modeF_global as mf
+from tempest.output import global_forecast as gfm
+from tests.test_global_forecast import bundle  # noqa: F401  (fixture)
+from tests.test_modeF_global import NEEDS_STATICS
+from tests.test_v3_fc01_places import NOW, WHEN, fetch, gf  # noqa: F401  (fixture)
+
+NH, NT = gfm.NH, gfm.NT
+V = slice(NH, 2 * NH)
+
+
+def corr(rng, k=NT, r=8):
+    a = rng.standard_normal((k, r))
+    return gfm.nearest_corr(a @ a.T + np.eye(k))
+
+
<email>
+def table(gf):  # noqa: F811
+    rng = np.random.default_rng(1)
+    lag = np.abs(np.subtract.outer(np.arange(NH), np.arange(NH)))
+    return dict(ties=np.stack([[corr(rng) for _ in range(4)] for _ in range(3)]), noise=corr(rng), size=np.tile(.12 * np.exp(-lag / 6), (3, 4, 1, 1)),
+                bundle_sha256=gf.sha256, years="2016-2020")
+
+
+def test_zone_mirror_and_noise_ties(table):
+    rng = np.random.default_rng(2)
+    served = corr(rng, mf.D)
+    assert [gfm.tie_zone(x) for x in (0, -23, 24, -24)] == [0, 0, 1, 2]
+    n, s = (gfm.column_ties(table, served, 1, la, "A", True) for la in (45.0, -45.0))
+    assert np.allclose(n[V, V], s[V, V]) and np.allclose(n[V, 2 * NH:], -s[V, 2 * NH:]) and np.allclose(n[:NH, 2 * NH:], s[:NH, 2 * NH:])
+    assert np.array_equal(gfm.column_ties(table, served, 1, 5.0, None, True), served[:NT, :NT])                      # tropics: never mirrored
+    assert np.allclose(gfm.column_ties(table, served, 1, 45.0, "B", False, np.zeros(NT)), served[:NT, :NT])
+    assert np.allclose(gfm.column_ties(table, served, 1, 45.0, "B", False, np.ones(NT)), table["noise"])
+    for la in (45.0, -45.0, 5.0):
+        for rough in (None, "A", "B"):
+            for m in (False, True):
+                c = gfm.column_ties(table, served, 0, la, rough, m, np.full(NT, .4))
+                assert np.allclose(np.diag(c), 1) and np.allclose(c, c.T) and np.linalg.eigvalsh(c).min() > 0
+
+
+@NEEDS_STATICS
+def test_off_is_bit_for_bit_and_only_wind_and_temperature_move(gf, table):  # noqa: F811
+    kw = dict(n=64, seed=4, now=NOW, fetch=fetch)
+    ref, info = gf.sample(48.0, 8.0, WHEN, **kw)
+    gf.rep_sd = np.full(mf.D, .1)
+    ref2 = gf.sample(48.0, 8.0, WHEN, **kw)[0]
+    seen = []
+    for opt in (dict(rough="A"), dict(rough="B"), dict(mirror=True), dict(patches=True), dict(rough="A", mirror=True, patches=True)):
+        x, i = gf.set_ties(table, **opt).sample(48.0, 8.0, WHEN, **kw)
+        assert np.array_equal(x[:, NT:mf.D], ref2[:, NT:mf.D]) and not np.array_equal(x[:, :NT], ref2[:, :NT])
+        assert any(q.startswith("modeF-ties-") and "2016-2020" in q for q in i["quality"]) and np.isfinite(x).all()
+        seen.append(x)
+    assert all(not np.array_equal(seen[a], seen[b]) for a in range(5) for b in range(a))
+    assert np.array_equal(gf.set_ties().sample(48.0, 8.0, WHEN, **kw)[0], ref2)
+    gf.rep_sd = None
+    y, j = gf.sample(48.0, 8.0, WHEN, **kw)
+    assert np.array_equal(y, ref) and j["quality"] == info["quality"]
+
+
<email>("patches", [False, True])
+def test_noise_has_the_ties_and_the_spread_of_the_table(gf, table, patches):  # noqa: F811
+    gf.set_ties(table, rough="A", patches=patches)
+    rng, n = np.random.default_rng(0), 40000
+    e = rng.standard_normal((n, mf.D))
+    z = gf._column_noise(e[:, :NT], rng.standard_normal((n, NH)), 2, 48.0, np.ones(mf.D))
+    C = gfm.column_ties(table, gf.C[2], 1, 48.0, "A")
+    assert np.abs(z.std(0) - 1).max() < .05 and np.abs(np.corrcoef(z.T) - C).max() < .06
+    kurt = (z[:, :2 * NH] ** 4).mean() / (z[:, :2 * NH] ** 2).mean() ** 2
+    assert (kurt > 3.1) == patches
+    rh, L = e @ gf.chol[2][NT:].T, np.linalg.cholesky(C + 1e-6 * np.eye(NT))                    # RH stays closer to T and wind than without the rotation
+    want = gf.C[2][NT:, :NT]
+    if not patches:
+        assert np.abs(rh.T @ z / n - want).mean() < np.abs(rh.T @ (e[:, :NT] @ L.T) / n - want).mean()
+
+
+@NEEDS_STATICS
+def test_several_places_with_patches(gf, table):  # noqa: F811
+    kw = dict(n=16, seed=4, now=NOW, fetch=fetch)
+    gf.set_ties(table, rough="A", mirror=True, patches=True)
+    x = gf.sample_places([48.0, 50.0], [8.0, 12.0], WHEN, **kw)[0]
+    assert np.array_equal(x[0], gf.sample(48.0, 8.0, WHEN, **kw)[0]) and not np.array_equal(x[0], x[1])
+
+
+def test_bad_tables_are_refused(gf, table, tmp_path):  # noqa: F811
+    for bad in (dict(table, bundle_sha256="x"), dict(table, noise=np.eye(3)), None):
+        with pytest.raises(ValueError):
+            gf.set_ties(bad, rough="A")
+    with pytest.raises(ValueError):
+        gf.set_ties(table, rough="C")
+    gf.rep_sd = None
+    with pytest.raises(ValueError):
+        gf.set_ties(table, rough="B")
+    np.savez(tmp_path / "t.npz", **table)
+    assert gf.set_ties(str(tmp_path / "t.npz"), rough="A").ties["name"] == "fc02A-fit2016-2020"
+    assert gf.set_ties().ties is None
+
+
+def test_fit_finds_ties_with_gaps_and_the_size_law(monkeypatch):
+    monkeypatch.syspath_prepend(str(Path(__file__).parents[1] / "scripts" / "global"))
+    J = importlib.import_module("v3_fc02_rough_judge")
+    rng, n = np.random.default_rng(3), 30000
+    C = corr(rng)
+    lag = np.abs(np.subtract.outer(np.arange(NH), np.arange(NH)))
+    K = .1 * np.exp(-lag / 8)
+    s = np.exp(rng.standard_normal((n, NH)) @ np.linalg.cholesky(K).T - np.diag(K))
+    e = rng.standard_normal((n, NT)); e[:, :NH] *= s; e[:, V] *= s
+    z = e @ np.linalg.cholesky(C).T
+    size, used = J.size_law(z, C)
+    assert used == n and abs(size[20, 20] - .1) < .03 and abs(size[20, 28] - .1 * np.exp(-1)) < .03
+    z[rng.random(z.shape) < .1] = np.nan
+    assert np.abs(J.pair_corr(z) - C).max() < .08
+    x = np.zeros((2, NT)); x[1, :NH] = 5e-3 * J.H                                               # 5 m/s per km in u
+    y = J.outputs(x, np.ones(NT, bool))
+    assert np.allclose(y["shear 0-18"], [0, 5]) and np.isclose(y["strongest wind 0-12"][1], .06 * 1000 * 1) and np.isclose(y["mean T 0-2"][1], 0)
+    f = np.ones(NT, bool); f[:30] = False
+    assert "shear 0-12" not in J.outputs(x, f)
+    sys.modules.pop("v3_fc02_rough_judge", None)
```

## Rows for `scripts/queue/queue.jsonl`

```
{"id": "fc02_ties_fit", "idea_id": "fc-rougher-members", "plan_row": "fc.02", "priority": "0_NOW", "order": 3.498, "lane": "cpu_light", "threads": 4, "ram_gb": 2, "max_hours": 1.5, "depends_on": [], "out": "data/kit/v3/fc/fc02_ties_fit", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_fc02_rough_judge.py fit --until 2020 2021 --tables data/kit/v3/fc --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "fc02_rough_judge_2021", "idea_id": "fc-rougher-members", "plan_row": "fc.02", "priority": "0_NOW", "order": 3.4985, "lane": "cpu_light", "threads": 4, "ram_gb": 2, "max_hours": 3, "depends_on": ["fc02_ties_fit"], "out": "data/kit/v3/fc/fc02_rough_judge_2021", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_fc02_rough_judge.py judge --year 2021 --tables data/kit/v3/fc --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "fc02_rough_judge_2022", "idea_id": "fc-rougher-members", "plan_row": "fc.02", "priority": "0_NOW", "order": 3.499, "lane": "cpu_light", "threads": 4, "ram_gb": 2, "max_hours": 3, "depends_on": ["fc02_rough_judge_2021"], "out": "data/kit/v3/fc/fc02_rough_judge_2022", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_fc02_rough_judge.py judge --year 2022 --tables data/kit/v3/fc --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
```

- The fit writes `data/kit/v3/fc/fc02_ties_2016_2020.npz` and `..._2021.npz` and refuses to overwrite. The judge for 2021 uses the first, for 2022 the second.
- Read 2021 first. If no arm meets the lines there, cancel the 2022 row, so 2022 stays unused.
- All arms run in one row. Before it starts, register **A + mirror + patches** as a new plan row with the rules of fc.02 and fc.06 unchanged. If you do not, its lines are information only.

## 3. What could make it wrong
1. **The patches were found on 2021.** The step-1 diagnosis and the dry run both use 2021 balloons, so the 2021 row is not a blind test for that arm. Its size numbers come from the fit years, not from 2021, but the choice to try it does not. The 2022 row is the honest one.
2. **Ten dates.** The dry run has four months and few dates; the ranges resample them but cannot show a season that is missing.
3. **0-18 km is close at one day group.** Offline, day 8 had .126; the pooled rule hides that. The JSON gives the share per day and zone.
4. **B + mirror + patches misses by .007 at 0-18 km.** With a full year it could go either way. If both pass, the rule says keep the better one: A was better at 0-18 km, B at 0-12 km. My proposal: decide by the 0-18 km score, and write that down now.
5. **Balloon reports.** Part of the roughness may be the balloon's own noise (swinging, averaging). The table then teaches it. It is the same yardstick as the rule, but not proof about the air.
6. **Layer means get slightly worse with patches** (at most +.34 % here, limit .5 % for fc.06 and 1 % for fc.02). This is the line to watch in the full year.
7. **Oceans.** All fit and judge stations are balloon sites, mostly on land.

Not done: RH roughness (served as it is), days 0-3 for the shear lines, the live 0.25 degree feed, and a public switch in `api.py`.

## 4. Next experiment, with a pass rule written first
Run `fc02_ties_fit`, `fc02_rough_judge_2021`, then `fc02_rough_judge_2022`. Pass for each arm, rules unchanged: shear 0-12 and 0-18 km at days 4-10 at least 5 % better in CRPS; limit passed in at most 10 % of soundings; no layer mean and no strongest wind worse by more than 1 %. For the mirror also: v-T tie within .05 in both hemispheres (reading fixed beforehand) and no layer mean or shear worse than .5 %. All on 2022, and the same sign on 2021. A new default stays the user's decision.
