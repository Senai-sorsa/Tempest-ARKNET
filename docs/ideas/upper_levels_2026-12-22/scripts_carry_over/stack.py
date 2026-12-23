"""Part 2, C: the extra inputs added ON TOP of the shipped strat_v2_fit2021 (small correction net: mean shift and log-sd change in units of the shipped sd). Fit: far stations 1991-2018 only, real balloon tops.
PASS (set before running), against the shipped chain on b5 (2019-21; note the shipped net itself saw 2019-20 at other stations): pooled 19-30 km CRPS of u or T >= 5 % lower at 50-90 lat (V) or 0-25 lat (L), station CI < 0,
  AND better than the control R0 (same correction net without extra inputs), AND no variable x band pooled over all stations worse by > 1 % with CI > 0. DEV 2022-23 is a look only.
Usage: stack.py <letters|0> [seed] -> CACHE/net_R<v>_<seed>.npz ; letters as in nets.py (V L W)."""
from nets import *
def fitc(X, Zt, seed, width=128, epochs=15, bs=4096, lr=2e-3):
    torch.manual_seed(seed); xm, xs = X.mean(0), np.maximum(X.std(0), 1e-3); k = Zt.shape[1]; A = torch.tensor((X - xm) / xs); B = torch.tensor(np.nan_to_num(Zt).astype("f4")); W = torch.tensor(np.isfinite(Zt))
    net = torch.nn.Sequential(torch.nn.Linear(X.shape[1], width), torch.nn.SiLU(), torch.nn.Linear(width, width), torch.nn.SiLU(), torch.nn.Linear(width, 2 * k)); torch.nn.init.zeros_(net[-1].weight); torch.nn.init.zeros_(net[-1].bias)
    S = epochs * (len(A) // bs); opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-2); sch = torch.optim.lr_scheduler.OneCycleLR(opt, lr, total_steps=S)
    for ep in range(epochs):
        p = torch.randperm(len(A))
        for j in range(len(A) // bs):
            b = p[j * bs:(j + 1) * bs]; o = net(A[b]); c = crps_t(o[:, :k], o[:, k:].clamp(-2, 2), B[b]); opt.zero_grad(); ((c * W[b]).sum() / W[b].sum()).backward(); opt.step(); sch.step()
    def pred(X2):
        with torch.no_grad(): o = torch.cat([net(torch.tensor((X2[i:i + 20000] - xm) / xs)) for i in range(0, len(X2), 20000)]).numpy()
        return o[:, :k], np.exp(np.clip(o[:, k:], -2, 2))
    return pred
def ship(X):
    q = [EXT.predict(X[i:i + 20000]) for i in range(0, len(X), 20000)]; return np.concatenate([a for a, _ in q]).astype("f4"), np.concatenate([b for _, b in q]).astype("f4")
if __name__ == "__main__":
    v = sys.argv[1]; seed = int(sys.argv[2]) if len(sys.argv) > 2 else 0; t0 = time.time(); out = f"{CACHE}/net_R{v}_{seed}.npz"; assert not os.path.exists(out); L = v.replace("0", "")
    F = big("fit", False); wd = F["A"][:, :3, 2:6].reshape(len(F["t"]), -1); m = np.isfinite(wd).all(1); X = inputs(L, F["lat"], F["lon"], F["t"], F["elev"], split_top(F["A"]), wd)[m]
    Y = (F["A"][:, :3, 9:] - F["A"][:, :3, 8:9]).reshape(len(m), -1)[m]; F = wd = None; mu, sd = ship(X[:, :21]); Zt = np.clip((Y - mu) / sd, -8, 8); Y = mu = sd = None
    p = fitc(X, Zt, seed); X = Zt = None; R = {}
    for nm in ("b5", "dev"):
        c, XX, tp, ot, oe, B = cases(nm, "a"); n, M = len(c), 100; r = lambda x: np.repeat(np.asarray(x), M); iw = [int(np.flatnonzero(H == h)[0]) for h in (12000, 13000, 14000, 15000)]
        w = np.stack([XX[k][:, :, iw] for k in VARS], 2).reshape(n * M, 12); XX = None
        x = inputs(L, r(c.lat).astype(float), r(c.lon).astype(float), r(c.t), r(c.elev_), {k: tp[k].reshape(n * M, 3) for k in VARS}, w); mu, sd = ship(x[:, :21]); dm, ds = p(x); base = np.stack([tp[k][:, :, 2] for k in VARS], 2).reshape(n * M, 3)[:, :, None]
        R[f"{nm}_a_mu"], R[f"{nm}_a_sd"] = ((mu + sd * dm).reshape(-1, 3, E) + base).reshape(n, M, 3, E).astype("f4"), (sd * ds).reshape(n, M, 3, E).astype("f4")
    np.savez(out, **R); print("R" + v, seed, f"{time.time()-t0:.0f}s")
