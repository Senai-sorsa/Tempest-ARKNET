"""Test A: covariance from the tangent directions of transformation groups acting on the forecast profile (flow-dependent vertical correlation).
Standardised residual z = r / sd (u, v, T: 132 numbers). Model: z = T(x) a + eps, a ~ N(0, A), eps ~ N(0, C), A and C per lead by EM on 2021.
Columns of T(x), each times 5 height bumps, all from the forecast column alone except 'lag':
 shift  (du/dz, dv/dz, dT/dz): stretching of the height axis (diffeomorphism);  turn (-v, u, 0): rotation;  amp (u, v, 0): scaling
 front  (0, 0, dv/dz), (0, 0, -du/dz): T change when the column is moved sideways, by the thermal wind relation
 lag    fc(L+24 h) - fc(L) for the same valid time (bred-vector stand-in)
C(x) is rescaled to unit diagonal: every served marginal stays the same, only the joint law changes.
Scores on 2022: closed-form CRPS of linear functions of the profile (1 km shear / lapse, layer differences, layer means) and log score per column.
Baselines: served copula C (4 lead bins); 'dull' = own C per lead x zone (tropics / north / south), 2021.
KILL RULE (written before the run): against 'dull', >= 2 % (CI < 0) in >= 3 of the 6 shear and layer-difference cells (u, v, T) on days 3-7,
and at least twice the gain of the placebo (T(x) from another valid time of the same month and place). 5 % = breakthrough."""
import numpy as np
import fclib as F

H = F.HEIGHTS; D = 132; LE = [0, 2, 4, 6, 8]; rng = np.random.default_rng(0)
bump = np.stack([np.interp(H, [500, 3000, 7000, 11000, 15000], np.eye(5)[k]) for k in range(5)])   # hat functions, sum 1
KINDS = ("shift", "turn", "amp", "front", "lag")


def load(y, leads=LE):
    C = F.load(y); e, mu, sd = (C[k][..., :D] for k in ("err", "mu", "sd")); out = {}
    zone = np.where(np.abs(C["lat"]) < 23.5, 0, np.where(C["lat"] > 0, 1, 2)); n = len(e)
    for l in leads:
        fc = (C["obs"][..., :D] + e[:, l]).astype(np.float32); s = sd[:, l].copy(); z = (e[:, l] + mu[:, l]) / s; d = e[:, l + 1] - e[:, l]
        ok = np.isfinite(z).all(-1) & np.isfinite(d).all(-1) & np.isfinite(fc).all(-1)
        out[l] = dict(z=z, s=s, fc=fc, d=d, ok=ok, mean=fc + mu[:, l])
    perm = np.concatenate([np.roll(np.arange(k, min(k + 5, n)), 1) for k in range(0, n, 5)])
    return out, zone, perm, C["lat"]


def tang(fc, d, s, lat, kinds):
    n = len(fc); f3 = fc.reshape(n, 3, 44); u, v = f3[:, 0], f3[:, 1]; g = np.gradient(f3, H, axis=-1) * 1000; o = np.zeros_like(u)
    sg = np.sign(lat)[:, None]; d3 = d.reshape(n, 3, 44) / 3
    base = dict(shift=[(g[:, 0], g[:, 1], g[:, 2])], turn=[(-v / 10, u / 10, o)], amp=[(u / 10, v / 10, o)],
                front=[(o, o, sg * g[:, 1] / 3), (o, o, -sg * g[:, 0] / 3)], lag=[(d3[:, 0], d3[:, 1], d3[:, 2])])
    c = [np.concatenate([b * w for b in t], -1) / s for k in kinds for t in base[k] for w in bump]
    return np.nan_to_num(np.stack(c, -1)).astype(np.float32)   # n, D, K


def em(z, T, it=12):
    K = T.shape[2]; C = np.cov(z.T, bias=True) * .7 + .02 * np.eye(D); A = np.eye(K) * .02
    for _ in range(it):
        P = np.linalg.inv(C).astype(np.float32); PT = np.einsum("de,nek->ndk", P, T, optimize=True); G = np.einsum("ndk,ndj->nkj", T, PT, optimize=True).astype(float)
        S = np.linalg.inv(np.linalg.inv(A) + G); m = np.einsum("nkj,nj->nk", S, np.einsum("ndk,nd->nk", PT, z))
        A = (S.sum(0) + m.T @ m) / len(z); e = z - np.einsum("ndk,nk->nd", T, m)
        L = np.linalg.cholesky(S).astype(np.float32); C = e.T.astype(float) @ e
        for i in range(0, len(z), 2000):
            TL = np.einsum("ndk,nkj->ndj", T[i:i + 2000], L[i:i + 2000]).transpose(1, 0, 2).reshape(D, -1); C += TL @ TL.T
        C /= len(z)
    return A, C + 1e-4 * np.eye(D)


def fun():
    """linear functions of the profile (rows), physical units"""
    W, nm = [], []
    hz = lambda lo, hi: ((H >= lo) & (H <= hi)) / ((H >= lo) & (H <= hi)).sum()
    B = [hz(*F.BANDS[b]) for b in F.BANDS]
    at = lambda h: np.array([np.interp(h, H, np.eye(44)[i]) for i in range(44)])
    for k, v in enumerate("uvT"):
        rows = [("shear1km", at(h + 1000) - at(h)) for h in range(50, 17000, 1000)] + [("layerdiff", B[i + 1] - B[i]) for i in range(3)] + [("layermean", b) for b in B]
        for n, w in rows:
            x = np.zeros(D); x[44 * k:44 * k + 44] = w; W.append(x); nm.append(n + " " + v)
    return np.array(W, np.float32), np.array(nm)


W, nm = fun(); cellsn = [f"{a} {v}" for a in ("shear1km", "layerdiff", "layermean") for v in "uvT"]


def score(z, s, C, Tf=None, A=None, bs=3000):
    """Tf(i, j) gives the tangents of rows i:j. Returns CRPS (n, functions) and negative log score (n,)"""
    cr, ls = [], []
    if Tf is None:
        dn = np.sqrt(np.diag(C)); R = C / np.outer(dn, dn); Ri = np.linalg.inv(R); ld = np.linalg.slogdet(R)[1]
    else:
        P = np.linalg.inv(C); ldc = np.linalg.slogdet(C)[1]; La = np.linalg.cholesky(A).astype(np.float32)
    for i in range(0, len(z), bs):
        zz, ss = z[i:i + bs], s[i:i + bs]; Ws = W[None] * ss[:, None]; val = np.einsum("nfd,nd->nf", Ws, zz)
        if Tf is None:
            var = (np.einsum("nfd,de->nfe", Ws, R.astype(np.float32), optimize=True) * Ws).sum(-1)
            l = .5 * (((zz @ Ri) * zz).sum(1) + ld)
        else:
            Lt = np.einsum("ndk,kj->ndj", Tf(i, i + bs), La); dn = np.sqrt(np.diag(C)[None] + (Lt ** 2).sum(-1))
            Wn = (Ws / dn[:, None]).astype(np.float32); var = (np.einsum("nfd,de->nfe", Wn, C.astype(np.float32), optimize=True) * Wn).sum(-1) + (np.einsum("nfd,ndk->nfk", Wn, Lt, optimize=True) ** 2).sum(-1)
            y = zz * dn; PT = np.einsum("de,nek->ndk", P, Lt, optimize=True); M = np.eye(Lt.shape[2]) + np.einsum("ndk,ndj->nkj", Lt, PT, optimize=True)
            b = np.einsum("ndk,nd->nk", PT, y); q = ((y @ P) * y).sum(1) - (b * np.linalg.solve(M, b[..., None])[..., 0]).sum(1)
            l = .5 * (q + ldc + np.linalg.slogdet(M)[1]) - np.log(dn).sum(1)
        cr.append(F.crps(val, np.sqrt(var))); ls.append(l)
    return np.concatenate(cr), np.concatenate(ls)


if __name__ == "__main__":
    fs = np.load("models/global/modeF_v2_full/tables.npz")["C"][:, :D, :D].astype(float)
    A21, zone, pa, lat = load(2021); A22, _, pb, _ = load(2022)
    print("% CRPS against dull (own C per lead x zone), minus = better, * = 95 % interval off 0; ls = log score per column, nats against dull, minus = better")
    print(" " * 14 + " ".join(f"{c[:12]:>12s}" for c in cellsn) + "      ls")
    for l in LE:
        a, b = A21[l], A22[l]; ni, pi = np.nonzero(b["ok"]); za, zb, sb = a["z"][a["ok"]], b["z"][b["ok"]], b["s"][b["ok"]]
        na, pai = np.nonzero(a["ok"]); sub = rng.permutation(len(na))[:12000]
        ref_c, ref_l = np.zeros((len(ni), len(W))), np.zeros(len(ni))
        for k in range(3):
            y = za[zone[pai] == k]; j = zone[pi] == k; ref_c[j], ref_l[j] = score(zb[j], sb[j], np.cov(y.T) + 1e-4 * np.eye(D))

        def show(tag, c, ll):
            line = f"d{l + 1} {tag:10s}"
            for cc in cellsn:
                f = nm == cc; n = np.zeros(ni.max() + 1); m = n.copy(); np.add.at(n, ni, c[:, f].mean(1)); np.add.at(m, ni, ref_c[:, f].mean(1))
                q = F.boot(n[:, None], m[:, None]); line += f" {100 * (q[0] - 1):+11.2f}{'*' if q[1] > 1 or q[2] < 1 else ' '}"
            print(line + f" {np.mean(ll - ref_l):+8.2f}", flush=True)

        day = l + 1; show("served", *score(zb, sb, fs[1 if day <= 3 else 2 if day <= 6 else 3] + 1e-4 * np.eye(D)))
        show("lead only", *score(zb, sb, np.cov(za.T) + 1e-4 * np.eye(D)))
        for tag, kinds, pl in (("geo", KINDS[:4], 0), ("geo plac", KINDS[:4], 1), ("lag", KINDS[4:], 0), ("lag plac", KINDS[4:], 1), ("all", KINDS, 0)):
            def T_of(P, n_, p_, perm):
                i = perm[n_] if pl else n_
                return tang(P["fc"][i, p_], P["d"][i, p_], P["s"][n_, p_], lat[p_], kinds)
            Ta = T_of(a, na[sub], pai[sub], pa); AA, CC = em(za[sub], Ta)
            share = (np.einsum("ndk,kj->ndj", Ta[:3000], AA) * Ta[:3000]).sum(-1).mean(0); Ta = None
            show(tag, *score(zb, sb, CC, lambda i, j: T_of(b, ni[i:j], pi[i:j], pb), AA))
            print(f"      share of variance u v T {share.reshape(3, 44).mean(1).round(2)}", flush=True)
