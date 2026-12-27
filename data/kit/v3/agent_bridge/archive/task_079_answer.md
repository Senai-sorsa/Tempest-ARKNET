# Answer to task_079

answered 2026-12-26 16:52; check it before use

# task_079: 100-300 m wind on reported levels only (D-27)

## 1. Answer
1. Patch ready and tested: `v3_screen_score.py --reported FILE`. Without the option, output is identical to today's. With it, reported levels decide and the old score stands beside it.
2. It removes 31 % of the u, v values at 0-1 km (12,294 -> 8,431), but no case and no station drops out of a judged cell. Seed-to-seed noise in the six changed cells stays about the same.
3. Use it only for rows registered after the table is committed. No finished arm was scored with it.

## 2. Evidence

**The written rule (v1; also in the docstring of `reported_wind.py`)**

| Point | Rule |
|---|---|
| Reported | A wind report within max(15 m, .2 H) of height H, and a level on both sides at most 2000 m apart (code 0 of `balloon_wind_gaps.py`) |
| Line (1), not known (255) | Both left out. On b5 no value with a wind has code 255, so this choice moves nothing today |
| Heights | 100, 150, 200, 300 m, u and v only |
| Changed cells | CRPS u and v 0-1 km, variogram u and v, strong wind 0-1 km, wind direction |
| Unchanged cells | T cells, all cells above 1 km, 1000-10 m shear, jet, ballistic sums (they need 90 % of the weight, and the mask would drop many cases) |
| Strong-wind q90 | At the four heights: the station's own reported winds of 2005-18 (up to 1500 flights each). Elsewhere: the frozen 2019-21 file |
| Threshold needs | 20 reports, else the station is left out at that height, for base and arm alike |
| Size | A 100-300 m number is read only with >= 300 cases from >= 20 stations |
| Mask | One file with a hash, applied to the truth before either arm is scored, so base and arm always share it |

**Cases lost, 2019-21 (1538 cases, 44 stations)**

| Height | With wind | Reported | Line | Stations left |
|---|---|---|---|---|
| 100 m | 1536 | 406 | 1130 (74 %) | 43 |
| 150 m | 1537 | 501 | 1036 (67 %) | 43 |
| 200 m | 1537 | 489 | 1048 (68 %) | 44 |
| 300 m | 1537 | 888 | 649 (42 %) | 43 |

| Cell | Cases before -> after | Stations |
|---|---|---|
| CRPS u, v 0-1 km; variogram u, v; wind direction | 1538 -> 1538 | 44 -> 44 |
| Strong wind 0-1 km | 1512 -> 1526 | 42 -> 44 |
| 100-300 m alone, u or v (new, shown only) | 1537 -> 1276 | 44 -> 44 |
| 100-300 m alone, strong wind (new, shown only) | 1511 -> 1247 | 42 -> 44 |

The strong-wind cell gains cases because two stations without a frozen threshold now have one from their own reports.

**Why the threshold must change with the mask.** Share of reported winds above the threshold at 100 / 150 / 200 / 300 m, where .10 is right:
- frozen file: .161 / .102 / .128 / .124
- new: .104 / .077 / .080 / .091

Mean threshold, frozen -> new: 10.10 -> 10.81, 11.15 -> 11.40, 11.83 -> 12.39, 12.84 -> 14.45 m/s. Five stations miss at least one new threshold (AYM00089532, CAM00071043, CHM00051644, FPM00091948, SPM00008383).

**Noise floor.** Seven same-recipe pairs: `gxs_lr4nf4k` and arm I, three seeds each, and `mr33_siteT10_lw3` against its `_b2`. Numbers are % change. Half width is half the 95 % range by station.

| Cell | rms, old | rms, reported | Largest, old | Largest, reported | Half width, old / reported |
|---|---|---|---|---|---|
| CRPS u 0-1 km | .37 | .33 | .94 | .83 | .41 / .40 |
| CRPS v 0-1 km | .12 | .14 | .22 | .26 | .34 / .33 |
| Variogram u | .08 | .09 | .12 | .14 | .22 / .22 |
| Variogram v | .07 | .08 | .15 | .17 | .18 / .18 |
| Strong wind 0-1 km | .36 | .44 | .77 | .93 | .61 / .60 |
| Wind direction | .10 | .11 | .21 | .21 | .28 / .28 |
| 100-300 m CRPS u (shown) | .40 | .27 | 1.02 | .60 | .44 / .45 |
| 100-300 m CRPS v (shown) | .15 | .17 | .32 | .33 | .37 / .36 |
| 100-300 m strong wind (shown) | .26 | .66 | .57 | 1.63 | .72 / .70 |

- No judged cell moved more than 1 % between seeds, so the 1 % veto line can stay.
- 100-300 m strong wind alone moved 1.63 %, with its range clear of 0, between two nets of one recipe. That is why it is shown and never a veto.
- The largest moves in the u and strong-wind cells come from the `siteT10_lw3` pair, not from the three-seed sets.

**Tests run**
- Default: old and patched scorer on `--smoke`, `gxs_lr4nf4k_s200` against `_s100`: JSON identical apart from `seconds`, printed text identical apart from timings.
- 20 tests pass: 5 new, plus `test_v3_screen_score.py` and `test_wind_gap_fill.py` against the patched scorer.
- `--reported` ran end to end on the same smoke pair. Both diffs apply on a copy of today's repo file.

**How to install**
1. `v3_screen_score.py` has CRLF line ends. Block A is LF: apply it with `sed 's/$/\r/' A.diff | patch -p1 --binary`. Block B is two new LF files: `patch -p1`.
2. Build the table once, from the repo root: `.venv/Scripts/python -W ignore scripts/global/reported_wind.py build`. It takes about 2 min on one core, reads raw reports up to 2021 only, and writes 62 kB to `configs/scoring/reported_wind_2019-21_v1.json`.
3. The sha256 inside must be `6074543316ecc88a85a234d3a214429cbc149163ec43805875af1eb4143c97cf`. If it differs, the input files differ from the ones I read: stop and compare.
4. Commit the table before the first row that uses it. New rows add `--reported configs/scoring/reported_wind_2019-21_v1.json` to the score command. No queued row needs a change, and I add none.

## Block A: apply first (`scripts/global/v3_screen_score.py`)
```diff
--- a/scripts/global/v3_screen_score.py
+++ b/scripts/global/v3_screen_score.py
@@ -2,6 +2,8 @@
 
     python scripts/global/v3_screen_score.py --row mr.35 --base b5_mr16_s100 --arm b5_q7_v10_s100 --target 'u / v variogram -.5 %' --out OUT.json
     several seeds: --base A_s100 A_s200 A_s300 --arm B_s100 B_s200 B_s300 (paired in order, per-case differences averaged over the seeds)
+    --reported FILE (opt-in, D-27; rule and file: reported_wind.py): 100-300 m wind is judged on reported balloon levels only, the same mask for reference
+    and arm; the old score on all levels stands beside it. Without the option nothing changes.
     --stations STA.json: only the left-out stations of v3_mr16_tables.py --step lso; --rule within2pct: the mr.16 reproduction rule
 
 The RAW model decides (user rule 2026-12-24): the b5 files hold the bare nets (rebuild_bench.py model --raw: no spread calibration, no climatology blend; no
@@ -327,19 +329,26 @@
         keep &= np.random.default_rng(1).random(len(c)) < .2; tag += "_smoke"
     whole, c = c, c[keep].reset_index(drop=True); y = {v: z[v].astype(float)[keep] for v in "uvT"}; st = c.station.to_numpy(str); sel = np.ones(len(c), bool); H = np.asarray(RE.H, float); low = H <= 1000
     band = {b: np.arange(len(H))[j] for b, j in RE.BAND.items()}; thr = TT.load()["thresholds"]
+    yd, thd, mask = y, thr, None                # the truth and thresholds that decide
+    if a.reported:
+        import reported_wind as RW
+        mask = RW.load(a.reported); yd, thd = RW.apply(mask, c.case, y, H, thr)
     cells15 = [f"crps {v} {b}" for v in "uvT" for b in band] + [f"vario {v}" for v in "uvT"]; lab = [stem([n[3:] if n.startswith("b5_") else n for n in q]) + tag for q in (a.base, a.arm)]
     print(f"### V3 E: {lab[1]} vs {lab[0]} - 2019-21 balloons, {len(c)} cases, {len(set(st))} stations, row {a.row}", flush=True); print(f"signal {SIGNAL}", flush=True)
     q = clim_quantiles(c, H, 100); fold = folds(st)
-    lk = ([], []); raw, mix, ws, cards, side, srv, sws, notes = ([], []), ([], []), ([], []), ([], []), ([], []), ([], []), ([], []), set(); partners = list(load(["b5_" + n for n in PARTNERS], whole, keep))
+    lk = ([], []); raw, mix, ws, cards, side, srv, sws, notes = ([], []), ([], []), ([], []), ([], []), ([], []), ([], []), ([], []), set(); rep, near = ([], []), ([], []); partners = list(load(["b5_" + n for n in PARTNERS], whole, keep))
     for k, names in enumerate((a.base, a.arm)):
         for name, x in zip(names, load(names, whole, keep)):
             if x["u"].shape[1] != 100 or not all(np.isfinite(x[v]).all() for v in "uvT"):
                 raise SystemExit(f"{name}: not 100 finite members")
-            score = lambda e: {**RE.scores(e, y, sel), **RE.tails(e, y, sel, st, thr=thr), "wind direction": direction_crps(e["u"], e["v"], y["u"], y["v"])}  # noqa: E731
-            raw[k].append(score(x)); lk[k].append(tropic_link(x, c.lat.to_numpy(float), H)); e, w = blend_arm(x, q, y, fold, band); mix[k].append(score(e)); ws[k].append(w)
+            score = lambda e, y=y, thr=thr: {**RE.scores(e, y, sel), **RE.tails(e, y, sel, st, thr=thr), "wind direction": direction_crps(e["u"], e["v"], y["u"], y["v"])}  # noqa: E731
+            raw[k].append(score(x))
+            if mask:
+                s = score(x, yd, thd); rep[k].append({**raw[k][-1], **{m: s[m] for m in RW.CELLS}}); near[k].append(RW.near_ground(x, yd, st, H, thd))
+            lk[k].append(tropic_link(x, c.lat.to_numpy(float), H)); e, w = blend_arm(x, q, y, fold, band); mix[k].append(score(e)); ws[k].append(w)
             e, m = served_stack(x, y, c, fold, H, partners); srv[k].append(score(e)); sws[k].append(blend_arm(e, q, y, fold, band)[1]); notes |= set(m)
             cards[k].append(card(name[3:] if name.startswith("b5_") else name, x, y, c, [os.path.join(RB.OUT, name + ".npz")] + ([a.stations] if a.stations else []), tag))
-            side[k].append(dict(spread=spread(x, low), cover=cover90(x, y, low), share=balloon_share(x, y, st, low)))
+            side[k].append(dict(spread=spread(x, low), cover=cover90(x, yd, low), share=balloon_share(x, yd, st, low)))
             print(f"  scored {name} ({time.time() - t0:.0f} s)", flush=True)
 
     def table(s):
@@ -349,6 +358,7 @@
 
     def boot(t, names):
         return [round(float(v), 3) for v in EG.boot(np.mean([t[m] for m in names], 0), st, np.random.default_rng(3))]
+    old, raw = raw, rep if mask else raw        # from here on `raw` is the score that decides
     T, B, S = table(raw), table(mix), table(srv); cells, bcells, scells = ({m: boot(t, [m]) for m in t} for t in (T, B, S))
     mean_card = [leaf_mean([d["part_a"] for d in q_]) for q_ in cards]; lines = [SC.flat(SC.lines_a(m)) for m in mean_card]; mean_side = [leaf_mean(q_) for q_ in side]
     if len(a.arm) > 1:
@@ -380,6 +390,16 @@
                          mean_of_15=dict(zip(("mean", "lo", "hi"), s15)), blend_w=dict(base=SW[0], arm=SW[1]), blend_w_mean=mean_w(SW)),
              flight=dict(note="report only, raw members: density-descent landing, 0-30 m rail wind, peak shear, Max-Q proxy", base=mean_card[0]["flight"], arm=mean_card[1]["flight"]),
              trace=TRACE, seconds=round(time.time() - t0))
+    if mask:
+        O, N = table(old), table(near); ocells = {m: boot(O, [m]) for m in O}; size = {m: (int(np.isfinite(t).sum()), len(set(st[np.isfinite(t)]))) for m, t in N.items()}
+        d["reported"] = dict(note="the cells above and the verdict read 100-300 m wind on reported levels only", version=mask["version"], sha256=mask["sha256"], masked_cells=list(RW.CELLS), levels=RW.counts(mask, z, whole.station.to_numpy(str), H),
+                             near_ground={m: dict(zip(("mean", "lo", "hi"), boot(N, [m])), cases=size[m][0], stations=size[m][1], readable=size[m][0] >= RW.MIN_CASES and size[m][1] >= RW.MIN_STATIONS) for m in N})
+        d["all_levels"] = dict(note="old score, shown for continuity, never in the verdict", cells=ocells, mean_of_15=dict(zip(("mean", "lo", "hi"), boot(O, cells15))), other_cells_worse=[m for m, v in ocells.items() if m not in named and v[0] > 1 and v[1] > 0])
+        print(f"\n100-300 m wind on reported levels only ({mask['version']}, sha256 {mask['sha256'][:16]})\n{'cell':24s} {'REPORTED (decides)':>28s} {'all levels (old, shown)':>30s}")
+        for m in RW.CELLS:
+            r, o = cells[m], ocells[m]; print(f"{m:24s} {r[0]:+7.2f} % [{r[1]:+6.2f}, {r[2]:+6.2f}] {o[0]:+14.2f} % [{o[1]:+6.2f}, {o[2]:+6.2f}]")
+        for m, r in d["reported"]["near_ground"].items():
+            print(f"{m:24s} {r['mean']:+7.2f} % [{r['lo']:+6.2f}, {r['hi']:+6.2f}] shown only, {r['cases']} cases, {r['stations']} stations{'' if r['readable'] else ': too few, not read'}")
     print(f"\n{'cell':24s} {'RAW (decides)':>28s} {'blended (diagnostic)':>30s} {'served stack (diagnostic)':>30s}")
     for m in cells:
         r, b, s = cells[m], bcells[m], scells[m]; print(f"{m:24s} {r[0]:+7.2f} % [{r[1]:+6.2f}, {r[2]:+6.2f}] {'worse' if r[1] > 0 else 'better' if r[2] < 0 else 'tie':6s} {b[0]:+7.2f} % [{b[1]:+6.2f}, {b[2]:+6.2f}] {s[0]:+7.2f} % [{s[1]:+6.2f}, {s[2]:+6.2f}]")
@@ -398,6 +418,7 @@
     p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
     p.add_argument("--row", default="smoke"); p.add_argument("--base", nargs="+"); p.add_argument("--arm", nargs="+"); p.add_argument("--target", default="crps 0-1 km -.5 %")
     p.add_argument("--stations"); p.add_argument("--rule", choices=("within2pct",)); p.add_argument("--models", default=os.path.join("models", "rebuild")); p.add_argument("--ztrop", default=ZTROP)
+    p.add_argument("--reported", metavar="FILE", help="judge 100-300 m wind on reported balloon levels only (D-27), e.g. configs/scoring/reported_wind_2019-21_v1.json")
     p.add_argument("--out", required=True); p.add_argument("--smoke", action="store_true", help="a fifth of the cases; without --base / --arm two finished nets")
     a = p.parse_args(argv)
     if a.smoke and not a.arm:
```

## Block B: new files (`scripts/global/reported_wind.py`, `tests/test_reported_wind.py`)
```diff
--- /dev/null
+++ b/scripts/global/reported_wind.py
@@ -0,0 +1,123 @@
+"""D-27: which 100-300 m winds of the b5 balloons were reported, and the strong-wind thresholds that go with them.
+
+Rule v1, fixed before any run is judged with it:
+  reported   the raw IGRA report has a wind within max(15 m, 0.2 H) of the height H and a level on both sides of it (code 0 of balloon_wind_gaps.py);
+             a line (code 1) and "not known" (code 255) are both left out, for the reference and the arm alike
+  heights    100, 150, 200, 300 m; u and v only. All other heights, and all temperatures, are scored as before
+  cells      CELLS below; layer sums (bwind) and the 1000 m - 10 m shear stay on all levels
+  q90        at the four heights: the station's own reported winds of 2005-18; at the other heights the frozen 2019-21 file as before.
+             fewer than MIN_REPORTS reports: no threshold, the station is left out of the strong-wind cell at that height
+  size       a 100-300 m number is read only with >= MIN_CASES cases from >= MIN_STATIONS stations
+  python scripts/global/reported_wind.py build [--out F]   write the file from the raw reports, about 2 min, one core (refuses to overwrite)
+  python scripts/global/reported_wind.py check [--out F]   print the counts of a file
+Use: v3_screen_score.py --reported F"""
+import argparse
+import hashlib
+import json
+import os
+import sys
+
+import numpy as np
+import pandas as pd
+
+ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
+VERSION = "reported_wind_2019-21_v1"
+PATH = os.path.join("configs", "scoring", VERSION + ".json")
+HEIGHTS = (100., 150., 200., 300.)
+FIT = (2005, 2018)
+FLIGHTS = 1500                                  # flights per station read for the q90, evenly spread over FIT
+MIN_REPORTS, MIN_CASES, MIN_STATIONS = 20, 300, 20
+CELLS = ("crps u 0-1 km", "crps v 0-1 km", "vario u", "vario v", "tw spd>q90 0-1 km", "wind direction")
+
+
+def digest(d):
+    return hashlib.sha256(json.dumps({k: v for k, v in d.items() if k != "sha256"}, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
+
+
+def q90(spd, gap):
+    """spd, gap (n, 4) -> four thresholds from the reported winds only, None below MIN_REPORTS"""
+    a = np.where(gap == 0, spd, np.nan); n = np.isfinite(a).sum(0)
+    return [round(float(np.nanquantile(a[:, j], .9)), 4) if n[j] >= MIN_REPORTS else None for j in range(a.shape[1])]
+
+
+def build():
+    import balloon_wind_gaps as BG
+    import earthgram_global as EG
+    import rebuild_bench as RB
+    from tempest.geo import holdout
+    c = pd.read_csv(RB.case_files("b5")[0]); H = np.asarray(EG.heights(), float); j = np.searchsorted(H, HEIGHTS); jb = np.searchsorted(BG.HB, HEIGHTS)
+    if not c.year.between(2019, 2021).all() or np.any(holdout.locked_mask(c.lat.to_numpy(), c.lon.to_numpy())):
+        raise SystemExit("b5 cases: a year outside 2019-21 or a holdout place")
+    t_case = pd.to_datetime(c.time_utc).to_numpy("M8[h]"); gap = np.full((len(c), len(HEIGHTS)), 255, int); thr, n = {}, {}
+    for sid in sorted(c.station.unique()):
+        i = np.flatnonzero(c.station == sid)
+        t, _, _, _, p = EG.load_station(os.path.join(ROOT, "data", "igra_heights", sid + ".npz"))
+        k = np.flatnonzero((t.year >= FIT[0]) & (t.year <= FIT[1]) & np.isfinite(p["u"][:, j]).any(1))
+        k = k[np.unique(np.linspace(0, len(k) - 1, min(len(k), FLIGHTS)).astype(int))] if len(k) else k
+        spd = np.hypot(p["u"][k][:, j], p["v"][k][:, j]).astype(float); g = np.full(spd.shape, 255, int)
+        _, r = BG.station((sid, np.arange(len(i) + len(k)), np.concatenate([t_case[i], t[k].to_numpy("M8[h]")])))
+        if r is not None:
+            row, full = r[0], np.full((len(i) + len(k), len(HEIGHTS)), 255, int); full[row] = r[3][:, jb]; gap[i], g = full[:len(i)], full[len(i):]
+        thr[sid] = q90(spd, g); n[sid] = (np.isfinite(spd) & (g == 0)).sum(0).tolist(); print(sid, len(i), "cases", thr[sid], n[sid], flush=True)
+    d = dict(version=VERSION, heights_m=list(HEIGHTS), fit_years=list(FIT), min_reports=MIN_REPORTS, case=c.case.tolist(), gap=gap.tolist(), q90=thr, reports=n)
+    d["sha256"] = digest(d)
+    return d
+
+
+def load(path=PATH):
+    with open(path, encoding="utf-8") as f:
+        d = json.load(f)
+    if d.get("version") != VERSION or digest(d) != d.get("sha256"):
+        raise SystemExit(f"{path}: wrong version, or edited after it was built")
+    return d
+
+
+def apply(d, case, y, H, thr):
+    """truth and thresholds on reported levels: (y', thr'), copies. y' has no u, v at the four heights where the balloon did not report."""
+    pos = {k: i for i, k in enumerate(d["case"])}
+    if set(case) - set(pos):
+        raise SystemExit("the reported-level file does not hold all scored cases")
+    g = np.array(d["gap"])[[pos[k] for k in case]]; j = [int(np.flatnonzero(np.asarray(H) == h)[0]) for h in d["heights_m"]]
+    out = {v: a.copy() for v, a in y.items()}
+    for v in "uv":
+        out[v][:, j] = np.where(g == 0, out[v][:, j], np.nan)
+    spd = {k: np.array(t, float) for k, t in thr["spd>q90"].items()}
+    for k in spd:
+        spd[k][j] = [np.nan if q is None else q for q in d["q90"].get(k, [None] * len(j))]
+    return out, {**thr, "spd>q90": spd}
+
+
+def near_ground(x, y, st, H, thr):
+    """{name: per case} 100-300 m only, for the shown lines"""
+    import earthgram_global as EG
+    j = [int(np.flatnonzero(np.asarray(H) == h)[0]) for h in HEIGHTS]; t = np.array([thr["spd>q90"].get(s, np.full(len(H), np.nan)) for s in st])[:, j]
+    xs, ys = (np.hypot(d["u"][..., j], d["v"][..., j]) for d in (x, y))
+    r = {f"crps {v} 100-300 m": EG.crps(x[v][..., j], y[v][:, j]) for v in "uv"}
+    r["tw spd>q90 100-300 m"] = EG.crps(np.maximum(xs, t[:, None]), np.maximum(ys, t))
+    return {k: np.where(np.isfinite(a).any(1), np.nansum(a, 1) / np.maximum(np.isfinite(a).sum(1), 1), np.nan) for k, a in r.items()}
+
+
+def counts(d, y, st, H):
+    """{height: cases with a wind, reported, line, not known, stations with a reported wind}"""
+    pos = [int(np.flatnonzero(np.asarray(H) == h)[0]) for h in d["heights_m"]]; g = np.array(d["gap"]); r = {}
+    for m, (h, j) in enumerate(zip(d["heights_m"], pos)):
+        ok = np.isfinite(y["u"][:, j]) & np.isfinite(y["v"][:, j])
+        r[f"{h:.0f} m"] = dict(with_wind=int(ok.sum()), reported=int((ok & (g[:, m] == 0)).sum()), line=int((ok & (g[:, m] == 1)).sum()),
+                               not_known=int((ok & (g[:, m] == 255)).sum()), stations=len(set(st[ok & (g[:, m] == 0)])))
+    return r
+
+
+if __name__ == "__main__":
+    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("cmd", choices=("build", "check")); ap.add_argument("--out", default=PATH)
+    a = ap.parse_args()
+    if a.cmd == "build":
+        if os.path.exists(a.out):
+            raise SystemExit(f"{a.out} exists: never overwritten")
+        s = json.dumps(build(), separators=(",", ":")) + "\n"
+        with open(a.out, "x", encoding="utf-8", newline="\n") as f:
+            f.write(s)
+    import rebuild_bench as RB
+    import rebuild_exp as RE
+    d = load(a.out); fc, ft = RB.case_files("b5"); z = np.load(ft); print(d["version"], "sha256", d["sha256"][:16])
+    for h, r in counts(d, {v: z[v] for v in "uv"}, pd.read_csv(fc).station.to_numpy(str), RE.H).items():
+        print(h, r)
--- /dev/null
+++ b/tests/test_reported_wind.py
@@ -0,0 +1,58 @@
+"""D-27: 100-300 m wind on reported balloon levels only (reported_wind.py, v3_screen_score.py --reported)"""
+import json
+import sys
+
+import numpy as np
+import pytest
+
+sys.path[:0] = ["scripts/global"]
+import balloon_wind_gaps as BG
+import reported_wind as RW
+
+H = np.array([10., 50., 100., 150., 200., 300., 500.])
+
+
+def table(tmp_path, gap, q=(5., 6., 7., 8.)):
+    d = dict(version=RW.VERSION, heights_m=list(RW.HEIGHTS), fit_years=[2005, 2018], min_reports=20, case=["a", "b", "c"], gap=gap, q90={"s": list(q)}, reports={"s": [99] * 4})
+    d["sha256"] = RW.digest(d); f = tmp_path / "r.json"; f.write_text(json.dumps(d)); return f
+
+
+def test_rule_is_the_one_of_the_gap_table():
+    # reports at 0, 92, 230, 1000 m: 100 m within 15 m; 150 and 200 m within 58 and 30 (> 30, <= 40); 300 m 70 > 60; outside the column = not known
+    assert BG.brackets(np.array([0., 92., 230., 1000.]))[2][1:].tolist() == [0, 1, 0, 1]
+    assert BG.brackets(np.array([120., 230.]))[2][1:].tolist() == [255, 0, 0, 255]
+
+
+def test_only_wind_at_the_four_heights_goes_and_inputs_stay(tmp_path):
+    d = RW.load(table(tmp_path, [[0, 1, 255, 0], [0, 0, 0, 0], [1, 1, 1, 1]])); y = {v: np.ones((2, 7)) for v in "uvT"}
+    thr = {"spd>q90": {"s": np.arange(7.), "other": np.arange(7.)}, "T>q90": {"s": np.zeros(7)}}
+    out, t = RW.apply(d, ["c", "a"], y, H, thr)                                                                # by case name, not by row
+    assert np.isnan(out["u"][0, 2:6]).all() and np.isfinite(out["u"][0, [0, 1, 6]]).all()
+    assert np.isnan(out["v"][1]).tolist() == [False, False, False, True, True, False, False]
+    assert np.isfinite(out["T"]).all() and all(np.isfinite(a).all() for a in y.values())
+    assert t["spd>q90"]["s"].tolist() == [0, 1, 5, 6, 7, 8, 6] and thr["spd>q90"]["s"][2] == 2 and t["T>q90"] is thr["T>q90"]
+    assert np.isnan(t["spd>q90"]["other"][2:6]).all()                                                          # no own reports: no threshold
+    with pytest.raises(SystemExit):
+        RW.apply(d, ["a", "x"], y, H, thr)
+
+
+def test_an_edited_file_is_refused(tmp_path):
+    f = table(tmp_path, [[0] * 4] * 3); RW.load(f); f.write_text(f.read_text().replace("[[0,", "[[1,", 1).replace("[[0, ", "[[1, ", 1))
+    with pytest.raises(SystemExit):
+        RW.load(f)
+
+
+def test_q90_reads_reports_only():
+    s = np.tile(np.arange(100.)[:, None], (1, 4)); g = np.zeros((100, 4), int); g[50:, 1] = 1; g[19:, 2] = 1; g[:, 3] = 255
+    a = RW.q90(s, g); assert a[0] == pytest.approx(89.1) and a[1] == pytest.approx(44.1) and a[2:] == [None, None]
+
+
+def test_a_change_on_line_levels_is_not_scored():
+    r = np.random.default_rng(0); x = {v: r.normal(size=(3, 30, 7)) for v in "uv"}; x2 = {v: a.copy() for v, a in x.items()}
+    y = {v: r.normal(size=(3, 7)) for v in "uv"}; st = np.array(["s"] * 3); thr = {"spd>q90": {"s": np.full(7, 1.)}}
+    for v in "uv":
+        y[v][:, 2] = np.nan; x2[v][..., 2] += 9
+    a, b = (RW.near_ground(q, y, st, H, thr) for q in (x, x2)); assert all(np.array_equal(a[m], b[m]) for m in a)
+    for v in "uv":
+        x2[v][..., 3] += 9
+    c = RW.near_ground(x2, y, st, H, thr); assert all((c[m] != a[m]).any() for m in a)
```

## 3. What could make it wrong
- **Reported levels are not a random sample.** Many are "significant levels", sent because the wind turned or peaked there. Base and arm share this, but the score now leans to such days.
- **The 0-1 km cell changes meaning.** 100-300 m falls from about half of its wind values to 27 %, so 10, 50, 500 and 750 m weigh more. An arm that acts only at 100-300 m moves this cell less than before; read the shown 100-300 m lines for it.
- **Lines remain elsewhere.** D-27 names 100-300 m only. In task_069, 34 % of the 500 m and 11 % of the 750 m values were lines too, and 50 m was not looked up.
- **Thin stations.** At 100 m, 14 of 44 stations have fewer than 5 reported cases, and five stations hold 25 % of them.
- **Parts still on all levels:** the shadow card (with the target "T-wind tie gap"), flight lines, blended and served diagnostics. `v3_layerstab_read.py`, `v3_goal2_table.py` and `v3_gapfill_read.py` do not know the option. D-27 is therefore done for the screen scorer only.
- The seven noise pairs are not independent: three seeds give three pairs.
- Not checked: a full (not smoke) run of the patched scorer, `--stations` with `--reported`, a run with three seeds, and the full test suite.

## 4. Next experiment, with a pass rule written first
**Install check, before any row is registered with the option.** Score `b5_mr33_ftI_noix_lr1_s200` against `b5_mr33_ftI_noix_lr1_s100` in full with `--reported`. These are two seeds of one recipe, so no arm is re-judged.
- Pass: the `all_levels` cells equal the cells of the same command without the option, to the last digit; the counts equal the table above; every one of the six changed cells is within 1 %.
- Any miss: do not use the option; send the two JSON files back.

After that, every new row states in its registration whether it is judged with `--reported`. A row registered without it stays without it. The gap fill stays parked: a new score is no reason to open it.
