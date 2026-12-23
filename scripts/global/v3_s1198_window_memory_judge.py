"""V3 s1.198 judge: a memory per height pattern for launch windows (tempest_arknet.corridor.WINDOW_MEMORY,
tempest.output.window_memory), against the tool without the option (one 57 h clock on the codes).

Rules, set 2026-12-23 in the plan row before this judge was run:
  (a) option off = bit for bit (the first launch hour of the option is the tool's own, checked here; off against the code
      before the change in the tests); on = the same set of u, v, T values at each hour and net height, RH re-dealt with T,
      p and rho recomputed from the re-dealt T (finite);
  (b) CRPS of the change between two hours, balloon pairs 2022-23 at the bench stations (m7_tool_window.py's cases),
      against the tool: mean of the nine change quantities at least 5 % better at 12 and at 24 h, none worse with its
      station-bootstrap range above 0;
  (c) 3, 6 and 9 h on all unlocked stations with such pairs: the same, but landing change 5 km may be up to 1.5 % worse;
  (d) windows of 3 or more hours (here 0, 12, 24 h): the non-neighbouring hours (0 -> 24 h) meet (b) too;
  (e) repeat with GLOBAL_REORDER on (if the corridor output is unchanged by it, (b) stands for (e)).
A miss on (c) only = offered from 12 h.
Change quantities, CRPS and bootstrap: copies of docs/ideas/upper_levels_2026-12-22/scripts_flight/m7_tool_window.py.
usage: v3_s1198_window_memory_judge.py OUT [--cases 400] [--cases-d 200] [--smoke]
"""
import argparse
import glob
import json
import os
import sys
import time

sys.path[:0] = [".", "scripts/global"]
import numpy as np
import pandas as pd

import earthgram_global as EG
import rebuild_bench as RB
import tempest_arknet.corridor as CO
from tempest_arknet import api
from tempest.geo.holdout import locked_mask

MEM = "data/kit/v3/s1198"
H = np.asarray(EG.heights(), float)
V = ("u", "v", "T")
kk = [int(np.argmin(abs(H - h))) for h in np.arange(1000, 18001, 1000)]
dz = np.gradient(H)
w8 = 8 * np.exp(H / 14400)
k5 = H <= 5000
mid = (H >= 5000) & (H <= 15000)
LAND5 = "landing change 5 km"


def chg(p, q):
    d = q - p; e = d[:, :2, kk[1:]] - d[:, :2, kk[:-1]]
    s = lambda z: np.hypot(*(z[:, :2, kk[1:]] - z[:, :2, kk[:-1]]).transpose(1, 0, 2))
    return {"wind change, each height": d[:, :2].reshape(len(d), -1), "T change, each height": d[:, 2],
            "change of 1 km wind steps": e.reshape(len(d), -1), "largest wind change 5-15 km": np.hypot(d[:, 0], d[:, 1])[:, mid].max(1)[:, None],
            "largest wind change 0-5 km": np.hypot(d[:, 0], d[:, 1])[:, k5].max(1)[:, None],
            "change of 1 km shear, each height": s(q) - s(p), "largest change of a 1 km step": np.hypot(e[:, 0], e[:, 1]).max(1)[:, None],
            LAND5: (d[:, :2, k5] / w8[k5] * dz[k5]).sum(2), "landing change 18 km": (d[:, :2] / w8 * dz).sum(2)}


def crps(e, o):
    r = np.sort(e, 0); n = len(e)
    return abs(e - o).mean(0) - (r * (2 * np.arange(1, n + 1) - n - 1)[:, None]).sum(0) / n ** 2


def boot(A, B, st):
    us = np.unique(st); p = np.array([A[st == s].sum() for s in us]); q = np.array([B[st == s].sum() for s in us])
    g = np.random.default_rng(1).multinomial(len(us), np.ones(len(us)) / len(us), 1000)
    r = np.percentile((g @ p) / (g @ q) * 100 - 100, [2.5, 97.5])
    return float(A.sum() / B.sum() * 100 - 100), float(r[0]), float(r[1])


def pair(d, a, l):
    """d: igra_heights npz dict; a: first hour (int hours). -> (2, 3, 44) balloon u, v, T (K) or None."""
    ih = [int(np.argmin(abs(d["heights"] - h))) for h in H]
    tm = d["time"].astype("M8[h]").astype(int)
    pos = {q: i for i, q in enumerate(tm)}
    if a not in pos or a + l not in pos or (np.datetime64(a + l, "h").astype("M8[Y]").astype(int) + 1970) > 2023:
        return None
    x = np.stack([np.stack([d[v][pos[q]][ih] for v in V]) for q in (a, a + l)])
    if not (x > -9000).all():
        return None
    x = x / 10.0
    if x[:, 2].mean() < 100:
        x[:, 2] += 273.15
    return x


def bench_cases(l, N):
    c = RB.load()[0]; c = c[c.year.isin([2022, 2023])].reset_index(drop=True); t = pd.to_datetime(c.time_utc); J = []
    for s, g in c.groupby("station"):
        d = dict(np.load(f"data/igra_heights/{s}.npz"))
        for i in g.index:
            x = pair(d, int(np.datetime64(t[i], "h").astype(int)), l)
            if x is not None:
                J.append((s, float(c.lat[i]), float(c.lon[i]), float(np.ravel(d["elev"])[0]), t[i], x))
    return [J[q] for q in np.random.default_rng(5).permutation(len(J))[:N]]


def all_station_cases(l, N, per=20):
    """every unlocked station (as m4_short_lags.py): first balloon 2022-23, second l h later and <= 2023."""
    rng = np.random.default_rng(1198 + l); J = []
    for f in sorted(glob.glob("data/igra_heights/*.npz")):
        d = dict(np.load(f))
        if len(d.get("time", [])) < 200:
            continue
        la, lo = float(np.ravel(d["lat"])[0]), float(np.ravel(d["lon"])[0])
        if locked_mask(np.array([la]), np.array([lo])).any():
            continue
        tm = d["time"].astype("M8[h]").astype(int); y = tm.astype("M8[h]").astype("M8[Y]").astype(int) + 1970
        tu = np.unique(tm[(y >= 2022) & (y <= 2023)]); hit = tu[np.isin(tu + l, tm)]
        for a in rng.permutation(np.array(hit, int))[:per]:
            x = pair(d, int(a), l)
            if x is not None:
                J.append((os.path.basename(f)[:-4], la, lo, float(np.ravel(d["elev"])[0]), pd.Timestamp(np.datetime64(int(a), "h")), x))
    return [J[q] for q in rng.permutation(len(J))[:N]]


def window(la, lo, el, t, launch_h, on, n=100):
    CO.WINDOW_MEMORY = MEM if on else None
    try:
        c = CO.Corridor(np.full(44, la), np.full(44, lo), el + H, np.zeros(44), str(t)[:16], tz="UTC", n=n, seed=0,
                        launch_s=3600.0 * np.asarray(launch_h, float))
        o = c.sample_window()
    finally:
        CO.WINDOW_MEMORY = None
    z = np.stack([o["u"], o["v"], o["temp"]], -2).astype(float)        # (L, n, 3, 44)
    ok = np.isfinite(o["p"]).all() and np.isfinite(o["rho"]).all()
    return z, getattr(c, "window_memory", None), ok


def judge(cases, launch_h, pairs, A):
    """pairs: list of (i, j) launch indices scored as changes; truth from the case's balloon pair. -> results per pair."""
    S, st, gaps, bad, t0 = {}, [], [], [], time.time()
    for s, la, lo, el, t, x in cases:
        try:
            zf, _, _ = window(la, lo, el, t, launch_h, False)
            zo, rec, ok = window(la, lo, el, t, launch_h, True)
        except Exception as e_:
            print("skip", s, type(e_).__name__, str(e_)[:100]); continue
        if zf[:, :, 2].mean() < 150 or not (np.isfinite(zf).all() and np.isfinite(zo).all()):
            print("skip: not finite", s); continue
        A["first_hour_same"] = A.get("first_hour_same", True) and bool(np.array_equal(zf[0], zo[0]))
        A["p_rho_finite"] = A.get("p_rho_finite", True) and bool(ok)
        gaps += [r["set_gap"] for r in rec or []]
        if not rec:
            bad.append(s)
        st.append(s); T = chg(x[:1], x[1:])
        for i, j in pairs:
            for arm, z in (("tool", zf), ("on", zo)):
                G = chg(z[i], z[j])
                for k in G:
                    S.setdefault((i, j, k, arm), []).append(crps(G[k], T[k][0]).mean())
    A["set_gap_max"] = max([A.get("set_gap_max", 0.0)] + gaps)
    A["no_record"] = A.get("no_record", 0) + len(bad)
    st = np.array(st); out = {}
    for i, j in pairs:
        q = {}
        for k in dict.fromkeys(k for (a, b, k, _) in S if (a, b) == (i, j)):
            q[k] = boot(np.array(S[i, j, k, "on"]), np.array(S[i, j, k, "tool"]), st)
        out[f"{launch_h[i]}-{launch_h[j]} h"] = dict(cases=len(st), stations=len(set(st)), q=q, mean=float(np.mean([v[0] for v in q.values()])))
    print(f"  {len(st)} cases, {len(set(st))} stations, {time.time() - t0:.0f} s", flush=True)
    return out


def show(name, r):
    print(f"{name}: {r['cases']} cases, {r['stations']} stations. CRPS of the change, option against the tool")
    for k, (m, lo, hi) in r["q"].items():
        print(f"  {k:34s} {m:+6.1f} [{lo:+.1f},{hi:+.1f}]")
    print(f"  mean {r['mean']:+.1f}", flush=True)


def ok_b(r, land_allow=None):
    worse = [k for k, (m, lo, hi) in r["q"].items() if lo > 0 and not (land_allow is not None and k == LAND5 and m <= land_allow)]
    return r["mean"] <= -5.0 and not worse, worse


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--cases", type=int, default=400); ap.add_argument("--cases-d", type=int, default=200)
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    if a.smoke:
        a.cases, a.cases_d = 12, 8
    t0 = time.time(); A = {}; R = {}; why = []
    for l in (12, 24):
        r = judge(bench_cases(l, a.cases), [0, l], [(0, 1)], A)[f"0-{l} h"]; R[f"b{l}"] = r; show(f"(b) {l} h, bench stations", r)
        g, worse = ok_b(r)
        if not g:
            why.append(f"(b) {l} h mean {r['mean']:+.1f}" + (f", worse: {', '.join(worse)}" if worse else ""))
    cmiss = []
    for l in (3, 6, 9):
        r = judge(all_station_cases(l, a.cases), [0, l], [(0, 1)], A)[f"0-{l} h"]; R[f"c{l}"] = r; show(f"(c) {l} h, all unlocked stations", r)
        g, worse = ok_b(r, land_allow=1.5)
        if not g:
            cmiss.append(f"(c) {l} h mean {r['mean']:+.1f}" + (f", worse: {', '.join(worse)}" if worse else ""))
    rd = judge(bench_cases(24, a.cases_d), [0, 12, 24], [(0, 2), (0, 1), (1, 2)], A); R["d"] = rd
    for k, r in rd.items():
        show(f"(d) window 0 12 24 h, {k}", r)
    g, worse = ok_b(rd["0-24 h"])
    if not g:
        why.append(f"(d) 0-24 h mean {rd['0-24 h']['mean']:+.1f}" + (f", worse: {', '.join(worse)}" if worse else ""))
    # (e): does GLOBAL_REORDER reach the corridor? compare on-output with it off and on, 10 cases
    same = True; was = api.GLOBAL_REORDER
    for s, la, lo, el, t, x in bench_cases(12, 10):
        z0, _, _ = window(la, lo, el, t, [0, 12], True)
        api.GLOBAL_REORDER = True
        try:
            z1, _, _ = window(la, lo, el, t, [0, 12], True)
        finally:
            api.GLOBAL_REORDER = was
        same &= bool(np.array_equal(z0, z1, equal_nan=True))
    if same:
        R["e"] = "Corridor output unchanged by GLOBAL_REORDER (Corridor._build calls the runtime directly): (b) stands for (e)"
    else:
        api.GLOBAL_REORDER = True
        try:
            for l in (12, 24):
                r = judge(bench_cases(l, a.cases), [0, l], [(0, 1)], A)[f"0-{l} h"]; R[f"e{l}"] = r; show(f"(e) {l} h, GLOBAL_REORDER on", r)
                g, worse = ok_b(r)
                if not g:
                    why.append(f"(e) {l} h mean {r['mean']:+.1f}" + (f", worse: {', '.join(worse)}" if worse else ""))
        finally:
            api.GLOBAL_REORDER = was
    print("(e)", R["e"] if same else "rerun with GLOBAL_REORDER on")
    a_ok = A.get("first_hour_same", False) and A.get("p_rho_finite", False) and A.get("set_gap_max", 1.0) == 0.0 and A.get("no_record", 1) == 0
    print(f"(a) first hour the tool's own {A.get('first_hour_same')}, p rho finite {A.get('p_rho_finite')}, largest gap between the value sets {A.get('set_gap_max')}, runs without a record {A.get('no_record')}")
    if not a_ok:
        why.insert(0, "(a)")
    if why:
        verdict = "FAIL: " + "; ".join(why + cmiss)
    elif cmiss:
        verdict = "PASS from 12 h only (offered from 12 h): " + "; ".join(cmiss)
    else:
        verdict = "PASS (a b c d e)"
    print(f"s1.198 verdict: {verdict}  ({time.time() - t0:.0f} s)")
    tmp = a.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(dict(verdict=verdict, a=A, results=R, smoke=a.smoke, cases=a.cases, cases_d=a.cases_d), f, indent=1, default=str)
    os.replace(tmp, a.out)


if __name__ == "__main__":
    main()
