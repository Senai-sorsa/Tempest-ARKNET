"""VS1b (2026-12-09, 0ii): per-station soft CM1c weight. CM1c's joint w (one weight for every station, fit on B5 2021) is replaced by a
per-station w_s fit on the same B5 2021 cases of that station (same objective, cm1c_profile.fit_w joint) and shrunk to the joint w:
w_s* = (n_s w_s + N0 w) / (n_s + N0), N0 = 12, rounded to the 0.05 grid; stations with no 2021 cases keep w. Applied to the S2 + RV1 V3 model.
Rule (set before, MASTER_PLAN 0ii): PASS if v 0-1 km fair CRPS is >= 0.3 pt better than cm1c_joint with station-block CI < 0, and no
reported cell is > 0.3 pt worse than cm1c_joint with CI > 0. Read-only, CPU."""
import os, sys
import numpy as np, pandas as pd
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global"), os.path.join(ROOT, "data", "kit", "rebuild")]
import earthgram_global as EG
import rebuild_bench as RB
import rebuild_exp as RE
import cm1_climmix as C1
import cm1c_profile as P
V = P.V; K = P.K; N0 = float(os.environ.get("VS1_N0", 12))


def shrink_w(ws, ns, w, n0=N0):
    return round(float(np.round(((ns * ws + n0 * w) / (ns + n0)) / 0.05) * 0.05), 2)


def selfcheck():
    assert shrink_w(0.5, 0, 0.85) == 0.85 and shrink_w(0.5, 12, 0.9) == 0.7 and abs(shrink_w(0.5, 1e6, 0.85) - 0.5) < 1e-9
    print("selfcheck ok")


def main():
    selfcheck()
    c, y, _, cl = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy(); assert not c.year[dev].isin([2024, 2025, 2026]).any()
    st = c.station.to_numpy()
    X, tB, nfit = P.arm(P.MODEL, c, cl)
    cb = pd.read_csv(K + "b5_cases.csv"); stb = cb.station.to_numpy()[(cb.year == 2021).to_numpy()]
    w = P.fit_w(tB, True)["u"]
    mixed = P.build(X, cl, {v: w for v in V}); out = {v: mixed[v].copy() for v in V}
    ws_all = []
    for s in np.unique(st):
        k = stb == s; ns = int(k.sum())
        ws = P.fit_w({v: tuple(t[k] for t in tB[v]) for v in V}, True)["u"] if ns else w
        wf = shrink_w(ws, ns, w); ws_all.append((s, ns, ws, wf))
        if wf != w:
            i = st == s; b = P.build({v: X[v][i] for v in V}, {v: cl[v][i] for v in V}, {v: wf for v in V})
            for v in V:
                out[v][i] = b[v]
    moved = [(s, ns, ws, wf) for s, ns, ws, wf in ws_all if wf != w]
    print(f"VS1b {P.MODEL}: joint w {w:.2f}, N0 {N0:g}; stations moved {len(moved)}/{len(ws_all)}: " + " ".join(f"{s}:{wf:.2f}(raw {ws:.2f},n{ns})" for s, ns, ws, wf in moved))
    cands = {"model": mixed, "vs1b": out}   # 'model' = cm1c_joint reference so rebuild_exp reports % vs it
    RE.report("VS1b per-station CM1c weight vs cm1c_joint (S2 + V3), DEV 2022-23", cands, y, dev, st)
    rng = np.random.default_rng(3); sc = {k: RE.scores(e, y, dev) for k, e in cands.items()}; bad = []
    for met in sc["model"]:
        base = np.nanmean(sc["model"][met]); m, lo, hi = EG.boot(sc["vs1b"][met] - sc["model"][met], st[dev], rng)
        if met == "crps v 0-1 km":
            vm, vhi = m / base, hi
        if m / base > 0.003 and lo > 0:
            bad.append(f"{met} {m / base:+.1%}")
    ok = vm <= -0.003 and vhi < 0 and not bad
    print(f"v 0-1 km {vm:+.2%} (CI hi {vhi / 1:+.4f}); cells > 0.3 pt worse CI > 0: {bad or 'none'}  RULE {'PASS' if ok else 'FAIL'}")


if __name__ == "__main__":
    main()
