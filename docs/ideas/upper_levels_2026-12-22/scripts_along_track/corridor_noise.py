"""Reference for s1.184: random numbers above 18 km that change along a flight and from launch hour to launch hour, instead of one seed for every anchor.
low(...)  19-34 km: vectors for StratExt.sample's `e`; learned place-dependent fields (kernels4.npz, c4).
high(...) above 34 km: vectors for each F1a draw (keys [seed, 34], [seed, 35], [seed, 36]); one plain kernel .778 exp(-(chord / 1381 km)^.946) (u3) * exp(-hours / 57) (u2).
Both: every anchor's vectors stay iid N(0, 1), so each single column keeps its spread and height links; row 0 (first anchor, first launch hour) is exactly the array the served seed gives, so the pad column does not change.
Usage in the product: predict (mu, sd) at every anchor first, then mix once, then sample. Run this file for its own checks (cwd = repo root)."""
import os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); K0, M = 5, 5; sig = lambda x: 1 / (1 + np.exp(-x))
HIGH = (.778, 1380.691, .946, 57.)
def chord(la, lo):
    la, lo = np.radians(la), np.radians(lo); x = np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)]
    return 6371. * np.sqrt(np.maximum(((x[:, None] - x[None])**2).sum(-1), 0))
def load(): return dict(np.load(os.path.join(HERE, "kernels4.npz")))
def features(la, doy, lsd):
    s, p = np.sin(np.radians(la)), doy * 2 * np.pi / 365.2425
    return np.c_[la / 60, np.abs(la) / 60, np.cos(np.radians(3 * la)), np.cos(p) * s, np.sin(p) * s, np.cos(2 * p), np.sin(2 * p), lsd]
def weights(k, F):                                             # (anchors, fields + 1, modes); the last field is never shared
    x = (F - k["mu"]) / k["sg"]; h = x @ k["f_0_weight"].T + k["f_0_bias"]; h = h * sig(h); y = (h @ k["f_2_weight"].T + k["f_2_bias"]).reshape(len(F), K0 + M + 1, 8) @ k["g"] + k["b"]
    y = np.exp(y - y.max(1, keepdims=True)); return y / y.sum(1, keepdims=True)
def low_cov(k, la, lo, hours, doy, lsd):                       # (modes, anchors, anchors)
    c = np.maximum(chord(la, lo), 1e-2); H = np.maximum(np.abs(hours[:, None] - hours[None]), 1e-3); dh = hours[:, None] - hours[None]; dl = np.abs(la[:, None] - la[None]) * 111.2; dn = np.radians((lo[:, None] - lo[None] + 180) % 360 - 180)
    K = [np.exp(-(c / np.exp(k["L"][i]))**(2 * sig(k["p"][i])) - (dl / np.exp(k["M"][i]))**2 - (H / np.exp(k["t"][i]))**(2 * sig(k["r"][i]))) for i in range(K0)]
    K += [np.cos((i + 1) * dn - k["wo"][i] * dh / 24) * np.exp(-(dl / np.exp(k["wM"][i]))**2 - np.abs(dh) / np.exp(k["wt"][i]) - (c / np.exp(k["wL"][i]))**2) for i in range(M)]
    w = np.sqrt(weights(k, features(la, doy, lsd))); C = np.einsum("akm,bkm,kab->mab", w[:, :-1], w[:, :-1], np.array(K)); i = np.arange(len(la)); C[:, i, i] = 1.; return C
def mix(C, z): return np.einsum("...ab,bn...->an...", np.linalg.cholesky(C + 1e-9 * np.eye(C.shape[-1])), z)
def low(k, Lg, la, lo, hours, doy, lsd, n, seed):
    """Lg: the served global height-link factor (StratExt.L); lsd: log predicted spread, member mean, (anchors, 36: u, v, T at 19-30 km). -> (anchors, n, 42)"""
    Q = np.linalg.solve(Lg, k["V"] * np.sqrt(k["lam"])); u, _, vt = np.linalg.svd(Q); Q = u @ vt; A = len(la); z = np.stack([np.random.default_rng(seed if a == 0 else [seed, 1184, a]).standard_normal((n, len(Q))) for a in range(A)]) @ Q
    L = np.linalg.cholesky(low_cov(k, la, lo, hours, doy, lsd) + 1e-9 * np.eye(A)); e = np.einsum("mab,bnm->anm", L, z) @ Q.T; e[0] = np.random.default_rng(seed).standard_normal((n, len(Q))); return e
def high(key, shape, la, lo, hours):
    """key: the served seed list, e.g. [seed, 34]. -> (anchors, *shape)"""
    s, L, p, tau = HIGH; A = len(la); C = s * np.exp(-(chord(la, lo) / L)**p - np.abs(hours[:, None] - hours[None]) / tau); C[np.arange(A), np.arange(A)] = 1.; z = np.stack([np.random.default_rng(list(key) + ([] if a == 0 else [1184, a])).standard_normal(shape) for a in range(A)])
    e = np.einsum("ab,b...->a...", np.linalg.cholesky(C), z); e[0] = z[0]; return e, C
if __name__ == "__main__":
    import sys, time; sys.path.insert(0, os.getcwd()); from tempest.output import strat_ext as se
    ext = se.StratExt("models/global/strat_v2_fit2021_sd3") if not hasattr(se, "load") else se.load("models/global/strat_v2_fit2021_sd3"); k = load(); A, n = 8, 4000; rng = np.random.default_rng(3)
    la = np.linspace(28, 52, A); lo = np.linspace(-80, -10, A); hr = np.r_[0, 0, 0, 0, 6, 12, 24, 48.]; doy = np.full(A, 15.) + hr / 24
    sd = np.exp(rng.normal(0, .1, (A, 36))) * np.exp(k["mu"][7:]); t = time.time(); e = low(k, ext.L, la, lo, hr, doy, np.log(sd), n, 7); print("seconds", round(time.time() - t, 2))
    print("first anchor identical to the served draw:", np.array_equal(e[0], np.random.default_rng(7).standard_normal((n, 42))))
    print("column mean / sd / largest off-diagonal link at each anchor:", np.abs(e.mean(1)).max().round(3), e.std(1).min().round(3), e.std(1).max().round(3), max(np.abs(np.corrcoef(x.T) - np.eye(42)).max() for x in e).round(3), "(sampling error", round(4 / n**.5, 3), ")")
    Q = np.linalg.solve(ext.L, k["V"] * np.sqrt(k["lam"])); print("Q orthogonal to", np.abs(Q @ Q.T - np.eye(42)).max().round(4)); C = low_cov(k, la, lo, hr, doy, np.log(sd)); print("smallest eigenvalue", np.linalg.eigvalsh(C).min().round(4))
    z = e @ ext.L.T; W = k["V"]**2 * k["lam"]; W = W / W.sum(1, keepdims=True); want = np.einsum("jm,mab->jab", W, C); got = np.array([np.corrcoef(z[:, :, j]) for j in range(42)]); print("link between anchors, drawn minus asked, largest:", np.abs(got - want).max().round(3)); print("links to the first anchor, u 24 km:", want[5, 0].round(2), "T 30 km:", want[28 + 11, 0].round(2))
    h, C = high([7, 34], (n, 21), la, lo, hr); print("above 34 km: first identical", np.array_equal(h[0], np.random.default_rng([7, 34]).standard_normal((n, 21))), "links drawn minus asked", max(np.abs(np.corrcoef(h[:, :, j]) - C).max() for j in range(21)).round(3)); print("links to the first anchor:", C[0].round(2))
    o = low(k, ext.L, la[:1], lo[:1], hr[:1], doy[:1], np.log(sd[:1]), 50, 7); print("one anchor identical:", np.array_equal(o[0], np.random.default_rng(7).standard_normal((50, 42))))
