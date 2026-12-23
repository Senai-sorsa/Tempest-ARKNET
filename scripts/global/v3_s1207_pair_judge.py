"""V3 s1.207 judge: turbulence-true columns (tempest.output.turb_pair, step `pair` of v3_post_stack_snap, after `cap`) vs the V3
recipe, DEV 2022-23, form B (Ri limits to .25, floor at the balloons' 75 % level, near-ground pairing weights x11_weights.json).
Rule set before any judge run (V3_SPRINT_PLAN s1.207), for each of seeds a, b, c (the recipe members of that seed):
  R1 shares of 500 m layers with Ri < .25 and < 1 in 1-2, 2-4, 4-8, 8-12, 12-18 km: summed |log ratio| to the balloons at least
     halved, no single cell worse (x2)
  R2 s1.206's steep-layer sum (9.0 / 9.5 K/km, 2-18 km) at least halved
  R3 no s1.206 score line (T bands, 1 km T steps, ln p, density, T energy, u-v-T energy) worse by > .1 % with its range above 0
  R4 mean |link error| of the u-T and v-T links at one height (three belts, 0-1 km and the five bands) not up by > .02 (x3)
  R5 near-ground links (five pairs, three belts, x10): mean |link error| at least halved, no single one up by > .05
  off = output unchanged and the own seeded stream: tests/test_v3_s1207_turb_pair.py
Report line (look only, RATIOS and W/T/L only, copy of x4_gram_turbulence.py): fair Brier of 'Ri < x' per layer, recipe + pair
against Earth-GRAM 2016, 2026 and station climatology.
  python scripts/global/v3_s1207_pair_judge.py OUT_PREFIX [--smoke]     (writes OUT_PREFIX.json, never overwrites)
"""
import os, sys, json, time
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np, pandas as pd
from v3_s1206_lim_judge import crps, es, measures, steep, R, SRC

BANDS = ((1000, 2000), (2000, 4000), (4000, 8000), (8000, 12000), (12000, 18000)); BL = ((0, 23.5), (23.5, 50), (50, 91))


def ri_shares(Q, H):
    from tempest.output.turb_pair import rich
    RQ = rich(Q, H)[0]; lo = H[:-1]
    return {(p, r, t): 1e3 * np.nanmean(np.where(np.isfinite(RQ[..., (lo >= p) & (lo < r)]), RQ[..., (lo >= p) & (lo < r)] < t, np.nan))
            for p, r in BANDS for t in (.25, 1.)}


def log_rule(o, w, b, log, name):
    s0 = s1 = 0.; worse = []; cells = {}
    for key in o:
        A, D = abs(np.log(o[key] / b[key])), abs(np.log(w[key] / b[key])); s0 += A; s1 += D; worse += [list(key)] * int(D > A + 1e-12)
        cells[f"{key[0]}-{key[1]} m {key[2]}"] = [round(o[key], 1), round(w[key], 1), round(b[key], 1)]
        log(f"  {name} {key[0]}-{key[1]} m {key[2]}: before {o[key]:.1f} after {w[key]:.1f} balloons {b[key]:.1f} per 1000")
    return s0, s1, worse, cells


def links(X0, Z, Y, H, al):
    """x3 rule 3: mean |member link - balloon link| of u-T and v-T, before and after."""
    mu, sd = X0.mean(1), X0.std(1).clip(1e-6); e0, e1 = [], []
    for v in (0, 1):
        yb = np.clip(((Y[:, v] - mu[:, v]) / sd[:, v]) * ((Y[:, 2] - mu[:, 2]) / sd[:, 2]), -6, 6)
        lk = [(((Q[:, :, v] - mu[:, None, v]) / sd[:, None, v]) * ((Q[:, :, 2] - mu[:, None, 2]) / sd[:, None, 2])).mean(1) for Q in (X0, Z)]
        for l, h in BL:
            m = (al >= l) & (al < h)
            for p, r in ((0, 1000), *BANDS):
                k = (H >= p) & (H < r); q = [np.nanmean(a[m][:, k]) for a in (*lk, yb)]; e0.append(abs(q[0] - q[2])); e1.append(abs(q[1] - q[2]))
    return float(np.mean(e0)), float(np.mean(e1))


def ground(X0, Z, Y, H, al):
    """x10 near-ground links: errors per (pair, belt) before and after."""
    from tempest.output.turb_pair import ground_feats, ranks, belt
    gw, gt = ground_feats(X0, H); yw, yt = ground_feats(Y, H); zw, zt = ground_feats(Z, H)
    L0 = (ranks(gw, gw) * ranks(gt, gt)).mean(1); L1 = (ranks(zw, gw) * ranks(zt, gt)).mean(1); TG = (ranks(yw[:, None], gw) * ranks(yt[:, None], gt))[:, 0]
    bel = belt(al); e0, e1 = [], []
    for p in range(5):
        for b in range(3):
            m = bel == b; q = [np.nanmean(a[m, p]) for a in (L0, L1, TG)]; e0.append(abs(q[0] - q[2])); e1.append(abs(q[1] - q[2]))
    return np.array(e0), np.array(e1)


def gram_report(Z, cc, H, Y, log):
    """Copy of x4_gram_turbulence.py scores (layers 1-18 km), recipe + pair against rivals: ratios and W/T/L only."""
    lo = H[:-1]; dz = np.diff(H); K = lo >= 1000; km = lo[K] / 1000; st = cc.station.to_numpy(); us = np.unique(st); bt = np.random.default_rng(0).integers(0, len(us), (1000, len(us)))

    def Ri(u, v, T):
        S2 = (np.diff(u, axis=-1) ** 2 + np.diff(v, axis=-1) ** 2) / dz ** 2
        return (9.80665 / (.5 * (T[..., 1:] + T[..., :-1])) * (np.diff(T, axis=-1) / dz + .0098) / np.maximum(S2, 1e-10))[..., K]
    RY = Ri(Y[:, 0], Y[:, 1], Y[:, 2]); Rr = {"pair": Ri(Z[:, :, 0], Z[:, :, 1], Z[:, :, 2])}
    for a, f in {"GRAM 2016": "dev_gram", "GRAM 2026": "dev_gram26m", "climatology": "dev_clim"}.items():
        if not os.path.exists(R + f + ".npz"):
            log(f"  report: {f} missing, skipped"); continue
        z = np.load(R + f + ".npz"); i = {k: n for n, k in enumerate(z["case"].astype(str))}; ix = np.array([i.get(str(k), -1) for k in cc.case])
        Rr[a] = Ri(*(np.where((ix >= 0)[:, None, None], z[v][np.maximum(ix, 0)].astype(float), np.nan) for v in "uvT"))

    def br(r, x):
        ok = np.isfinite(r); n = ok.sum(1); p = (np.where(ok, r < x, 0)).sum(1) / np.maximum(n, 1); o = np.where(np.isfinite(RY), RY < x, np.nan)
        return np.where(n >= 20, (p - o) ** 2 - p * (1 - p) / np.maximum(n - 1, 1), np.nan)

    def ratio(a, b):
        ok = np.isfinite(a) & np.isfinite(b); P, Q = (np.array([np.where(ok, v, 0)[st == k].sum() for k in us]) for v in (a, b)); w = 100 * (P[bt].sum(1) / Q[bt].sum(1) - 1); l, h = np.quantile(w, [.025, .975])
        return f"{100 * (P.sum() / Q.sum() - 1):+6.1f} % [{l:+.1f},{h:+.1f}] {'W' if h < 0 else 'L' if l > 0 else 'T'}"
    for x in (.25, .5, 1.):
        A = {a: br(r, x) for a, r in Rr.items()}
        for riv in [k for k in Rr if k != "pair"]:
            log(f"  report Ri < {x} vs {riv:11s} | layer chance " + " | ".join(f"{p}-{q} km {ratio(A['pair'][:, (km >= p) & (km < q)], A[riv][:, (km >= p) & (km < q)])}" for p, q in ((1, 3), (3, 6), (6, 10), (10, 14), (14, 18))))


def judge(r, H, c, y, Bk, smoke, log):
    from tempest.output import turb_pair as TP
    z = np.load(R + SRC.format(r=r) + ".npz"); assert list(z["case"]) == c.case.astype(str).tolist()
    s = c.year.isin([2022, 2023]).to_numpy()
    X = np.stack([z[v][s] for v in "uvT"], 2).astype(float); Y = np.stack([y[v][s] for v in "uvT"], 1).astype(float); cc = c[s].reset_index(drop=True)
    ok = np.isfinite(X).all((1, 2, 3)) & np.isfinite(Y).all((1, 2)); X, Y, cc = X[ok], Y[ok], cc[ok].reset_index(drop=True)
    if smoke:
        k = np.random.default_rng(0).choice(len(X), min(400, len(X)), replace=False); k.sort(); X, Y, cc = X[k], Y[k], cc.iloc[k].reset_index(drop=True)
    al = abs(cc.lat.to_numpy()); t0 = time.time(); Z = TP.apply(X, cc.lat.to_numpy(), H, Bk, lim=2021)
    d = abs(Z[:, :, 2] - X[:, :, 2]); log(f"seed {r}: cases {len(X)} stations {cc.station.nunique()}; pair {time.time() - t0:.0f} s; T mean |change| {d.mean():.3f} K, 99 % {np.quantile(d, .99):.2f} K")
    a0, a1, worse1, cells1 = log_rule(ri_shares(X, H), ri_shares(Z, H), ri_shares(Y, H), log, "Ri <")
    r1 = bool(a1 <= .5 * a0 and not worse1); log(f"  R1 Ri summed |log ratio| {a0:.2f} -> {a1:.2f}, worse {worse1}: {'PASS' if r1 else 'FAIL'}")
    o, w = steep(X[:, :, 2], H), steep(Z[:, :, 2], H); b = steep(Y[:, 2], H); s0 = sum(abs(np.log(o[k] / b[k])) for k in o); s1 = sum(abs(np.log(w[k] / b[k])) for k in o)
    r2 = bool(s1 <= .5 * s0); log(f"  R2 steep summed |log ratio| {s0:.2f} -> {s1:.2f}: {'PASS' if r2 else 'FAIL'}")
    F = measures(H); sdv = Y.std(0); st = cc.station.to_numpy(); us = np.unique(st); bt = np.random.default_rng(0).integers(0, len(us), (1000, len(us)))

    def score(Q):
        T = Q[:, :, 2]; out = {k: (crps(f(T), f(Y[:, 2])) / f(Y[:, 2]).std(0)).mean(1) for k, f in F.items()}
        out["T energy"] = es(T / sdv[2], Y[:, 2] / sdv[2]); out["u-v-T energy"] = es((Q / sdv).reshape(*Q.shape[:2], -1), (Y / sdv).reshape(len(Y), -1))
        return out
    b0, b1 = score(X), score(Z); rows = {}; bad = []
    for k in b0:
        P, Q = (np.array([v[k][st == s_].sum() for s_ in us]) for v in (b1, b0)); wv = 100 * (P[bt].sum(1) / Q[bt].sum(1) - 1)
        pc, lo_, hi_ = 100 * (P.sum() / Q.sum() - 1), np.quantile(wv, .025), np.quantile(wv, .975); rows[k] = [round(pc, 3), round(lo_, 3), round(hi_, 3)]
        bad += [k] * int(pc > .1 and lo_ > 0); log(f"   {k:16s}{pc:+6.2f} % [{lo_:+.2f},{hi_:+.2f}]")
    r3 = not bad; log(f"  R3 worse lines {bad}: {'PASS' if r3 else 'FAIL'}")
    l0, l1 = links(X, Z, Y, H, al); r4 = bool(l1 - l0 <= .02); log(f"  R4 u-T v-T link error {l0:.3f} -> {l1:.3f}: {'PASS' if r4 else 'FAIL'}")
    e0, e1 = ground(X, Z, Y, H, al); r5 = bool(e1.mean() <= e0.mean() / 2 and (e1 - e0).max() <= .05)
    log(f"  R5 near-ground link error {e0.mean():.3f} -> {e1.mean():.3f}, largest single rise {(e1 - e0).max():+.3f}: {'PASS' if r5 else 'FAIL'}")
    gram_report(Z, cc, H, Y, log)
    res = dict(cases=len(X), r1=[round(a0, 2), round(a1, 2), worse1], ri=cells1, r2=[round(s0, 2), round(s1, 2)], scores=rows,
               r4=[round(l0, 4), round(l1, 4)], r5=[round(float(e0.mean()), 4), round(float(e1.mean()), 4), round(float((e1 - e0).max()), 4)],
               R1=r1, R2=r2, R3=r3, R4=r4, R5=r5)
    res["ok"] = all(res[k] for k in ("R1", "R2", "R3", "R4", "R5"))
    return res


def main(pref, smoke=False):
    import earthgram_global as EG
    from tempest.output import member_snap as MS
    js = pref + ".json"; assert not os.path.exists(js), f"{js} exists (never overwrite)"
    H = np.asarray(EG.heights(), float); c = pd.read_csv(R + "dev_cases.csv"); t = np.load(R + "dev_truth.npz"); assert list(t["case"]) == c.case.astype(str).tolist()
    y = {v: t[v] for v in "uvT"}; Bk = MS.load_bank(); lines = []

    def log(m):
        print(m, flush=True); lines.append(m)
    res = {r: judge(r, H, c, y, Bk, smoke, log) for r in "abc"}
    ok = all(v["ok"] for v in res.values())
    v = dict(id="s1.207", verdict="PASS" if ok else "FAIL", smoke=smoke,
             seeds={r: {k: x[k] for k in ("R1", "R2", "R3", "R4", "R5", "r1", "r2", "r4", "r5")} for r, x in res.items()})
    print("s1.207 verdict:", json.dumps(v), flush=True)
    tmp = js + ".tmp"
    with open(tmp, "w", encoding="utf8") as f:
        json.dump(dict(**v, detail=res, log=lines), f, indent=1)
    os.replace(tmp, js)


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if len(a) != 1:
        raise SystemExit(__doc__)
    main(a[0], "--smoke" in sys.argv)
