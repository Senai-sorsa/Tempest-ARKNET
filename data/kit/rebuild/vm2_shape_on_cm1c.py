"""VM2 (2026-12-09): does VM1 arm B (model ensemble mean + station-clim anomalies, below 1 km) still gain on top of the CM1c joint
stack, and for which vars? Arms, all DEV 2022-23, baseline = cm1c_joint (S2 + RV1 V3 + CM1c joint w fit on B5 2021):
  Bv   = B on v only, then CM1c joint;   Buv = B on u and v;   Buvt = B on u, v and T.
Per var, B is first checked on B5 2021 (no CM1c) and only applied where it gains there (fit-side pick, no DEV choice).
Rule (set before, MASTER_PLAN 0io): PASS if the picked arm improves DEV crps v 0-1 km (or u 0-1 km) by >= 0.3 pt vs cm1c_joint with
station-block CI < 0, no reported cell is > 0.3 pt worse with CI > 0, and miss5-95 u/v/T moves <= 0.02. Read-only, CPU."""
import os, sys
import numpy as np, pandas as pd
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global"), os.path.join(ROOT, "data", "kit", "rebuild")]
import earthgram_global as EG
import rebuild_bench as RB
import rebuild_exp as RE
import cm1c_profile as CP
from vm1_meanshape import swap, resample
from vs1_station_route import crps_low, K, MODEL


def selfcheck():
    r = np.random.default_rng(1); L = len(CP.HEIGHTS)
    X = {v: r.normal(size=(2, 12, L)) for v in CP.V}; C = {v: r.normal(size=(2, 12, L)) for v in CP.V}
    a = apply_b(X, C, ())
    assert all(np.array_equal(a[v], X[v]) for v in CP.V)
    b = apply_b(X, C, ("v",)); assert np.array_equal(b["u"], X["u"]) and not np.array_equal(b["v"], X["v"])
    f = swap_w(X["u"], C["u"], FULL); assert np.allclose(f.mean(1), X["u"].mean(1))
    assert np.allclose(swap_w(X["u"], C["u"], np.zeros(L)), X["u"]) and TAPER[0] == 1 and TAPER[-1] == 0
    print("selfcheck ok")


def apply_b(X, C, vs):
    return {v: (swap(X[v], C[v], "B") if v in vs else X[v]) for v in CP.V}


H = np.asarray(CP.HEIGHTS, float)
TAPER = np.clip((2000 - H) / 1500, 0, 1)        # 0ip variant 2: 1 below 500 m, linear to 0 at 2 km
FULL = np.ones(len(H))


def swap_w(X, C, wz):
    """model mean + wz(h)-weighted blend of clim anomalies (all heights, same launch per member) and model anomalies."""
    Cm = resample(C, X.shape[1])
    mx, mc = np.nanmean(X, 1, keepdims=True), np.nanmean(Cm, 1, keepdims=True)
    new = mx + wz * (Cm - mc) + (1 - wz) * (X - mx)
    return np.where(np.isfinite(new), new, X)


def apply_w(X, C, wz):
    return {v: swap_w(X[v], C[v], wz) for v in CP.V}


def main():
    selfcheck()
    c, y, _, cl = RB.load()
    dev = c.year.isin([2022, 2023]).to_numpy(); assert not c.year[dev].isin([2024, 2025, 2026]).any()
    st = c.station.to_numpy()
    X, tB, nfit = CP.arm(MODEL, c, cl)
    w = CP.fit_w(tB, True); print(f"VM2 {MODEL}: cm1c_joint w {w['u']:.2f} (fit B5 2021, {nfit} cases)")
    # fit-side pick: B per var on B5 2021 on raw S2 members (V3 only shifts the mean, which B replaces anyway)
    cb = pd.read_csv(K + "b5_cases.csv"); fr = (cb.year == 2021).to_numpy(); assert (cb.year[fr] <= 2021).all()
    zb, tb, zc = (np.load(K + f) for f in (f"b5_{MODEL}.npz", "b5_truth.npz", "b5_clim.npz"))
    pick = []
    for v in CP.V:
        Xb, yb, Cb = zb[v][fr].astype(float), tb[v][fr].astype(float), zc[v][fr].astype(float)
        g = 100 * (np.nanmean(crps_low(swap(Xb, Cb, "B"), yb)) / np.nanmean(crps_low(Xb, yb)) - 1)
        print(f"  B5 2021 B on {v} 0-1 km (raw S2, no V3): {g:+.2f} %"); pick += [v] if g <= -0.3 else []
    print(f"  fit-side pick: {pick}")
    cands = {"model": CP.build(X, cl, w)}       # baseline = cm1c_joint (judge treats key 'model' as the baseline)
    VAR = os.environ.get("VM2_VAR", "splice")    # 0ip: "coherent" = whole-profile (Ball) and tapered (Btap) arms, u/v/T
    arms = (("Bv", ("v",)), ("Buv", ("u", "v")), ("Buvt", ("u", "v", "T"))) if VAR == "splice" else (("Ball", FULL), ("Btap", TAPER))
    for name, a in arms:
        cands[name] = CP.build(apply_b(X, cl, a) if VAR == "splice" else apply_w(X, cl, a), cl, w)
    RE.report("VM2 arm B on top of cm1c_joint (baseline), DEV 2022-23", cands, y, dev, st)
    sc = {k: RE.scores(e, y, dev) for k, e in cands.items()}
    cov = {k: RE.coverage(e, y, dev) for k, e in cands.items()}
    rng = np.random.default_rng(3); best = {"v": "Bv", "uv": "Buv", "uvT": "Buvt"}.get("".join(pick), None) if VAR == "splice" else "Btap"
    for k in [a[0] for a in arms]:
        win, bad = [], []
        for met in sc["model"]:
            base = np.nanmean(sc["model"][met]); m, lo, hi = EG.boot(sc[k][met] - sc["model"][met], st[dev], rng)
            if met in ("crps v 0-1 km", "crps u 0-1 km") and m / base <= -0.003 and hi < 0:
                win.append(f"{met} {m / base:+.2%}")
            if m / base > 0.003 and lo > 0:
                bad.append(f"{met} {m / base:+.2%}")
        dc = max(abs(cov[k][f"miss5-95 {v}"] - cov["model"][f"miss5-95 {v}"]) for v in CP.V)
        ok = bool(win) and not bad and dc <= 0.02
        print(f"{k}{' (fit-side pick)' if k == best else ''}: wins {win or 'none'}; worse {bad or 'none'}; max |d miss5-95| {dc:.3f}  {'PASS' if ok else 'FAIL'}")
    print(f"RULE judged on the fit-side pick: {best}")


if __name__ == "__main__":
    main()
