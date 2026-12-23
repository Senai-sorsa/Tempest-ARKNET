"""V3 s1.196 judge: the served rc6 repair of the opt-in re-order (tempest/output/global_reorder.reorder(shrink=...),
api.GLOBAL_REORDER_SHRINK) against s1.189b (the same deal without the shrink), on the default model's bench members
(bundle_v3): the 44 bench stations (dev_model.npz, 2022-23 rows) plus the s1.195 new tropical stations (t40_model.npz),
seeds 4 5 (the random draw of the 2,000 local balloons, rng([seed, case])), templates never from the case's own station.
Scores as docs/ideas/upper_levels_2026-12-22/scripts_flight/k1_default_reorder.py (copied, not imported).
Rule (V3_SPRINT_PLAN s1.196, set 2026-12-23 before the run), on each seed:
  (a) values at each height unchanged (sorted members equal), option off = bit for bit (tests/test_v3_s1196_reorder_shrink.py);
  (b) largest 1 km wind change 0-18 km and largest 500 m change 0-5 km both better, station ranges below 0;
  (c) 1 km temperature step better, range below 0;
  (d) strongest wind, landing 5 / 18 km, strongest 1 km T rise and fall not worse by > .3 % with range above 0.
Writes <out>.json (never overwritten).

    python scripts/global/v3_s1196_reorder_shrink_judge.py data/kit/v3/upper/laneE/s1196_judge_v1
"""
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import earthgram_global as EG  # noqa: E402
import rebuild_bench as RB  # noqa: E402
from tempest.output import global_reorder as GR  # noqa: E402
from tempest.output import member_snap as MS  # noqa: E402
from tempest_arknet import api  # noqa: E402

V = GR.VARS
SEEDS = (4, 5)
H = np.asarray(EG.heights(), float)


def load_sets():
    """-> X (n, M, 3, L) float32 members, Y (n, 3, L), case table (station, lat, doy, set)."""
    c, y, m, _ = RB.load()
    keep = c.year.isin([2022, 2023]).to_numpy()
    zt = np.load(os.path.join(RB.OUT, "t40_truth.npz")); ct = pd.read_csv(os.path.join(RB.OUT, "t40_cases.csv"))
    zm = np.load(os.path.join(RB.OUT, "t40_model.npz"))
    assert list(zt["case"]) == list(zm["case"]) == ct.case.tolist()
    assert set(ct.year) <= {2022, 2023} and not (set(ct.station) & set(c.station))
    Xs, Ys, cs = [], [], []
    for cc, yy, mm, k, name in ((c, y, m, keep, "bench44"), (ct, {v: zt[v] for v in V}, {v: zm[v] for v in V}, np.ones(len(ct), bool), "t40")):
        ok = k & np.all([np.isfinite(yy[v]).all(1) & np.isfinite(mm[v]).all((1, 2)) for v in V], 0)
        Xs.append(np.stack([mm[v][ok] for v in V], 2).astype(np.float32)); Ys.append(np.stack([yy[v][ok] for v in V], 1).astype(float))
        d = cc[ok].reset_index(drop=True)
        cs.append(pd.DataFrame(dict(station=d.station.astype(str), lat=d.lat.astype(float),
                                    doy=pd.to_datetime(d.time_utc).dt.dayofyear, set=name)))
    return np.concatenate(Xs), np.concatenate(Ys), pd.concat(cs, ignore_index=True)


def arm(X, c, G, B, seed):
    Z = X.copy(); used = 0
    for i, x in enumerate(X):
        xi = {v: x[:, q] for q, v in enumerate(V)}
        sh = None if seed is None else (B, float(c.lat[i]), float(c.doy[i]), np.random.default_rng([seed, i]))
        r, u = GR.reorder(xi, G, station=c.station[i], shrink=sh); used += u
        for q, v in enumerate(V):
            Z[i, :, q] = r[v]
    return Z, used


# scores: copied from k1_default_reorder.py
def crps(x, t):
    x = np.sort(x, 1); M = x.shape[1]; w = (2 * np.arange(1, M + 1) - M - 1).reshape((1, M) + (1,) * (x.ndim - 2)); return abs(x - t[:, None]).mean(1) - (w * x).sum(1) / (M * (M - 1))
def es(x, t): M = x.shape[1]; return np.linalg.norm(x - t[:, None], axis=-1).mean(1) - .5 * np.mean([np.linalg.norm(x - np.roll(x, k, 1), axis=-1).mean(1) for k in range(1, M)], 0)
def pairs(d, a, b): return map(np.array, zip(*[(i, j) for i in range(44) for j in [int(np.argmin(abs(H - H[i] - d)))] if abs(H[j] - H[i] - d) < .1 * d and H[i] >= a and H[j] <= b]))
def dw(q, d, a, b): i, j = pairs(d, a, b); return np.hypot(q[..., 0, j] - q[..., 0, i], q[..., 1, j] - q[..., 1, i])
def dT(q, d, a, b): i, j = pairs(d, a, b); return q[..., 2, j] - q[..., 2, i]
wl = np.gradient(H) / (8 * np.exp(H / 14400.)) / 1e3
F = {"1 km shear 0-18": lambda q: dw(q, 1000, 0, 18001).max(-1), "500 m shear 0-5": lambda q: dw(q, 500, 0, 5000).max(-1), "1 km shear 12-18": lambda q: dw(q, 1000, 12000, 18001).max(-1), "top wind": lambda q: np.hypot(q[..., 0, :], q[..., 1, :]).max(-1), "strongest 1 km T rise": lambda q: dT(q, 1000, 0, 18001).max(-1), "strongest 1 km T fall": lambda q: dT(q, 1000, 0, 18001).min(-1)}


def score(Z, Y):
    r = {k: crps(f(Z), f(Y)) for k, f in F.items()}; r["T step 1 km"] = crps(dT(Z, 1000, 0, 18001), dT(Y, 1000, 0, 18001)).mean(1)
    for t in (5000, 18000):
        w = H <= t; r[f"landing {t // 1000} km"] = es((Z[:, :, :2][..., w] * wl[w]).sum(-1), (Y[:, :2][..., w] * wl[w]).sum(-1))
    return r


def rel(a, b, st, ss, n=2000):
    A = np.array([a[st == s].sum() for s in ss]); C = np.array([b[st == s].sum() for s in ss]); w = np.random.default_rng(1).integers(0, len(ss), (n, len(ss)))
    q = np.quantile(A[w].sum(1) / C[w].sum(1), (.025, .975)); return [float(100 * (v - 1)) for v in (A.sum() / C.sum(), *q)]


BINS = ((0, 2500), (1500, 5000), (5000, 9000), (9000, 12000), (12000, 15000), (15000, 18001))
D_KEYS = ("top wind", "landing 5 km", "landing 18 km", "strongest 1 km T rise", "strongest 1 km T fall")


def main(out):
    assert not os.path.exists(out + ".json"), f"{out}.json exists (new tag needed)"
    t0 = time.time()
    X, Y, c = load_sets(); st = c.station.to_numpy(); us = np.unique(st); la = c.lat.to_numpy()
    G = GR.load_bank(os.path.join(ROOT, api.GLOBAL_REORDER_BANK)); B = MS.load_bank(os.path.join(ROOT, api.GLOBAL_REORDER_SNAP_BANK))
    print(f"cases {len(c)} (bench44 {int((c.set == 'bench44').sum())}, t40 {int((c.set == 't40').sum())}), stations {len(us)}", flush=True)
    Z0, u0 = arm(X, c, G, B, None); r0 = score(Z0, Y)
    rep = dict(cases=len(c), stations=len(us), seeds={}, rules={})
    for s in (None,) + SEEDS:
        Z = Z0 if s is None else arm(X, c, G, B, s)[0]
        name = "s1189b" if s is None else f"rc6 seed {s}"
        kept = bool(np.array_equal(np.sort(Z, 1), np.sort(X, 1)))
        print(f"== {name}  {time.time() - t0:.0f} s; value sets kept {kept}")
        print("  squared 1 km steps, members / balloons; columns", " ".join(f"{p // 1000}-{q // 1000}" for p, q in BINS))
        for lo, hi in ((0, 23), (23, 35), (35, 50), (50, 90)):
            m = (abs(la) >= lo) & (abs(la) < hi)
            if m.sum() == 0:
                continue
            print(f"   {lo:2d}-{hi:2d} wind", " ".join("%.2f" % ((dw(Z[m], 1000, p, q) ** 2).mean() / (dw(Y[m], 1000, p, q) ** 2).mean()) for p, q in BINS),
                  "  T (variance)", " ".join("%.2f" % (dT(Z[m], 1000, p, q).var(1).mean() / ((dT(Y[m], 1000, p, q) - dT(Z[m], 1000, p, q).mean(1)) ** 2).mean()) for p, q in BINS))
        if s is None:
            rep["s1189b_used"] = int(u0); rep["s1189b_kept"] = kept; continue
        r = score(Z, Y); R = {k: rel(r[k], r0[k], st, us) for k in r}
        for k, v in R.items():
            sub = {g: rel(r[k][c.set == g], r0[k][c.set == g], st[c.set == g], np.unique(st[c.set == g])) for g in ("bench44", "t40")}
            print(f"  {k:22s} vs s1189b all {v[0]:+6.2f} [{v[1]:+.2f},{v[2]:+.2f}]   bench44 {sub['bench44'][0]:+6.2f}   t40 {sub['t40'][0]:+6.2f} [{sub['t40'][1]:+.2f},{sub['t40'][2]:+.2f}]")
        rb = all(R[k][0] < 0 and R[k][2] < 0 for k in ("1 km shear 0-18", "500 m shear 0-5"))
        rc = R["T step 1 km"][0] < 0 and R["T step 1 km"][2] < 0
        rd = all(not (R[k][0] > .3 and R[k][1] > 0) for k in D_KEYS)
        rep["seeds"][s] = dict(rel=R, kept=kept, rules={"a_values_kept": kept, "b_shears_better": rb, "c_T_step_better": rc, "d_not_worse": rd})
        print(f"  rules seed {s}: a {kept} b {rb} c {rc} d {rd}", flush=True)
    ok = all(all(v["rules"].values()) for v in rep["seeds"].values()) and rep["s1189b_kept"]
    rep["verdict"] = "PASS" if ok else "FAIL"; rep["secs"] = time.time() - t0
    tmp = out + ".json.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(rep, fh, indent=1, default=float)
    os.replace(tmp, out + ".json")
    print("s1.196 verdict:", rep["verdict"], {s: v["rules"] for s, v in rep["seeds"].items()}, f"({rep['secs']:.0f} s)")


if __name__ == "__main__":
    main(sys.argv[1])
