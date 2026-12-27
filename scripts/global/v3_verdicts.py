"""Shadow verdicts beside the official gate (mr.01, I-00a, I-00b). Report only: the official verdict stays the single-seed veto of
v3_e_score.py until the user answers D-01. No line here starts with DONE or RESULT, so the queue never reads one as a verdict.

Usage (repo root), DEV 2022-23, one BASE=ARM pair per seed (the arm of seed k against the base of seed k):
  python scripts/global/v3_verdicts.py BASE_s100=ARM_s100 BASE_s200=ARM_s200 BASE_s300=ARM_s300
  python scripts/global/v3_verdicts.py --selftest      synthetic check of the thresholds (mr.01's rule)
Reads E_TARGETS / E_WORSE_ALL as v3_e_score does. Prints a 2 x 2 table and appends GATE_SHADOW rows to results.jsonl:
  rows    single-seed veto (official: one seed with a clearly worse cell is a FAIL; PASS needs every seed to pass) and
          seed mean (per-case differences averaged over the seeds, same rule; also FAIL when most seeds are clearly worse in the same cell)
  columns tail thresholds from the scored balloons (official) and frozen from 2019-21
"clearly worse" = > 0.5 % with the 95 % station-block interval above 0, as in the gate."""
import collections, os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np
import rebuild_exp as RE, earthgram_global as EG
from tempest.scoring import tail_thresholds as TT


def judge(diff, basemean, st, gated, targets):
    """the gate's rule on per-case differences {metric: (n,)} -> verdict, worse, better"""
    rng = np.random.default_rng(3); worse, better = [], []
    for met, d in diff.items():
        mu, lo, hi = EG.boot(d, st, rng); rel = mu / basemean[met]
        if (gated is None or met.startswith(gated)) and lo > 0 and rel > .005:
            worse.append((met, rel))
        if met in targets and hi < 0:
            better.append((met, rel))
    return ("FAIL" if worse else "PASS" if better else "TIE"), worse, better


def diffs(b, a):
    return {m: a[m] - b[m] for m in b}


def dual(pairs, st, gated, targets):
    """pairs [(base scores, arm scores)] per seed -> {"veto": (verdict, notes), "mean": (verdict, notes)}"""
    one = [judge(diffs(b, a), {m: np.nanmean(b[m]) for m in b}, st, gated, targets) for b, a in pairs]
    vs = [o[0] for o in one]
    veto = "FAIL" if "FAIL" in vs else "PASS" if all(v == "PASS" for v in vs) else "TIE"
    mets = pairs[0][0].keys()
    mv, mw, mb = judge({m: np.mean([a[m] - b[m] for b, a in pairs], 0) for m in mets},
                       {m: np.mean([np.nanmean(b[m]) for b, _ in pairs]) for m in mets}, st, gated, targets)
    n = collections.Counter(m for o in one for m, _ in o[1])
    most = [m for m, k in n.items() if len(pairs) > 1 and k > len(pairs) / 2]
    return {"seeds": one, "veto": (veto, vs), "mean": ("FAIL" if most else mv, mw, mb, most)}


def fmt(x):
    return "[" + "; ".join(f"{m} {r:+.1%}" for m, r in x) + "]"


def shadow(sc, mods, y, dev, st, base, arms, gated, targets, title):
    """called by v3_e_score after its DONE lines: the same rule with frozen tail thresholds"""
    t = TT.load(); rows = []
    fz = {k: {**{m: v for m, v in sc[k].items() if not m.startswith("tw ")}, **RE.tails(mods[k], y, dev, st, thr=t["thresholds"])} for k in mods}
    print(f"SHADOW frozen thresholds {t['version']} sha256 {t['sha256'][:12]} (report only, not a verdict)")
    for a in arms:
        v, w, b = judge(diffs(fz[base], fz[a]), {m: np.nanmean(x) for m, x in fz[base].items()}, st[dev], gated, targets)
        print(f"SHADOW frozen {t['version']} {a} {v}: worse {fmt(w)}, target better {fmt(b)}")
        rows.append(dict(metric="GATE_SHADOW", variant=a, rule="single", thr=t["version"], thr_sha=t["sha256"][:12], verdict=v,
                         worse=[f"{m} {r:+.1%}" for m, r in w], better=[f"{m} {r:+.1%}" for m, r in b]))
    RE.paper_log(title, base, int(dev.sum()), rows)


def main(specs):
    import rebuild_bench as RB
    from tempest import runinfo
    pairs = [tuple(s.split("=", 1)) for s in specs]
    targets = [t for t in os.environ.get("E_TARGETS", "vario u,vario v").split(",") if t]
    gated = None if os.environ.get("E_WORSE_ALL") == "1" else ("crps", "tw")
    with runinfo.record("score_shadow", None, pairs=specs) as res:
        import pandas as pd
        c = pd.read_csv(RB.CASES); z = np.load(os.path.join(RB.OUT, "dev_truth.npz")); assert list(z["case"]) == c.case.tolist()
        dev = c.year.isin([2022, 2023]).to_numpy(); st = c.station.to_numpy(); s = st[dev]; every = np.ones(dev.sum(), bool)
        y = {v: z[v][dev].astype(float) for v in RE.V}; t = TT.load(); sc = {}
        for k in dict.fromkeys(n for p in pairs for n in p):
            q = np.load(os.path.join(RB.OUT, k + ".npz")); assert list(q["case"]) == c.case.tolist(), k
            e = {v: q[v][dev].astype(float) for v in RE.V}; m = RE.scores(e, y, every)
            sc[k] = {None: {**m, **RE.tails(e, y, every, s)}, t["version"]: {**m, **RE.tails(e, y, every, s, thr=t["thresholds"])}}
        print(f"SHADOW dual verdicts, {len(pairs)} seed pairs, DEV 2022-23 n {dev.sum()} (report only; the single-seed veto decides until D-01)")
        rows = []
        for th in (None, t["version"]):
            r = dual([(sc[b][th], sc[a][th]) for b, a in pairs], s, gated, targets); lab = th or "scored balloons (official)"
            print(f"SHADOW thresholds {lab}: single-seed veto {r['veto'][0]} | {len(pairs)}-seed mean {r['mean'][0]}")
            for (b, a), o in zip(pairs, r["seeds"]):
                print(f"    {a} vs {b}: {o[0]} worse {fmt(o[1])} better {len(o[2])} targets")
            print(f"    seed mean: worse {fmt(r['mean'][1])} better {len(r['mean'][2])} targets; worse in most seeds {r['mean'][3]}")
            for rule in ("veto", "mean"):
                rows.append(dict(metric="GATE_SHADOW", variant="+".join(a for _, a in pairs), rule=rule, thr=th or "scored", verdict=r[rule][0],
                                 seeds=r["veto"][1]))
        res["verdicts"] = {f"{r['rule']}/{r['thr']}": r["verdict"] for r in rows}
        RE.paper_log("SHADOW dual verdicts", "+".join(b for b, _ in pairs), int(dev.sum()), rows)


S = (.8, .9, 1., 1.1, 1.2)     # member spread / true spread


def _synthetic(job):
    """one batch of the selftest -> {threshold rule: (len(S), 12) summed cell scores}"""
    import pandas as pd
    import rebuild_bench as RB
    seed, reps = job; N, NR, M = 24, 36, 100
    c = pd.read_csv(os.path.join(RB.OUT, "b5_cases.csv")); z = np.load(os.path.join(RB.OUT, "b5_truth.npz")); H = np.asarray(RE.H)
    x = np.concatenate([z[v].astype(float) for v in RE.V], 1); sid = c.station.astype(str).to_numpy(); n = len(H); rg = np.random.default_rng(seed)
    acc = {w: np.zeros((len(S), 12)) for w in ("scored", "frozen", "loo")}
    split = lambda a: {v: a[..., i * n:(i + 1) * n] for i, v in enumerate(RE.V)}
    par = []
    for k in np.unique(sid):
        a = x[sid == k]; mu = np.nanmean(a, 0); par.append((k, mu, np.nan_to_num(a - mu) / np.sqrt(max(len(a) - 1, 1))))
    st = np.repeat([p[0] for p in par], N); rs = np.repeat([p[0] for p in par], NR); own = np.arange(len(st)).astype(str); ev = np.ones(len(st), bool)
    draw = lambda p, *sh: rg.normal(size=(*sh, p[2].shape[0])) @ p[2]
    mu = np.concatenate([np.repeat(p[1][None], N, 0) for p in par])
    rest = np.array([[j for j in range(N) if j != i] for i in range(N)])
    for _ in range(reps):
        y = mu + np.concatenate([draw(p, N) for p in par]); ref = np.concatenate([p[1] + draw(p, NR) for p in par])
        dv = np.concatenate([draw(p, N, M) for p in par]); Y = split(y)
        thr = TT.quantiles(*(split(ref)[v] for v in ("u", "v", "T")), rs, H)
        f = {"spd": np.hypot(Y["u"], Y["v"]), "T": Y["T"]}         # leave-one-out: the station's other 23 cases
        loo = {cell: dict(zip(own, np.concatenate([np.quantile(f[v][i:i + N][rest], q, 1) for i in range(0, len(y), N)]))) for cell, v, q in TT.CELLS}
        for j, s in enumerate(S):
            X = split(mu[:, None] + s * dv)
            for w, (g, t) in dict(scored=(st, None), frozen=(st, thr), loo=(own, loo)).items():
                acc[w][j] += [np.nanmean(v) for v in RE.tails(X, Y, ev, g, thr=t).values()]
    return acc


def selftest(seed=1, jobs=8, reps=4):
    """mr.01: truth and members drawn from each station's own 2019-21 mean and height covariance, member spread s x the true one, 24 scored
    cases per station and 100 members as in DEV, thresholds from 36 other cases. A fair score is lowest at s = 1. Uses RE.tails, all 12 cells."""
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(jobs) as ex:
        parts = list(ex.map(_synthetic, [(seed + 100 * i, reps) for i in range(jobs)]))
    acc = {w: sum(p[w] for p in parts) for w in parts[0]}
    names = [f"{a} {b}" for a in ("spd>q90", "T>q90", "T<q10") for b in RE.BAND]; best = {w: np.array(S)[a.argmin(0)] for w, a in acc.items()}
    for w, a in acc.items():
        r = 100 * (a / a[2] - 1)
        print(f"{w:7s} cells lowest at spread 1.0: {(best[w] == 1).sum()} of 12; at .8: {(best[w] == .8).sum()}; mean change at .8 / .9 / 1.1 / 1.2: "
              + " / ".join(f"{r[j].mean():+.2f} %" for j in (0, 1, 3, 4)))
    r9 = 100 * (acc["frozen"][1] / acc["frozen"][2] - 1); one = np.array([100 * (p["frozen"][1] / p["frozen"][2] - 1) for p in parts])
    print("frozen, spread .9 against 1.0 per cell, % (+- s.e. over batches):", ", ".join(f"{a:+.2f}+-{e:.2f}" for a, e in zip(r9, one.std(0, ddof=1) / jobs ** .5)))
    ok = (best["frozen"] != .8).all() and (best["frozen"] == 1).sum() >= 11 and (best["frozen"] == best["loo"]).sum() >= 11
    print("not at 1.0 (frozen):", [f"{n_} {b}" for n_, b in zip(names, best["frozen"]) if b != 1], "| frozen = leave-one-out in", (best["frozen"] == best["loo"]).sum(), "of 12")
    print("selftest", "PASS" if ok else "FAIL"); return ok


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(0 if selftest() else 1)
    if len(sys.argv) < 2 or not all("=" in a for a in sys.argv[1:]):
        sys.exit(__doc__)
    main(sys.argv[1:])
