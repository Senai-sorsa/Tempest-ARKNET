# Answer to task_053

answered 2026-12-26 04:30; check it before use

**1. Answer.** The script is finished (147 lines, below) and its selftest passes; it reproduces my earlier ratios within .01, and seeds 100 and 200 of arm I agree on 7 of 7 W / T / L. **Seed 300 does not exist** (no `b5_mr33_ftI_noix_lr1_s300.npz`, no queue row), so the three-seed run is still owed.
Against the station's own climatology (2021): 0 wins, 3 ties, 4 losses. Losses: turbulent layers, peak loads (through shear), rare extremes (through T > q90), pad wind.
An Earth-GRAM 2026 run on the `b5` cases is small: 1,538 cases x 100 members, about 25 min, under 1.5 process-hours, about 50 MB. It needs a 4-line patch and your or the user's go. **Fix the tie / loss line first** (section 3): a model exactly level with Earth-GRAM would still show a loss about 9 times in 10.

**2. Evidence**

I am only allowed to write through `bridge.py`, so there is no separate `.py` file in the outbox: copy the code block at the end to `scripts/global/v3_goal2_table.py`. I ran that same text through standard input from the repo root (CPU, 4 threads, `TEMPEST_RUNINFO=0`), about 10 s per call.

*Table, arm I, seeds 100 + 200 averaged per case.* Lower is better, brackets are 95 % station ranges.

| Measure | / station climatology, 2021 only (213 cases, 27 stations) | W/T/L | / noise floor, 2019-21 (875 cases, 719 with a partner) | Guard, 2019-21 (seed 100, seed 200) |
|---|---|---|---|---|
| 1 wind change | 1.001 [.987, 1.017] | T | 1.018 [1.002, 1.033] | MISSED: 250 m mean 1.130, 1.132 |
| 2 turbulent layers | **1.962 [1.600, 2.482]** | L | 2.141 [1.832, 2.535] | MISSED: share x5.26, x5.24 |
| 3 peak loads | 1.027 [.999, 1.057] | L | 1.056 [1.016, 1.097] | met (p95 .96-1.08) |
| 4 density | .990 [.954, 1.027] | T | .992 [.950, 1.034] | met (.998-1.000) |
| 5 landing 10 km | .973 [.944, 1.003] | T | .985 [.947, 1.026] | met (cover .891, .893) |
| 6 rare extremes | 1.017 [.981, 1.056] | L | 1.104 [1.060, 1.152], see note | met (.98-1.25) |
| 7 pad wind | **1.148 [1.045, 1.282]** | L | 1.073 [.982, 1.196] | MISSED: calm + inversion x.25, x.26 |

- Measure 3 loses only through peak shear 3-12 km (1.145 [1.082, 1.222]); q-alpha .983 and wind pressure .952 are ties.
- Measure 6 loses only through T > q90 (1.093 [1.019, 1.172]); speed > q90 .995 and T < q10 .965 are ties. This is new: the model is weak on hot extremes. I have not looked at which heights.
- On the 2021 subset the guards of measures 3 (wind pressure p95 1.30) and, for seed 200, 6 (.668 against a line of .67) are also missed. With 213 cases these are noisy; read guards on the 875 cases.

*Your pass lines*

| Line | Result |
|---|---|
| Selftest: other-year balloons / floor within .05 | pass, .965-1.019 on the 16 lines outside measure 6 |
| Selftest: held-out member, outside rate within .15 | pass, 1.010 / 1.029 / 1.031 |
| Earlier ratios within .01 | pass on all shared lines (largest gap .001) |
| Seeds agree on ≥ 6 of 7 | pass, 7 of 7 against both references, for the two seeds that exist |

**Two selftest changes I made after a first failure, so please check them:**
- The first version held out member 0 only and gave .829 for speed, outside the line. Single members scatter from .78 to 1.38, because one member is one draw. The test now averages every tenth member.
- Measure 6 is printed but not counted. Its threshold leaves out the judged case but not its partner balloons, so the partners score 1.06-1.12 instead of 1. Read arm I's 1.104 against about 1.09, not against 1.00: about level. My first floor for measure 6 (1.33) was simply wrong and is fixed. The ratio to a reference model does not have this problem.

*Size of the Earth-GRAM run*

| Item | Value | Source |
|---|---|---|
| Cases | 1,538 (504 / 510 / 524 in 2019 / 20 / 21), 44 stations | `b5_cases.csv` |
| Members, heights | 100 x 44 | as in the DEV runs |
| Wall time | about 25 min | the 2026 run on 1,056 DEV cases took 17 min (`gram26m_run.log`), scaled by 1.46 |
| Process-hours | about .8 with 2 parallel processes, 1.2 with 3 | the log does not say which was used; default is 2 |
| Disk | about 47 MB kept; one work folder per process, removed after each case | `dev_gram26m.npz` is 32 MB |
| Downloads | none; suite and MERRA-2 data are installed | |
| Failures seen | 0 in the 2026 DEV run; the reruns for NaN heights are built in and inside the 17 min | |

Script: `scripts/global/rebuild_bench.py gram --gram24 merra2`, with `EARTHGRAM_SUITE=2.2.0`, which calls `scripts/global/earthgram2024.py run_case24`. **As it stands it ignores `--tag` and always runs the DEV cases.** Patch for `cmd_gram24` (default behaviour unchanged):

```
+    assert a.tag in ("dev", "b5")
-    f = os.path.join(OUT, f"dev_{g}{a.gram24[0]}{'_smoke' if a.limit else ''}.npz")
+    f = os.path.join(OUT, f"{a.tag}_{g}{a.gram24[0]}{'_smoke' if a.limit else ''}.npz")
-    c = pd.read_csv(CASES); H = EG.heights(); yr = c.year.to_numpy()
+    c = pd.read_csv(case_files(a.tag)[0]); H = EG.heights(); yr = c.year.to_numpy()
-    work = os.path.join(ROOT, "data", "earthgram", "runs", f"rebuild_dev_g{g[-2:]}{a.gram24[0]}"); os.makedirs(work, exist_ok=True)
+    work = os.path.join(ROOT, "data", "earthgram", "runs", f"rebuild_{a.tag}_g{g[-2:]}{a.gram24[0]}"); os.makedirs(work, exist_ok=True)
```
Command after the go: `EARTHGRAM_SUITE=2.2.0 rebuild_bench.py gram --tag b5 --gram24 merra2 --jobs 3` -> `b5_gram26m.npz`; then `v3_goal2_table.py --arm ... --ref gram26m`. A smoke run is `--limit 5`. I started nothing and did not test the patch.

**3. What could make it wrong**
- **The win / tie / loss line I proposed in task_050 is too strict, and I should have seen it then.** "Tie" needs a ratio ≤ 1.01, but the station noise of the ratio (one standard error, from the ranges above) is .008 for measure 1, .015-.019 for 3 to 6, .06 for 7 and .2 for 2. A model exactly level would be called a loss with chance .10, .48, .25, .30, .25, .30, .43 for measures 1 to 7. If they were independent, "0 losses" would be met only about 7 % of the time. The noise against Earth-GRAM may differ, but the problem stays.
  Proposal, to be decided **before** any Earth-GRAM number is seen: loss = range entirely above 1; range holds 1 and ratio > 1.01 = "undecided", which blocks a goal-2 claim until more cases settle it, but is not called a loss. With that rule the table above reads 2 clear losses (2, 7) and 2 undecided (3, 6). The script still has the old rule; the change is one line in `verdict`.
- Two seeds are one recipe with the same data. Their agreement says little about station noise, which is the larger part.
- The station climatology is not Earth-GRAM: 0 wins here does not predict the result there.
- Complete columns only: 875 of 1,538 cases. The Earth-GRAM table will use the same 875.
- Landing uses 49 of 50 pair lags instead of every pair; it matches the all-pairs value to .001.

**4. Next experiment**
1. Main copies the script, runs `--selftest`, then uses it on each finished `b5` arm with `--ref mr33_ftI_noix_lr1_s100`. Line for a goal-2 arm at seed 101 (from task_050): one of turbulent layers, peak shear 3-12 km or pad wind better by ≥ 3 % with a range clear of 1, none of the other rows > 1 % worse with a clear range.
2. Settle the loss line, apply the patch, `--limit 5` smoke, then the full Earth-GRAM run on the go. Pass for the run itself: 0 failed cases, 0 NaN cells, and every outside rate finite.
3. Seed 300 of arm I only if a table is to be quoted as a three-seed mean; for finding weak spots two seeds are enough.

**The script** (147 lines)

```python
"""Goal-2 table: seven flight measures on the b5 balloons (2019-21), fair CRPS, ratio to a reference and to the noise floor, W / T / L.
Specification: task_050. Run from the repo root, CPU:
  python scripts/global/v3_goal2_table.py --selftest
  python scripts/global/v3_goal2_table.py --arm mr33_ftI_noix_lr1_s100 mr33_ftI_noix_lr1_s200 --ref clim [--out OUT.json]
Several arms are seeds of one model: per-case scores are averaged first. Names are files data/kit/rebuild/b5_<name>.npz.
Win: ratio <= .95 and its 95 % station range below 1. Tie: range holds 1 and ratio <= 1.01. "better": range below 1, short of 5 %. Else loss.
Goal 2 is met with >= 4 wins, no loss and every guard met, and only against Earth-GRAM (print ratios, never its scores)."""
import argparse, json, os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np
import pandas as pd
import rebuild_bench as RB, rebuild_exp as RE, wind_qc
from v3_report_rows import TAILS, fair_thresholds
from v3_shadow_card import fall_drift, richardson

H = np.asarray(RE.H, float)[:44]
SEP = {D: np.array([(i, j) for i in range(44) for j in range(44) if H[j] - H[i] == D and H[i] >= 500 and H[j] <= 12000]).T for D in (250, 500, 1000, 2000)}
NAMES = {1: "wind change", 2: "turbulent layers", 3: "peak loads", 4: "density", 5: "landing 10 km", 6: "rare extremes", 7: "pad wind"}
PARTS = {1: [f"1 dV {D} m" for D in SEP], 2: ["2 Ri<.25"], 3: ["3 q-alpha", "3 wind pressure", "3 shear 3-12"], 4: [f"4 rho {h} km" for h in (3, 6, 12, 18)],
         5: ["5 land 10 km", "5 land 3 km", "5 land 17.5 km"], 6: ["6 " + t[0] for t in TAILS], 7: ["7 pad wind"]}
MAIN = {**PARTS, 5: PARTS[5][:1]}      # landing: 10 km decides, 3 and 17.5 km are shown

def feats(q, thr):
    """u, v, T (n, members, 44) -> {name: (n, members, ...)}; members with a gap become NaN. thr: tail thresholds (n, 44)."""
    u, v, T = (q[k] for k in "uvT"); w = np.hypot(u, v); f = {}
    f |= {f"1 dV {D} m": np.hypot(u[..., j] - u[..., i], v[..., j] - v[..., i]) for D, (i, j) in SEP.items()}
    f["2 Ri<.25"] = (richardson(u, v, T, H)[..., H[:-1] >= 1000] < .25).mean(-1)
    lp = np.concatenate([0 * T[..., :1], -np.cumsum(9.80665 / 287.05 * np.diff(H) * .5 * (1 / T[..., 1:] + 1 / T[..., :-1]), -1)], -1)
    rho = 101325 * np.exp(lp) / (287.05 * T); sh = np.hypot(np.diff(u), np.diff(v)) / np.diff(H)      # one ground pressure for all: tests T only
    f["3 q-alpha"] = (125 * rho * w)[..., (H >= 500) & (H <= 3000)].max(-1)
    f["3 wind pressure"] = (.5 * rho * w ** 2)[..., H <= 12000].max(-1)
    f["3 shear 3-12"] = sh[..., (H[:-1] >= 3000) & (H[1:] <= 12000)].max(-1)
    f |= {f"4 rho {h} km": rho[..., H == h * 1000][..., 0] for h in (3, 6, 12, 18)}
    f |= {f"5 land {t:g} km": fall_drift(u, v, T, H, t * 1000) for t in (3, 10, 17.5)}
    for n, _, cut in TAILS:
        f["6 " + n] = cut(w if n[:3] == "spd" else T, thr[n][:, None])
    f["7 pad wind"] = np.hypot(*(q[k][..., 0] * 5 / 6 + q[k][..., 1] / 6 for k in "uv"))
    f["g calm+inv"] = ((w[..., 0] < 2) & (T[..., 5] - T[..., 0] > 2)).astype(float)
    gap = ~np.isfinite(u + v + T).all(-1)
    for a in f.values():
        a[gap] = np.nan
    return f

def score(k, a, o):
    """fair CRPS per case (energy score for landing); a (n, members, ...) with NaN for absent members, o (n, ...)"""
    if k[0] == "5":     # shortcut: pair lags below half the members, not every pair; use all pairs if members are few and it matters
        pair = np.nanmean([np.linalg.norm(a - np.roll(a, s, 1), axis=-1) for s in range(1, max(a.shape[1] // 2, 2))], (0, 2))
        return np.nanmean(np.linalg.norm(a - o[:, None], axis=-1), 1) - pair / 2
    m = np.isfinite(a).sum(1, keepdims=True); i = np.arange(1, a.shape[1] + 1).reshape((1, -1) + (1,) * (a.ndim - 2))
    r = np.nanmean(np.abs(a - o[:, None]), 1) - np.nansum(np.sort(a, 1) * (2 * i - m - 1), 1) / (m * (m - 1))[:, 0]
    return r.reshape(len(r), -1).mean(1)

def rates(x, y):
    """how often the balloon lies outside all members, over the honest rate 1/(m+1): speed high, T high, T low"""
    m = np.isfinite(x["T"][..., 0]).sum(1)[:, None] + 1; s, t = np.hypot(x["u"], x["v"]), np.hypot(y["u"], y["v"])
    return [np.mean((t > np.nanmax(s, 1)) * m), np.mean((y["T"] > np.nanmax(x["T"], 1)) * m), np.mean((y["T"] < np.nanmin(x["T"], 1)) * m)]

def guards(X, Y, x, y):
    """{measure: (name, values, met)}; X, Y features of members and balloons, x, y the profiles. Values are members / balloons except 5 and 6."""
    mean = lambda ks: [np.nanmean(X[k]) / np.mean(Y[k]) for k in ks]; near = lambda r, d: max(abs(t - 1) for t in r) <= d
    a, o = X["5 land 10 km"], Y["5 land 10 km"]; mu = np.nanmean(a, 1); d = a - mu[:, None]; e = np.nan_to_num(d)
    P = np.linalg.inv(np.einsum("nmi,nmj->nij", e, e)); far = lambda t: np.einsum("nmi,nij,nmj->nm", t, P, t)
    cover = np.mean(far((o - mu)[:, None])[:, 0] <= np.nanquantile(far(d), .9, 1))
    r = {1: mean(PARTS[1]), 2: mean(PARTS[2]), 3: [np.nanquantile(X[k], .95) / np.quantile(Y[k], .95) for k in PARTS[3]], 4: mean(PARTS[4]), 5: [cover], 6: rates(x, y), 7: mean(["g calm+inv"])}
    met = {1: near(r[1], .1), 2: near(r[2], .2), 3: near(r[3], .1), 4: near(r[4], .003), 5: .86 <= cover <= .94, 6: .67 <= min(r[6]) and max(r[6]) <= 1.5, 7: near(r[7], .2)}
    name = {1: "mean", 2: "share", 3: "p95", 4: "mean", 5: "90 % cover", 6: "outside rate", 7: "calm+inv share"}
    return {k: (name[k], [round(float(t), 3) for t in r[k]], bool(met[k])) for k in r}

def partners(c):
    """index pairs: same station and calendar month, other year"""
    yr = c.year.to_numpy(); G = c.groupby([c.station, pd.to_datetime(c.time_utc).dt.month]).indices.values()
    return np.array([(i, j) for g in G for i in g for j in g if yr[i] != yr[j]]).T

def floor(Y, y, thr, P, n):
    """half the mean difference to the partners: the score of a perfect station-month climatology; NaN without a partner"""
    cnt = np.bincount(P[0], minlength=n); r = {}; Q = feats({k: q[P[1]][:, None] for k, q in y.items()}, {k: t[P[0]] for k, t in thr.items()})
    for k, o in Y.items():
        d = o[P[0]] - Q[k][:, 0]; d = np.linalg.norm(d, axis=-1) if k[0] == "5" else np.abs(d).reshape(len(d), -1).mean(1)
        r[k] = np.where(cnt > 0, np.bincount(P[0], d, n) / np.maximum(cnt, 1) / 2, np.nan)
    return r

def ratio(parts, A, C, st):
    """mean over the parts of sum(A) / sum(C), with the 95 % range from 2000 station resamples"""
    us, ix = np.unique(st, return_inverse=True); rng = np.random.default_rng(0); L = len(us); r, b = [], []
    B = np.stack([np.bincount(rng.integers(0, L, L), minlength=L) for _ in range(2000)])
    for k in parts:
        ok = np.isfinite(A[k] + C[k]); a, c = (np.bincount(ix[ok], q[k][ok], L) for q in (A, C)); r.append(a.sum() / c.sum()); b.append((B @ a) / (B @ c))
    return [round(float(t), 3) for t in (np.mean(r), *np.percentile(np.mean(b, 0), [2.5, 97.5]))]

def verdict(r, lo, hi):
    return ("W" if r <= .95 else "better") if hi < 1 else "T" if lo <= 1 and r <= 1.01 else "L"

def load(name, c, ok):
    with np.load(os.path.join(RB.OUT, f"b5_{name}.npz")) as z:
        assert z["case"].astype(str).tolist() == c.case.astype(str).tolist(), f"{name}: other case order"
        x = {k: z[k][ok].astype(float) for k in "uvT"}
    gap = ~np.isfinite(x["u"] + x["v"] + x["T"]).all(-1)
    return {k: np.where(gap[..., None], np.nan, a) for k, a in x.items()}

def selftest(arm, Y, F, P, y, thr, c, ok):
    lists = [P[1][P[0] == i] for i in range(len(F["7 pad wind"]))]; x = {k: np.full((len(lists), max(map(len, lists)), 44), np.nan) for k in "uvT"}; bad = 0
    for i, k in ((i, k) for i in range(len(lists)) for k in "uvT"):
        x[k][i, :len(lists[i])] = y[k][lists[i]]
    use = np.array([len(l) >= 2 for l in lists]); X = feats(x, thr)
    for k in (k for q in PARTS.values() for k in q):      # 6 is shown, not tested: its threshold leaves out the case but not its partners
        r = np.sum(score(k, X[k][use], Y[k][use])) / F[k][use].sum(); bad += k[0] != "6" and abs(r - 1) > .05; print(f"other years / floor  {k:17s}{r:.3f}")
    x = load(arm, c, ok); hold = [rates({k: np.delete(q, i, 1) for k, q in x.items()}, {k: q[:, i] for k, q in x.items()}) for i in range(0, x["T"].shape[1], 10)]
    r = np.mean(hold, 0); bad += abs(r - 1).max() > .15; print("held-out members, outside rates", r.round(3), "single members", np.round(hold, 2).tolist())
    raise SystemExit("selftest FAILED" if bad else print("selftest ok"))

def main():
    p = argparse.ArgumentParser(); p.add_argument("--arm", nargs="+", default=["mr33_ftI_noix_lr1_s100"]); p.add_argument("--ref"); p.add_argument("--out")
    p.add_argument("--selftest", action="store_true"); a = p.parse_args()
    if a.out and os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists: never overwritten")
    fc, ft = RB.case_files("b5"); c = pd.read_csv(fc); assert c.year.max() <= 2021
    with np.load(ft) as z:
        y = {k: z[k].astype(float) for k in "uvT"}
    y["u"], y["v"], _ = wind_qc.clean(y["u"], y["v"], H); ok = np.flatnonzero(np.isfinite(y["u"] + y["v"] + y["T"]).all(1)); y = {k: q[ok] for k, q in y.items()}
    st = c.station.to_numpy()[ok]; thr = {n: fair_thresholds(np.hypot(y["u"], y["v"]) if n[:3] == "spd" else y["T"], st, q) for n, q, _ in TAILS}
    Y = {k: t[:, 0] for k, t in feats({k: q[:, None] for k, q in y.items()}, thr).items()}; P = partners(c.iloc[ok]); F = floor(Y, y, thr, P, len(ok))
    if a.selftest:
        selftest(a.arm[0], Y, F, P, y, thr, c, ok)
    keep = np.ones(len(ok), bool); ref = load(a.ref, c, ok) if a.ref else None
    if ref:      # b5_clim.npz holds the judged balloon itself in 24 % of the 2019-20 cases, so 2021 only
        keep = (np.isfinite(ref["T"][..., 0]).sum(1) >= 30) & ((a.ref != "clim") | (c.year.to_numpy()[ok] == 2021))
    cut = lambda d: {k: q[keep] for k, q in d.items()}
    y, Y, F, thr, st, ok = cut(y), cut(Y), cut(F), cut(thr), st[keep], ok[keep]; S, G, R, rows = [], [], F, {}
    print(f"{len(ok)} complete cases, {len(set(st))} stations, {np.isfinite(F['7 pad wind']).sum()} with a partner year")
    for n in a.arm:
        x = load(n, c, ok); X = feats(x, thr); S.append({k: score(k, X[k], Y[k]) for k in Y}); G.append(guards(X, Y, x, y))
    if ref:
        X = feats(cut(ref), thr); R = {k: score(k, X[k], Y[k]) for k in Y}
    A = {k: np.mean([s[k] for s in S], 0) for k in Y}
    for i, name in NAMES.items():
        q, f = ratio(MAIN[i], A, R, st), ratio(MAIN[i], A, F, st); met = all(g[i][2] for g in G); part = {k[2:]: (ratio([k], A, R, st), ratio([k], A, F, st)[0]) for k in PARTS[i]}
        rows[name] = dict(ratio=q, verdict=verdict(*q), floor=f, guard=[g[i][:2] for g in G], guard_met=met, parts=part)
        print(f"{i} {name:17s}{q[0]:.3f} [{q[1]:.3f}, {q[2]:.3f}] {verdict(*q):7s}floor {f[0]:.3f}  guard {'met' if met else 'MISSED'}: {G[0][i][0]} {[g[i][1] for g in G]}")
        if len(part) > 1:
            print("    " + "; ".join(f"{k} {t[0]:.3f} [{t[1]:.3f}, {t[2]:.3f}] floor {o:.3f}" for k, (t, o) in part.items()))
    v = [r["verdict"] for r in rows.values()]; miss = [n for n, r in rows.items() if not r["guard_met"]]
    print(f"against {a.ref or 'the noise floor'}: wins {v.count('W')} of 7, losses {v.count('L')}, guards missed: {', '.join(miss) or 'none'}")
    if a.out:
        json.dump(dict(arm=a.arm, ref=a.ref, cases=len(ok), rows=rows), open(a.out, "w"), indent=1)

if __name__ == "__main__":
    main()
```
