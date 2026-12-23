"""D4: scale member wind departures separately along / across the ensemble-mean flow (gains by local ens-mean speed tercile x band, fit on b5 variances),
against the same number of isotropic gains. DEV 2022-23 diagnostic. Self-check: gains of 1 return the members."""
import sys, os
sys.path[:0] = [os.getcwd(), "scripts/global", "docs/ideas/deep_research_2026-12-21/scripts_symmetry_frames"]
import numpy as np, pandas as pd, contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    from d3_frames import G, BAND
import earthgram_global as EG
rng = np.random.default_rng(0)
def split(x): m = np.nanmean(x, 1); return m, m / np.maximum(np.abs(m), 1e-6), np.abs(m)
def apply(x, P, iso):
    m, e, s = split(x); d = (x - m[:, None]) * e.conj()[:, None]; ga, gc = np.ones(s.shape), np.ones(s.shape)
    for b, j in BAND.items():
        q, A = P[b]; t = (s[:, j] > q[0]).astype(int) + (s[:, j] > q[1]); g = A[t]
        ga[:, j], gc[:, j] = (g[..., 2], g[..., 2]) if iso else (g[..., 0], g[..., 1])
    return m[:, None] + (d.real * ga[:, None] + 1j * d.imag * gc[:, None]) * e[:, None]
def fit(x, y):
    m, e, s = split(x); d = (x - m[:, None]) * e.conj()[:, None]; r = (y - m) * e.conj(); P = {}
    for b, j in BAND.items():
        q = np.nanquantile(s[:, j], [1/3, 2/3]); t = (s[:, j] > q[0]).astype(int) + (s[:, j] > q[1]); A = np.ones((3, 3))
        for k in range(3):
            o = (t == k) & np.isfinite(r[:, j]) & np.isfinite(s[:, j]); R = r[:, j][o]; W = np.moveaxis(d[:, :, j], 1, -1)[o]
            va, vc = np.nanmean(W.real**2), np.nanmean(W.imag**2); ra, rc = np.mean(R.real**2), np.mean(R.imag**2)
            A[k] = np.sqrt([ra / va, rc / vc, (ra + rc) / (va + vc)])
        P[b] = (q, A)
    return P
_, yb, Xb = G["b5"]; c, y, X = G["dev"]; st = pd.factorize(c.station)[0]; S = st.max() + 1; sp = np.abs(y); thr = np.full(sp.shape, np.nan)
for k in range(S): thr[st == k] = np.nanquantile(sp[st == k], .9, 0)
def met(x):
    f = np.float32; s = np.abs(x)
    r = {"crps u": EG.crps(x.real.astype(f), y.real), "crps v": EG.crps(x.imag.astype(f), y.imag), "crps spd": EG.crps(s.astype(f), sp), "tw spd>q90": EG.crps(np.maximum(s, thr[:, None]).astype(f), np.maximum(sp, thr))}
    return {(k, b): np.nanmean(v[:, j], 1) for k, v in r.items() for b, j in BAND.items()}
Pf = [fit(a, yb) for a in Xb]; one = {b: (q, np.ones((3, 3))) for b, (q, A) in Pf[0].items()}; assert np.nanmax(np.abs(apply(X[0], one, False) - X[0])) < 1e-3
for b in BAND: print(b, "gains [along, across, iso] low/mid/high speed", np.mean([P[b][1] for P in Pf], 0).round(2).tolist())
acc = [{}, {}, {}]
for x, P in zip(X, Pf):
    for a, z in zip(acc, (x, apply(x, P, True), apply(x, P, False))):
        for k, v in met(z).items(): a[k] = a.get(k, 0) + v
def cmp(a, b): ok = np.isfinite(a) & np.isfinite(b); A, B = np.bincount(st[ok], a[ok], S), np.bincount(st[ok], b[ok], S); bs = [(lambda i: B[i].sum() / A[i].sum() - 1)(rng.integers(0, S, S)) for _ in range(500)]; return f"{B.sum()/A.sum()-1:+.2%} [{np.quantile(bs,.025):+.2%},{np.quantile(bs,.975):+.2%}]"
for k in acc[0]: print(f"{k[0]:11s} {k[1]:5s} iso vs raw {cmp(acc[0][k], acc[1][k])} | flow-frame vs raw {cmp(acc[0][k], acc[2][k])} | flow-frame vs iso {cmp(acc[1][k], acc[2][k])}")
