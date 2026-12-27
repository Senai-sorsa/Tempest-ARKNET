# Answer to task_055

answered 2026-12-26 04:45; check it before use

## 1. Answer in 3 lines or less
**Climatology file:** no verdict flips firmly. `pc2.a1` is undecided (1.028 becomes 1.019 against a limit of 1.02, and 5 of 8 bank draws pass). Two fitted constants do move: `w_low` .40 to .70 and the old RV1 factors. The served stack is clean.
**T' law, 2-10 km:** it passes every pooled line on the fit stations, but only with 32 seeds. 8 seeds are too few. Rule text and patch are below. The judge half was not opened.
**T' law, 0-2 km:** the three-band refit misses low Ri, so `sheet` stays there. Do not apply a sub-band patch.

## 2. Evidence
All CPU, printed only, 2019-21 cases or the 2017-18 fit half. No new score on 2022-23.

### 2a. Who reads `b5_clim.npz`
The judged balloon is in its own bank in 23.8 % of 2019 cases, 23.5 % of 2020 and 0 % of 2021.

| reader | published | with a clean bank | flips? |
|---|---|---|---|
| `scripts/global/v3_m1_read.py:54` (`pc2.a1`, 0x7e) | 1.029, NEAR | see 2b | undecided |
| `v3_10_lowwind.py:142` (0oz), `w_low`, chosen on 2021 | .40, the edge of its grid | .70 of the six values I tried (.85 .70 .55 .40 .30 .20) | constant yes. The FAIL was judged on DEV and stands; I did not re-judge |
| same script, RA28 turning angles | +2.5/+.5, +6.1/-4.1, +6.9/-11.1, +14.8/-8.5 deg (NH/SH at .1, .5, 1, 1.5 km) | +2.5/+.6, +6.3/-3.9, +7.1/-10.9, +15.0/-8.4 | no, at most .2 deg |
| `v3_11_seam.py` (0p0) | T bias 15-18 km +.473/+.366/-.044 per year, `a` = 0 | +.476/+.369/-.038, `a` = 0 | no |
| `v3_14_engmf.py`, `v3_14_loc_0sa.py`, `v3_s209_dol_v2.py` | fitted on 2021 | no own balloon in the bank | no |
| served stack (`d1b_export_stack.py`), `cm1c_profile.py`, `stack_cm1c.py`, `bs1`, `tr1` | fitted on 2021 | clean | no |
| `rv1_vshrink.py`, fitted on 2019-21 | V3 k: u .40/.62/.70/.84, v .40/.40/.66/.50 | u .58/.82/.82/.90, v .40/.58/.74/.64 | constants yes, too much shrink. The DEV PASS stands for the old constants only |
| `cm1_climmix.py`, `rv1_on_cloudnet.py` | fitted on all years | not rerun | CM1b was already refitted on 2021; 0gj open |
| `rv8`, `rv9`, `sb1`, research scripts | diagnostics | not rerun | no verdict rests on them that I found |

### 2b. `pc2.a1`: T CRPS at 0-200 m over station climatology, limit 1.02, mean of 8 bank draws

| bank | own set of cases | same 1,460 cases | 2021 only, same cases | draws that pass (own set) |
|---|---|---|---|---|
| old | 1.028 | 1.033 | 1.031 | 0 of 8 |
| through 2020, own balloon out | 1.023 | 1.030 | 1.028 | 1 of 8 |
| through 2020, own year out | 1.007 | 1.020 | 1.026 | 8 of 8 |
| through 2018 | 1.019 | 1.019 | 1.024 | 5 of 8 |

- The own balloon explains only .003 of the .014 shift on equal cases. The rest comes from the bank being older or lacking that year. 2021 moves too, and it never had its own balloon in the bank.
- The station range is about +-.035, far wider than the distance to the limit. One draw of the bank moves the ratio by up to .01.
- So do not re-label it PASS. Write "undecided: 1.019 through 2018, 1.024 on 2021". The arm still beats its base in all four banks by about .011.
- For later m1 rows: use the mean of 8 bank draws, equal cases, and PASS only if the upper station range is at or below the limit.

### 2c. Clean file: patch and build
`last` defaults to the old value. I ran the patched function in memory: the default gives the saved file exactly.
```diff
--- a/scripts/global/earthgram_global.py
+++ b/scripts/global/earthgram_global.py
-def clim_bank(c, rng):
+def clim_bank(c, rng, last=2020):
-        base = t.year <= 2020
+        base = t.year <= last
```
Build (12 s or less, .9 GB RAM peak, 81 MB in memory, about 28 MB on disk):
```
.venv/Scripts/python -c "import sys,os; sys.path[:0]=['.','scripts/global']; import numpy as np,pandas as pd,earthgram_global as EG; f='data/kit/rebuild/b5_clim_le2018.npz'; assert not os.path.exists(f); c=pd.read_csv('data/kit/rebuild/b5_cases.csv'); np.savez_compressed(f,case=c.case.to_numpy(str),**EG.clim_bank(c,np.random.default_rng(1),last=2018))"
```
- Readers: change `b5_clim` to `b5_clim_le2018` in `v3_m1_read.py:54` (default), `v3_10_lowwind.py:142`, and the B5 paths in `v3_11_seam.py`. Leave the 2021-only readers and the old `data/kit/rebuild/` scripts; a note is enough. Write new output names.
- 76 of 1,536 cases lose their bank (under 10 balloons), so compare on equal cases.

### 2d. T' law: what the fit half says (813 balloons, 53 stations, 32 seeds, law of `theta_fit.json`)
Values are balloons / sheet / law.

| band | steep % | 100 m rms | 10 m roughness | low Ri % | log spread | flight roughness CRPS, law vs sheet | lines |
|---|---|---|---|---|---|---|---|
| 2-10 km | 1.89/8.17/1.96 | .226/.222/.220 | .0336/.0188/.0337 | 12.1/14.4/13.3 | -.028 | **-7.2 % [-13.1, -1.2]** | all pass |
| 0-2 km | 6.20/13.8/6.17 | .383/.366/.367 | .0735/.0460/.0811 | 22.5/23.7/23.8 | -.101 | -33.7 % [-39.7, -26.9] | misses Ri, spread |

**My task_044 line needs a correction.** I proposed 8 seeds. Four separate sets of 8 give -8.2, -8.0, -5.0 and -6.7 %, and two of the four ranges touch 0. An 800-balloon run with another numbering gave -4.5 [-11.6, +2.8]. Use 32.

**Refit of 0-2 km in three bands** (split at 300 m and 1 km; fitted on 800 balloons, 3 seeds in the scan, two full turns until nothing moved):

| band | s | L | e | tau | loss, 8 seeds | misses |
|---|---|---|---|---|---|---|
| 10-300 m | 1.5 (grid edge) | 60 | .002 | .6 | 10.2 | low Ri; spread +.22 |
| 300-1000 m | 1.2 | 100 | .006 | .6 | 10.0 | 10 m roughness 1.24; low Ri |
| 1-2 km | 1.2 | 200 (grid edge) | .007 | .6 | 5.0 | spread -.101 (limit .10) |

- Whole 0-2 km: steep 6.24 against 6.25, rms .98, roughness 1.13, spread -.095. All pass. Low Ri does not: +.38 points against the sheet over 32 seeds (per-seed sd .22), where the two-band law has +.04.
- The refit therefore trades one fault for another. More constants for T' will not mend it; the wind draw in weakly stable layers is the next suspect (the stability gate of task_044).
- A 4-entry law is a two-line change in `theta_draw`, and I checked that 2-entry laws stay byte-equal. I leave it out because nothing would use it.

### 2e. Text to append to `rule_theta.md`, before the judge half is opened
```
## Amendment 2026-12-26 (claude3 task_044, task_055), written after the fit stations missed the per-seed spread line and before the judge half was opened
Changed: every measure is its mean over 32 seeds (8-39), not each of seeds 4-7. This is a LOOSENING.
Changed: the spread line is now (a) |mean log spread ratio| <= .10 AND (b) the fair CRPS of each flight's own log rms of 100 m T' steps is below "sheet", station-bootstrap 95 % range clear of 0. (b) is an ADDITION.
Unchanged: steep, rms, d2 and Ri limits, the stations, the years, the 600 skipped sondes, the constants of theta_fit.json.
Band 0-2 km: CLOSED on the fit stations (low Ri not below "sheet", also after a refit in three bands). "sheet" stays there. Its judge numbers are report only.
Band 2-10 km: passes on the fit stations, goes to the judge once. PASS = the law serves 2-10 km alone, still opt-in. Any miss = "sheet" stays and the law is closed.
Seen before: seeds 8-39 were used on the fit stations. The number of seeds was raised to 32 after 8 proved too noisy there.
```

### 2f. Patch for `scripts/global/v3_mr49_theta.py`
Run in memory exactly as below through `judge()` with `do="check"`. It gave the table in 2d in 84 s. Without `--pooled` nothing changes.
```diff
--- a/scripts/global/v3_mr49_theta.py
+++ b/scripts/global/v3_mr49_theta.py
@@ before def fit(a):
+def rough(tp, b):
+    """log of each flight's own rms of 100 m T' steps"""
+    x = tp[:, BAND[b]]; return np.log(np.sqrt(((x[:, 10:] - x[:, :-10]) ** 2).mean(1)))
+
+
+def fair(m, y):
+    """fair CRPS per flight, m (members, flights)"""
+    n = len(m); return np.abs(m - y).mean(0) - np.abs(m[:, None] - m[None]).sum((0, 1)) / (2 * n * (n - 1))
+
+
+def pooled(X, la, mo, sid, law, seeds):
+    """amended rule: each measure is its mean over the seeds; the spread line is |mean log ratio| <= .10 and flight roughness CRPS below sheet, station range clear of 0"""
+    ids = np.arange(len(X)); Tl = sg.line(X[:, 2][:, sg.NODE]); m = {"theta": [], "sheet": []}; q = {"theta": [], "sheet": []}; out = {}; ok = []
+    for seed in seeds:
+        u, v, _ = wind(X, la, mo, seed, ids)
+        for k, t in (("theta", sg.member_theta(u, v, Tl, seed, ids, law)), ("sheet", sg.member_tprime(u, v, Tl, seed, ids))):
+            m[k].append([measure(t, Tl, b, u, v) for b in range(2)]); q[k].append([rough(t, b) for b in range(2)])
+    st = np.unique(sid, return_inverse=True)[1]; pick = np.random.default_rng(0).integers(0, st.max() + 1, (2000, st.max() + 1))
+    for b in range(2):
+        o = measure(X[:, 2] - Tl, Tl, b, X[:, 0], X[:, 1]); n, s = ({c: float(np.mean([y[b][c] for y in m[k]])) for c in o} for k in ("theta", "sheet"))
+        c1, c0 = (np.bincount(st, fair(np.array([y[b] for y in q[k]]), rough(X[:, 2] - Tl, b))) for k in ("theta", "sheet"))
+        r = 100 * (c1[pick].sum(1) / c0[pick].sum(1) - 1); gain = [float(100 * (c1.sum() / c0.sum() - 1)), *map(float, np.percentile(r, (2.5, 97.5)))]
+        far = float(np.mean([np.log(y[b]["spread"] / o["spread"]) for y in m["theta"]])); p = {k: bool(x) for k, x in dict(lines(n, s, o, b), spread=abs(far) <= .10 and gain[2] < 0).items()}
+        ok.append(all(p.values())); out[f"{NAME[b]} km"] = dict(sondes=o, sheet=s, theta=n, log_spread=far, rough_crps_pct=gain, lines=p)
+        print(NAME[b], *(k + " " + "/".join(f"{y[k]:.3g}" for y in (o, s, n)) for k in o), f"log spread {far:+.3f} rough {gain[0]:+.1f} [{gain[1]:+.1f}, {gain[2]:+.1f}]", "ok" if ok[-1] else "MISS " + ",".join(k for k in p if not p[k]), flush=True)
+    return dict(cells=out, pass_0_2=ok[0], pass_2_10=ok[1], sondes=len(X), stations=int(st.max()) + 1, law=law, seeds=list(seeds))
+
+
@@ in judge(a), directly before "ids = np.arange(len(X)); Tl = ...; out = {}; ok = [True, True]"
+    if a.pooled:
+        return pooled(X, la, mo, sid, law, range(8, 8 + a.pooled))
@@ in the argument parser, before a = ap.parse_args()
+    ap.add_argument("--pooled", type=int, default=0, help="amended rule: this many seeds from 8 on, pooled")
```

### 2g. Queue verdict: `ft_wd4z3_s100` (finished except its mast score)
**It meets all four of its lines; confirm with seed 200.** Against `mr33_ftI_noix_lr1_s100`: step variance ratio at 1-5 / 5-11 km falls from 1.25/1.11 to 1.09/1.02 (u) and from 1.17/1.13 to .995/.99 (v). Shear 100-500 m is 3.739 to 3.735, so the 300 m floor cured the 6.5 % loss of `ft_wd4`. Low Ri drops 3 to 5 per 1000 in every belt at 1-6 km, though it is still 2 to 5 times the balloons. Fast winds at 1-5 km improve .45 % [.26, .68]. CRPS is a tie (mean -.02 %) and one of the cells listed is worse: T < q10 at 12-18 km +.28 % [+.10, +.47], below the 1 % limit. `ft_wd4z3_s100_low` was still running, so the mast winds are open.

**`gapf_ftI_s200` read:** 3 cells better, 5 worse, 13 tie. Tower 100 m -1.8 % [-3.0, -.7], but forest 30 m +2.1 % [+1.0, +3.0]. No promotion from this alone.

**Next wave (about 1.5 GPU hours by the seed-100 times, about .25 GB):** add only if `ft_wd4z3_s100_low_score` shows no mast cell worse than 1 % with a clear range.
- Config `configs/rebuild/ft_wd4z3_s200.toml` = the s100 file with `seed = 200`.
- Rows: copy the seven `ft_wd4z3_s100_*` rows, replace every `s100` by `s200` (this also points the base to `mr33_ftI_noix_lr1_s200`, whose files exist), orders 2.750-2.756 (free). `validate_queue.check` on these rows gives one complaint only: the config file is not there yet.

## 3. What could make it wrong
- The law was fitted on 800 of the 813 balloons that I check it on, so 2d is in-sample. The -7.2 % has z of about 2.4; on a judge set of the same size, line (b) alone would pass only about two times in three. A miss there would not prove the law wrong, but the rule must still close it.
- The T' tests use the balloon's own values at the model heights, not the net's.
- I tried `w_low` at six values, not on the script's own nine; .65 or .75 could be the exact pick.
- The three-band scan used 3 seeds and stopped at two grid edges. A wider grid may lower the loss, but the low Ri miss grew when the sheets were strengthened.
- "Own year out" and "through 2018" also change how old the bank is. I cannot split age from year-to-year persistence.

## 4. Next experiment, with a pass rule written first
1. Append 2e to `rule_theta.md`, apply 2f, then run once: `v3_mr49_theta.py judge --table data/kit/v3/mr49/theta_fit.json --pooled 32 --out data/kit/v3/mr49/theta_judge2019_pooled.json` (CPU, about 2 minutes if the set is of similar size). Pass rule: 2e, 2-10 km only.
2. If it passes, the law needs a switch that uses it at 2-10 km and `sheet` below; `t_law="theta"` now sets both bands. That is a separate small change with its own byte-equal test.
3. Apply 2c, rebuild, and reword 0x7e to "undecided". No rerun of 0oz, 0p0 or RA28 is worth the time.
