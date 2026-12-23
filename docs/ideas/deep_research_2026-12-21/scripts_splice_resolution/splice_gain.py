"""Verified form of the patch proposed in splice_resolution.md. CPU only; imports train.py read-only.
usage: splice_gain.py PREP.npz   -> selftest on synthetic rows, then the patch function on real rows (gains fitted <= 2010, printed on 2011-2021)."""
import sys, numpy as np, torch
from tempest.generator.train import HEIGHTS, anchor_splice

# ---- patch text (goes next to anchor_splice in train.py) ----
def anchor_splice_gain(t, A, j, zone, seam, tm, ts, nh, tab):
    """Regression (Matheron) splice. t (B, n) data targets, A (B, M, n) anchor draws, j (B,) the draw used, zone (B,) latitude zone.
    Levels from `seam` up: m_up + lam (a_up - m_up - Gb x(a - m)) + Go x(d - m), m = mean of the M draws, x = P-weighted means of the levels below the seam.
    tab: P (nh, p), Gb / Go (zone, var, nh - seam, p), lam (zone, var, nh - seam), vars (profile indices). Gb = Go = the taper weight and lam = 1 give the linear taper."""
    out, r = t.clone(), torch.arange(len(t), device=t.device)
    for i, v in enumerate(tab["vars"]):
        c = slice(v * nh, v * nh + nh)
        lev = lambda y: (y[..., c] * ts[c] + tm[c]).cumsum(-1)
        d, L = lev(t), lev(A.to(t.dtype)); a, m = L[r, j], L.mean(1)
        g = lambda G, x: torch.einsum("bhp,bp->bh", G[zone, i], x @ tab["P"])
        up = m[:, seam:] + tab["lam"][zone, i] * (a[:, seam:] - m[:, seam:] - g(tab["Gb"], a - m)) + g(tab["Go"], d - m)
        dz = torch.diff(torch.cat([d[:, seam - 1:seam], up], 1), dim=1)
        s = slice(v * nh + seam, v * nh + nh)
        out[:, s] = (dz - tm[s]) / ts[s]
    return out

# ---- table fit (goes into scripts/fit_splice_gain.py) ----
def ridge(Sxx, Sxy, l=1e-3):
    d = np.sqrt(np.diag(Sxx)); return (np.linalg.solve(Sxx / np.outer(d, d) + l * np.eye(len(d)), Sxy / d[:, None]) / d[:, None]).T
def fit(R, Rd, C, zi, H, seam, T=2):
    """R / Rd: data levels minus base mean, without / with departure (n, 3, nh). C: base within-row covariance by zone (3, 3nh, 3nh)."""
    nh, nz = len(H), len(C); P = np.zeros((nh, 3)); P[(H >= 1000) & (H < 5000), 0] = 1; P[(H >= 5000) & (H < H[seam]), 1] = 1; P[seam - 1, 2] = 1; P /= P.sum(0)
    Gb = np.zeros((nz, 3, nh - seam, 3)); Go = Gb.copy(); lam = np.ones((nz, 3, nh - seam))
    for k in range(nz):
        for v in range(3):
            c = C[k][v * nh:v * nh + nh, v * nh:v * nh + nh]
            if v != T: Gb[k, v, :, 2] = Go[k, v, :, 2] = c[seam - 1, seam:] / c[seam - 1, seam - 1]; continue
            q = zi == k; X, Y = R[q][:, v] @ P, R[q][:, v, seam:]; S = P.T @ c @ P
            Go[k, v] = ridge(X.T @ X, X.T @ Y); Gb[k, v] = ridge(S, P.T @ c[:, seam:])
            B = np.eye(nh)[seam:] - Gb[k, v] @ P.T; inn = np.einsum("ij,jk,ik->i", B, c, B)
            lam[k, v] = np.sqrt(np.clip((np.diag(c)[seam:] - (Rd[q][:, v] @ P @ Go[k, v].T).var(0)) / inn, .3, 1))
    return dict(P=P, Gb=Gb, Go=Go, lam=lam)
def to_t(tab): return {k: torch.as_tensor(x, dtype=torch.float32) for k, x in tab.items()} | dict(vars=[0, 1, 2])

if __name__ == "__main__":
    H = np.asarray(HEIGHTS, float); nh = len(H); s = int(np.searchsorted(H, 11000.)); g = torch.Generator().manual_seed(0); n = 179
    tm, ts = torch.randn(n, generator=g), torch.rand(n, generator=g) + .5; t, A = torch.randn(64, n, generator=g), torch.randn(64, 8, n, generator=g)
    j, z = torch.randint(8, (64,), generator=g), torch.randint(3, (64,), generator=g); r = torch.arange(64)
    w = torch.as_tensor((1 - (H - H[s]) / 4500).clip(0, 1), dtype=torch.float32); P = torch.zeros(nh, 3); P[s - 1, 2] = 1
    G = torch.zeros(3, 3, nh - s, 3); G[..., 2] = w[s:]; tab = dict(P=P, Gb=G, Go=G, lam=torch.ones(3, 3, nh - s), vars=[0, 1, 2])
    a, b = anchor_splice_gain(t, A, j, z, s, tm, ts, nh, tab), anchor_splice(t, A[r, j], s, tm, ts, 4, nh, [0, 1, 2], w)
    print("1 taper weight as gain vs anchor_splice, max abs diff", float((a - b).abs().max())); assert torch.allclose(a, b, atol=1e-3)
    same = torch.ones(n, dtype=bool)
    for v in range(3): same[v * nh + s:v * nh + nh] = False
    assert torch.equal(a[:, same], t[:, same]); print("2 below seam, RH and surface columns bit-identical")
    # 3 synthetic: base and data Gaussians with different known covariances; fit on one half, test on the other
    rg = np.random.default_rng(0); N = 24000; e = np.exp(-abs(H[:, None] - H) / 6000); sg = np.where((H[:, None] < 11000) == (H < 11000), 1, -1.) ; up = (H >= 11000)
    cb = 9 * e + 1e-6 * np.eye(nh); f = np.exp(-((H - 7000) / 3000) ** 2) - np.exp(-((H - 15000) / 3000) ** 2); cd = 5 * e + 4 * np.outer(f, f); q = 3 / np.sqrt(np.diag(cd)); cd = cd * np.outer(q, q)
    dr = lambda c, *sh: (rg.standard_normal((*sh, 3, nh)) @ np.linalg.cholesky(c + 1e-6 * np.eye(nh)).T)
    D, B8 = dr(cd, N), dr(cb, N, 8); C = np.zeros((3, 3 * nh, 3 * nh))
    for v in range(3): C[:, v * nh:v * nh + nh, v * nh:v * nh + nh] = cb
    zi = rg.integers(0, 3, N); h = np.arange(N) < N // 2; tb = to_t(fit(D[h], D[h], C, zi[h], H, s))
    pk = lambda L: torch.as_tensor(np.diff(L, axis=-1, prepend=0).reshape(*L.shape[:-2], 3 * nh), dtype=torch.float32); o1, z0 = torch.ones(3 * nh), torch.zeros(3 * nh)
    o = anchor_splice_gain(pk(D[~h]), pk(B8[~h]), torch.as_tensor(rg.integers(0, 8, (~h).sum())), torch.as_tensor(zi[~h]), s, z0, o1, nh, tb).numpy().reshape(-1, 3, nh).cumsum(-1)
    bl = lambda x: np.corrcoef(x[:, (H >= 5000) & (H < 11000)].mean(1), x[:, H >= 12000].mean(1))[0, 1]
    sr = o[:, :, s:].std(0) / 3; print("3 synthetic sd ratio min/max u,v", sr[:2].min().round(3), sr[:2].max().round(3), "T", sr[2].min().round(3), sr[2].max().round(3), "| T corr 5-11 x 12-18 data", bl(D[~h][:, 2]).round(3), "spliced", bl(o[:, 2]).round(3), "base", bl(B8[:, 0, 2]).round(3))
    # 4 real rows
    p = np.load(sys.argv[1]); mu, yr = p["mu"], p["year"]; assert yr.max() <= 2021; zi = np.digitize(abs(p["lat"]), [30, 50]); f = yr <= 2010; R, Rd = p["t"] - mu, p["td"] - mu
    tb = to_t(fit(R[f].astype(float), Rd[f].astype(float), p["C"], zi[f], H, s)); q = ~f; dd = p["td"][q]; dr8 = p["dr"][q][:, :8]
    jj = torch.as_tensor(rg.integers(0, 8, q.sum())); zz = torch.as_tensor(zi[q]); v0 = np.sqrt(np.stack([np.diag(c) for c in p["C"]])[zi[q]].mean(0)).reshape(3, nh)
    J = [int(abs(H - x).argmin()) for x in (12000, 13000, 14000, 15000, 17000, 18000)]
    def show(nm, lv):
        x = lv - mu[q]; print(f"4 {nm:22s} corr 5-11x12-18 u v T", [round(float(bl(x[:, v])), 2) for v in range(3)], "T zones", [round(float(bl(x[zi[q] == k][:, 2])), 2) for k in range(3)],
            "spread/base 12 13 14 15 17 18", [[round(float(np.sqrt((x[:, v, k] ** 2).mean()) / v0[v, k]), 2) for k in J] for v in range(3)])
    run = lambda tt: anchor_splice_gain(pk(dd), pk(dr8), jj, zz, s, z0, o1, nh, tt).numpy().reshape(-1, 3, nh).cumsum(-1)
    show("data", p["t"][q]); show("now", p["now"][q]); show("patch, M = 8", run(tb))
    only = dict(tb); only["Gb"], only["Go"], only["lam"] = tb["Gb"].clone(), tb["Go"].clone(), tb["lam"].clone(); only["lam"][:, 2] = 1
    for k in ("Gb", "Go"): only[k][:, 2] = 0; only[k][:, 2, :, 2] = w[s:]
    show("patch uv, T taper", run(only))
