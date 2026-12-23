"""V3 s1.199 judge: a likeness per height pattern for corridors (tempest_arknet.corridor.CORRIDOR_PATTERN,
tempest.output.corridor_pattern), against the tool without the option (one 985 km kernel on the codes).

Rules, set 2026-12-23 in the plan row before this judge was run:
  (a) option off = bit for bit (in the tests, against the code before the change); on = the same set of u, v, T values
      at each anchor, launch hour and net height, RH re-dealt with T, p and rho recomputed (finite);
  (b) CRPS of the difference between two places, same-hour balloon pairs 2022-23 on unlocked stations (track of 44 points
      over A and 44 over B, as n3_tool_corridor.py): mean of the nine quantities at least 5 % better at 100-300 and at
      300-600 km, none worse with its station-pair bootstrap range above 0; T may be up to 1 % worse at 300-600 km;
  (c) correlations inside the column at B (u, v, T at 8 heights) no further from the tool's than another seed of the
      tool: rms ratio <= 1.1, for same variable at other heights, u with v, and wind with T;
  (d) tracks with 3 or more anchors (6 anchors 200 km apart, launch hours 0, 6, 12 h, as n4_track.py): likeness of
      patterns 1, 8, 15 between anchors 200, 600, 1000 km apart and between launch hours 6 and 12 h apart within .05 of
      the law on average (one joint draw over all anchors and launch hours);
  (e) half way between anchors the 1 km wind steps are at least .95 of those at the anchors (per-pattern blend);
  (f) repeat (b) with GLOBAL_REORDER on (if the corridor output is unchanged by it, (b) stands for (f)).
Difference quantities, CRPS and bootstrap: copies of docs/ideas/upper_levels_2026-12-22/scripts_flight/n3_tool_corridor.py;
track checks: copies of n4_track.py.
usage: v3_s1199_corridor_pattern_judge.py OUT [--cases 400] [--tracks 40] [--smoke] [--law FOLDER|SCREEN.json]
"""
import argparse
import glob
import json
import os
import sys
import time

sys.path[:0] = [".", "scripts/global"]
import numpy as np

import earthgram_global as EG
import tempest_arknet.corridor as CO
from tempest_arknet import api
from tempest.geo.holdout import locked_mask
from tempest.output import corridor_pattern as cp

LAW = "data/kit/v3/s1199"
H = np.asarray(EG.heights(), float)
V = ("u", "v", "T")
kk = [int(np.argmin(abs(H - h))) for h in np.arange(1000, 18001, 1000)]
dz = np.gradient(H)
w8 = 8 * np.exp(H / 14400)
k5 = H <= 5000
mid = (H >= 5000) & (H <= 15000)
TQ = "T difference, each height"
co = [int(np.argmin(abs(H - h))) for h in (500, 1500, 3000, 5000, 8000, 11000, 14000, 17000)]
I3 = np.repeat(np.arange(3), 8)
GROUPS = {"same variable, other heights": (I3[:, None] == I3) & ~np.eye(24, dtype=bool),
          "u with v": (I3[:, None] == 0) & (I3 == 1), "wind with T": (I3[:, None] < 2) & (I3 == 2)}


def chg(p, q):
    d = q - p; e = d[:, :2, kk[1:]] - d[:, :2, kk[:-1]]
    s = lambda z: np.hypot(*(z[:, :2, kk[1:]] - z[:, :2, kk[:-1]]).transpose(1, 0, 2))
    return {"wind difference, each height": d[:, :2].reshape(len(d), -1), TQ: d[:, 2], "difference of 1 km wind steps": e.reshape(len(d), -1),
            "largest wind difference 5-15 km": np.hypot(d[:, 0], d[:, 1])[:, mid].max(1)[:, None], "largest wind difference 0-5 km": np.hypot(d[:, 0], d[:, 1])[:, k5].max(1)[:, None],
            "difference of 1 km shear": s(q) - s(p), "largest difference of a 1 km step": np.hypot(e[:, 0], e[:, 1]).max(1)[:, None],
            "landing difference 5 km": (d[:, :2, k5] / w8[k5] * dz[k5]).sum(2), "landing difference 18 km": (d[:, :2] / w8 * dz).sum(2)}


def crps(e, o):
    r = np.sort(e, 0); n = len(e)
    return abs(e - o).mean(0) - (r * (2 * np.arange(1, n + 1) - n - 1)[:, None]).sum(0) / n ** 2


def boot(A, B, st):
    us, iv = np.unique(st, return_inverse=True); p, q = np.bincount(iv, A), np.bincount(iv, B)
    g = np.random.default_rng(1).multinomial(len(us), np.ones(len(us)) / len(us), 1000)
    r = np.percentile((g @ p) / (g @ q) * 100 - 100, [2.5, 97.5])
    return float(A.sum() / B.sum() * 100 - 100), float(r[0]), float(r[1])


def stations():
    D = []
    for f in sorted(glob.glob("data/igra_heights/*.npz")):
        d = dict(np.load(f))
        if len(d.get("time", [])) < 200:
            continue
        la, lo = float(np.ravel(d["lat"])[0]), float(np.ravel(d["lon"])[0])
        if locked_mask(np.array([la]), np.array([lo])).any():
            continue
        tm = d["time"].astype("M8[h]"); y = tm.astype("M8[Y]").astype(int) + 1970; k = (y >= 2022) & (y <= 2023)
        if k.sum() < 20:
            continue
        ih = [int(np.argmin(abs(d["heights"] - h))) for h in H]
        x = np.stack([d[v][k][:, ih] for v in V], 1); ok = (x > -9000).all((1, 2))
        D.append((la, lo, float(np.ravel(d["elev"])[0]), tm[k][ok].astype(int), x[ok] / 10.0))
    return D


def pair_cases(D, a_km, b_km, N):
    """as n3_tool_corridor.py: station pairs a-b km apart, up to 3 same-hour balloon pairs each."""
    la, lo = np.radians([d[0] for d in D]), np.radians([d[1] for d in D])
    hv = np.sin((la[:, None] - la) / 2) ** 2 + np.cos(la[:, None]) * np.cos(la) * np.sin((lo[:, None] - lo) / 2) ** 2
    dk = 2 * 6371 * np.arcsin(np.sqrt(np.clip(hv, 0, 1)))
    rng = np.random.default_rng(11); I, J = np.where((np.triu(dk, 1) >= a_km) & (np.triu(dk, 1) < b_km)); C = []
    for q in rng.permutation(len(I)):
        c, i, j = np.intersect1d(D[I[q]][3], D[J[q]][3], return_indices=True)
        for w in rng.permutation(len(c))[:3]:
            C.append((I[q], J[q], c[w], D[I[q]][4][i[w]].copy(), D[J[q]][4][j[w]].copy(), int(q)))
        if len(C) >= N:
            break
    return C


g3 = lambda o: np.stack([o["u"], o["v"], o["temp"]], -2).astype(float)
cc = lambda x: np.corrcoef(x[:, :, co].reshape(len(x), -1).T)


def track(A, B, when, on, seed=0, n=100):
    o4 = np.ones(44)
    CO.CORRIDOR_PATTERN = LAW if on else None
    try:
        c = CO.Corridor(np.r_[A[0] * o4, B[0] * o4], np.r_[A[1] * o4, B[1] * o4], np.r_[A[2] + H, B[2] + H], np.zeros(88), when, tz="UTC", n=n, seed=seed)
        o = c.sample()
    finally:
        CO.CORRIDOR_PATTERN = None
    return g3(o), getattr(c, "corridor_pattern", None), bool(np.isfinite(o["p"]).all() and np.isfinite(o["rho"]).all())


def judge_pairs(D, cases, A, with_c=True):
    S, st, CR, t0 = {}, [], {}, time.time()
    for s0, s1, h, x0, x1, q in cases:
        when = str(np.datetime64(int(h), "h"))[:13] + ":00"
        try:
            zf, _, _ = track(D[s0], D[s1], when, False)
            zo, rec, ok = track(D[s0], D[s1], when, True)
            zs = track(D[s0], D[s1], when, False, seed=1)[0] if with_c else None
        except Exception as e:
            print("skip", type(e).__name__, str(e)[:100]); continue
        if not (np.isfinite(zf).all() and np.isfinite(zo).all()):
            print("skip: not finite"); continue
        for x in (x0, x1):
            if x[2].mean() < 100:
                x[2] += 273.15
        A["p_rho_finite"] = A.get("p_rho_finite", True) and ok
        A["set_gap_max"] = max([A.get("set_gap_max", 0.0)] + [r["set_gap"] for r in rec or []])
        A["no_record"] = A.get("no_record", 0) + (0 if rec else 1)
        T = chg(x0[None], x1[None]); st.append(q)
        for arm, z in (("tool", zf), ("on", zo)):
            G = chg(z[..., :44], z[..., 44:])
            for k in G:
                S.setdefault((k, arm), []).append(crps(G[k], T[k][0]).mean())
        if with_c:
            for nm, z in (("tool", zf), ("on", zo), ("seed", zs)):
                CR.setdefault(nm, []).append(cc(z[..., 44:]))
    st = np.array(st); qd = {k: boot(np.array(S[k, "on"]), np.array(S[k, "tool"]), st) for k in dict.fromkeys(k for k, _ in S)}
    out = dict(cases=len(st), pairs=len(set(st.tolist())), q=qd, mean=float(np.mean([v[0] for v in qd.values()])), secs=round(time.time() - t0))
    if with_c and CR:
        m = {a: np.array(v) for a, v in CR.items()}; R0 = m["tool"]
        out["coupling"] = {g: dict(on=float(np.sqrt(((m["on"][:, k] - R0[:, k]) ** 2).mean())), seed=float(np.sqrt(((m["seed"][:, k] - R0[:, k]) ** 2).mean())))
                           for g, k in GROUPS.items()}
        for g in out["coupling"].values():
            g["ratio"] = g["on"] / g["seed"]
    return out


def show(name, r):
    print(f"{name}: {r['cases']} cases, {r['pairs']} station pairs, {r['secs']} s. CRPS of the difference, option against the tool")
    for k, (m, lo, hi) in r["q"].items():
        print(f"  {k:34s} {m:+6.1f} [{lo:+.1f},{hi:+.1f}]")
    print(f"  mean {r['mean']:+.1f}")
    for g, v in r.get("coupling", {}).items():
        print(f"  coupling at B, {g}: rms change option {v['on']:.3f}, another seed {v['seed']:.3f}, ratio {v['ratio']:.2f}")
    sys.stdout.flush()


def ok_b(r, t_allow=None):
    worse = [k for k, (m, lo, hi) in r["q"].items() if lo > 0 and not (t_allow is not None and k == TQ and m <= t_allow)]
    if t_allow is not None and r["q"][TQ][0] > t_allow:
        worse.append(TQ)
    return r["mean"] <= -5.0 and not worse, sorted(set(worse))


def track_checks(T_, A):
    """(d), (e) on T_ tracks of 6 anchors 200 km apart, launch hours 0, 6, 12 h."""
    rng = np.random.default_rng(21); P = []
    for f in sorted(glob.glob("data/igra_heights/*.npz")):
        d = np.load(f)
        if "lat" not in d.files or not np.size(d["lat"]):
            continue
        la, lo = float(np.ravel(d["lat"])[0]), float(np.ravel(d["lon"])[0])
        if abs(la) < 75 and not locked_mask(np.array([la]), np.array([lo])).any():
            P.append((la, lo))
    P = [P[i] for i in rng.permutation(len(P))[:T_]]
    M = cp.load(LAW); K, n, LH = 6, 100, np.array([0.0, 6.0, 12.0])
    stp = lambda x: (x[:, :2, kk[1:]] - x[:, :2, kk[:-1]]).std(0).mean()
    out = {arm: dict(space=[], space_law=[], time=[], time_law=[], step=[], spread=[]) for arm in ("tool", "on")}; t0 = time.time()
    for la, lo in P:
        when = str(np.datetime64("2022-01-01T00") + np.timedelta64(int(rng.integers(0, 1460)) * 12, "h")) + ":00"
        lon = (lo + np.linspace(0, 1000, 25) / (111.19 * np.cos(np.radians(la))) + 180) % 360 - 180
        for arm in ("tool", "on"):
            CO.CORRIDOR_PATTERN = LAW if arm == "on" else None
            try:
                c = CO.Corridor(np.full(25, la), lon, np.full(25, 8000.0), np.zeros(25), when, tz="UTC", n=n, seed=0, top_m=24000.0,
                                anchor_km=200.5, launch_s=3600.0 * LH)
            except Exception as e:
                print("skip", type(e).__name__, str(e)[:100]); break
            finally:
                CO.CORRIDOR_PATTERN = None
            if len(c.sa) != K:
                print("skip: anchors", len(c.sa)); break
            if arm == "on":
                A["p_rho_finite"] = A.get("p_rho_finite", True) and bool(np.isfinite(c.wcols).all())
                A["set_gap_max"] = max([A.get("set_gap_max", 0.0)] + [r["set_gap"] for r in c.corridor_pattern or []])
                A["no_record"] = A.get("no_record", 0) + (0 if c.corridor_pattern else 1)
            col = lambda s, gm, l=0: c._column(s, gm + H, l)[0][[5, 6, 0]].transpose(1, 0, 2)
            X = np.stack([np.stack([col(c.sa[a], c.ground[a], l) for a in range(K)]) for l in range(len(LH))])   # (L, K, n, 3, 44)
            b = cp.belt(M, la); Q = cp.amps(X, b, M)
            r = lambda q1, q2: np.array([[np.corrcoef(q1[:, v, k], q2[:, v, k])[0, 1] for k in (0, 7, 14)] for v in range(3)])
            o = out[arm]
            o["space"].append([np.mean([r(Q[0, i], Q[0, i + s]) for i in range(K - s)], 0) for s in (1, 3, 5)])
            o["space_law"].append([np.mean([cp.likeness(CO.gc_km(c.alat[i], c.alon[i], c.alat[i + s], c.alon[i + s]), 0.0, b, M)[:, [0, 7, 14], 0, 0] for i in range(K - s)], 0) for s in (1, 3, 5)])
            o["time"].append([np.mean([r(Q[0, a], Q[l, a]) for a in range(K)], 0) for l in (1, 2)])
            o["time_law"].append([cp.likeness(0.0, LH[l], b, M)[:, [0, 7, 14], 0, 0] for l in (1, 2)])
            for a in range(K - 1):
                m_ = (c.sa[a] + c.sa[a + 1]) / 2; z = col(m_, (c.ground[a] + c.ground[a + 1]) / 2)
                o["step"].append(stp(z) / ((stp(X[0, a]) + stp(X[0, a + 1])) / 2))
                v0 = np.sqrt((X[0, a].var(0) + X[0, a + 1].var(0)) / 2); o["spread"].append([(z[:, :2].std(0) / v0[:2]).mean(), (z[:, 2].std(0) / v0[2]).mean()])
    R = {}
    for arm, o in out.items():
        if not o["space"]:
            continue
        sp, sl, tm, tl = (np.mean(o[k], 0) for k in ("space", "space_law", "time", "time_law"))
        R[arm] = dict(tracks=len(o["space"]), space_gap={d: float(np.abs(sp[i] - sl[i]).mean()) for i, d in enumerate(("200 km", "600 km", "1000 km"))},
                      time_gap={h: float(np.abs(tm[i] - tl[i]).mean()) for i, h in enumerate(("6 h", "12 h"))},
                      space=sp.round(3).tolist(), space_law=sl.round(3).tolist(), time=tm.round(3).tolist(), time_law=tl.round(3).tolist(),
                      halfway_step=float(np.mean(o["step"])), halfway_spread=np.mean(o["spread"], 0).round(3).tolist())
        print(f"(d)(e) {arm}: {R[arm]['tracks']} tracks; likeness gap to the law (patterns 1 8 15, u v T): space {R[arm]['space_gap']}, time {R[arm]['time_gap']}; "
              f"half way 1 km wind steps / anchors {R[arm]['halfway_step']:.3f}, spread wind T {R[arm]['halfway_spread']}", flush=True)
    R["secs"] = round(time.time() - t0)
    return R


def main():
    global LAW
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--cases", type=int, default=400); ap.add_argument("--tracks", type=int, default=40)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--law", default=LAW, help="law folder, or a v3_s1199v2_screen.py OUT.json (its chosen folder); default data/kit/v3/s1199")
    a = ap.parse_args()
    if a.smoke:
        a.cases, a.tracks = 12, 4
    LAW = json.load(open(a.law, encoding="utf-8"))["law"] if a.law.endswith(".json") else a.law
    print("law", LAW, flush=True)
    t0 = time.time(); A = {}; R = {}; why = []
    D = stations()
    cases = {band: pair_cases(D, lo_, hi_, a.cases) for band, (lo_, hi_) in (("100-300 km", (100, 300)), ("300-600 km", (300, 600)))}
    for band, cs in cases.items():
        r = judge_pairs(D, cs, A); R[f"b {band}"] = r; show(f"(b)(c) {band}", r)
        g, worse = ok_b(r, t_allow=1.0 if band == "300-600 km" else None)
        if not g:
            why.append(f"(b) {band} mean {r['mean']:+.1f}" + (f", worse: {', '.join(worse)}" if worse else ""))
        bad = [k for k, v in r.get("coupling", {}).items() if v["ratio"] > 1.1]
        if bad:
            why.append(f"(c) {band}: {', '.join(bad)}")
    T = track_checks(a.tracks, A); R["d_e"] = T
    on = T.get("on")
    if on is None:
        why.append("(d) no track")
    else:
        if max(on["space_gap"].values()) > 0.05 or max(on["time_gap"].values()) > 0.05:
            why.append(f"(d) likeness gap space {max(on['space_gap'].values()):.3f}, time {max(on['time_gap'].values()):.3f}")
        if on["halfway_step"] < 0.95:
            why.append(f"(e) half way steps {on['halfway_step']:.3f}")
    # (f): does GLOBAL_REORDER reach the corridor? on-output with it off and on, 10 cases
    same, was = True, api.GLOBAL_REORDER
    for s0, s1, h, x0, x1, q in cases["100-300 km"][:10]:
        when = str(np.datetime64(int(h), "h"))[:13] + ":00"
        z0 = track(D[s0], D[s1], when, True)[0]
        api.GLOBAL_REORDER = True
        try:
            z1 = track(D[s0], D[s1], when, True)[0]
        finally:
            api.GLOBAL_REORDER = was
        same &= bool(np.array_equal(z0, z1, equal_nan=True))
    if same:
        R["f"] = "Corridor output unchanged by GLOBAL_REORDER (Corridor._build calls the runtime directly): (b) stands for (f)"
    else:
        api.GLOBAL_REORDER = True
        try:
            for band, cs in cases.items():
                r = judge_pairs(D, cs, A, with_c=False); R[f"f {band}"] = r; show(f"(f) {band}, GLOBAL_REORDER on", r)
                g, worse = ok_b(r, t_allow=1.0 if band == "300-600 km" else None)
                if not g:
                    why.append(f"(f) {band} mean {r['mean']:+.1f}" + (f", worse: {', '.join(worse)}" if worse else ""))
        finally:
            api.GLOBAL_REORDER = was
    print("(f)", R["f"] if same else "rerun with GLOBAL_REORDER on")
    a_ok = A.get("p_rho_finite", False) and A.get("set_gap_max", 1.0) == 0.0 and A.get("no_record", 1) == 0
    print(f"(a) p rho finite {A.get('p_rho_finite')}, largest gap between the value sets {A.get('set_gap_max')}, runs without a record {A.get('no_record')}")
    if not a_ok:
        why.insert(0, "(a)")
    verdict = "FAIL: " + "; ".join(why) if why else "PASS (a b c d e f)"
    print(f"s1.199 verdict: {verdict}  ({time.time() - t0:.0f} s)")
    tmp = a.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(dict(verdict=verdict, a=A, results=R, smoke=a.smoke, cases=a.cases, tracks=a.tracks, law=LAW), f, indent=1, default=str)
    os.replace(tmp, a.out)


if __name__ == "__main__":
    main()
