"""V3 s1.208 judge: ground inversions (tempest.output.inversion_stretch, step `inv` of v3_post_stack_snap, after `pair`) vs the
recipe with s1.207 `pair` on, DEV 2022-23, once, seeds a b c, 1000 station resamplings, c and g0 fitted on all 2019-21
(data/kit/v3/s1208/stretch_coef.json, scripts/global/v3_s1208_fit_stretch.py). Rule set before the run (V3_SPRINT_PLAN s1.208),
on cases poleward of 23.5 deg:
  R1 summed |log ratio| to balloons of the shares of 10-300 m rise > 2 and > 4 K at least halved
  R2 CRPS of the rise better by >= .5 %, range below 0
  R3 CRPS of T at 10, 50, 100, 200 m none worse by > .1 % with range above 0
  R4 Brier of 'rise > 2 K' and of '10 m wind < 2 m/s with rise > 2 K' both better
  R5 output stays physical: every T finite and inside 150-340 K, only levels below 300 m moved, u and v unchanged
     (the recipe files hold u, v, T only: 2 m T and humidity follow the moved 10 m T where the tool derives them)
  off = output unchanged and tropics untouched: tests/test_v3_s1208_inversion.py
  python scripts/global/v3_s1208_inv_judge.py OUT_PREFIX [--smoke] [--coef PATH]     (writes OUT_PREFIX.json, never overwrites)
"""
import os, sys, json, time
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np, pandas as pd
from v3_s1206_lim_judge import R, SRC


def crps(x, y):
    x = np.sort(x, 1); n = x.shape[1]
    return np.abs(x - y[:, None]).mean(1) - (x * (2 * np.arange(1, n + 1) - n - 1)).sum(1) / n ** 2


def judge(r, H, c, y, Bk, cf, smoke, log):
    from tempest.output import turb_pair as TP, inversion_stretch as IS
    z = np.load(R + SRC.format(r=r) + ".npz"); assert list(z["case"]) == c.case.astype(str).tolist()
    s = c.year.isin([2022, 2023]).to_numpy()
    X = np.stack([z[v][s] for v in "uvT"], 2).astype(float); Y = np.stack([y[v][s] for v in "uvT"], 1).astype(float); cc = c[s].reset_index(drop=True)
    ok = np.isfinite(X).all((1, 2, 3)) & np.isfinite(Y).all((1, 2)); X, Y, cc = X[ok], Y[ok], cc[ok].reset_index(drop=True)
    if smoke:
        k = np.random.default_rng(0).choice(len(X), min(400, len(X)), replace=False); k.sort(); X, Y, cc = X[k], Y[k], cc.iloc[k].reset_index(drop=True)
    lat = cc.lat.to_numpy(); t0 = time.time(); P = TP.apply(X, lat, H, Bk, lim=2021)
    Z = P.copy(); Z[:, :, 2] = IS.apply(P[:, :, 2], lat, H, *cf); i3 = int(np.argmin(abs(H - 300)))
    m = abs(lat) >= 23.5; st = cc.station.to_numpy()[m]; sc = pd.factorize(st)[0]; n = sc.max() + 1; rng = np.random.default_rng(0)
    W_ = np.stack([np.bincount(rng.integers(0, n, n), minlength=n) for _ in range(1000)])[:, sc]
    log(f"seed {r}: cases {len(X)}, poleward {m.sum()} at {n} stations; pair + inv {time.time() - t0:.0f} s")

    def line(name, a, b):
        q = 100 * (b.sum() / a.sum() - 1); lo_, hi_ = np.quantile(100 * (W_ @ b / (W_ @ a) - 1), [.025, .975])
        log(f"  {name:28s} {q:+.2f} % [{lo_:+.2f}, {hi_:+.2f}]"); return [round(q, 3), round(lo_, 3), round(hi_, 3)]
    Tm, T2, Ty = P[m][:, :, 2], Z[m][:, :, 2], Y[m][:, 2]; gm, g2, gy = Tm[..., i3] - Tm[..., 0], T2[..., i3] - T2[..., 0], Ty[:, i3] - Ty[:, 0]
    e0 = e1 = 0.; sh = {}
    for t in (2, 4):
        o, a, b = (gy > t).mean(), (gm > t).mean(), (g2 > t).mean(); e0 += abs(np.log(a / o)); e1 += abs(np.log(b / o)); sh[t] = [round(o, 3), round(a, 3), round(b, 3)]
        log(f"  rise > {t} K: balloons {o:.3f} before {a:.3f} after {b:.3f}")
    r1 = bool(e1 <= e0 / 2); log(f"  R1 shares |log ratio| {e0:.2f} -> {e1:.2f}: {'PASS' if r1 else 'FAIL'}")
    G = line("CRPS of the rise", crps(gm, gy), crps(g2, gy)); r2 = bool(G[0] <= -.5 and G[2] < 0); log(f"  R2: {'PASS' if r2 else 'FAIL'}")
    TL = {f"{H[k]:.0f} m": line(f"CRPS T {H[k]:.0f} m", crps(Tm[..., k], Ty[:, k]), crps(T2[..., k], Ty[:, k])) for k in range(i3)}
    r3 = not any(TL[k][0] > .1 and TL[k][1] > 0 for k in ("10 m", "50 m", "100 m", "200 m")); log(f"  R3 (10, 50, 100, 200 m): {'PASS' if r3 else 'FAIL'}")
    ws = np.hypot(P[m][:, :, 0, 0], P[m][:, :, 1, 0]); wo = np.hypot(Y[m][:, 0, 0], Y[m][:, 1, 0]); bs = lambda p, o: (p.mean(1) - o) ** 2; oo = (wo < 2) & (gy > 2)
    B1 = line("Brier rise > 2 K", bs(gm > 2, gy > 2), bs(g2 > 2, gy > 2)); B2 = line("Brier calm and rise > 2 K", bs((ws < 2) & (gm > 2), oo), bs((ws < 2) & (g2 > 2), oo))
    r4 = bool(B1[0] < 0 and B2[0] < 0); log(f"  R4: {'PASS' if r4 else 'FAIL'}")
    r5 = bool(np.isfinite(Z).all() and Z[:, :, 2].min() > 150 and Z[:, :, 2].max() < 340 and np.array_equal(Z[:, :, :2], P[:, :, :2])
              and np.array_equal(Z[:, :, 2, i3:], P[:, :, 2, i3:]) and np.array_equal(Z[~m], P[~m]))
    log(f"  R5 physical, only below 300 m, u v and tropics unchanged: {'PASS' if r5 else 'FAIL'}; T change mean {abs(Z - P).mean():.3f} K, largest {abs(Z - P).max():.2f} K")
    res = dict(cases=len(X), poleward=int(m.sum()), shares=sh, r1=[round(e0, 3), round(e1, 3)], crps_rise=G, crps_T=TL, brier=[B1, B2],
               R1=r1, R2=r2, R3=r3, R4=r4, R5=r5)
    res["ok"] = all(res[k] for k in ("R1", "R2", "R3", "R4", "R5"))
    return res


def main(pref, smoke=False, coef=None):
    import earthgram_global as EG
    from tempest.output import member_snap as MS, inversion_stretch as IS
    js = pref + ".json"; assert not os.path.exists(js), f"{js} exists (never overwrite)"
    cf = IS.load(coef or IS.COEF); H = np.asarray(EG.heights(), float)
    c = pd.read_csv(R + "dev_cases.csv"); t = np.load(R + "dev_truth.npz"); assert list(t["case"]) == c.case.astype(str).tolist()
    y = {v: t[v] for v in "uvT"}; Bk = MS.load_bank(); lines = []

    def log(m_):
        print(m_, flush=True); lines.append(m_)
    log(f"c {cf[0]} g0 {cf[1]} from {coef or IS.COEF}")
    res = {r: judge(r, H, c, y, Bk, cf, smoke, log) for r in "abc"}
    v = dict(id="s1.208", verdict="PASS" if all(x["ok"] for x in res.values()) else "FAIL", smoke=smoke, c=cf[0], g0=cf[1],
             seeds={r: {k: x[k] for k in ("R1", "R2", "R3", "R4", "R5", "r1", "crps_rise")} for r, x in res.items()})
    print("s1.208 verdict:", json.dumps(v), flush=True)
    with open(js + ".tmp", "w", encoding="utf8") as f:
        json.dump(dict(**v, detail=res, log=lines), f, indent=1)
    os.replace(js + ".tmp", js)


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]; co = None
    if "--coef" in sys.argv:
        co = sys.argv[sys.argv.index("--coef") + 1]; a.remove(co)
    if len(a) != 1:
        raise SystemExit(__doc__)
    main(a[0], "--smoke" in sys.argv, co)
