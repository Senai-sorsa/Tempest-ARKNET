"""Variants that need more than a switch. Usage: nets2.py <variant> <fold>. Folds, rows and training length are those of nets.py.
state<L>  : base inputs + 12 numbers for the state of the stratosphere, seen by the OTHER stations' balloons up to L days before launch:
            mean u anomaly near the equator (|lat| < 12) at 20, 23, 26, 30 km over 40 days; u at 26, 30 and T at 26, 30 km in 55-75 N and in 50-90 S over 10 days.
mix       : two Gaussians per height with one shared weight per profile (disturbed / undisturbed), closed-form CRPS loss.
RULE (before the run): pass = CRPS of u at 23-34 km at least 2 % better than base over the six left-out blocks, 95 % interval (blocks of 1 year) clear of 0, no other variable/height band worse by > 0.3 %.
Breakthrough = 5 % or more. Only grp 0/1 balloons (never the judged station) make the state; climatology for anomalies is fitted on training rows only."""
from nets import *
HS = {"eq": [("u", 20), ("u", 23), ("u", 26), ("u", 30)], "N": [("u", 26), ("u", 30), ("T", 26), ("T", 30)], "S": [("u", 26), ("u", 30), ("T", 26), ("T", 30)]}
BOX = {"eq": (-12, 12, 40), "N": (55, 75, 10), "S": (-90, -50, 10)}
def basis(i):
    w = 2 * np.pi * M["doy"][i] / 365.25; s = np.sin(np.radians(M["lat"][i])); lo = np.radians(M["lon"][i])
    a = [np.ones(len(i)), np.cos(w), np.sin(w), np.cos(2 * w), np.sin(2 * w)]; b = [np.ones(len(i)), s, s * s, np.cos(lo), np.sin(lo)]; return np.stack([p * q for p in a for q in b], 1)
def state(tr, lag):
    """daily table (days, 12), trailing means ending `lag` days before"""
    day = M["time"].astype("datetime64[D]").astype(int); d0 = day.min(); nd = day.max() - d0 + 1; out = []; src = np.flatnonzero((M["grp"] <= 1) & (M["yr"] <= 2021)); trm = np.zeros(len(day), bool); trm[tr] = True
    for bx, L in HS.items():
        a, b, win = BOX[bx]; q = src[(M["lat"][src] >= a) & (M["lat"][src] <= b)]; B = basis(q)
        for v, h in L:
            y = get(v, q, [int(np.flatnonzero(H == h * 1000)[0])])[:, 0].astype(float); ok = np.isfinite(y); f = ok & trm[q]; co = np.linalg.solve(B[f].T @ B[f] + 5 * np.eye(B.shape[1]), B[f].T @ y[f]); r = y - B @ co
            s = np.bincount(day[q][ok] - d0, r[ok], nd); n = np.bincount(day[q][ok] - d0, minlength=nd); cs, cn = np.r_[0, np.cumsum(s)], np.r_[0, np.cumsum(n)]
            e = np.clip(np.arange(nd) - lag + 1, 0, nd); g = np.clip(e - win, 0, nd); out.append((cs[e] - cs[g]) / (cn[e] - cn[g] + 3))     # shrinks to 0 when few balloons
    return np.stack(out, 1).astype("f4"), day - d0
def A_(m, s): z = m / s; n = torch.distributions.Normal(0.0, 1.0); return 2 * s * torch.exp(n.log_prob(z)) + m * (2 * n.cdf(z) - 1)
def crps_mix(m, s, w, y):
    """m, s (n, k, 2), w (n, 1, 2)"""
    t = (w * A_(y[..., None] - m, s)).sum(-1); c = 0
    for i in range(2):
        for j in range(2): c = c + w[..., i] * w[..., j] * A_(m[..., i] - m[..., j], torch.sqrt(s[..., i] ** 2 + s[..., j] ** 2))
    return t - .5 * c
def fit_mix(X, Y, X2, epochs=20, bs=4096, lr=2e-3):
    torch.manual_seed(0); xm, xs = X.mean(0), np.maximum(X.std(0), 1e-3); rm, rs = np.nanmean(Y, 0), np.nanstd(Y, 0); k = Y.shape[1]
    A = torch.tensor((X - xm) / xs); B = torch.tensor(np.nan_to_num((Y - rm) / rs)); W = torch.tensor(np.isfinite(Y)); L, n = [], X.shape[1]
    for _ in range(3): L += [torch.nn.Linear(n, 256), torch.nn.SiLU()]; n = 256
    net = torch.nn.Sequential(*L, torch.nn.Linear(n, 4 * k + 1)); opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-4); sch = torch.optim.lr_scheduler.OneCycleLR(opt, lr, total_steps=epochs * (len(A) // bs))
    def head(o): m = torch.stack([o[:, :k], o[:, k:2 * k]], -1); s = torch.exp(torch.stack([o[:, 2 * k:3 * k], o[:, 3 * k:4 * k]], -1).clamp(-6, 3)); p = torch.sigmoid(o[:, -1:] - 1); return m, s, torch.stack([1 - p, p], -1)
    for ep in range(epochs):
        p = torch.randperm(len(A))
        for j in range(len(A) // bs): b = p[j * bs:(j + 1) * bs]; opt.zero_grad(); c = crps_mix(*head(net(A[b])), B[b]); ((c * W[b]).sum() / W[b].sum()).backward(); opt.step(); sch.step()
    with torch.no_grad(): o = [head(net(torch.tensor((X2[i:i + 20000] - xm) / xs))) for i in range(0, len(X2), 20000)]
    m, s, w = (torch.cat([a[q] for a in o]).numpy() for q in range(3)); return m * rs[:, None] + rm[:, None], s * rs[:, None], w
if __name__ == "__main__":
    var, f = sys.argv[1], int(sys.argv[2]); t0 = time.time(); out = os.path.join(os.environ["S34"], f"p_{var}_{f}.npz"); tr, te = split(f); X, Y = xy(tr); X2, Y2 = xy(te); extra = {}
    if var.startswith("state"):
        S, dd = state(tr, int(var[5:])); X, X2 = np.c_[X, S[dd[tr]]], np.c_[X2, S[dd[te]]]; mu, sd = fit(X, Y)(X2); c = crps_g(Y2, mu, sd)
    else:
        m, s, w = fit_mix(X, Y, X2); T = torch.tensor; c = crps_mix(T(m), T(s), T(w), T(np.nan_to_num(Y2))).numpy(); c[~np.isfinite(Y2)] = np.nan; mu = (m * w).sum(-1); sd = np.sqrt(((s ** 2 + m ** 2) * w).sum(-1) - mu ** 2); extra = dict(m=m.astype("f4"), s=s.astype("f4"), w=w.astype("f4"))
    np.savez(out, i=te, mu=mu.astype("f4"), sd=sd.astype("f4"), crps=c.astype("f4"), **extra)
    print(var, f, len(tr), len(te), "crps", " ".join(f"{v}{b} {np.nanmean(c[:, cols(v, b)]):.3f}" for v in VARS for b in BAND), f"{time.time()-t0:.0f}s", flush=True)
