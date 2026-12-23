"""V3 s1.197 judge: few flights that stand in for many (tempest.output.few_members, api monte_carlo(..., few=k)).

Rules, set 2026-12-23 in the plan row before this judge was run:
  (a) option off = bit for bit; picked members are exact copies of drawn ones (served path, checked here and in the tests);
  (b) recipe seeds a b c (lr4nf4k_msw3{a,b,c}_lqm70s50_sshigh_uv_a16blrocap, the dev bench pools), n = 20 of 100, 2022-23:
      at least 50 % of random's loss against the pool taken away on u, v, T at each height, and 40 % on the mean of the
      held-back quantities (wind speed, 2 km wind and T steps, largest 500 m shear 0-5 km, wind load index, landing 5 / 18 km,
      density);
  (c) on the balloons no quantity worse than random 20 with its station-bootstrap range above 0;
  (d) the same on whole profiles 0-80 km (served api.monte_carlo, extension balloon_msis_f1a, n 100, 500 m steps; the levels above
      18 km are added to the first two groups) against the drawn pool, and (c) on the balloons 0-18 km for those picks;
  (e) under 1 s for 100 members (served pick, whole profile).
A miss on (d) only = offered for 0-18 km only (api.FEW_MEMBERS_TOP = 18000, the default).
Part B also prints the l2 column of docs/ideas/upper_levels_2026-12-22/scripts_flight/l2_n20{a,b,c}.log: the same random stream,
so the served functions must give those numbers exactly (check "ref").
usage: v3_s1197_few_members_judge.py OUT [--cases-d 400] [--seeds-b abc] [--smoke]
"""
import argparse
import json
import os
import re
import sys
import time

sys.path[:0] = [".", "scripts/global"]
import numpy as np
import pandas as pd

import earthgram_global as EG
import rebuild_bench as RB
from tempest.output import few_members as fm

V = ("u", "v", "T")
HELD = ("wind speed", "2 km wind steps", "2 km T steps", "largest 500 m shear 0-5", "wind load index", "landing 5 km", "landing 18 km", "density")
REF = "docs/ideas/upper_levels_2026-12-22/scripts_flight/l2_n20{}.log"


def crps(e, t):
    return abs(e - t).mean(0) - abs(e[:, None] - e[None]).mean((0, 1)) / 2


def loss(a, b):
    return abs(a[:, None] - b[None]).mean((0, 1)) - abs(a[:, None] - a[None]).mean((0, 1)) / 2 - abs(b[:, None] - b[None]).mean((0, 1)) / 2


def boot(a, b, st):
    us = np.unique(st)
    A = np.array([a[st == s].sum() for s in us])
    B = np.array([b[st == s].sum() for s in us])
    w_ = np.random.default_rng(1).multinomial(len(us), np.ones(len(us)) / len(us), 1000)
    q = np.percentile((w_ @ A) / (w_ @ B) * 100 - 100, [2.5, 97.5])
    return A.sum() / B.sum() * 100 - 100, q[0], q[1]


def fmt(p):
    return f"{p[0]:+6.1f} [{p[1]:+.1f},{p[2]:+.1f}]"


def verdict_one(R, st, K):
    share = {k: 100 - 100 * R["pick"][k][:, 0].sum() / R["random"][k][:, 0].sum() for k in K}
    bal = {k: boot(R["pick"][k][:, 1], R["random"][k][:, 1], st) for k in K}
    held = float(np.mean([share[k] for k in HELD]))
    worse = [k for k in K if bal[k][1] > 0]
    ok = share["u v T at each height"] >= 50 and held >= 40 and not worse
    return ok, share, bal, held, worse


def score(f, t, A, K):
    out = {}
    for k in K:
        s = f[k].std(0) + 1e-9
        out[k] = {a: np.mean([(np.mean(loss(e[k], f[k]) / s), np.mean(crps(e[k], t[k]) / s)) for e in A[a]], 0) for a in A}
    return out


def part_b(seed, smoke):
    """l2's own stream: per case 4 random draws, l1 choice (values only), l2 choice (three groups)."""
    H = np.asarray(EG.heights(), float)
    rng = np.random.default_rng(0)
    c, y, _, _ = RB.load()
    P = [dict(np.load(f"data/kit/rebuild/lr4nf4k_msw3{seed}_lqm70s50_sshigh_uv_a16blrocap.npz"))]
    assert list(P[0]["case"]) == c.case.tolist()
    sel = (c.year.isin([2022, 2023]).to_numpy() & np.all([np.isfinite(y[v]).all(1) for v in V], 0)
           & np.all([np.isfinite(p[v]).all((1, 2)) for p in P for v in V], 0))
    X = np.concatenate([np.stack([p[v][sel] for v in V], 2) for p in P], 1).astype(float)
    Y = np.stack([y[v][sel] for v in V], 1).astype(float)[:, None]
    st = c.station.to_numpy()[sel]
    N = 40 if smoke else len(X)
    st = st[:N]
    K = list(fm.feats(X[0, :3], H))
    R = {a: {k: np.zeros((N, 2)) for k in K} for a in ("random", "l1", "pick")}
    t0 = time.time()
    for i in range(N):
        x = X[i]
        f = fm.feats(x, H)
        t = fm.feats(Y[i], H)
        A = {"random": [{k: f[k][j] for k in K} for j in (rng.choice(100, 20, False) for _ in range(4))]}
        S = fm.choose(fm.distance(f, fm.GROUPS[:1]), 20, rng)
        A["l1"] = [{k: f[k][S] for k in K}]
        S = fm.choose(fm.distance(f), 20, rng)
        A["pick"] = [{k: f[k][S] for k in K}]
        sc = score(f, t, A, K)
        for k in K:
            for a in A:
                R[a][k][i] = sc[k][a]
    ok, share, bal, held, worse = verdict_one(R, st, K)
    ref, refok = {}, None
    rp = REF.format(seed)
    if os.path.exists(rp) and not smoke:
        for ln in open(rp, encoding="utf-8"):
            m = re.match(r"\s{2}(.+?)\s+l1:.*?l2:\s+(-?\d+) % \|\s+(\S+ \[\S+\])", ln)
            if m:
                ref[m.group(1).strip()] = f"{int(m.group(2))} | {m.group(3)}"
        mine = {k: f"{share[k]:.0f} | {fmt(bal[k]).strip()}" for k in K}
        bad = [k for k in ref if ref[k] != mine.get(k)]
        refok = not bad and len(ref) == len(K)
        for k in bad:
            print(f"  ref mismatch {k}: log {ref[k]} | here {mine.get(k)}", flush=True)
    print(f"== part B seed {seed}: {N} cases, {len(np.unique(st))} stations, {time.time() - t0:.0f} s; ref {refok}", flush=True)
    for k in K:
        print(f"  {k:24s} loss taken away {share[k]:5.0f} % | balloon CRPS vs random 20 {fmt(bal[k])}", flush=True)
    print(f"  held-back mean {held:.1f} % (>= 40); u v T {share['u v T at each height']:.1f} % (>= 50); worse with range > 0: {worse or 'none'} -> {'PASS' if ok else 'FAIL'}", flush=True)
    return dict(ok=bool(ok), ref=refok, n=N, held=held, share=share, worse=worse, bal={k: list(map(float, v)) for k, v in bal.items()})


def part_d(n_cases, seeds, smoke):
    from tempest_arknet import api
    H = np.asarray(EG.heights(), float)
    c, y, _, _ = RB.load()
    sel = np.flatnonzero(c.year.isin([2022, 2023]).to_numpy() & np.all([np.isfinite(y[v]).all(1) for v in V], 0))
    idx = np.sort(np.random.default_rng(1197).choice(sel, min(n_cases, len(sel)), replace=False))
    zg = np.arange(0, 80001, 500.0)
    out, tsec = {}, []
    for sd in seeds:
        K = None
        rows, sts, nbad, t0 = [], [], 0, time.time()
        for i, j in enumerate(idx):
            r = c.iloc[j]
            site = api.LaunchSite("judge", float(r.lat), float(r.lon), float(r.elev))
            tu = pd.Timestamp(r.time_utc).tz_localize("UTC")
            try:
                mc = api.monte_carlo(site, tu, tz="UTC", n=100, seed=int(sd), top_m=float(r.elev) + 80_000, step_m=500, extension="balloon_msis_f1a")
            except Exception as e:
                nbad += 1
                print(f"  case {j} {r.case} failed: {type(e).__name__}: {e}", flush=True)
                continue
            alt = mc.mean["alt_m"].to_numpy() - float(r.elev)
            Z = np.stack([np.array([np.interp(zg, alt, q) for q in np.asarray(mc.values(nm), float)]) for nm in ("u", "v", "temp")], 1)
            if not np.isfinite(Z).all():
                nbad += 1
                continue
            rng = np.random.default_rng([int(sd), int(j)])
            t1 = time.perf_counter()
            S = fm.pick(Z[:, 0], Z[:, 1], Z[:, 2], zg, 20, rng, None)
            tsec.append(time.perf_counter() - t1)
            fw = fm.feats(Z, zg)
            Kw = list(fw)
            rnd = [rng.choice(100, 20, False) for _ in range(4)]
            Aw = {"random": [{k: fw[k][q] for k in Kw} for q in rnd], "pick": [{k: fw[k][S] for k in Kw}]}
            low = np.stack([np.array([np.interp(H, zg, q) for q in Z[:, v]]) for v in range(3)], 1)
            fl = fm.feats(low, H)
            tl = fm.feats(np.stack([y[v][j] for v in V])[None].astype(float), H)
            K = list(fl)
            Al = {"random": [{k: fl[k][q] for k in K} for q in rnd], "pick": [{k: fl[k][S] for k in K}]}
            sw = score(fw, {k: fw[k][:1] for k in Kw}, Aw, Kw)    # pool loss part only (the CRPS column is not used)
            sl = score(fl, tl, Al, K)
            rows.append((sw, sl))
            sts.append(r.station)
            if smoke and len(rows) >= 12:
                break
            if i % 100 == 0:
                print(f"  seed {sd}: {i + 1}/{len(idx)} {time.time() - t0:.0f} s", flush=True)
        st = np.array(sts)
        Rw = {a: {k: np.array([[rw[0][k][a][0], 0] for rw in rows]) for k in Kw} for a in ("random", "pick")}
        Rl = {a: {k: np.array([[0, rw[1][k][a][1]] for rw in rows]) for k in K} for a in ("random", "pick")}
        share = {k: 100 - 100 * Rw["pick"][k][:, 0].sum() / Rw["random"][k][:, 0].sum() for k in Kw}
        held = float(np.mean([share[k] for k in HELD]))
        bal = {k: boot(Rl["pick"][k][:, 1], Rl["random"][k][:, 1], st) for k in K}
        worse = [k for k in K if bal[k][1] > 0]
        ok = share["u v T at each height"] >= 50 and held >= 40 and not worse
        print(f"== part D seed {sd}: {len(rows)} cases ({nbad} failed), {time.time() - t0:.0f} s", flush=True)
        for k in Kw:
            print(f"  {k:24s} whole-profile loss taken away {share[k]:5.0f} % | balloon 0-18 km CRPS vs random 20 {fmt(bal[k])}", flush=True)
        print(f"  held-back mean {held:.1f} % (>= 40); u v T {share['u v T at each height']:.1f} % (>= 50); worse: {worse or 'none'} -> {'PASS' if ok else 'FAIL'}", flush=True)
        out[str(sd)] = dict(ok=bool(ok), n=len(rows), failed=nbad, held=held, share=share, worse=worse, bal={k: list(map(float, v)) for k, v in bal.items()})
    return out, float(np.max(tsec)) if tsec else float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--cases-d", type=int, default=400)
    ap.add_argument("--seeds-b", default="abc")
    ap.add_argument("--seeds-d", default="0,1,2")
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    t0 = time.time()
    B = {s: part_b(s, a.smoke) for s in a.seeds_b}
    D, tmax = part_d(a.cases_d, [int(s) for s in a.seeds_d.split(",")], a.smoke)
    rb = all(v["ok"] for v in B.values())
    rref = all(v["ref"] is not False for v in B.values())
    rd = all(v["ok"] for v in D.values())
    re_ = tmax < 1.0
    if not rref:
        v = "FAIL (ref: served functions do not give the l2 log numbers)"
    elif rb and re_ and rd:
        v = "PASS (b c d e)"
    elif rb and re_:
        v = "PASS 0-18 km only (b c e; d missed: offered for 0-18 km, FEW_MEMBERS_TOP 18000)"
    else:
        v = f"FAIL (b/c {'ok' if rb else 'miss'}, d {'ok' if rd else 'miss'}, e {'ok' if re_ else 'miss'} {tmax:.3f} s)"
    print(f"(e) slowest whole-profile pick of 100: {tmax:.3f} s (< 1)")
    print(f"s1.197 verdict: {v} ({time.time() - t0:.0f} s)", flush=True)
    res = dict(verdict=v, B=B, D=D, pick_secs_max=tmax, secs=round(time.time() - t0), smoke=a.smoke)
    tmp = a.out + ".json.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=float)
    os.replace(tmp, a.out + ".json")


if __name__ == "__main__":
    main()
