"""CM1e (2026-12-09): in-sample check of the CM1c weight. The CM1c weight is fit on B5 2021, inside S2's training years. Here the same
objective (fair mixture CRPS over 0-18 km, each var normalised by its w = 1 score, joint w) is swept on DEV 2022-23 to find the DEV-best
weight. DIAGNOSTIC ONLY: the DEV-best weight is never used to build or ship anything (fit stays <= 2021).
Rule (set before running, MASTER_PLAN 0ie): PASS (in-sample bias of the fit is small) if, for both S2 seeds, the DEV-best joint w is within
0.10 of the 2021-fit w AND the DEV objective at the 2021-fit w is within 0.2 % of the DEV-best objective. Read-only, CPU."""
import os, sys
import numpy as np
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global"), os.path.join(ROOT, "data", "kit", "rebuild")]
import rebuild_bench as RB
import cm1_climmix as C1
import cm1c_profile as P
V = P.V


def curve(t):
    """t {v: terms} -> joint normalised objective per grid weight (sum over vars, 3.0 at w = 1)."""
    return sum(np.array([np.nanmean(C1.mix(t[v], w)) for w in C1.WG]) / np.nanmean(C1.mix(t[v], 1.0)) for v in V)


def selfcheck():
    r = np.random.default_rng(5); y = r.normal(size=(40, 4)); X = y[:, None] + r.normal(0, 2, (40, 30, 4)); C = y[:, None] + r.normal(0, .5, (40, 30, 4))
    t = {v: C1.terms(X, C, y) for v in V}; c = curve(t)
    assert abs(c[-1] - 3.0) < 1e-9 and C1.WG[int(np.argmin(c))] < 0.5   # sharper clim arm -> weight leans to clim
    print("selfcheck ok")


def main():
    selfcheck()
    c, y, _, cl = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy(); assert not c.year[dev].isin([2024, 2025, 2026]).any()
    ok = True
    for model in ("s2_gx19b_i17c", "s2_gx19b_i17c_s100"):
        X, tB, _ = P.arm(model, c, cl)
        wf = P.fit_w(tB, True)["u"]
        tD = {v: C1.terms(X[v][dev], cl[v][dev].astype(float), y[v][dev].astype(float)) for v in V}
        cD, cF = curve(tD), curve(tB)
        i = int(np.nanargmin(cD)); wd = C1.WG[i]; gap = cD[C1.WG == wf][0] / cD[i] - 1
        print(f"{model}: 2021-fit w {wf:.2f}; DEV-best w {wd:.2f}; DEV objective at fit w vs best {gap:+.3%}")
        print("  w       " + " ".join(f"{w:5.2f}" for w in C1.WG[8:]))
        print("  DEV obj " + " ".join(f"{x:5.3f}" for x in cD[8:]))
        print("  2021obj " + " ".join(f"{x:5.3f}" for x in cF[8:]))
        ok &= abs(wd - wf) <= 0.10 + 1e-9 and gap <= 0.002
    print(f"RULE {'PASS' if ok else 'FAIL'}")


if __name__ == "__main__":
    main()
