# Answer to task_091

answered 2026-12-26 20:14; check it before use

## 1. Answer
Both patches are ready and tested, and I see no reason to hold either back. **Part 1:** arm I gives 1.050 (250 m wind steps) and 4.56 (low Ri) at the same heights, as in answer 083; scores, wins and losses do not move. **The wind-change guard changes from missed to met for arm I; the low-Ri guard stays missed.**
**Part 2:** one new call, `global_atmosphere_places`, tied by default, `tied=False` for separate noise; every existing call is untouched.

## 2. Evidence

### Part 1, goal-2 guards at reported heights
Built from the raw reports: all 1,538 b5 cases have one within 1 h; .733 of the heights carry a wind and .659 a temperature. 2 min on one core.

Arm I seed 100, members / balloon at the balloon's reported heights, stations drawn 2,000 times:

| guard | all heights (today) | reported heights | 95 % range |
|---|---|---|---|
| wind step 250 m | 1.130 | 1.050 | 1.00-1.10 |
| 500 m | 1.042 | .984 | .96-1.01 |
| 1000 m | 1.028 | .999 | .97-1.02 |
| 2000 m | 1.024 | 1.012 | .99-1.04 |
| low Ri share | 5.26 | 4.56 | 3.73-5.78 |

- Seeds 200 / 300: 1.051 / 1.050 and 4.53 / 4.55. 083 gave 1.050 [.99, 1.10] and 4.56 [3.8, 5.8]: same values. The small range difference comes from more draws (2,000 instead of 400). On all 875 complete cases and on the 874 of 0xde the result is the same.
- Earth-GRAM gets the same treatment, as ratios to the balloon only: wind steps 1.596 / 1.240 / 1.132 / 1.120 become 1.414 / 1.145 / 1.097 / 1.107, low Ri 6.52 becomes 4.83. It misses both guards either way.
- Only guards change: `ratio`, `verdict`, `floor`, `parts` and the old `guard` values are equal between both modes, on the 0xde table (4 wins, 0 losses, 0 undecided) and on the `dr43_locnoise_s101` table. There no guard changes its result: the base has .812 at 250 m instead of .80, still missed.
- `--old-guards` reproduces 0xde: every number of `eg26_b5_table.json` and every line of its `.log` is equal, and so is `dr43_locnoise_s101_goal2.json`. The one difference in both JSON files is the line `"oni_form": "centred"`: today's unpatched script writes it too (D-30), the recorded files are older.
- `--selftest` output is byte for byte that of today's file.
- JSON names: `guard` (all heights, as before), `guard_reported_heights`, `guard_met` (now decided by the latter for rows 1 and 2), `guard_met_all_heights`, `ref_guard`, and `guard_rule` at the top with version and hash. Run time 37 s instead of 25 s.
- `v3_peak_shear.py` imports this file but uses only `load`, `score`, `ratio` and constants: not touched.

### Part 2, several places in one forecast run
- `global_atmosphere_places(lats, lons, when, tz=None, *, n, seed, elevation, forecast_bundle, now, tied=True)` returns a list of tables and a list of infos, in the order given. Row k is the same state of the air in every table.
- One place alone equals `global_atmosphere(mode="forecast")` bit for bit, tied or not, with and without `elevation`, with `KEYED_RANDOM` on and off (tested). `api.global_atmosphere` is not edited.
- **Why the switch is useful:** calling today's function once per place with the same seed uses the same normals everywhere, so places 5,000 km apart are fully tied. That is neither separate nor right.
- **Order:** the first place is the anchor and has its own call's numbers. A new order changes the draws of the others, not their law or their tie.

What happens to layers after the noise (read in the code, first two rows also tested):

| layer | tie |
|---|---|
| site shift (`elevation`) | kept: a fixed function of each profile |
| fixed shift and scale per height, RH clip | kept |
| router to a station's launches (`station=`) | **breaks it.** Launches are picked per station, so from day 8 the tie fades with the router weight (about a quarter gone at day 10). The new call therefore has no `station=` |
| `chain`, `aux`, `scale`, `balloon=` | climate mode only, not in this path |
| gust law of `_global_forecast_set`, METAR blend | not reached by the new call; those functions still take one place |

- **Mix bundles:** refused, tied or not. Their arm pick is seeded without the place, so it would be the same at every place. For separate places use one call each with its own seed.
- **Different run starts:** the tie stays, with its lead group from the first place, and all infos carry `modeF-places-different-runs`. It is then only roughly right: the leads differ by 6 h or more.

### Tests
On patched copies: 74 passed (new `test_reported_heights.py`, extended `test_v3_fc01_places.py`, and the existing `test_global_forecast.py`, `test_tool_forecast_mode.py`, `test_reported_wind.py`, `tempest_arknet/tests/test_tempest_arknet.py`). Both diffs applied to clean copies and gave my files byte for byte.

**Line ends:** diffs are written with LF. `v3_goal2_table.py`, the two new files of part 1 and `README.md` are LF: apply as they are. Block 2a touches CRLF files: `sed 's/$/\r/' part2a.diff | patch -p1 --binary`.

## Block A: part 1
````diff
--- a/scripts/global/v3_goal2_table.py
+++ b/scripts/global/v3_goal2_table.py
@@ -5,12 +5,14 @@
 Several arms are seeds of one model: per-case scores are averaged first. Names are files data/kit/rebuild/b5_<name>.npz.
 Win: ratio <= .95 and its 95 % station range below 1. Tie: range holds 1 and ratio <= 1.01. "better": range below 1, short of 5 %.
 Loss: range above 1. Undecided: range holds 1 and ratio > 1.01; it blocks a goal-2 claim (set 2026-12-26, before any Earth-GRAM number on b5).
-Goal 2 is met with >= 4 wins, no loss, nothing undecided and every guard met, and only against Earth-GRAM (print ratios, never its scores)."""
+Goal 2 is met with >= 4 wins, no loss, nothing undecided and every guard met, and only against Earth-GRAM (print ratios, never its scores).
+Guards 1 and 2 (D-32, 2026-12-26) are decided at the heights the balloon reported, members and balloon alike (reported_heights.py); the reading at all
+heights is printed beside. --old-guards gives the table as before the ruling (0xde and earlier), byte for byte."""
 import argparse, json, os, sys
 ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
 import numpy as np
 import pandas as pd
-import rebuild_bench as RB, rebuild_exp as RE, wind_qc
+import rebuild_bench as RB, rebuild_exp as RE, reported_heights as RH, wind_qc
 from v3_report_rows import TAILS, fair_thresholds
 from v3_shadow_card import fall_drift, richardson
 
@@ -67,6 +69,12 @@
     name = {1: "mean", 2: "share", 3: "p95", 4: "mean", 5: "90 % cover", 6: "outside rate", 7: "calm+inv share"}
     return {k: (name[k], [round(float(t), 3) for t in r[k]], bool(met[k])) for k in r}
 
+def same_heights(x, y, thr, A):
+    """guards 1 and 2 with members and balloons read at the balloon's reported heights: {measure: (values, met)}"""
+    X, Y = (feats(RH.apply(A, q), thr) for q in (x, {k: q[:, None] for k, q in y.items()}))
+    r = {i: [np.nanmean(X[k]) / np.mean(Y[k]) for k in PARTS[i]] for i in (1, 2)}
+    return {i: ([round(float(t), 3) for t in v], bool(max(abs(t - 1) for t in v) <= {1: .1, 2: .2}[i])) for i, v in r.items()}
+
 def partners(c):
     """index pairs: same station and calendar month, other year"""
     yr = c.year.to_numpy(); G = c.groupby([c.station, pd.to_datetime(c.time_utc).dt.month]).indices.values()
@@ -111,7 +119,8 @@
 
 def main():
     p = argparse.ArgumentParser(); p.add_argument("--arm", nargs="+", default=["mr33_ftI_noix_lr1_s100"]); p.add_argument("--ref"); p.add_argument("--out")
-    p.add_argument("--selftest", action="store_true"); a = p.parse_args()
+    p.add_argument("--selftest", action="store_true"); p.add_argument("--old-guards", action="store_true", help="wind-step and low-Ri guards at all heights, as in 0xde")
+    p.add_argument("--reported-heights", default=RH.PATH); a = p.parse_args()
     if a.out and os.path.exists(a.out):
         raise SystemExit(f"{a.out} exists: never overwritten")
     nets = a.arm + ([a.ref] if a.ref and not a.ref.startswith(("clim", "gram")) else [])
@@ -128,23 +137,35 @@
     if ref:      # b5_clim.npz holds the judged balloon itself in 24 % of the 2019-20 cases, so 2021 only
         keep = (np.isfinite(ref["T"][..., 0]).sum(1) >= 30) & ((a.ref != "clim") | (c.year.to_numpy()[ok] == 2021))
     cut = lambda d: {k: q[keep] for k, q in d.items()}
-    y, Y, F, thr, st, ok = cut(y), cut(Y), cut(F), cut(thr), st[keep], ok[keep]; S, G, R, rows = [], [], F, {}
+    y, Y, F, thr, st, ok = cut(y), cut(Y), cut(F), cut(thr), st[keep], ok[keep]; S, G, R, rows, N, NR = [], [], F, {}, [], None
+    d32 = None if a.old_guards else RH.load(a.reported_heights); lines = d32 and RH.lines(d32, c.case.to_numpy(str)[ok], H)
     print(f"{len(ok)} complete cases, {len(set(st))} stations, {np.isfinite(F['7 pad wind']).sum()} with a partner year")
     for n in a.arm:
         x = load(n, c, ok); X = feats(x, thr); S.append({k: score(k, X[k], Y[k]) for k in Y}); G.append(guards(X, Y, x, y))
+        if d32:
+            N.append(same_heights(x, y, thr, lines))
     if ref:
-        X = feats(cut(ref), thr); R = {k: score(k, X[k], Y[k]) for k in Y}
+        ref = cut(ref); X = feats(ref, thr); R = {k: score(k, X[k], Y[k]) for k in Y}
+        if d32:
+            g = guards(X, Y, ref, y); NR = {i: dict(guard_all_heights=g[i][1], guard_reported_heights=v[0], met=v[1]) for i, v in same_heights(ref, y, thr, lines).items()}
     A = {k: np.mean([s[k] for s in S], 0) for k in Y}
     for i, name in NAMES.items():
         q, f = ratio(MAIN[i], A, R, st), ratio(MAIN[i], A, F, st); met = all(g[i][2] for g in G); part = {k[2:]: (ratio([k], A, R, st), ratio([k], A, F, st)[0]) for k in PARTS[i]}
+        if d32 and i in (1, 2):
+            met = all(g[i][1] for g in N)
         rows[name] = dict(ratio=q, verdict=verdict(*q), floor=f, guard=[g[i][:2] for g in G], guard_met=met, parts=part)
         print(f"{i} {name:17s}{q[0]:.3f} [{q[1]:.3f}, {q[2]:.3f}] {verdict(*q):7s}floor {f[0]:.3f}  guard {'met' if met else 'MISSED'}: {G[0][i][0]} {[g[i][1] for g in G]}")
+        if d32 and i in (1, 2):
+            rows[name] |= dict(guard_reported_heights=[g[i][0] for g in N], guard_met_all_heights=all(g[i][2] for g in G), **({"ref_guard": NR[i]} if NR else {}))
+            print(f"    guard decided at reported heights: {[g[i][0] for g in N]} (line above: all heights, {'met' if rows[name]['guard_met_all_heights'] else 'MISSED'})"
+                  + (f"; {a.ref}: {NR[i]['guard_reported_heights']}, all heights {NR[i]['guard_all_heights']}" if NR else ""))
         if len(part) > 1:
             print("    " + "; ".join(f"{k} {t[0]:.3f} [{t[1]:.3f}, {t[2]:.3f}] floor {o:.3f}" for k, (t, o) in part.items()))
     v = [r["verdict"] for r in rows.values()]; miss = [n for n, r in rows.items() if not r["guard_met"]]
     print(f"against {a.ref or 'the noise floor'}: wins {v.count('W')} of 7, losses {v.count('L')}, undecided {v.count('undecided')}, guards missed: {', '.join(miss) or 'none'}")
     if a.out:
-        json.dump(dict(arm=a.arm, ref=a.ref, oni_form=form, cases=len(ok), rows=rows), open(a.out, "w"), indent=1)
+        rule = {} if a.old_guards else dict(guard_rule=f"D-32: 1 and 2 at reported heights, {d32['version']} {d32['sha256'][:16]}")
+        json.dump(dict(arm=a.arm, ref=a.ref, oni_form=form, cases=len(ok), **rule, rows=rows), open(a.out, "w"), indent=1)
 
 if __name__ == "__main__":
     main()
--- /dev/null
+++ b/scripts/global/reported_heights.py
@@ -0,0 +1,112 @@
+"""D-32: at which of the 44 heights did each b5 balloon report a wind and a temperature? For the goal-2 guards on wind steps and low Ri.
+
+Rule v1 (answer 083, ruled 2026-12-26):
+  kept   a height with a raw report in its own half step (the borders lie midway between neighbours); the lowest and highest height always stay.
+         A report between two heights counts for the nearest one. Report: the raw one nearest in time, at most 1 h from the case
+  apply  all other heights are read from a straight line between kept ones, in the same way for the balloon, the members and any reference
+         (u and v by the wind mask, T by the temperature mask)
+  python scripts/global/reported_heights.py build [--out F]   write the file from the raw reports, a few minutes, one core (refuses to overwrite)
+  python scripts/global/reported_heights.py check [--out F]   print the shares of a file
+Use: v3_goal2_table.py"""
+import argparse
+import json
+import os
+import sys
+
+import numpy as np
+import pandas as pd
+
+ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
+from reported_wind import digest
+
+VERSION = "reported_heights_2019-21_v1"
+PATH = os.path.join("configs", "scoring", VERSION + ".json")
+
+
+def kept(h, H):
+    """report heights (m) -> (len(H),) True where a height has a report in its own half step; both ends True"""
+    k = np.histogram(h, np.r_[-1, (H[1:] + H[:-1]) / 2, 1e9])[0] > 0; k[[0, -1]] = True
+    return k
+
+
+def levels(a):
+    """one parsed report -> heights (m above the first level) with a wind, heights with a temperature; None without a first level"""
+    from tempest.ingest.igra_to_heights import G0, geometric_height, heights_gph, magnus_rh
+    lt2, p, gph, tc, rh, dpd, wd, ws = a.T[1:]; tk = tc / 10 + 273.15
+    z = heights_gph(lt2, p, gph, tk, np.where(np.isfinite(rh), rh / 10, magnus_rh(tk, tk - dpd / 10))); s = np.flatnonzero(lt2 == 1)
+    if not len(s) or not np.isfinite(z[s[0]]):
+        return None
+    h = geometric_height(z * G0, None) - geometric_height(z[s[0]] * G0, None); ok = np.isfinite(h) & (h >= 0)
+    return h[ok & np.isfinite(wd) & np.isfinite(ws)], h[ok & np.isfinite(tk)]
+
+
+def station(sid, t, H):
+    """case hours of one station -> {case number: (wind mask, T mask)}"""
+    import balloon_wind_gaps as BG
+    from tempest.ingest.igra_to_heights import parse
+    want = {str(x) for d in (-1, 0, 1) for x in t + np.timedelta64(d, "h")}; best = {}
+    for tx in BG.raw_text(os.path.join(ROOT, BG.RAW, f"{sid}-data.txt.zip"), want):
+        for hd, a in parse(tx):
+            dt = np.abs((t - np.datetime64(f"{hd[13:17]}-{hd[18:20]}-{hd[21:23]}T{hd[24:26]}", "h")).astype(int)); j = int(dt.argmin())
+            q = levels(a) if dt[j] <= 1 and (j not in best or dt[j] < best[j][0]) else None
+            if q is not None:
+                best[j] = (dt[j], *(kept(h, H) for h in q))
+    return {j: b[1:] for j, b in best.items()}
+
+
+def check_cases(c):
+    from tempest.geo import holdout
+    if not c.year.between(2019, 2021).all() or np.any(holdout.locked_mask(c.lat.to_numpy(float), c.lon.to_numpy(float))):
+        raise SystemExit("b5 cases: a year outside 2019-21 or a holdout place")
+
+
+def build():
+    import rebuild_bench as RB
+    import rebuild_exp as RE
+    H = np.asarray(RE.H, float)[:44]; c = pd.read_csv(RB.case_files("b5")[0]); check_cases(c)
+    t = pd.to_datetime(c.time_utc).to_numpy("M8[h]"); w, T = [""] * len(c), [""] * len(c)
+    for sid, i in c.groupby("station").indices.items():
+        r = station(sid, t[i], H); print(sid, len(i), "cases", len(r), "with a raw report", flush=True)
+        for j, (a, b) in r.items():
+            w[i[j]], T[i[j]] = ("".join("01"[int(q)] for q in m) for m in (a, b))
+    d = dict(version=VERSION, heights_m=H.tolist(), case=c.case.tolist(), wind=w, temperature=T); d["sha256"] = digest(d)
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
+def lines(d, case, H):
+    """{u, v, T: (n, 44, 44)}: values at H -> values at H with straight lines over the heights without a report"""
+    pos = {k: i for i, k in enumerate(d["case"])}
+    if d["heights_m"] != list(H) or any(k not in pos or not d["wind"][pos[k]] or not d["temperature"][pos[k]] for k in case):
+        raise SystemExit("the reported-heights file has other heights, or no raw report for a scored case")
+    r = {}
+    for v in ("wind", "temperature"):
+        k = [np.flatnonzero(np.array(list(d[v][pos[q]])) == "1") for q in case]
+        r[v] = np.stack([np.stack([np.interp(H, H[i], e[i]) for e in np.eye(len(H))], 1) for i in k])
+    return dict(u=r["wind"], v=r["wind"], T=r["temperature"])
+
+
+def apply(A, q):
+    """q {u, v, T: (n, members, 44)} read at the reported heights; a member with a gap stays NaN"""
+    return {k: q[k] @ A[k].transpose(0, 2, 1) for k in "uvT"}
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
+    d = load(a.out); print(d["version"], "sha256", d["sha256"][:16], "cases", len(d["case"]), "without a raw report", sum(not k for k in d["wind"]))
+    for v in ("wind", "temperature"):
+        print(v, "share of heights with a report", round(float(np.mean([k.count("1") / len(k) for k in d[v] if k])), 3))
--- /dev/null
+++ b/tests/test_reported_heights.py
@@ -0,0 +1,66 @@
+"""D-32: goal-2 guards 1 and 2 at the heights the balloon reported (scripts/global/reported_heights.py)."""
+import json
+import os
+import sys
+
+import numpy as np
+import pandas as pd
+import pytest
+
+sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "global"))
+import reported_heights as RH
+import v3_goal2_table as G
+
+H = np.asarray(G.H, float)
+
+
+def file_dict(n, wind, T):
+    d = dict(version=RH.VERSION, heights_m=H.tolist(), case=[f"c{i}" for i in range(n)], wind=[wind] * n, temperature=[T] * n)
+    return d | {"sha256": RH.digest(d)}
+
+
+def test_kept_uses_the_nearest_height_and_both_ends():
+    k = RH.kept(np.array([H[5] + .4 * (H[6] - H[5]), H[9] - .4 * (H[9] - H[8])]), H)
+    assert np.flatnonzero(k).tolist() == [0, 5, 9, len(H) - 1]
+    assert np.flatnonzero(RH.kept(np.array([]), H)).tolist() == [0, len(H) - 1]
+
+
+def test_apply_is_a_straight_line_over_the_missing_heights_only():
+    k = np.ones(len(H), int); k[[7, 8, 20]] = 0; full = "1" * len(H)
+    A = RH.lines(file_dict(2, "".join(map(str, k)), full), ["c1", "c0"], H)
+    q = {v: np.random.default_rng(i).normal(size=(2, 3, len(H))) for i, v in enumerate("uvT")}; q["u"][0, 1] = np.nan; r = RH.apply(A, q); on = k == 1
+    assert np.allclose(r["u"][..., on], q["u"][..., on], equal_nan=True) and np.allclose(r["T"], q["T"]) and np.isnan(r["u"][0, 1]).all()
+    assert np.allclose(r["v"][1, 2], np.interp(H, H[on], q["v"][1, 2][on]))
+
+
+def test_file_is_checked(tmp_path):
+    f = tmp_path / "h.json"; d = file_dict(2, "1" * len(H), "1" * len(H)); f.write_text(json.dumps(d)); assert RH.load(f)["case"] == ["c0", "c1"]
+    f.write_text(json.dumps(d | {"wind": ["1" * (len(H) - 1) + "0"] * 2}))
+    with pytest.raises(SystemExit, match="edited"):
+        RH.load(f)
+    with pytest.raises(SystemExit, match="no raw report"):
+        RH.lines(d, ["c0", "c9"], H)
+    with pytest.raises(SystemExit, match="no raw report"):
+        RH.lines(d | {"wind": ["", d["wind"][1]]}, ["c0"], H)
+
+
+def test_other_years_and_holdout_places_are_refused(monkeypatch):
+    from tempest.geo import holdout
+    c = pd.DataFrame(dict(year=[2019, 2021], lat=[48.0, 48.0], lon=[8.0, 8.0])); monkeypatch.setattr(holdout, "locked_mask", lambda la, lo: np.zeros(len(la), bool)); RH.check_cases(c)
+    with pytest.raises(SystemExit):
+        RH.check_cases(c.assign(year=[2019, 2022]))
+    monkeypatch.setattr(holdout, "locked_mask", lambda la, lo: np.ones(len(la), bool))
+    with pytest.raises(SystemExit):
+        RH.check_cases(c)
+
+
+def test_same_heights_ratio_is_one_for_the_balloon_and_drops_unseen_steps():
+    n = 40; z = np.arange(len(H)); y = {k: np.random.default_rng(i).normal(size=(n, len(H))).cumsum(1) for i, k in enumerate("uv")} | {"T": np.tile(290 - .012 * H, (n, 1))}
+    thr = {k: np.full((n, 1), 1e9) for k, _, _ in G.TAILS}
+    w = "".join("1" if i % 3 == 0 else "0" for i in z); A = RH.lines(file_dict(n, w, "1" * len(H)), [f"c{i}" for i in range(n)], H)
+    on = RH.kept(H[::3], H); line = {k: np.stack([np.interp(H, H[on], q) for q in y[k][:, on]]) for k in "uv"} | {"T": y["T"]}
+    full = {k: q[:, None] for k, q in y.items()}
+    r = G.same_heights(full, line, thr, A)                                     # a balloon that only shows its reported heights, a member with all of them
+    assert np.allclose(r[1][0], 1) and r[1][1] and np.allclose(r[2][0], 1) and r[2][1]
+    X, Y = G.feats(full, thr), G.feats({k: q[:, None] for k, q in line.items()}, thr); k = G.PARTS[1][0]
+    assert np.mean(X[k]) / np.mean(Y[k]) > 1.1                                   # the reading at all heights blames the member
````
Then build the version file once; no goal-2 table runs without it, except with `--old-guards`:
```bash
.venv/Scripts/python -W ignore -u scripts/global/reported_heights.py build
```
Expected sha256 (first line of `check`): `03eaf7be5e96182dd9327e6dce95405d04feb2aeb5736ba0adfd13941f7edf3f`, 188 kB, `configs/scoring/reported_heights_2019-21_v1.json`. If it differs, stop: the raw reports or the height formula changed.

## Block B: part 2a (CRLF files)
````diff
--- a/tempest/output/global_forecast.py
+++ b/tempest/output/global_forecast.py
@@ -38,7 +38,7 @@
 RUN_START_FIX = False   # V3 fc.09 (opt-in): the 06/18 UTC IFS runs reach only 144 h, so hours beyond that are taken as
                         # the 00/12 UTC run 6 h before (lead + 6 h); False = the announced last run for every hour (as before)
 SHORT_RUN_MAX_H = 144
-# V3 fc.01 (opt-in, sample_places): tie of the forecast error between two places d km apart, c exp(-(d/a)^p), as (c, a km, p) for lead days
+# V3 fc.01 (the default of sample_places, D-33): tie of the forecast error between two places d km apart, c exp(-(d/a)^p), as (c, a km, p) for lead days
 # 1-3, 4-6, 7-10 (day 0 uses the first). Fitted by scripts/global/v3_fc01_places_judge.py fit on months 1, 4, 7, 10 of the years in the key.
 PLACE_TIE = {
     "2016-2020": ((0.995, 426.0, 1.15), (0.991, 642.0, 1.44), (0.986, 838.0, 1.57)),
@@ -449,17 +449,18 @@
         return out, info
 
     def sample_places(self, lats, lons, when, n=200, seed=0, now=None, fetch=None, tie=None):
-        """V3 fc.01 (opt-in): member k is one state of the air at all places -> (x (places, n, 179), [info per place]).
+        """V3 fc.01 (default for several places, D-33): member k is one state of the air at all places -> (x (places, n, 179), [info per place]).
         Each place goes through sample() and keeps its own distribution; only the noise is shared, by distance and lead (place_tie, one tie for
         every column, so the ties inside a profile stay as served). The first place gives exactly sample(..., seed=seed); a repeated place gives equal
-        draws. tie: three (c, a km, p) as in PLACE_TIE; None = its newest fit."""
+        draws. tie: three (c, a km, p) as in PLACE_TIE; None = its newest fit; False = separate noise at each place (first and repeated places as above)."""
         lats, lons = np.atleast_1d(np.asarray(lats, float)), np.atleast_1d(np.asarray(lons, float))
         if lats.ndim != 1 or lats.shape != lons.shape or not len(lats) or not (np.isfinite(lats) & np.isfinite(lons)).all():
             raise ValueError("lats and lons must be equally long lists of finite numbers")
         if self.mix:
             raise SystemExit("sample_places is not defined for mix bundles (their arm picks are not tied)")
         from tempest.forecast.modeF_global_eval import lead_bin_index
-        name = "custom" if tie is not None else max(PLACE_TIE)
+        separate = tie is False
+        name = "none" if separate else "custom" if tie is not None else max(PLACE_TIE)
         tie = PLACE_TIE[name] if tie is None else tie
         now = _utc(now) if now else datetime.now(timezone.utc).replace(tzinfo=None)   # one clock for all places
         key = np.stack([lats, lons % 360], 1)
@@ -472,12 +473,13 @@
         i0 = first[0]
         got = [self.sample(lats[i0], lons[i0], when, n=n, seed=seed, now=now, fetch=fetch, eps=e[0])]
         b = max(int(lead_bin_index(np.array([round(got[0][1]["lead_h"] / 24)]))[0]) - 1, 0)
-        L = np.linalg.cholesky(place_tie(lats[first], lons[first], *tie[b]))
+        L = np.eye(len(first)) if separate else np.linalg.cholesky(place_tie(lats[first], lons[first], *tie[b]))
         for k, i in enumerate(first[1:], 1):
             got.append(self.sample(lats[i], lons[i], when, n=n, seed=seed, now=now, fetch=fetch, eps=np.tensordot(L[k, :k + 1], e[:k + 1], 1)))
         mixed_runs = len({g[1]["start_utc"] for g in got}) > 1                         # a cached older run at some place: the tie is then only roughly right
         infos = []
         for j in back:
             q = got[j][1]
-            infos.append({**q, "place_tie": f"{name}, lead group {b + 1}", "quality": [*q["quality"], "modeF-places-tied", *(["modeF-places-different-runs"] if mixed_runs else [])]})
+            infos.append({**q, "place_tie": name if separate else f"{name}, lead group {b + 1}",
+                          "quality": [*q["quality"], "modeF-places-separate" if separate else "modeF-places-tied", *(["modeF-places-different-runs"] if mixed_runs else [])]})
         return np.stack([got[j][0] for j in back]), infos
--- a/tempest_arknet/api.py
+++ b/tempest_arknet/api.py
@@ -1709,3 +1709,27 @@
     if note:
         info = dict(info, mode="climate", quality=list(info.get("quality", [])) + [note])
     return pd.DataFrame(x, columns=physical_names()), info
+
+
+def global_atmosphere_places(lats, lons, when, tz: str | None = None, *, n: int = 199, seed: int = 0, elevation=None,
+                             forecast_bundle: str = FORECAST_BUNDLE, now=None, tied: bool = True) -> tuple[list[pd.DataFrame], list[dict]]:
+    """The corrected forecast at several places in one run (V3 fc.01, D-33): row k of every table is the same state of the air.
+
+    Returns ([samples per place], [info per place]) in the order given, each as global_atmosphere(mode="forecast") returns them. The first place
+    has exactly that call's numbers for the same seed; a repeated place has equal rows. Each place keeps its own distribution, tied or not.
+    elevation: None, or one value (m above MSL, or None) per place. tied=False: separate noise at each place. Forecast only, no station=:
+    see tempest.output.global_forecast.GlobalForecast.sample_places. Mix bundles are refused."""
+    from tempest.scoring.score import physical_names
+    lats, lons = np.atleast_1d(np.asarray(lats, float)), np.atleast_1d(np.asarray(lons, float))
+    if lats.ndim != 1 or lats.shape != lons.shape or not len(lats):
+        raise ValueError("lats and lons must be equally long lists")
+    elev = [None] * len(lats) if elevation is None else list(np.atleast_1d(np.asarray(elevation, object)))
+    if len(elev) != len(lats):
+        raise ValueError("elevation needs one value per place")
+    elev = [None if e is None else _check_elevation(e) for e in elev]    # before any fetch
+    t = _utc(when, tz)
+    if KEYED_RANDOM:                                                    # keyed on the first place, as its own call would be
+        seed = _run_seed(seed, float(lats[0]), float(lons[0]), t)
+    x, info = _global_forecast(str(forecast_bundle)).sample_places(lats, lons, t, n=n, seed=seed, now=now, tie=None if tied else False)
+    got = [_forecast_site_shift(*q) for q in zip(x, info, elev)]
+    return [pd.DataFrame(q, columns=physical_names()) for q, _ in got], [i for _, i in got]
--- a/tempest_arknet/__init__.py
+++ b/tempest_arknet/__init__.py
@@ -2,8 +2,8 @@
 
 Same interface as dynamics/tools/weather/earthgram. See api.py for usage and README.md for setup.
 """
-from .api import (LaunchSite, MonteCarlo, Profile, TempestNotFound, check_install, global_atmosphere, is_installed,
-                  launch_window, monte_carlo, profile, set_speed_of_sound)
+from .api import (LaunchSite, MonteCarlo, Profile, TempestNotFound, check_install, global_atmosphere,
+                  global_atmosphere_places, is_installed, launch_window, monte_carlo, profile, set_speed_of_sound)
 from .corridor import Corridor
 from .export import openrocket_wind_csv, summary_table
 
@@ -14,6 +14,7 @@
 
 __all__ = [
     "LaunchSite", "Profile", "MonteCarlo", "profile", "monte_carlo", "launch_window", "global_atmosphere",
+    "global_atmosphere_places",
     "TempestNotFound", "check_install", "is_installed", "set_speed_of_sound",
     "openrocket_wind_csv", "summary_table", "Corridor",
 ]
--- a/tests/test_v3_fc01_places.py
+++ b/tests/test_v3_fc01_places.py
@@ -94,3 +94,43 @@
     gf.mix = {"w": 1}
     with pytest.raises(SystemExit):
         gf.sample_places(LAT, LON, WHEN, fetch=fetch, **kw)
+
+
+@NEEDS_STATICS
+def test_separate_noise_switch(gf):
+    n, kw = 20000, dict(now=NOW, fetch=fetch)
+    x, i = gf.sample_places([48.0, 48.5, 48.0], [8.0, 8.0, 8.0], WHEN, n=n, seed=3, tie=False, **kw)
+    assert np.array_equal(x[0], gf.sample(48.0, 8.0, WHEN, n=n, seed=3, **kw)[0]) and np.array_equal(x[0], x[2])
+    assert max(abs(np.corrcoef(x[0][:, c], x[1][:, c])[0, 1]) for c in (0, 60, 100)) < .04
+    assert i[1]["place_tie"] == "none" and "modeF-places-separate" in i[1]["quality"] and "modeF-places-tied" not in i[1]["quality"]
+
+
+@NEEDS_STATICS
<email>("keyed", (False, True))
+def test_public_call(gf, monkeypatch, keyed):
+    import tempest_arknet as ta
+    from tempest_arknet import api
+
+    class G:                                                                     # the served object with a fake download
+        sample = staticmethod(lambda *a, **k: gf.sample(*a, fetch=fetch, **k))
+        sample_places = staticmethod(lambda *a, **k: gf.sample_places(*a, fetch=fetch, **k))
+    monkeypatch.setattr(api, "_global_forecast", lambda b: G)
+    monkeypatch.setattr(api, "KEYED_RANDOM", keyed)
+    kw = dict(tz="UTC", n=16, seed=3, now=NOW)
+    one = [ta.global_atmosphere(48.0, 8.0, WHEN, mode="forecast", elevation=e, **kw) for e in (None, 900.0)]
+    for e, (ref, ri) in zip((None, 900.0), one):
+        for tied in (True, False):
+            x, i = ta.global_atmosphere_places(48.0, 8.0, WHEN, elevation=e, tied=tied, **kw)
+            assert len(x) == 1 and x[0].equals(ref) and {k: v for k, v in i[0].items() if k not in ("quality", "place_tie")} == {k: v for k, v in ri.items() if k != "quality"}
+    x, i = ta.global_atmosphere_places([48.0, 50.0, 48.0], [8.0, 12.0, 8.0], WHEN, elevation=[None, None, 900.0], **kw)
+    assert x[0].equals(one[0][0]) and x[2].equals(one[1][0]) and [q["ground_m"] for q in i] == [gf.sample(a, b, WHEN, n=2, now=NOW, fetch=fetch)[1]["ground_m"] for a, b in ((48, 8), (50, 12), (48, 8))]
+    y, _ = ta.global_atmosphere_places([48.0, 48.5], [8.0, 8.0], WHEN, tied=False, **kw)
+    z, _ = ta.global_atmosphere_places([48.0, 48.5], [8.0, 8.0], WHEN, **kw)
+    assert y[0].equals(z[0]) and not y[1].equals(z[1])
+    r, _ = ta.global_atmosphere_places([48.5, 48.0], [8.0, 8.0], WHEN, **kw)       # the answer follows the order given; the first place anchors the draws
+    assert r[0].equals(ta.global_atmosphere(48.5, 8.0, WHEN, mode="forecast", **kw)[0])
+    for bad in (dict(elevation=[1.0]), dict(elevation=[None, float("nan")])):
+        with pytest.raises(ValueError):
+            ta.global_atmosphere_places([48.0, 50.0], [8.0, 12.0], WHEN, **bad, **kw)
+    with pytest.raises(ValueError):
+        ta.global_atmosphere_places([48.0, 50.0], [8.0], WHEN, **kw)
````

## Block C: part 2b (README, LF)
````diff
--- a/tempest_arknet/README.md
+++ b/tempest_arknet/README.md
@@ -116,6 +116,10 @@
 ```python
 df, info = ta.global_atmosphere(67.89, 21.1, "2026-12-03 12:00", tz="UTC", mode="auto")
 ```
+Several places in one forecast run: row `k` of every table is the same state of the air (`tied=False`: separate noise at each place).
+```python
+dfs, infos = ta.global_atmosphere_places([67.89, 68.4], [21.1, 22.5], "2026-12-03 12:00", tz="UTC")
+```
 ```bash
 python -m tempest_arknet global --mode auto --lat 67.89 --lon 21.1 --when "2026-12-03 12:00" --n 199 --out kiruna.npz
 ```
````

## Rows for `scripts/queue/queue.jsonl`
Optional, after block A and the build: the Earth-GRAM table of 0xde under the new rule, as a new record beside the old one. The numbers above come from exactly this run.
```jsonl
{"id": "eg26_b5_table_d32", "idea_id": "earthgram26-on-b5", "plan_row": "mr.89", "priority": "0_NOW", "order": 3.52, "lane": "cpu_light", "threads": 4, "ram_gb": 4, "max_hours": 0.5, "depends_on": [], "out": "data/kit/v3/q7/eg26_b5_table_d32", "cmd": ".venv/Scripts/python -W ignore -u scripts/global/v3_goal2_table.py --arm mr33_ftI_noix_lr1_s100 mr33_ftI_noix_lr1_s200 mr33_ftI_noix_lr1_s300 --ref gram26m --out $OUT.json", "env": {"CUDA_VISIBLE_DEVICES": "-1"}}
```

## 3. What could make it wrong
- The 250 m guard is met on its mean (1.05, limit 1.10), but the range reaches 1.10. Under the rule as ruled that counts as met; I would not call it "clearly inside".
- Straight lines between reported heights smooth both sides. An arm with too much fine structure between reports is no longer punished by guards 1 and 2. The value for all heights is still printed, so watch it.
- A report between two heights counts for the nearest one, up to half a step away.
- Not checked: the new call against a live download (tests use a fake one), the served bundle's router tie in numbers (the "about a quarter" follows from its ramp), the full test suite.

## 4. Next experiment, with a pass rule written first
None needed for the patches. If the optional row runs: it must give wins 4, losses 0, undecided 0, guards missed "turbulent layers, pad wind", and all `ratio` values equal to `eg26_b5_table.json`. Anything else means the patch or the version file went wrong: revert and tell me.
