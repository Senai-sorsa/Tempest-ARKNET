"""V3 s1.206 judge: soft lapse limit (tempest.output.soft_cap, step `lim` of v3_post_stack_snap, after `cap`) vs the V3 recipe, DEV 2022-23.
Scores copied from docs/ideas/upper_levels_2026-12-22/scripts_flight/w2_layer_links.py / w4_soft_cap.py (nothing imported from them):
CRPS of derived T measures (scaled by the balloons' spread), T and joint u-v-T energy; % change vs the recipe, 1000 station bootstrap.
Rule set before the run (V3_SPRINT_PLAN s1.206), for each of seeds a, b, c (the recipe members of that seed):
  R1 share of layers steeper than 9.0 and 9.5 K/km in 2-4, 4-8, 8-12, 12-18 km: summed |log ratio| to the balloons at least halved, no single cell worse
  R2 T 0-1 / 1-5 / 5-12 / 12-18 km, 1 km T steps, ln p 2-5 and 10-18 km, density 5/10/12/15 km, T energy, u-v-T energy:
     none worse by > .1 % with its 95 % range above 0
  R3 u and v bit for bit; R4 the step off (not in the list) gives the recipe bit for bit (checked in tests/test_v3_s1206_soft_cap.py)
Port note: offline seed a (one stream over all cases) gave 11.74 -> 2.68; this runtime draws per case, so it is re-measured, not copied.
  python scripts/global/v3_s1206_lim_judge.py OUT_PREFIX [--smoke]     (writes OUT_PREFIX.json, never overwrites)
"""
import os, sys, json, time
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np, pandas as pd

R = "data/kit/rebuild/"; SRC = "lr4nf4k_msw3{r}_lqm70s50_sshigh_uv_a16blrocap"


def crps(x, t):
    x = np.sort(x, 1); M = x.shape[1]; w = (2 * np.arange(1, M + 1) - M - 1).reshape((1, M) + (1,) * (x.ndim - 2))
    return abs(x - t[:, None]).mean(1) - (w * x).sum(1) / (M * (M - 1))


def es(x, t):
    M = x.shape[1]
    return np.linalg.norm(x - t[:, None], axis=-1).mean(1) - .5 * np.mean([np.linalg.norm(x - np.roll(x, k, 1), axis=-1).mean(1) for k in range(1, M, 5)], 0)


def measures(H):
    W = np.diff(H); at = lambda h: int(np.argmin(abs(H - h)))
    cum = lambda T: 34.163 * np.concatenate([np.zeros(T.shape[:-1] + (1,)), np.cumsum(W * .5e-3 * (1 / T[..., 1:] + 1 / T[..., :-1]), -1)], -1)
    hi = [at(h) for h in (10000, 12000, 14000, 16000, 18000)]; J = [(i, at(H[i] + 1000)) for i in range(len(H)) if H[i] <= 17000]; a_, b_ = map(list, zip(*J))
    F = {"ln p 10-18 km": lambda T: cum(T)[..., hi], "ln p 2-5 km": lambda T: cum(T)[..., [at(2000), at(5000)]],
         **{f"density {h} km": (lambda h: lambda T: (-cum(T)[..., at(h * 1000)] - np.log(T[..., at(h * 1000)]))[..., None])(h) for h in (5, 10, 12, 15)},
         "1 km T steps": lambda T: T[..., b_] - T[..., a_]}
    F.update({f"T {l}-{h} km": (lambda l, h: lambda T: T[..., (H >= 1e3 * l) & (H <= 1e3 * h)])(l, h) for l, h in ((0, 1), (1, 5), (5, 12), (12, 18))})
    return F


def steep(T, H):
    """{(band, t): per 1000 layers steeper than t K/km}."""
    from tempest.output.soft_cap import lapse
    G = lapse(T, H); lo = H[:-1]
    return {(p, r, t): 1e3 * (G[..., (lo >= p) & (lo < r)] > t).mean() for p, r in ((2000, 4000), (4000, 8000), (8000, 12000), (12000, 18000)) for t in (9., 9.5)}


def judge(r, H, c, y, Bk, smoke, log):
    from tempest.output import soft_cap as SC
    z = np.load(R + SRC.format(r=r) + ".npz"); assert list(z["case"]) == c.case.astype(str).tolist()
    s = c.year.isin([2022, 2023]).to_numpy()
    X = np.stack([z[v][s] for v in "uvT"], 2).astype(float); Y = np.stack([y[v][s] for v in "uvT"], 1).astype(float); cc = c[s].reset_index(drop=True)
    ok = np.isfinite(X).all((1, 2, 3)) & np.isfinite(Y).all((1, 2)); X, Y, cc = X[ok], Y[ok], cc[ok].reset_index(drop=True)
    if smoke:
        k = np.random.default_rng(0).choice(len(X), min(400, len(X)), replace=False); k.sort(); X, Y, cc = X[k], Y[k], cc.iloc[k].reset_index(drop=True)
    t0 = time.time(); Z = X.copy(); Z[:, :, 2] = SC.apply(X[:, :, 2], cc.lat.to_numpy(), H, Bk, lim=2021)
    d = abs(Z[:, :, 2] - X[:, :, 2]); log(f"seed {r}: cases {len(X)} stations {cc.station.nunique()}; lim {time.time() - t0:.0f} s; mean |change| {d.mean():.3f} K, 99 % {np.quantile(d, .99):.2f} K")
    o, w, b = steep(X[:, :, 2], H), steep(Z[:, :, 2], H), steep(Y[:, 2], H); s0 = s1 = 0.; worse = []; cells = {}
    for key in o:
        A, D = abs(np.log(o[key] / b[key])), abs(np.log(w[key] / b[key])); s0 += A; s1 += D; worse += [list(key)] * int(D > A + 1e-12)
        cells[f"{key[0]}-{key[1]} m >{key[2]}"] = [round(o[key], 1), round(w[key], 1), round(b[key], 1)]
        log(f"  {key[0]}-{key[1]} m steeper than {key[2]}: before {o[key]:.1f} after {w[key]:.1f} balloons {b[key]:.1f} per 1000")
    r1 = bool(s1 <= .5 * s0 and not worse); log(f"  R1 summed |log ratio| {s0:.2f} -> {s1:.2f}, worse {worse}: {'PASS' if r1 else 'FAIL'}")
    F = measures(H); sdv = Y.std(0); st = cc.station.to_numpy(); us = np.unique(st); bt = np.random.default_rng(0).integers(0, len(us), (1000, len(us)))

    def score(Q):
        T = Q[:, :, 2]; out = {k: (crps(f(T), f(Y[:, 2])) / f(Y[:, 2]).std(0)).mean(1) for k, f in F.items()}
        out["T energy"] = es(T / sdv[2], Y[:, 2] / sdv[2]); out["u-v-T energy"] = es((Q / sdv).reshape(*Q.shape[:2], -1), (Y / sdv).reshape(len(Y), -1))
        return out
    a0, a1 = score(X), score(Z); rows = {}; bad = []
    for k in a0:
        P, Q = (np.array([v[k][st == s_].sum() for s_ in us]) for v in (a1, a0)); wv = 100 * (P[bt].sum(1) / Q[bt].sum(1) - 1)
        pc, lo_, hi_ = 100 * (P.sum() / Q.sum() - 1), np.quantile(wv, .025), np.quantile(wv, .975); rows[k] = [round(pc, 3), round(lo_, 3), round(hi_, 3)]
        if pc > .1 and lo_ > 0:
            bad.append(k)
        log(f"   {k:16s}{pc:+6.2f} % [{lo_:+.2f},{hi_:+.2f}]")
    r2 = not bad; r3 = bool(np.array_equal(Z[:, :, :2], X[:, :, :2]))
    log(f"  R2 worse lines {bad}: {'PASS' if r2 else 'FAIL'}; R3 u, v unchanged: {'PASS' if r3 else 'FAIL'}")
    return dict(cases=len(X), r1=[round(s0, 2), round(s1, 2), worse], cells=cells, scores=rows, R1=r1, R2=r2, R3=r3, ok=r1 and r2 and r3)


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
    v = dict(id="s1.206", verdict="PASS" if ok else "FAIL", smoke=smoke, seeds={r: dict(R1=x["R1"], R2=x["R2"], R3=x["R3"], r1=x["r1"]) for r, x in res.items()})
    print("s1.206 verdict:", json.dumps(v), flush=True)
    tmp = js + ".tmp"
    with open(tmp, "w", encoding="utf8") as f:
        json.dump(dict(**v, detail=res, log=lines), f, indent=1)
    os.replace(tmp, js)


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    if len(a) != 1:
        raise SystemExit(__doc__)
    main(a[0], "--smoke" in sys.argv)
