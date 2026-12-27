"""V3 s1.199 v2 screen: choose one variant law (v3_s1199v2_laws.py) on balloon pairs 2019-21 (never 2022-23), by the
rule written in the plan row before this ran:
  each variant's rule (b) and (c) of v3_s1199_corridor_pattern_judge.py on 2019-21 same-hour pairs, 100-300 and
  300-600 km (tool, its other seed and every variant on the same cases); chosen = among variants passing (b) and (c)
  in both bands, the lowest (b) mean at 100-300 km; if none passes, the one with the fewest failed items, then the
  lowest mean. Writes OUT.json with the choice; the 2022-23 judge then runs with --law on the chosen folder.
usage: v3_s1199v2_screen.py OUT [--cases 300] [--smoke] [--root DIR --vars a,b] (opt-in, s1.199 v3; default v2 folders)
"""
import argparse
import glob
import json
import os
import sys
import time

sys.path[:0] = [".", "scripts/global"]
import numpy as np

import v3_s1199_corridor_pattern_judge as J
from tempest.geo.holdout import locked_mask

VARS = ("a", "b125", "b150", "c")
ROOT = "data/kit/v3/s1199v2"


def stations(y0, y1):
    """J.stations with the years as arguments (same filters)."""
    D = []
    for f in sorted(glob.glob("data/igra_heights/*.npz")):
        d = dict(np.load(f))
        if len(d.get("time", [])) < 200:
            continue
        la, lo = float(np.ravel(d["lat"])[0]), float(np.ravel(d["lon"])[0])
        if locked_mask(np.array([la]), np.array([lo])).any():
            continue
        tm = d["time"].astype("M8[h]"); y = tm.astype("M8[Y]").astype(int) + 1970; k = (y >= y0) & (y <= y1)
        if k.sum() < 20:
            continue
        ih = [int(np.argmin(abs(d["heights"] - h))) for h in J.H]
        x = np.stack([d[v][k][:, ih] for v in J.V], 1); ok = (x > -9000).all((1, 2))
        D.append((la, lo, float(np.ravel(d["elev"])[0]), tm[k][ok].astype(int), x[ok] / 10.0))
    return D


def run(D, cases, laws):
    S, st, CR, t0 = {}, [], {}, time.time()
    for s0, s1, h, x0, x1, q in cases:
        when = str(np.datetime64(int(h), "h"))[:13] + ":00"
        try:
            Z = {"tool": J.track(D[s0], D[s1], when, False)[0], "seed": J.track(D[s0], D[s1], when, False, seed=1)[0]}
            for v in laws:
                J.LAW = os.path.join(ROOT, v)
                Z[v] = J.track(D[s0], D[s1], when, True)[0]
        except Exception as e:
            print("skip", type(e).__name__, str(e)[:100]); continue
        if not all(np.isfinite(z).all() for z in Z.values()):
            print("skip: not finite"); continue
        for x in (x0, x1):
            if x[2].mean() < 100:
                x[2] += 273.15
        T = J.chg(x0[None], x1[None]); st.append(q)
        for arm in ["tool", *laws]:
            G = J.chg(Z[arm][..., :44], Z[arm][..., 44:])
            for k in G:
                S.setdefault((k, arm), []).append(J.crps(G[k], T[k][0]).mean())
        for arm, z in Z.items():
            CR.setdefault(arm, []).append(J.cc(z[..., 44:]))
    st = np.array(st); out = {}
    m = {a: np.array(v) for a, v in CR.items()}; R0 = m["tool"]
    rs = {g: float(np.sqrt(((m["seed"][:, k] - R0[:, k]) ** 2).mean())) for g, k in J.GROUPS.items()}
    for v in laws:
        qd = {k: J.boot(np.array(S[k, v]), np.array(S[k, "tool"]), st) for k in dict.fromkeys(k for k, _ in S)}
        cp_ = {g: dict(on=float(np.sqrt(((m[v][:, k] - R0[:, k]) ** 2).mean())), seed=rs[g]) for g, k in J.GROUPS.items()}
        for g in cp_.values():
            g["ratio"] = g["on"] / g["seed"]
        out[v] = dict(cases=len(st), pairs=len(set(st.tolist())), q=qd, mean=float(np.mean([x[0] for x in qd.values()])), coupling=cp_,
                      secs=round(time.time() - t0))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--cases", type=int, default=300); ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--root", default=None); ap.add_argument("--vars", default=None)
    a = ap.parse_args()
    global ROOT, VARS
    if a.root:
        ROOT = a.root
    if a.vars:
        VARS = tuple(a.vars.split(","))
    if os.path.exists(a.out):
        sys.exit(f"{a.out} exists; use a new tag")
    if a.smoke:
        a.cases = 6
    for v in VARS:
        assert os.path.exists(os.path.join(ROOT, v, "n1_law.npz")), f"run v3_s1199v2_laws.py first ({v})"
    t0 = time.time(); D = stations(2019, 2021); R = {}; fails = {v: [] for v in VARS}
    for band, (lo_, hi_) in (("100-300 km", (100, 300)), ("300-600 km", (300, 600))):
        r = run(D, J.pair_cases(D, lo_, hi_, a.cases), VARS)
        for v in VARS:
            R[f"{v} {band}"] = r[v]; J.show(f"{v} {band} (2019-21)", r[v])
            g, worse = J.ok_b(r[v], t_allow=1.0 if band == "300-600 km" else None)
            if not g:
                fails[v].append(f"(b) {band} mean {r[v]['mean']:+.1f}" + (f", worse: {', '.join(worse)}" if worse else ""))
            fails[v] += [f"(c) {band}: {k}" for k, c in r[v]["coupling"].items() if c["ratio"] > 1.1]
    key = lambda v: (len(fails[v]), R[f"{v} 100-300 km"]["mean"])
    best = min(VARS, key=key)
    for v in VARS:
        print(f"{v}: {'passes (b)(c)' if not fails[v] else '; '.join(fails[v])}")
    print(f"s1.199 v2 screen: chosen {best} ({'passes' if not fails[best] else 'fewest failed items'}) ({time.time() - t0:.0f} s)")
    tmp = a.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(dict(verdict=f"chosen {best}", chosen=best, law=os.path.join(ROOT, best), fails=fails, results=R, smoke=a.smoke,
                       cases=a.cases, years="2019-2021"), f, indent=1, default=str)
    os.replace(tmp, a.out)


if __name__ == "__main__":
    main()
