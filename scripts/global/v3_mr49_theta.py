"""mr.49 / iss.55: constants and judge of the per-member T' in potential temperature (tempest_arknet/subgrid.py member_theta).
Rule and definitions: data/kit/v3/mr49/rule_theta.md. fit: 2017-18 sondes of one half of the stations; check: the rule's lines on those same
stations; judge: 2019 sondes of the other half, once."""
import argparse
import glob
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from tempest_arknet import subgrid as sg  # noqa: E402

G = 9.80665
K = int((sg.FINE < sg.T_TOP).sum()); BAND = [np.flatnonzero(sg.BAND_OF_FINE[:K] == b) for b in range(2)]; NAME = ("0-2", "2-10")
STEEP = (.5, .25)
GRID = dict(s=(.6, .7, .8, .9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5), L=(20., 30., 40., 50., 60., 70., 85., 100., 120.),
            e=(.003, .005, .006, .007, .008, .009, .011), tau=(0., .15, .3, .45, .6, .75, .9))


def sondes(first, last, half, skip=0):
    """finite sondes of the years at one half of the stations, without those that v3_mr49_tprime.load(first, last, skip) gave"""
    X, la, mo, sid = [], [], [], []; every = set()
    for f in sorted(glob.glob("data/kit/rebuild/gx21_raw_t/*.npz")):
        with np.load(f) as z:
            every |= set(z["sid"].tolist()); k = (z["year"] >= first) & (z["year"] <= last); x = z["X"][k]; ok = np.isfinite(x).all((1, 2))
            X.append(x[ok].astype(float)); la.append(z["lat"][k][ok]); mo.append(z["month"][k][ok]); sid.append(z["sid"][k][ok])
    X, la, mo, sid = (np.concatenate(a) for a in (X, la, mo, sid)); every = np.array(sorted(every)); p = np.random.default_rng(55).permutation(len(every)); c = len(every) // 2
    keep = np.isin(sid, every[p[:c] if half == "fit" else p[c:]])
    if skip:
        keep[np.random.default_rng(0).permutation(len(X))[:skip]] = False
    return X[keep], la[keep], mo[keep], sid[keep]


def wind(X, la, mo, seed, ids):
    q = [X[:, k][:, sg.NODE] for k in range(3)]; d = sg.member_detail(*q, la, mo, seed, sg.MR49_LAW, ids)
    return sg.line(q[0]) + d[:, 0], sg.line(q[1]) + d[:, 1], sg.line(q[2])


def measure(tp, Tl, b, u=None, v=None):
    j = BAND[b]; x = tp[:, j]; T = Tl[:, j] + x; d = x[:, 10:] - x[:, :-10]; g = (T[:, 10:] - T[:, :-10]) / 100.0; own = np.sqrt((d ** 2).mean(1)); m = d - d.mean()
    r = dict(steep=100 * float((g < -sg.GAMMA_D).mean()), rms=float(np.sqrt((d ** 2).mean())), d2=float(np.sqrt((np.diff(x, 2, axis=1) ** 2).mean())),
             skew=float((m ** 3).mean() / (m ** 2).mean() ** 1.5), spread=float(own.std()))
    if u is not None:
        s2 = sum((w[:, j][:, 10:] - w[:, j][:, :-10]) ** 2 for w in (u, v)) / 1e4
        r["ri"] = 100 * float((G / (0.5 * (T[:, 10:] + T[:, :-10])) * (g + sg.GAMMA_D) < .25 * s2).mean())
    return r


def loss(r, o, b):
    return float(((r["steep"] - o["steep"]) / STEEP[b]) ** 2 + (np.log(r["rms"] / o["rms"]) / .025) ** 2 + (np.log(r["d2"] / o["d2"]) / .075) ** 2
                 + ((r["skew"] - o["skew"]) / .5) ** 2 + (np.log(r["spread"] / o["spread"]) / .1) ** 2)


def lines(new, old, o, b):
    """the pass lines of the rule file for one seed"""
    far = [abs(np.log(r["spread"] / o["spread"])) for r in (new, old)]
    return dict(steep=abs(new["steep"] - o["steep"]) <= (1.0, .5)[b], rms=.95 <= new["rms"] / o["rms"] <= 1.05, d2=.85 <= new["d2"] / o["d2"] <= 1.15,
                ri=new["ri"] <= old["ri"], spread=far[0] < far[1])


def rough(tp, b):
    """log of each flight's own rms of 100 m T' steps"""
    x = tp[:, BAND[b]]; return np.log(np.sqrt(((x[:, 10:] - x[:, :-10]) ** 2).mean(1)))


def fair(m, y):
    """fair CRPS per flight, m (members, flights)"""
    n = len(m); return np.abs(m - y).mean(0) - np.abs(m[:, None] - m[None]).sum((0, 1)) / (2 * n * (n - 1))


def pooled(X, la, mo, sid, law, seeds):
    """amended rule: each measure is its mean over the seeds; the spread line is |mean log ratio| <= .10 and flight roughness CRPS below sheet, station range clear of 0"""
    ids = np.arange(len(X)); Tl = sg.line(X[:, 2][:, sg.NODE]); m = {"theta": [], "sheet": []}; q = {"theta": [], "sheet": []}; out = {}; ok = []
    for seed in seeds:
        u, v, _ = wind(X, la, mo, seed, ids)
        for k, t in (("theta", sg.member_theta(u, v, Tl, seed, ids, law)), ("sheet", sg.member_tprime(u, v, Tl, seed, ids))):
            m[k].append([measure(t, Tl, b, u, v) for b in range(2)]); q[k].append([rough(t, b) for b in range(2)])
    st = np.unique(sid, return_inverse=True)[1]; pick = np.random.default_rng(0).integers(0, st.max() + 1, (2000, st.max() + 1))
    for b in range(2):
        o = measure(X[:, 2] - Tl, Tl, b, X[:, 0], X[:, 1]); n, s = ({c: float(np.mean([y[b][c] for y in m[k]])) for c in o} for k in ("theta", "sheet"))
        c1, c0 = (np.bincount(st, fair(np.array([y[b] for y in q[k]]), rough(X[:, 2] - Tl, b))) for k in ("theta", "sheet"))
        r = 100 * (c1[pick].sum(1) / c0[pick].sum(1) - 1); gain = [float(100 * (c1.sum() / c0.sum() - 1)), *map(float, np.percentile(r, (2.5, 97.5)))]
        far = float(np.mean([np.log(y[b]["spread"] / o["spread"]) for y in m["theta"]])); p = {k: bool(x) for k, x in dict(lines(n, s, o, b), spread=abs(far) <= .10 and gain[2] < 0).items()}
        ok.append(all(p.values())); out[f"{NAME[b]} km"] = dict(sondes=o, sheet=s, theta=n, log_spread=far, rough_crps_pct=gain, lines=p)
        print(NAME[b], *(k + " " + "/".join(f"{y[k]:.3g}" for y in (o, s, n)) for k in o), f"log spread {far:+.3f} rough {gain[0]:+.1f} [{gain[1]:+.1f}, {gain[2]:+.1f}]", "ok" if ok[-1] else "MISS " + ",".join(k for k in p if not p[k]), flush=True)
    return dict(cells=out, pass_0_2=ok[0], pass_2_10=ok[1], sondes=len(X), stations=int(st.max()) + 1, law=law, seeds=list(seeds))


def fit(a):
    X, la, mo, _ = sondes(2017, 2018, "fit"); i = np.sort(np.random.default_rng(1).permutation(len(X))[:a.n]); X, la, mo = X[i], la[i], mo[i]; ids = np.arange(len(X))
    Tl = sg.line(X[:, 2][:, sg.NODE]); obs = [measure(X[:, 2] - Tl, Tl, b) for b in range(2)]; parts = []
    for s in range(a.seeds):
        parts.append({k: x.astype(np.float32) for k, x in sg.theta_parts(*wind(X, la, mo, s, ids), s, ids).items()})
    print(len(X), "sondes drawn", flush=True)
    law = {k: list(x) for k, x in sg.T_THETA.items()}

    def score(q, seeds):
        """both bands at once: they share no constant"""
        m = [[measure(t, Tl[:, :K], b) for b in range(2)] for t in (sg.theta_draw(parts[s], q) for s in seeds)]
        r = [{k: float(np.mean([y[b][k] for y in m])) for k in m[0][b]} for b in range(2)]
        return [loss(r[b], obs[b], b) for b in range(2)], r

    few = range(min(a.scan, a.seeds)); best, _ = score(law, few); print("start", best, flush=True)
    for turn in range(a.turns):
        moved = False
        for k in ("s", "tau", "L", "e"):
            at = [int(np.argmin([abs(g - law[k][b]) for g in GRID[k]])) for b in range(2)]
            for step in (-1, 1):
                go = [True, True]; pos = list(at)
                while True:
                    q = {c: list(x) for c, x in law.items()}
                    for b in range(2):
                        go[b] = go[b] and 0 <= pos[b] + step < len(GRID[k])
                        if go[b]:
                            pos[b] += step; q[k][b] = GRID[k][pos[b]]
                    if not any(go):
                        break
                    val, _ = score(q, few)
                    for b in range(2):
                        go[b] = go[b] and val[b] < best[b]
                        if go[b]:
                            best[b] = val[b]; law[k][b] = q[k][b]; moved = True
        print("turn", turn, law, [round(x, 2) for x in best], flush=True)
        if not moved:
            break
    start = {k: list(x) for k, x in sg.T_THETA.items()}; val, _ = score(law, range(a.seeds)); v0, _ = score(start, range(a.seeds)); print("all seeds", val, "start", v0)
    for b in range(2):
        if v0[b] < val[b]:
            for k in law:
                law[k][b] = start[k][b]
    val, r = score(law, range(a.seeds)); print(json.dumps(dict(law=law, obs=obs, fit=r)))
    return dict(law=law, loss=val, loss_start=v0, obs=obs, fit=r, sondes=len(X), seeds=a.seeds, scan=a.scan)


def judge(a):
    with open(a.table) as f:
        law = json.load(f)["law"]
    half, years = ("fit", (2017, 2018)) if a.do == "check" else ("judge", (2019, 2019)); X, la, mo, sid = sondes(*years, half, 0 if a.do == "check" else 600)
    if a.do == "check":
        i = np.sort(np.random.default_rng(1).permutation(len(X))[:a.n]); X, la, mo, sid = X[i], la[i], mo[i], sid[i]
    if a.pooled:
        return pooled(X, la, mo, sid, law, range(8, 8 + a.pooled))
    ids = np.arange(len(X)); Tl = sg.line(X[:, 2][:, sg.NODE]); out = {}; ok = [True, True]
    for seed in (4, 5, 6, 7):
        u, v, _ = wind(X, la, mo, seed, ids); new = sg.member_theta(u, v, Tl, seed, ids, law); old = sg.member_tprime(u, v, Tl, seed, ids)
        for b in range(2):
            o = measure(X[:, 2] - Tl, Tl, b, X[:, 0], X[:, 1]); n, s = measure(new, Tl, b, u, v), measure(old, Tl, b, u, v); p = {k: bool(x) for k, x in lines(n, s, o, b).items()}
            ok[b] = ok[b] and all(p.values()); out[f"seed {seed} {NAME[b]} km"] = dict(sondes=o, sheet=s, theta=n, lines=p)
            print(seed, NAME[b], *(k + " " + "/".join(f"{y[k]:.3g}" for y in (o, s, n)) for k in o), "ok" if all(p.values()) else "MISS " + ",".join(k for k in p if not p[k]), flush=True)
    print("2-10 km", "PASS" if ok[1] else "MISS", "| 0-2 km", "PASS" if ok[0] else "MISS", "|", len(X), "sondes", len(set(sid.tolist())), "stations")
    return dict(cells=out, pass_0_2=ok[0], pass_2_10=ok[1], sondes=len(X), stations=len(set(sid.tolist())), law=law, years=years)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("do", choices=("fit", "check", "judge")); ap.add_argument("--out", required=True); ap.add_argument("--table")
    ap.add_argument("--n", type=int, default=800); ap.add_argument("--seeds", type=int, default=8); ap.add_argument("--scan", type=int, default=4); ap.add_argument("--turns", type=int, default=4)
    ap.add_argument("--pooled", type=int, default=0, help="amended rule: this many seeds from 8 on, pooled")
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists: never overwritten")
    t0 = time.time(); r = (fit if a.do == "fit" else judge)(a)
    with open(a.out, "w") as f:
        json.dump(dict(r, seconds=round(time.time() - t0)), f, indent=1)
