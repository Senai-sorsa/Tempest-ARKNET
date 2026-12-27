"""Shape of the T links between heights in raw nets, by latitude belt, against balloons (mr.33, s1.145; reading only, no verdict).

    python scripts/global/v3_tmatrix_read.py --names b5_mr16_base b5_mr33_lw3 --out OUT.json

2019-21 b5 cases. Members: departures from the ensemble mean. Balloons: balloon minus the ensemble mean of the first net, station mean out (the same
balloon matrix for all nets). Per belt: gap = rms difference of the 44 x 44 T correlation matrices; low = link of 0-1 with 10-12.5 km; mid = link of
5-10 with 12.5-17 km (link = mean likeness between two layers over the root of the mean likeness inside each). Changes against the first net carry a
95 % range over stations (the same draws for all nets; the balloon matrix is drawn again too). p18 = error over spread of p18/p1 in the belt with its
95 % range over stations (as in the shadow card: every balloon that has it, 1 = honest)."""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
BELTS = {"<30": (0, 30), "30-60": (30, 60), ">60": (60, 91)}


def corr(s):
    q = np.sqrt(np.diagonal(s, axis1=-2, axis2=-1)); return s / (q[..., None] * q[..., None, :])


def layers(H):
    return [(H >= lo) & (H <= hi) for lo, hi in ((-np.inf, 999), (5000, 10000), (10000, 12500), (12500, 17000))]


def link(C, a, b):
    m = lambda p, q: C[..., p, :][..., q].mean((-2, -1)); return m(a, b) / np.sqrt(m(a, a) * m(b, b))


def read(C, O, H):
    """C, O (..., 44, 44) -> gap, low, mid of C"""
    low, mid, trop, top = layers(H); i, j = np.triu_indices(C.shape[-1], 1)
    return dict(gap=np.sqrt(((C - O)[..., i, j] ** 2).mean(-1)), low=link(C, low, trop), mid=link(C, mid, top))


def ratio(f, o, i, k):
    """error over spread of members f (n, m) against o (n,), station numbers i, station draws k (b, stations) -> value, 95 % range"""
    g = np.isfinite(o); n = k.shape[1]; tot = lambda q: np.bincount(i[g], q[g], n)
    e, v = tot((f.mean(1) - o) ** 2), tot(f.var(1, ddof=1)); b = np.sqrt(e[k].sum(1) / v[k].sum(1))
    return [float(np.sqrt(e.sum() / v.sum())), *map(float, np.percentile(b, [2.5, 97.5]))]


def main():
    p = argparse.ArgumentParser(); p.add_argument("--names", nargs="+", required=True); p.add_argument("--out", required=True); a = p.parse_args()
    import rebuild_bench as RB
    import rebuild_exp as RE
    import v3_report_rows as RR
    import v3_screen_score as SS
    if os.path.exists(a.out):
        raise SystemExit(f"{a.out} exists")
    fc, ft = RB.case_files("b5"); c = pd.read_csv(fc); z = np.load(ft)
    if list(z["case"]) != c.case.tolist() or not c.year.between(*SS.YEARS).all():
        raise SystemExit("b5 cases: truth order or years are not 2019-21")
    H = np.asarray(RE.H, float); y = z["T"].astype(float); lat = np.abs(c.lat.to_numpy(float)); st = c.station.to_numpy(str); R = {}; base = {}
    full = np.isfinite(y).all(1)      # complete balloons only, so the balloon matrix is a true correlation matrix
    for name, x in zip(a.names, SS.load(a.names, c, np.ones(len(c), bool))):
        T = x["T"].astype(float); mean = T.mean(1); d = T - mean[:, None]; R[name] = {}; f18 = RR.DER["p18/p1"]; p18, o18 = f18(T), f18(y)
        for belt, (lo, hi) in BELTS.items():
            w = (lat >= lo) & (lat < hi); u, i = np.unique(st[w], return_inverse=True); n = len(u); k = np.random.default_rng(3).integers(0, n, (400, n))
            s = np.stack([np.einsum("cma,cmb->ab", q, q) for q in (d[w][i == g] for g in range(n))])
            if name == a.names[0]:
                e = (y - mean)[w]; o = []
                for g in range(n):
                    q = e[(i == g) & full[w]]; q = q - q.mean(0) if len(q) else np.zeros((1, 44)); o.append(q.T @ q)
                base[belt] = dict(o=np.stack(o), n=int((full & w).sum()))
            o = base[belt]["o"]; O = corr(o.sum(0)); Ob = corr(o[k].sum(1)); v = read(corr(s.sum(0)), O, H); vb = read(corr(s[k].sum(1)), Ob, H)
            r = {q: float(f) for q, f in v.items()} | dict(stations=n, cases=int(w.sum()))
            if name == a.names[0]:
                base[belt].update(v=v, vb=vb); t, tb = read(O, O, H), read(Ob, O, H)
                r["balloon"] = {q: [float(t[q]), *map(float, np.percentile(tb[q], [2.5, 97.5]))] for q in ("low", "mid")} | dict(complete=base[belt]["n"], sampling_gap=float(np.median(tb["gap"])))
            else:
                r["change"] = {q: [float(v[q] - base[belt]["v"][q]), *map(float, np.percentile(vb[q] - base[belt]["vb"][q], [2.5, 97.5]))] for q in v}
            r["p18"] = ratio(p18[w], o18[w], i, k); R[name][belt] = r
            print(f"{name[3:]:18s} {belt:6s} gap {r['gap']:.3f} low {r['low']:+.2f} mid {r['mid']:+.2f} p18 {r['p18'][0]:.2f} [{r['p18'][1]:.2f}, {r['p18'][2]:.2f}] " + (json.dumps(r.get("balloon") or {q: np.round(f, 3).tolist() for q, f in r["change"].items()})), flush=True)
    with open(a.out, "x", encoding="utf-8") as f:
        json.dump(dict(row="T matrix by belt", verdict="READ", names=a.names, years=list(SS.YEARS), belts=R), f, indent=1)


if __name__ == "__main__":
    main()
