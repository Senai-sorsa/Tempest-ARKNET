# Answer to task_081

answered 2026-12-26 14:41; check it before use

## 1. Answer
Patch, judge and tests are ready. `sample_places()` ties the noise by distance and lead; every old `sample()` call is bit for bit as before (old and new tree gave the same hash with the served bundle).
In a dry run on two months of 2021 through the real `sample()`, the rule is met: January by u, v and T, April by v and T. u is the weak one against separate seeds. This is not the verdict: that needs the two full years below. I made no score on 2022.
It fits beside a GPU training: 0.87 GB peak, 4 threads, about 1 h per year. No full Mode F evaluation is needed.

## 2. Evidence

**The tie.** Fitted on ERA5 minus HRES minus the served nets, 0-12 km mean, 986 balloon places, months 1, 4, 7, 10 of each year. Measured on 2016-2021, days 7-10:

| km | 31 | 77 | 161 | 255 | 379 | 527 | 704 | 903 | 1153 |
|---|---|---|---|---|---|---|---|---|---|
| u | .99 | .95 | .89 | .81 | .69 | .54 | .38 | .23 | .09 |
| v | .99 | .96 | .91 | .83 | .72 | .57 | .42 | .26 | .10 |
| T | .99 | .96 | .92 | .88 | .82 | .73 | .62 | .49 | .35 |

- Tables (c, a km, p) for days 1-3, 4-6, 7-10: 2016-2020 (.995, 426, 1.15), (.991, 642, 1.44), (.986, 838, 1.57); 2016-2021 (.995, 426, 1.15), (.990, 646, 1.44), (.986, 842, 1.57). Day 0 uses the first.
- Fitted on each single year, days 7-10 give a = 813-864 km and p = 1.54-1.60. The nets were trained on 2016-2020 and not on 2021, and 2021 gives the same tie, so training years do not distort it.
- Positive definite by construction: straight-line distance, p <= 2, c < 1. Tested with 600 places, some within 100 m of each other and across the date line. Values outside these limits are refused.
- Each place keeps its own distribution and its own profile ties, because one tie serves all columns (tested with 20,000 members).

**Dry run of the judge** (fit 2016-2020, days 7-10, 0-600 km, change in fair CRPS of the difference between two places, %, 95 % range):

| 2021 | dates | pair-times | u: one seed / separate | v: one seed / separate | T: one seed / separate |
|---|---|---|---|---|---|
| January, day 9 only | 2 | 1,768 | -21.8 [-23.5, -20.0] / -7.5 [-14.4, -1.1] | -21.0 [-23.2, -18.4] / -11.4 [-18.1, -5.9] | -15.7 [-21.1, -5.9] / -20.9 [-30.0, -12.8] |
| April, days 7-10 | 3 | 2,157 | -22.1 [-23.7, -20.5] / -3.1 [-7.4, +.4] | -22.2 [-23.7, -20.8] / -7.5 [-11.0, -4.1] | -18.0 [-20.1, -15.2] / -17.0 [-20.5, -13.4] |

With so few dates the ranges are rough. T has slightly more pair-times than u and v. Beyond 600 km (April) nothing is gained for u and v against separate seeds: +1.1 / +.5 % at 600-1000 km (ranges include 0), +.4 / +1.1 [+.25, +1.97] % at 1000-1500 km. That last value for v is a small, clear loss, outside the rule's distance.

**Cost, measured.** April 2021, all six leads: 5 min 15 s, 0.84 GB. January, one lead: 1 min 54 s, 0.87 GB. Twelve months: about 1 h (estimate from April). Fit: about 22 s per month of data, 0.49 GB.

**Checks.** 27 tests pass on a fresh tree with the blocks applied (5 new, plus `test_global_forecast.py` and `test_v3_fc09.py`). The three rows pass `validate_queue.py` with its real parsers.

**How to apply.** Both blocks were applied with `patch -p1` to an LF copy of HEAD eac512f3. The working file has CRLF line ends, so use `git apply --ignore-whitespace`, or convert it first; I did not run `git apply`.

## Block A: apply first (`tempest/output/global_forecast.py`)
```diff
--- a/tempest/output/global_forecast.py
+++ b/tempest/output/global_forecast.py
@@ -38,6 +38,12 @@
 RUN_START_FIX = False   # V3 fc.09 (opt-in): the 06/18 UTC IFS runs reach only 144 h, so hours beyond that are taken as
                         # the 00/12 UTC run 6 h before (lead + 6 h); False = the announced last run for every hour (as before)
 SHORT_RUN_MAX_H = 144
+# V3 fc.01 (opt-in, sample_places): tie of the forecast error between two places d km apart, c exp(-(d/a)^p), as (c, a km, p) for lead days
+# 1-3, 4-6, 7-10 (day 0 uses the first). Fitted by scripts/global/v3_fc01_places_judge.py fit on months 1, 4, 7, 10 of the years in the key.
+PLACE_TIE = {
+    "2016-2020": ((0.995, 426.0, 1.15), (0.991, 642.0, 1.44), (0.986, 838.0, 1.57)),
+    "2016-2021": ((0.995, 426.0, 1.15), (0.99, 646.0, 1.44), (0.986, 842.0, 1.57)),
+}
 
 
 def run_start_used(start, valid, fix=None):
@@ -51,6 +57,23 @@
     return start
 
 
+def place_km(lat, lon):
+    """Straight-line distances (km) between places, (P, P)."""
+    a, b = np.radians(np.asarray(lat, float)), np.radians(np.asarray(lon, float))
+    x = 6371.0 * np.stack([np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)], -1)
+    return np.sqrt(((x[:, None] - x[None]) ** 2).sum(-1))
+
+
+def place_tie(lat, lon, c, a_km, p):
+    """V3 fc.01: tie matrix (P, P) of different places, c exp(-(d/a)^p) off the diagonal. Positive definite for c < 1 and p <= 2: straight-line
+    distance and this shape give a valid covariance, and the rest 1 - c sits on the diagonal."""
+    if not (0 <= c < 1 and a_km > 0 and 0 < p <= 2):
+        raise ValueError(f"tie (c {c}, a {a_km} km, p {p}) needs 0 <= c < 1, a > 0, 0 < p <= 2")
+    R = c * np.exp(-(place_km(lat, lon) / a_km) ** p)
+    R[np.diag_indices(len(R))] = 1.0
+    return R
+
+
 def _utc(t):
     if isinstance(t, str):
         t = datetime.fromisoformat(t)
@@ -250,11 +273,12 @@
             out.append((m_, sd if self.rep_sd is None else np.sqrt(sd ** 2 + self.rep_sd ** 2)))
         return out
 
-    def sample(self, lat, lon, when, n=200, seed=0, now=None, fetch=None, clim=None, daci=None):
+    def sample(self, lat, lon, when, n=200, seed=0, now=None, fetch=None, clim=None, daci=None, eps=None):
         """clim (0ot, opt-in): {u|v|T: (n, NH)} station balloon launches (station_clim(..., m=n)) for a gx1 bundle; None, or
         a bundle without gx1, leaves the output as before.
         daci (V3-07, opt-in): a tempest.calibrate.daci.DelayedACI; u, v, T members are scaled about their mean by its scale
-        for this lead bin and run start (outcomes known by then). info["daci_lead_bin"] is the bin to observe() under."""
+        for this lead bin and run start (outcomes known by then). info["daci_lead_bin"] is the bin to observe() under.
+        eps (V3 fc.01, for sample_places): (n, D) independent N(0, 1) numbers to use instead of the seed's own."""
         from tempest.geo.statics import statics
         from tempest.forecast.modeF_global_eval import lead_bin_index
         t = _utc(when)
@@ -282,7 +306,7 @@
         mu, sd = self.correct(fc, lat, lon, oro, np.datetime64(t_hr, "h"), lead_h)
         rng = np.random.default_rng(seed)
         b = int(lead_bin_index(np.array([round(lead_h / 24)]))[0])
-        z = rng.standard_normal((n, D)) @ self.chol[b].T
+        z = (rng.standard_normal((n, D)) if eps is None else eps) @ self.chol[b].T
         if self.mix:   # 0nx: per-column arm choice (seeded), same copula normals
             w = self.mix_w if "lead_hi" not in self.mix else self.mix_w[int(np.searchsorted(self.mix["lead_hi"], lead_h))]   # served <= 240 <= last edge
             x = (fc + mf.mix_draw([(m_[None], s_[None]) for m_, s_ in self.arms(fc, lat, lon, oro, np.datetime64(t_hr, "h"), lead_h)], w, m=n, seed=(seed, 1),
@@ -327,3 +351,35 @@
         if daci is not None:
             info["daci_lead_bin"] = b
         return out, info
+
+    def sample_places(self, lats, lons, when, n=200, seed=0, now=None, fetch=None, tie=None):
+        """V3 fc.01 (opt-in): member k is one state of the air at all places -> (x (places, n, 179), [info per place]).
+        Each place goes through sample() and keeps its own distribution; only the noise is shared, by distance and lead (place_tie, one tie for
+        every column, so the ties inside a profile stay as served). The first place gives exactly sample(..., seed=seed); a repeated place gives equal
+        draws. tie: three (c, a km, p) as in PLACE_TIE; None = its newest fit."""
+        lats, lons = np.atleast_1d(np.asarray(lats, float)), np.atleast_1d(np.asarray(lons, float))
+        if lats.ndim != 1 or lats.shape != lons.shape or not len(lats) or not (np.isfinite(lats) & np.isfinite(lons)).all():
+            raise ValueError("lats and lons must be equally long lists of finite numbers")
+        if self.mix:
+            raise SystemExit("sample_places is not defined for mix bundles (their arm picks are not tied)")
+        from tempest.forecast.modeF_global_eval import lead_bin_index
+        name = "custom" if tie is not None else max(PLACE_TIE)
+        tie = PLACE_TIE[name] if tie is None else tie
+        now = _utc(now) if now else datetime.now(timezone.utc).replace(tzinfo=None)   # one clock for all places
+        key = np.stack([lats, lons % 360], 1)
+        _, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True)
+        order = np.argsort(first)                                                     # unique places in the order given
+        first, back = first[order], np.argsort(order)[back.ravel()]
+        e = np.random.default_rng(seed).standard_normal((len(first), n, D))           # block 0 = the numbers sample(seed) draws
+        i0 = first[0]
+        got = [self.sample(lats[i0], lons[i0], when, n=n, seed=seed, now=now, fetch=fetch, eps=e[0])]
+        b = max(int(lead_bin_index(np.array([round(got[0][1]["lead_h"] / 24)]))[0]) - 1, 0)
+        L = np.linalg.cholesky(place_tie(lats[first], lons[first], *tie[b]))
+        for k, i in enumerate(first[1:], 1):
+            got.append(self.sample(lats[i], lons[i], when, n=n, seed=seed, now=now, fetch=fetch, eps=np.tensordot(L[k, :k + 1], e[:k + 1], 1)))
+        mixed_runs = len({g[1]["start_utc"] for g in got}) > 1                         # a cached older run at some place: the tie is then only roughly right
+        infos = []
+        for j in back:
+            q = got[j][1]
+            infos.append({**q, "place_tie": f"{name}, lead group {b + 1}", "quality": [*q["quality"], "modeF-places-tied", *(["modeF-places-different-runs"] if mixed_runs else [])]})
+        return np.stack([got[j][0] for j in back]), infos
```

## Block B: judge and tests (two new files)
```diff
--- /dev/null
+++ b/scripts/global/v3_fc01_places_judge.py
@@ -0,0 +1,361 @@
+"""V3 fc.01: several places at once (GlobalForecast.sample_places), fit of the tie by distance and the judge with balloons. CPU, month by month.
+
+  fit    ERA5 minus HRES minus the served nets, 0-12 km mean of u, v, T in units of its own spread, at the balloon places; tie per
+         distance class -> c exp(-(d/a)^p) per lead group, for each --until year (fit years 2016..until). Checks PLACE_TIE when it is there.
+  judge  the real GlobalForecast.sample() (served balloon layers on) for all places with a balloon at that hour, three ways: tied (sample_places),
+         one seed for all, separate seeds. Fair CRPS of the difference of the 0-12 km mean between two places. --year 2022 uses the table fitted
+         through 2021, --year 2021 the table fitted through 2020.
+         RULE (V3_SPRINT_PLAN fc.01): days 7-10, 0-600 km, >= 3 % better than one seed AND than separate seeds, interval below 0, for 2 of u, v, T;
+         one place alone unchanged bit for bit.
+Intervals: whole valid times and places resampled. The disk cache of sample() is bypassed (the document comes from the archive) and each document is converted once for the three ways; nothing else.
+  python scripts/global/v3_fc01_places_judge.py fit --until 2020 2021 --out OUT.json
+  python scripts/global/v3_fc01_places_judge.py judge --year 2022 --out OUT.json"""
+import argparse
+import json
+import os
+import sys
+import time
+
+import numpy as np
+
+sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
+from tempest.forecast import modeF_global as mf
+from tempest.geo import global_store as gs, holdout
+from tempest.output import global_forecast as G
+from tempest.profiles.to_heights import HEIGHTS, PROFILE
+
+BUNDLE = "models/global/modeF_v2_full"
+H = np.asarray(HEIGHTS, float)
+LOW = np.flatnonzero(H <= 12000)
+GW = np.gradient(H)[LOW]
+V = ("u", "v", "T")
+COL = {v: PROFILE.index(v) * len(H) + LOW for v in V}
+MAXD = dict(u=40.0, v=40.0, T=20.0)                        # a balloon further than this from ERA5 is a bad record (as the offline check)
+GROUPS = {"d1-3": (1, 3), "d4-6": (4, 6), "d7-10": (7, 10)}
+EDGES = np.array([0, 50, 100, 200, 300, 450, 600, 800, 1000, 1300, 1600, 2000, 2500.0])
+
+
+def peak_gb():
+    """Peak RAM of this process (Windows and Linux)."""
+    if os.name == "nt":
+        import ctypes
+        from ctypes import wintypes as w
+        class P(ctypes.Structure):
+            _fields_ = [("cb", w.DWORD), ("faults", w.DWORD)] + [(k, ctypes.c_size_t) for k in ("peak", "ws", "a", "b", "c", "d", "pf", "ppf")]
+        p = P(); p.cb = ctypes.sizeof(P)
+        k = ctypes.WinDLL("kernel32"); k.GetCurrentProcess.restype = w.HANDLE
+        f = ctypes.WinDLL("psapi").GetProcessMemoryInfo; f.argtypes = [w.HANDLE, ctypes.POINTER(P), w.DWORD]
+        return p.peak / 2 ** 30 if f(k.GetCurrentProcess(), ctypes.byref(p), p.cb) else None
+    import resource
+    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20
+
+
+def places():
+    """Store points with a balloon file, without the held-out stations -> (store index, station ids)."""
+    pts = gs.points(gs.STORE)
+    with np.load(os.path.join(gs.HRES, "points.npz")) as d:
+        ids, held = d["igra"].astype(str), set(d["held_igra"].astype(str).tolist())
+    i = np.array([k for k, s in enumerate(ids) if s and s not in held and os.path.exists(f"data/igra_heights/{s}.npz")])
+    holdout.check(pts["lat"][i], pts["lon"][i], what="fc.01 places")
+    return {k: v[i] for k, v in pts.items()}, i, ids[i]
+
+
+def cut(path, code, idx, skip=()):
+    """One month of a store at the points idx only, decoded; array by array, so that the full month is never held."""
+    out = {}
+    with np.load(path) as d:
+        code = code or gs._code(d)
+        for k in d.files:
+            if k == "code" or k in skip:
+                continue
+            x = d[k]
+            if k in code:
+                s, o = code[k]
+                x = x[..., idx].astype(np.float32) * np.float32(s) + np.float32(o)
+            out[k] = x
+    return out
+
+
+def hres(ym, idx):
+    h = cut(os.path.join(gs.HRES, f"{ym}.npz"), None, idx)
+    holdout.check(times=h["valid"], what=f"HRES month {ym}", max_year=2022)
+    return h
+
+
+def era5(ym, pts, idx, oro, t):
+    """ERA5 profiles (t, place, D) at the valid times t."""
+    from tempest.ingest.fetch_global import CODE
+    e = cut(os.path.join(gs.STORE, f"{ym[:4]}-{ym[4:]}.npz"), CODE, idx)
+    holdout.check(times=e["valid_time"], what=f"ERA5 month {ym}", max_year=2022)
+    e["r"] = np.maximum(e["r"], 0)
+    ev = np.asarray(e["valid_time"], "datetime64[h]")
+    j = np.array([int(np.flatnonzero(ev == x)[0]) if (ev == x).any() else -1 for x in t])
+    if (j < 0).any():
+        raise SystemExit(f"{ym}: ERA5 has no row at {t[j < 0]}")
+    p, _ = gs.profiles(e, pts, t=j, oro_m=oro)
+    return np.concatenate([p[v] for v in PROFILE], -1)
+
+
+def geometry(lat, lon, dmax=EDGES[-1]):
+    d = G.place_km(lat, lon)
+    i, j = np.triu_indices(len(lat), 1)
+    k = d[i, j] < dmax
+    return i[k], j[k], d[i, j][k]
+
+
+def tie_curve(d, c, a, p):
+    return c * np.exp(-(d / a) ** p)
+
+
+def fit_step(a, gf):
+    from scipy.optimize import least_squares
+    from tempest.geo.statics import statics
+    pts, idx, _ = places()
+    oro = statics(pts["lat"], pts["lon"])["oro_m"]
+    I, J, dist = geometry(pts["lat"], pts["lon"])
+    b = np.digitize(dist, EDGES) - 1
+    nb, C = len(EDGES) - 1, [L @ L.T for L in gf.chol]
+    S = {}                                                 # (year, group, variable) -> sums per distance class: ab, (a2 + b2) / 2, n
+    for y in range(a.first, max(a.until) + 1):
+        for mo in a.months:
+            ym, t0 = f"{y}{mo:02d}", time.time()
+            h = hres(ym, idx)
+            m, _ = mf.hres_month(h, pts, gf.r_mixed)
+            valid = np.asarray(h["valid"], "datetime64[h]")
+            t = np.unique(valid)
+            ob = era5(ym, pts, idx, oro, t)
+            for r in range(len(valid)):
+                L = int(h["lead_h"][r])
+                g = [k for k, (lo, hi) in GROUPS.items() if lo <= round(L / 24) <= hi]
+                if not g or L % 24 > 6:                    # one run per day of lead
+                    continue
+                fc, _ = gs.profiles(m, pts, t=slice(r, r + 1), oro_m=oro)
+                fc = np.concatenate([fc[v][0] for v in PROFILE], -1).astype(np.float32)
+                ok = np.isfinite(fc).all(1)
+                X = mf.inputs(dict(fc=np.nan_to_num(fc), lat=pts["lat"], lon=pts["lon"], oro=oro, valid=np.full(len(fc), valid[r]), lead_h=np.full(len(fc), L)))
+                x = ((X - gf.xm) / gf.xs).astype(np.float32)
+                o = np.stack([s.run(None, {"x": x})[0] for s in [gf.sess, *gf.members]])
+                mu, sd = o[..., :mf.D] * gf.ys, np.exp(np.clip(o[..., mf.D:], -7, 5)) * gf.ys
+                mu, sd = mu.mean(0), np.sqrt((sd ** 2).mean(0) + mu.var(0))
+                res = ob[int(np.searchsorted(t, valid[r]))] - fc - mu
+                w = GW / GW.sum()
+                K = C[1 + list(GROUPS).index(g[0])]
+                for v in V:
+                    q = sd[:, COL[v]] * w
+                    z = res[:, COL[v]] @ w / np.sqrt(np.einsum("ni,ij,nj->n", q, K[np.ix_(COL[v], COL[v])], q))
+                    f = np.isfinite(z) & ok
+                    f = f[I] & f[J]
+                    za, zb, bb = z[I][f], z[J][f], b[f]
+                    s = S.setdefault((y, g[0], v), np.zeros((3, nb)))
+                    s += np.stack([np.bincount(bb, q_, nb) for q_ in (za * zb, .5 * (za ** 2 + zb ** 2), np.ones(len(za)))])
+            print(ym, f"{time.time() - t0:.1f} s, peak {peak_gb():.2f} GB", flush=True)
+    dm = np.array([dist[b == k].mean() if (b == k).any() else np.nan for k in range(nb)])
+    out = {}
+    for u in a.until:
+        tab = {}
+        for g in GROUPS:
+            tv = {v: sum(S[(y, g, v)] for y in range(a.first, u + 1)) for v in V}
+            tie = np.array([tv[v][0] / np.maximum(tv[v][1], 1e-9) for v in V])
+            n, k = tv["u"][2], tv["u"][2] > 0
+            k &= dm < 1300                                 # every class counts the same; past this the ties are near 0 or below, which the curve cannot follow
+            f = least_squares(lambda q: tie_curve(dm[k], *q) - tie[:, k].mean(0), [.95, 700., 1.3], bounds=([0, 50, .3], [.995, 5000, 2]))
+            tab[g] = dict(c=round(float(f.x[0]), 3), a_km=round(float(f.x[1]), 0), p=round(float(f.x[2]), 2), km=dm.round(0).tolist(),
+                          tie={v: tie[i].round(3).tolist() for i, v in enumerate(V)}, fitted=tie_curve(dm, *f.x).round(3).tolist(), pairs=n.tolist())
+            print(f"{a.first}-{u} {g}: c {f.x[0]:.3f} a {f.x[1]:.0f} km p {f.x[2]:.2f}\n   km     {dm.round(0)}\n   mean   {tie.mean(0).round(2)}\n   fitted {tie_curve(dm, *f.x).round(2)}"
+                  + "".join(f"\n   {v}      {tie[i].round(2)}" for i, v in enumerate(V)), flush=True)
+        have = getattr(G, "PLACE_TIE", {}).get(f"{a.first}-{u}")
+        if have:
+            q = np.array([[tab[g]["c"], tab[g]["a_km"], tab[g]["p"]] for g in GROUPS])
+            gap = max(float(np.abs(tie_curve(dm, *q[i]) - tie_curve(dm, *have[i])).max()) for i in range(3))
+            tab["largest_gap_to_PLACE_TIE"] = round(gap, 4)
+            print(f"   largest gap to the table in global_forecast.py: {gap:.4f}")
+        out[f"{a.first}-{u}"] = tab
+    return dict(step="fit", months=a.months, places=len(idx), tables=out, sums={f"{y} {g} {v}": s.tolist() for (y, g, v), s in S.items()})
+
+
+# ------------------------------------------------------------------------------------------------------------------- judge
+
+def doc_of(h, r, p, mixed):
+    """HRES record r at place p as the Open-Meteo document sample() reads (tests/test_global_forecast.om_doc)."""
+    lev = np.asarray(h["level"], float)
+    t = h["t"][r, :, p].astype(float)
+    rh = gs.q_to_rh(h["q"][r, :, p], t, lev, mixed=mixed)
+    H_ = {"time": [str(np.datetime64(h["valid"][r], "h")) + ":00"]}
+    ws = lambda a, b: (float(np.hypot(a, b)), float(np.degrees(np.arctan2(-a, -b)) % 360))
+    for k, L in enumerate(lev.astype(int)):
+        s, d = ws(h["u"][r, k, p], h["v"][r, k, p])
+        H_[f"temperature_{L}hPa"], H_[f"relative_humidity_{L}hPa"] = [float(t[k] - 273.15)], [float(rh[k])]
+        H_[f"wind_speed_{L}hPa"], H_[f"wind_direction_{L}hPa"] = [s], [d]
+        H_[f"geopotential_height_{L}hPa"] = [float(h["z"][r, k, p] / 9.80665)]
+    s, d = ws(h["u10"][r, p], h["v10"][r, p])
+    H_.update(temperature_2m=[float(h["t2m"][r, p] - 273.15)], wind_speed_10m=[s], wind_direction_10m=[d], surface_pressure=[float(h["sp"][r, p] / 100)])
+    start = np.datetime64(h["valid"][r], "s") - np.timedelta64(int(h["lead_h"][r]), "h")
+    return {"hourly": H_, "tempest_run_start": int(start.astype("datetime64[s]").astype(int))}
+
+
+def read_balloons(ids, year):
+    """Per station: time, elev, u, v, T of that year's launches (each file is read once)."""
+    from tempest.ingest.igra_to_heights import load
+    out = []
+    for s in ids:
+        q = load(f"data/igra_heights/{s}.npz")
+        tm = np.asarray(q["time"]).astype("datetime64[h]")
+        f = tm.astype("datetime64[Y]").astype(int) + 1970 == year
+        out.append(dict(time=tm[f], elev=np.asarray(q["elev"])[f], **{v: q[v][f, :len(H)] for v in V}))
+    return out
+
+
+def balloons(bank, oro, t, era):
+    """(t, place, 3, low heights): u, v, T of the balloon within 1 h, heights above the grid ground, NaN where it has none (offline rules)."""
+    o = np.full((len(t), len(bank), 3, len(LOW)), np.nan, np.float32)
+    for p, q in enumerate(bank):
+        tm = q["time"]
+        for i, w in enumerate(t):
+            if not len(tm):
+                break
+            k = int(np.argmin(np.abs((tm - w).astype(int))))
+            dz = float(q["elev"][k]) - float(oro[p])
+            if abs(int((tm[k] - w).astype(int))) > 1 or not abs(dz) <= 150:
+                continue
+            for n, c in enumerate(V):
+                x = np.asarray(q[c][k], float)
+                f = np.isfinite(x)
+                if f.sum() < 5:
+                    continue
+                hh = H[LOW] - dz
+                y = np.interp(hh, H[f], x[f], left=np.nan, right=np.nan)
+                y[np.abs(H[f][None] - hh[:, None]).min(1) > np.maximum(300, .1 * hh)] = np.nan
+                if dz > 0:
+                    y[H[LOW] < dz + 10] = np.nan
+                y[np.abs(y - era[i, p, COL[c]]) > MAXD[c]] = np.nan
+                o[i, p, n] = y
+    return o
+
+
+def fair_crps(x, y):
+    """x (pairs, members), y (pairs,) -> fair CRPS."""
+    n = x.shape[1]
+    s = np.sort(x, 1)
+    return np.abs(x - y[:, None]).mean(1) - (s * (2 * np.arange(1, n + 1) - n - 1)).sum(1) / (n * (n - 1))
+
+
+def judge_step(a, gf):
+    from tempest.geo.statics import statics
+    fit_years = f"2016-{a.year - 1}"
+    table = G.PLACE_TIE[fit_years]
+    pts, idx, ids = places()
+    oro = statics(pts["lat"], pts["lon"])["oro_m"]
+    lat, lon = pts["lat"], pts["lon"]
+    I, J, dist = geometry(lat, lon, 1500.0)
+    box = {}
+    G._cached = lambda la, lo, day, el, now, fetch: (box[(round(la, 4), round(lo, 4))], None)     # the archive document instead of network and disk
+    real, memo = G.profile_from_doc, {}
+
+    def once(doc, *q):                                     # the three ways read the same document: convert it once
+        if id(doc) not in memo:
+            memo[id(doc)] = real(doc, *q)
+        return memo[id(doc)]
+    G.profile_from_doc = once
+    bank = read_balloons(ids, a.year)
+    R, same_bits, first_same, runs, calls = [], True, True, {}, 0
+    for mo in a.months:
+        ym, t0 = f"{a.year}{mo:02d}", time.time()
+        h = hres(ym, idx)
+        valid = np.asarray(h["valid"], "datetime64[h]")
+        t = np.unique(valid)
+        t = t[np.isin(t.astype(int) % 24, (0, 12))]
+        if not len(t):
+            continue
+        era = era5(ym, pts, idx, oro, t)
+        ob = balloons(bank, oro, t, era)
+        for r in range(len(valid)):
+            L, i = int(h["lead_h"][r]), np.flatnonzero(t == valid[r])
+            if not len(i) or L not in a.leads:
+                continue
+            o = ob[i[0]]
+            cover = ((np.isfinite(o) * GW).sum(-1) >= .8 * GW.sum()).any(-1)
+            top = h["z"][r, np.argmin(h["level"])] / 9.80665 - oro                                 # sample() refuses places where 50 hPa is below 18 km
+            use = np.flatnonzero(cover & (top > H[-1]) & np.isfinite(top))
+            pr = np.isin(I, use) & np.isin(J, use)
+            if not pr.any():
+                continue
+            box.clear(); memo.clear()
+            box.update({(round(float(lat[p]), 4), round(float(lon[p]), 4)): doc_of(h, r, p, gf.r_mixed) for p in use})
+            when, now, seed = str(valid[r]) + ":00", str(valid[r]) + ":00", 1000 * int(valid[r].astype(int)) + L
+            tied, info = gf.sample_places(lat[use], lon[use], when, n=a.n, seed=seed, now=now, tie=table)
+            one = np.stack([gf.sample(lat[p], lon[p], when, n=a.n, seed=seed, now=now)[0] for p in use])
+            sep = np.stack([gf.sample(lat[p], lon[p], when, n=a.n, seed=(seed, 7, int(p)), now=now)[0] for p in use])
+            calls += 3 * len(use)
+            first_same &= np.array_equal(tied[0], one[0])
+            same_bits &= np.array_equal(gf.sample_places(lat[use[-1:]], lon[use[-1:]], when, n=a.n, seed=seed, now=now, tie=table)[0][0], one[-1])
+            at = np.full(len(idx), -1); at[use] = np.arange(len(use))
+            ii, jj = I[pr], J[pr]
+            for k, v in enumerate(V):
+                both = np.isfinite(o[ii, k]) & np.isfinite(o[jj, k])
+                f = (both * GW).sum(1) >= .8 * GW.sum()
+                w = both[f] * GW; w = (w / w.sum(1, keepdims=True)).astype(np.float32)
+                y = (np.nan_to_num(o[jj[f], k] - o[ii[f], k]) * w).sum(1)
+                cr = []
+                for x in (tied, one, sep):
+                    s = x[:, :, COL[v]]
+                    cr.append(np.concatenate([fair_crps(np.einsum("pnh,ph->pn", s[at[jj[f][q:q + 512]]] - s[at[ii[f][q:q + 512]]], w[q:q + 512]), y[q:q + 512])
+                                              for q in range(0, len(y), 512)] or [np.empty(0)]))
+                R.append(np.column_stack([np.full(len(y), int(valid[r].astype(int))), np.full(len(y), L), np.full(len(y), k), ii[f], jj[f], dist[pr][f], *cr]))
+        runs[ym] = round(time.time() - t0, 1)
+        print(ym, f"{runs[ym]} s, {calls} sample() calls so far, peak {peak_gb():.2f} GB", flush=True)
+    R = np.concatenate(R)
+    rng, NB = np.random.default_rng(0), 1000
+    out = {}
+    for g, (lo, hi) in GROUPS.items():
+        for d0, d1 in ((0, 300), (300, 600), (0, 600), (600, 1000), (1000, 1500)):
+            for k, v in enumerate(V):
+                q = R[(R[:, 2] == k) & (R[:, 5] >= d0) & (R[:, 5] < d1) & (np.round(R[:, 1] / 24) >= lo) & (np.round(R[:, 1] / 24) <= hi)]
+                nt = len(np.unique(q[:, [0, 3, 4]], axis=0)) if len(q) else 0
+                if nt < 30:
+                    continue
+                tu, ti = np.unique(q[:, 0], return_inverse=True)
+                i1, i2 = q[:, 3].astype(int), q[:, 4].astype(int)
+                m = {}
+                bs = {"one_seed": [], "separate": []}
+                for _ in range(NB):
+                    w = np.bincount(rng.integers(len(tu), size=len(tu)), minlength=len(tu))[ti] * (wp := np.bincount(rng.integers(len(idx), size=len(idx)), minlength=len(idx)))[i1] * wp[i2]
+                    if w.sum():
+                        c = w @ q[:, 6:9]
+                        bs["one_seed"].append(c[0] / c[1]); bs["separate"].append(c[0] / c[2])
+                for z, nm in ((7, "one_seed"), (8, "separate")):
+                    m["vs_" + nm] = dict(pct=round(100 * (q[:, 6].sum() / q[:, z].sum() - 1), 2), ci=(100 * (np.quantile(bs[nm], [.025, .975]) - 1)).round(2).tolist())
+                out[f"{g} {d0}-{d1} km {v}"] = dict(pair_times=nt, dates=len(tu), pairs=len(np.unique(q[:, 3:5], axis=0)), **m)
+    good = [v for v in V if all((c := out.get(f"d7-10 0-600 km {v}", {}).get(k)) and c["pct"] <= -3 and c["ci"][1] < 0 for k in ("vs_one_seed", "vs_separate"))]
+    verdict = "PASS" if len(good) >= 2 and same_bits and first_same else "FAIL"
+    for k, m in out.items():
+        print(f"{k:24s} pair-times {m['pair_times']:6d} dates {m['dates']:3d} | vs one seed {m['vs_one_seed']['pct']:+.1f} {m['vs_one_seed']['ci']} | vs separate {m['vs_separate']['pct']:+.1f} {m['vs_separate']['ci']}")
+    print(f"{verdict}: {good} meet the rule; one place alone bit for bit: {same_bits}; first place of a list bit for bit: {first_same}")
+    return dict(step="judge", year=a.year, fit_years=fit_years, table=table, n=a.n, leads=a.leads, sample_calls=calls, scores=out, variables_that_pass=good,
+                one_place_bits=bool(same_bits), first_place_bits=bool(first_same), verdict=verdict, seconds=runs)
+
+
+def main():
+    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
+    ap.add_argument("step", choices=("fit", "judge"))
+    ap.add_argument("--year", type=int, choices=(2021, 2022))
+    ap.add_argument("--until", type=int, nargs="+", default=[2020, 2021], choices=(2016, 2017, 2018, 2019, 2020, 2021))
+    ap.add_argument("--first", type=int, default=2016, choices=range(2016, 2022))
+    ap.add_argument("--months", type=int, nargs="+", default=list(range(1, 13)))
+    ap.add_argument("--leads", type=int, nargs="+", default=[48, 120, 168, 192, 216, 240])
+    ap.add_argument("--n", type=int, default=200)
+    ap.add_argument("--out", required=True)
+    a = ap.parse_args()
+    if a.step == "judge" and a.year is None:
+        ap.error("judge needs --year")
+    if os.path.exists(a.out):
+        raise SystemExit(f"{a.out} exists, not overwritten")
+    gf = G.GlobalForecast(BUNDLE)
+    res = fit_step(a, gf) if a.step == "fit" else judge_step(a, gf)
+    res.update(bundle_sha256=gf.sha256, peak_gb=round(peak_gb(), 2))
+    with open(a.out, "w", encoding="utf-8") as f:
+        json.dump(res, f, indent=1)
+    print("wrote", a.out, "| peak", res["peak_gb"], "GB")
+
+
+if __name__ == "__main__":
+    main()
--- /dev/null
+++ b/tests/test_v3_fc01_places.py
@@ -0,0 +1,96 @@
+"""V3 fc.01: several places at once (GlobalForecast.sample_places)."""
+from datetime import datetime, timezone
+
+import numpy as np
+import pytest
+
+from tempest.forecast import modeF_global as mf
+from tempest.output import global_forecast as gfm
+from tests.test_global_forecast import bundle, fake_doc  # noqa: F401  (fixture)
+from tests.test_modeF_global import NEEDS_STATICS
+
+NOW, WHEN = datetime(2026, 12, 1, 7), "2026-12-03T18"
+START = int(datetime(2026, 12, 1, 0, tzinfo=timezone.utc).timestamp())
+LAT, LON = [48.0, 48.5, 50.0, 35.0], [8.0, 8.0, 12.0, 20.0]
+
+
<email>
+def gf(bundle, tmp_path, monkeypatch):  # noqa: F811
+    monkeypatch.setattr(gfm, "CACHE", tmp_path / "cache")
+    g = gfm.GlobalForecast(str(bundle))
+    A = np.random.default_rng(5).standard_normal((mf.D, 6))
+    C = A @ A.T + np.eye(mf.D)
+    s = np.sqrt(np.diag(C))
+    g.chol = np.tile(np.linalg.cholesky(C / s / s[:, None]), (4, 1, 1))     # columns tied inside a profile, as in the served table
+    return g
+
+
+def fetch(lat, lon, day, elev):
+    return fake_doc(START)
+
+
<email>("fit", sorted(gfm.PLACE_TIE))
+def test_tie_matrix_is_positive_definite(fit):
+    rng = np.random.default_rng(0)
+    near = rng.uniform(0, 1e-3, (200, 2)) + [50, 179.9995]                   # 200 places within 100 m, across the date line
+    far = np.stack([np.degrees(np.arcsin(rng.uniform(-1, 1, 400))), rng.uniform(-180, 180, 400)], 1)
+    q = np.concatenate([near, far])
+    assert len(gfm.PLACE_TIE[fit]) == 3
+    for tie in gfm.PLACE_TIE[fit]:
+        R = gfm.place_tie(q[:, 0], q[:, 1], *tie)
+        assert np.linalg.eigvalsh(R).min() > .5 * (1 - tie[0]) and np.allclose(R, R.T) and (np.diag(R) == 1).all()
+    for bad in ((1.0, 500, 1), (.9, 500, 2.1), (.9, -1, 1), (float("nan"), 500, 1)):
+        with pytest.raises(ValueError):
+            gfm.place_tie([0, 1], [0, 1], *bad)
+
+
+@NEEDS_STATICS
+def test_one_place_first_place_and_repeats_are_bit_for_bit(gf):
+    kw = dict(n=32, now=NOW, fetch=fetch)
+    ref, ri = gf.sample(48.0, 8.0, WHEN, seed=3, **kw)
+    x, i = gf.sample_places(48.0, 8.0, WHEN, seed=3, **kw)
+    assert x.shape == (1, 32, mf.D + 3) and x.dtype == ref.dtype and np.array_equal(x[0], ref)
+    assert {k: v for k, v in i[0].items() if k not in ("quality", "place_tie")} == {k: v for k, v in ri.items() if k != "quality"}
+    y, j = gf.sample_places([48.0, 50.0, 48.0, 48.0], [8.0, 12.0, 368.0, 8.0], WHEN, seed=3, **kw)
+    assert np.array_equal(y[0], ref) and np.array_equal(y[3], ref) and np.array_equal(y[2], ref) and not np.array_equal(y[1], ref)
+    assert len(j) == 4 and "modeF-places-tied" in j[1]["quality"] and max(gfm.PLACE_TIE) in j[1]["place_tie"]
+    assert np.array_equal(y, gf.sample_places([48.0, 50.0, 48.0, 48.0], [8.0, 12.0, 368.0, 8.0], WHEN, seed=3, **kw)[0])
+    assert np.array_equal(gf.sample(48.0, 8.0, WHEN, seed=3, eps=np.random.default_rng(3).standard_normal((32, mf.D)), **kw)[0], ref)
+
+
+@NEEDS_STATICS
+def test_each_place_keeps_its_law_and_the_tie_is_the_table(gf):
+    n, kw = 20000, dict(now=NOW, fetch=fetch)
+    x, info = gf.sample_places(LAT, LON, WHEN, n=n, seed=1, **kw)
+    assert info[0]["lead_h"] == 66
+    R = gfm.place_tie(LAT, LON, *gfm.PLACE_TIE[max(gfm.PLACE_TIE)][0])       # 66 h = lead days 1-3
+    uvt = slice(0, 3 * gfm.NH)
+    for p in range(1, len(LAT)):
+        one = gf.sample(LAT[p], LON[p], WHEN, n=n, seed=99, **kw)[0][:, uvt]
+        a, b, s = x[p][:, uvt].mean(0), one.mean(0), one.std(0)
+        assert (np.abs(a - b) < .06 * s).all() and np.allclose(x[p][:, uvt].std(0), s, rtol=.05)
+        assert np.abs(np.corrcoef(x[p][:, uvt], rowvar=False) - np.corrcoef(one, rowvar=False)).max() < .06      # ties inside the profile
+    for p in range(len(LAT)):
+        for q in range(p):
+            r = [np.corrcoef(x[p][:, c], x[q][:, c])[0, 1] for c in (0, 60, 100)]
+            assert np.abs(np.array(r) - R[p, q]).max() < .04
+
+
+@NEEDS_STATICS
+def test_lead_group_runs_and_refusals(gf):
+    kw = dict(n=4, now=NOW)
+    tie = [(.9, 500, 1), (.8, 500, 1), (.7, 500, 1)]
+    for hours, group in ((6, 1), (66, 1), (120, 2), (240, 3)):
+        start = int(datetime(2026, 12, 3, 18, tzinfo=timezone.utc).timestamp()) - 3600 * hours
+        gfm.CACHE = gfm.CACHE.parent / f"c{hours}"
+        _, i = gf.sample_places(LAT, LON, WHEN, tie=tie, fetch=lambda *_: fake_doc(start), **kw)
+        assert i[0]["place_tie"] == f"custom, lead group {group}"
+    gfm.CACHE = gfm.CACHE.parent / "runs"
+    _, i = gf.sample_places(LAT[:2], LON[:2], WHEN, fetch=lambda la, *_: fake_doc(START - (21600 if la > 48.2 else 0)), **kw)
+    assert all("modeF-places-different-runs" in q["quality"] for q in i)
+    for la, lo in (([1, 2], [1]), ([], []), ([np.nan], [1.0])):
+        with pytest.raises(ValueError):
+            gf.sample_places(la, lo, WHEN, fetch=fetch, **kw)
+    gf.mix = {"w": 1}
+    with pytest.raises(SystemExit):
+        gf.sample_places(LAT, LON, WHEN, fetch=fetch, **kw)
```

## Rows for `scripts/queue/queue.jsonl`
```
{"id": "fc01_tie_fit2020", "idea_id": "fc-places-together", "plan_row": "fc.01", "priority": "0_NOW", "order": 3.495, "lane": "cpu_light", "threads": 4, "ram_gb": 2, "max_hours": 1, "depends_on": [], "out": "data/kit/v3/fc/fc01_tie_fit2020", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_fc01_places_judge.py fit --first 2016 --until 2020 --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "fc01_places_judge_2021", "idea_id": "fc-places-together", "plan_row": "fc.01", "priority": "0_NOW", "order": 3.496, "lane": "cpu_light", "threads": 4, "ram_gb": 2, "max_hours": 2.5, "depends_on": [], "out": "data/kit/v3/fc/fc01_places_judge_2021", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_fc01_places_judge.py judge --year 2021 --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
{"id": "fc01_places_judge_2022", "idea_id": "fc-places-together", "plan_row": "fc.01", "priority": "0_NOW", "order": 3.497, "lane": "cpu_light", "threads": 4, "ram_gb": 2, "max_hours": 2.5, "depends_on": ["fc01_places_judge_2021"], "out": "data/kit/v3/fc/fc01_places_judge_2022", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_fc01_places_judge.py judge --year 2022 --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
```
- `fc01_tie_fit2020` is optional. It refits the table on all 12 months and prints the gap to the shipped one. Do not change the shipped table after a judge row has run.
- If 2021 fails, cancel the 2022 row: the rule needs both years, and 2022 then stays unused.
- The judge refuses to overwrite its output.

## 3. What could make it wrong
Self-made attack: what of the offline gain could vanish in the real path?

1. **It already shrank for u.** Offline: -21.8 / -11.2 % from 45 pairs of places. Real path, April: -22.1 / -3.1 %. One tie for all three variables is too strong for u beyond 300 km and too weak for T. The rule needs 2 of 3, so v and T carry it. A tie per variable could help u, but it changes the ties inside a profile, so it is a new idea and not part of this patch.
2. **The gain against one seed is the easy half.** One seed ties places 600 km apart at 1.0, which is plainly wrong. The gain against separate seeds is the honest measure of the tie.
3. **The curve cannot go below 0.** Measured u and v ties are -.06 to -.10 beyond about 1,450 km. The patch gives about 0 there.
4. **ERA5 is smoother than balloons.** The tie is fitted on ERA5; at days 1-3 the balloon ties are lower. The rule looks at days 7-10 only, so read the d1-3 lines before anyone uses this for short leads.
5. **Layer mean against single height.** The tie is fitted on the 0-12 km mean. Single heights, wind near the ground and RH were not judged.
6. **Few independent dates.** About 30 dates a year have balloons at 00 or 12 UTC. The bootstrap resamples dates and places, but one season can still dominate.
7. **Not the live service.** The judge gives `sample()` archived HRES as its document. The live 0.25 degree feed, and places served from different runs, are not tested. Different runs are flagged (`modeF-places-different-runs`).
8. **Balloon places are mostly on land.** Ocean pairs are untested, and the tie depends on neither latitude nor direction.
9. **Same stations in fit and judge.** The fit uses ERA5 at the places where the balloons are judged, in earlier years. With three numbers per lead group I expect little effect, but I did not test left-out stations.

Not done: `tempest_arknet/api.py` still calls `sample()` for one place, so users cannot reach this yet. Mix bundles are refused, and `clim` and `daci` are not offered for lists.

## 4. Next experiment, with a pass rule written first
Run `fc01_places_judge_2021`, then `fc01_places_judge_2022`. Pass (the plan's rule, unchanged): days 7-10, 0-600 km, at least 3 % better than one seed and than separate seeds, interval below 0, for the same 2 of u, v, T on 2022; the same sign on 2021; `one_place_bits` and `first_place_bits` true. The script's verdict is per year, so check "same sign on 2021" by hand. If it passes, the user decides whether the public call gets a list form.
