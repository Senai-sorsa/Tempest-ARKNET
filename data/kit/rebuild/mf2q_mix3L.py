"""0ny-b (2026-12-12): variant of 0nu with LEAD-RESOLVED weights (one P/S/Q simplex per lead band x var x height band, fit on
2021, not pooled over leads), after 0ny (the lead-shared 0nu weights in the full stack) failed on one cell: 24 h u12-18 +0.8 %
[+0.4, +1.2] (Q weight 0.5 there at every lead). Rule for this script unchanged (as 0nu, below); the stack rule is in mf_mix_mm.py.
Weights saved as w (L, V, B, 3) with lead_lo / lead_hi (h). Everything else as 0nu:
0nu (2026-12-12, block C follow-up, FINAL_VARIANT_TEST_PLAN §4 "clim arm Q retrained, mix weights refit on 2021"):
D5 3-arm mix on the retrained Mode F: P = mf2r_rec_s0, S = mf2r_rec_s1 (the block C pick, 0nt), Q = new clim arm mf2q_clim_s0
(t58 form: ship w1024 d3 cosine dropout 0.1, --clim clim_1deg_le2020, nll 0.3; trained on the p100 fix_rh rows, 2016-20,
val 2021, because a p300 clim train needs ~20 GB, the RAM floor). Copy of DP10q (0i0) with the p300 fix_rh rows.
Weights: one P/S/Q simplex (0.1 grid) per var x height band, shared by all leads (DP10q ship form), fit on 2021; judged DEV 2022.
C = mix(P, S) with weights fit on 2021 the same way (16 sets; the 2-seed control).
Rule (set before, = 0l1 / DP10m): pooled M3 beats C in >= 8/16 cells at 8-10 d with CI < 0, and no lead x var x band cell is
> 0.5 % worse than C with CI > 0. PASS = the mix stays in the final stack (FINAL_COMBINATION F8 "on after the retrain").
Predictions in 50k-row chunks (row-wise net, same values; the first run was stopped at 20.6 GB, 0.06 GB free).
Read-only; writes only the new weights file argv[5] (refused if it exists). CPU.
  python mf2q_mix3.py P.pt S.pt Q.pt ROWS.npz OUT_weights.npz"""
import os, sys
import numpy as np
import torch
sys.path[:0] = [".", "scripts/global"]
import dp6_gefs as D
from tempest.forecast import modeF_global as mg
from tempest.geo import clim_global as cg
H = np.asarray(D.HEIGHTS)
bands = {"0-1": (0, 1000), "1-5": (1000, 5000), "5-12": (5000, 12000), "12-18": (12000, 18001)}
SIMPLEX = np.array([(a / 10, b / 10, (10 - a - b) / 10) for a in range(11) for b in range(11 - a)])   # weights on (P, S, Q)
CW = SIMPLEX[SIMPLEX[:, 2] == 0]


def terms(arms, y):
    """Per-row a_i = E|X_i - y| and b_ij = E|X_i - X_j| for the Gaussian members; mixture CRPS(w) = w.a - 0.5 w'Bw."""
    a = np.stack([D._ea(m - y, s) for m, s in arms], -1)
    b = np.stack([np.stack([D._ea(mi - mj, np.sqrt(si ** 2 + sj ** 2)) for mj, sj in arms], -1) for mi, si in arms], -2)
    return a, b


def crps_w(a, b, w):
    return a @ w - 0.5 * np.einsum("...ij,i,j->...", b, w, w)


# self-check: 3-member form equals crps_mix2 for (1-w, 0, w) and the Gaussian for (1, 0, 0)
_r = np.random.default_rng(3); _m = _r.normal(0, 1, (3, 40)); _s = _r.uniform(0.5, 2, (3, 40)); _y = _r.normal(0, 1, 40)
_a, _b = terms(list(zip(_m, _s)), _y)
assert np.allclose(crps_w(_a, _b, np.array([0.7, 0, 0.3])), D.crps_mix2(0.3, _m[0], _s[0], _m[2], _s[2], _y))
assert np.allclose(crps_w(_a, _b, np.array([1.0, 0, 0])), mg.crps_gauss(_m[0], _s[0], _y))
assert len(SIMPLEX) == 66 and np.allclose(SIMPLEX.sum(1), 1) and len(CW) == 11

if __name__ == "__main__":
    pP, pS, pQ, rows, out = sys.argv[1:6]
    assert not os.path.exists(out), f"{out} exists (never overwrite)"
    CLIM = cg.load("models/global/clim_1deg_le2020.npz")
    mg._clim_years_ok(CLIM)
    z = np.load(rows); yr = z["year"]
    assert not np.isin(yr, [2024, 2025, 2026]).any()
    ck = [torch.load(p, map_location="cpu", weights_only=False) for p in (pP, pS, pQ)]
    assert not ck[0].get("clim") and not ck[1].get("clim") and ck[2].get("clim"), "argv: plain P, plain S, clim Q"

    def cells():
        for L, (lo, hi) in D.LEADS.items():
            for vi, v in enumerate(D.PROFILE):
                for b, (zl, zh) in bands.items():
                    yield L, (lo, hi), v, b, vi * D.NH + np.where((H >= zl) & (H < zh))[0]

    def year(yv):
        k = yr == yv
        r = {}
        for n in ("fc", "obs", "lead_h", "valid", "lat", "lon", "oro"):
            r[n] = z[n][k]
        assert r["lead_h"].max() <= 240
        y = r["obs"].astype(np.float64) - r["fc"]
        arms = []
        for c in ck:
            X = mg.lag_inputs(r, False, CLIM if c.get("clim") else None, c.get("lead_basis", ()))
            o = [mg.predict(c, X[i:i + 50_000]) for i in range(0, len(X), 50_000)]   # row chunks: a one-shot conv-64 pass on a year hit ~20 GB
            mu, sd = np.concatenate([q[0] for q in o]), np.concatenate([q[1] for q in o]); X = o = None
            arms.append((mu.astype(np.float64), sd.astype(np.float64)))
        return r, y, arms

    def cell_terms(r, y, arms, lo, hi, cc):
        j = (r["lead_h"] >= lo) & (r["lead_h"] <= hi)
        return j, terms([(m[j][:, cc], s[j][:, cc]) for m, s in arms], y[j][:, cc])

    rv, yv, av = year(2021)
    pool = {}
    for L, (lo, hi), v, b, cc in cells():
        _, (a, bb) = cell_terms(rv, yv, av, lo, hi, cc)
        sc = np.array([crps_w(a, bb, w).mean() for w in SIMPLEX])
        pool[L, v, b] = sc   # 0ny-b: per lead band, no pooling
    wM = {k: SIMPLEX[int(np.argmin(s))] for k, s in pool.items()}
    wC = {k: CW[int(np.argmin(s[(SIMPLEX[:, 2] == 0)]))] for k, s in pool.items()}
    rv = yv = av = None
    r, y, ar = year(2022)
    day = r["valid"].astype("datetime64[D]").astype(np.int64); ud, inv = np.unique(day, return_inverse=True)
    B = np.random.default_rng(0).integers(0, len(ud), (1000, len(ud)))

    def ci(x, x0, j):
        sa, sb = np.bincount(inv[j], x, len(ud)), np.bincount(inv[j], x0, len(ud))
        bs = 100 * (sa[B].sum(1) / sb[B].sum(1) - 1); lo_, hi_ = np.percentile(bs, [2.5, 97.5])
        return 100 * (x.sum() / x0.sum() - 1), lo_, hi_

    win, bad, rows_ = 0, 0, {}
    for L, (lo, hi), v, b, cc in cells():
        j, (a, bb) = cell_terms(r, y, ar, lo, hi, cc)
        cm, cc_ = crps_w(a, bb, wM[L, v, b]).mean(1), crps_w(a, bb, wC[L, v, b]).mean(1)
        e, l_, h_ = ci(cm, cc_, j)
        w = wM[L, v, b]
        rows_.setdefault(L, []).append(f"{v}{b} w{w[0]:.1f}/{w[1]:.1f}/{w[2]:.1f} C{e:+.1f}[{l_:+.1f},{h_:+.1f}]")
        win += L == "8-10 d" and h_ < 0
        bad += e > 0.5 and l_ > 0
    tmp = out + ".tmp.npz"
    np.savez(tmp, vars=np.array(D.PROFILE), bands=np.array(list(bands)), w=np.array([[[wM[L, v, b] for b in bands] for v in D.PROFILE] for L in D.LEADS]),
             wC=np.array([[[wC[L, v, b] for b in bands] for v in D.PROFILE] for L in D.LEADS]),
             lead_lo=np.array([lo for lo, _ in D.LEADS.values()]), lead_hi=np.array([hi for _, hi in D.LEADS.values()]), arms=np.array([pP, pS, pQ]), fit_year=2021)
    os.replace(tmp, out)
    print(f"0ny-b lead-resolved M3 (P {pP}, S {pS}, Q {pQ}) pooled per var x band, fit 2021, judged 2022 (DEV), n {len(y):,} rows, {len(ud)} days; % vs C = mix(P, S)")
    for L, row in rows_.items():
        print(f"{L:6s} " + "  ".join(row))
    ok = win >= 8 and bad == 0
    print(f"8-10 d cells M3 better than C with CI < 0: {win}/16; lead x cells > 0.5 % worse (CI > 0): {bad}; weights -> {out}  RULE {'PASS' if ok else 'FAIL'}")
