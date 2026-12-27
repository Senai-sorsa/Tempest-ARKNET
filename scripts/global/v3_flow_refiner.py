"""V3 s1.102a (2026-12-19, Gemini 48h plan 2.8): few-step residual flow-matching (rectified flow) refiner on top of a trained generator.
Works in bench space (physical u, v, T at the 44 bench heights = 132 dims), conditioned on the ensemble-mean profile mu only:
  x0 = (member - mu) / sd   (the generator's own residual)      x1 = (truth - mu) / sd   (the sonde's residual)
  v(x_t, t, mu) learns E[x1 - x0 | x_t, t, mu] on x_t = (1 - t) x0 + t x1 (independent pairs given mu); sampling = n Euler steps from x0.
So it can move the residual distribution (spread, skew, vertical structure, and the mean via E[x1]) wherever the generator is off.
Training pairs: <= 2021 balloon rows of the training set (fit years only): K lr4nf draws give mu, one more draw gives x0.
  build  BASE [--n 150000] [--k 32] [--ptag P] -> data/kit/v3/flow/pairs_BASE[P].npz (fit takes --ptag too)      (models/rebuild/BASE.pt; GPU if present)
  fit    BASE [--steps 20000] [--tag T]    -> models/rebuild/frf_BASE[T].pt          (val = 2021 rows, best val kept)
  apply  BASE [--steps-ode 4] [--tag T] [--bench B]  -> data/kit/rebuild/B_frf{n}[T].npz and b5_ (bench B default BASE)
  build-b5 BASE [--ptag _b5]  (v2) pairs from the b5 bench (2019-21, out of sample like DEV): every member paired with its case's sonde,
           NaN truth cells filled along height for the input and masked out of the loss
  fit options (v2): --w 512 --depth 4 --nocond (condition on nothing; stored in the checkpoint, apply reads them)
                   --center: shift x1 so its train mean equals x0's (shape-only refiner, no mean correction learned)
Never overwrites.  --test: self-check only."""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np, torch, torch.nn as nn

KIT = os.path.join(ROOT, "data", "kit", "rebuild"); FD = os.path.join(ROOT, "data", "kit", "v3", "flow")
DATA = os.path.join(ROOT, "data", "train", "rebuild_balloon_ft_uvrhT1kdb_ee_tfs_tfd25_ple16_ix_tle.npz")
VARS = ("u", "v", "T"); D = 132
dev = "cuda" if torch.cuda.is_available() else "cpu"


class Net(nn.Module):
    def __init__(self, d=D, w=512, depth=4):
        super().__init__()
        L = [nn.Linear(2 * d + 16, w), nn.SiLU()]
        for _ in range(depth - 1):
            L += [nn.Linear(w, w), nn.SiLU()]
        self.f = nn.Sequential(*L, nn.Linear(w, d))
        nn.init.zeros_(self.f[-1].weight); nn.init.zeros_(self.f[-1].bias)   # starts as the identity map (v = 0)
        self.register_buffer("fr", torch.arange(1, 9).float() * np.pi)

    def forward(self, x, t, c):
        te = torch.cat([torch.sin(t[:, None] * self.fr), torch.cos(t[:, None] * self.fr)], 1)
        return self.f(torch.cat([x, c, te], 1))


@torch.no_grad()
def integrate(net, x0, c, n):
    x = x0.clone()
    for i in range(n):
        x = x + net(x, torch.full((len(x),), i / n, device=x.device), c) / n
    return x


def fm_loss(net, x0, x1, c, m=None):
    t = torch.rand(len(x0), device=x0.device)
    xt = (1 - t[:, None]) * x0 + t[:, None] * x1
    e = (net(xt, t, c) - (x1 - x0)) ** 2
    return e.mean() if m is None else (e * m).sum() / m.sum()


def selftest():
    torch.manual_seed(0)
    class V(nn.Module):
        def forward(self, x, t, c): return c                 # constant velocity c: x1 = x0 + c exactly with any n
    x0 = torch.randn(5, 3); c = torch.randn(5, 3)
    assert torch.allclose(integrate(V(), x0, c, 4), x0 + c, atol=1e-6)
    net = Net(d=3, w=32, depth=2)
    assert torch.allclose(integrate(net, x0, torch.cat([c], 1), 4), x0)   # zero-init last layer = identity
    opt = torch.optim.Adam(net.parameters(), 3e-3)                 # learn a shift of +2 conditioned on nothing useful
    for _ in range(600):
        a = torch.randn(256, 3); l = fm_loss(net, a, a + 2.0, torch.zeros(256, 3)); opt.zero_grad(); l.backward(); opt.step()
    y = integrate(net, torch.randn(2000, 3), torch.zeros(2000, 3), 4)
    assert abs(float(y.mean()) - 2.0) < 0.15 and abs(float(y.std()) - 1.0) < 0.15, (float(y.mean()), float(y.std()))
    m = torch.zeros(4, 3); m[:, 0] = 1                              # masked loss only sees column 0
    a = torch.randn(4, 3); b = a.clone(); b[:, 1:] += 99
    assert torch.allclose(fm_loss(Net(d=3, w=8, depth=1), a, b, a, m), fm_loss(Net(d=3, w=8, depth=1), a[:, :1].repeat(1, 3), b[:, :1].repeat(1, 3), a, None))
    print("v3_flow_refiner selftest ok")


def uvT(phys):
    """(..., 179) physical -> (..., 132) u, v, T at the 44 heights (PROFILE order u, v, RH, T)."""
    from tempest.generator.sample import PROFILE
    n = 44
    return np.concatenate([phys[..., PROFILE.index(v) * n:(PROFILE.index(v) + 1) * n] for v in VARS], -1)


def build(base, n, k, ptag):
    from tempest.generator.sample import Sampler, to_physical
    f = os.path.join(FD, f"pairs_{base}{ptag}.npz"); assert not os.path.exists(f), f"{f} exists"
    os.makedirs(FD, exist_ok=True)
    z = np.load(DATA); b = np.load(str(z["base_npz"]))
    yr = b["year"]; ok = (yr <= 2021) & (b["fill_top_idx"].min(1) >= 43)
    idx = np.sort(np.random.default_rng(0).choice(np.flatnonzero(ok), n, replace=False))
    smp = Sampler(os.path.join(ROOT, "models", "rebuild", base + ".pt"), device=dev)
    assert smp.cond_names is None or list(smp.cond_names) == list(z["cond_names"]), "cond schema mismatch"
    torch.manual_seed(0)
    mu = np.empty((n, D), np.float32); s = np.empty((n, D), np.float32)
    B = 2048
    for j in range(0, n, B):
        c = z["cond"][idx[j:j + B]]
        y = uvT(to_physical(smp(np.repeat(c, k + 1, 0)))).reshape(len(c), k + 1, D)
        mu[j:j + B] = y[:, :k].mean(1); s[j:j + B] = y[:, k]
    tr = uvT(to_physical(b["target"][idx])).astype(np.float32)
    np.savez(f, idx=idx, year=yr[idx], mu=mu, s=s, y=tr, k=k)
    r = tr - mu; print(f"wrote {f}: n {n}, k {k}; truth-mu sd T(10m) {r[:, 88].std():.2f} vs member-mu {(s - mu)[:, 88].std():.2f}, "
                      f"mean |bias| {np.abs(r.mean(0)).mean():.3f}")


def build_b5(base, ptag):
    import pandas as pd, rebuild_bench as RB, earthgram_global as EG
    from v3_simschaake import fill_h
    f = os.path.join(FD, f"pairs_{base}{ptag}.npz"); assert not os.path.exists(f), f"{f} exists"
    os.makedirs(FD, exist_ok=True); H = EG.heights()
    cb = pd.read_csv(os.path.join(RB.OUT, "b5_cases.csv")); assert cb.year.max() <= 2021
    yb = np.load(os.path.join(KIT, "b5_truth.npz")); zb = np.load(os.path.join(KIT, f"b5_{base}.npz"))
    assert list(yb["case"]) == list(zb["case"]) == cb.case.tolist()
    X = np.concatenate([zb[v].astype(np.float32) for v in VARS], -1)                 # (C, M, 132)
    Yr = np.concatenate([yb[v].astype(np.float32) for v in VARS], -1)
    Yf = np.concatenate([fill_h(yb[v].astype(float), H) for v in VARS], -1).astype(np.float32)
    ok = np.isfinite(X).all((1, 2)) & np.isfinite(Yf).all(1); C, M = X[ok].shape[:2]
    mu = X[ok].mean(1)
    rep = lambda a: np.repeat(a, M, 0)
    np.savez(f, year=rep(cb.year.to_numpy()[ok]), case=rep(cb.case.to_numpy()[ok]), mu=rep(mu), s=X[ok].reshape(-1, D), y=rep(Yf[ok]),
             m=rep(np.isfinite(Yr[ok]).astype(np.float32)), k=M)
    print(f"wrote {f}: {C} b5 cases x {M} members; truth cells finite {np.isfinite(Yr[ok]).mean():.3f}")


def stats(p):
    r = p["y"] - p["mu"]; m = p["mu"]
    return dict(sd=r.std(0) + 1e-3, cm=m.mean(0), cs=m.std(0) + 1e-3)


def fit(base, steps, tag, ptag, w=512, depth=4, nocond=False, center=False):
    f = os.path.join(ROOT, "models", "rebuild", f"frf_{base}{tag}.pt"); assert not os.path.exists(f), f"{f} exists"
    p = {k: v for k, v in np.load(os.path.join(FD, f"pairs_{base}{ptag}.npz"), allow_pickle=True).items() if v.dtype != object}   # own file; b5 pairs carry an object case column
    st = stats(p); T = lambda a: torch.as_tensor(a, dtype=torch.float32, device=dev)
    x0 = T((p["s"] - p["mu"]) / st["sd"]); x1 = T((p["y"] - p["mu"]) / st["sd"]); c = T((p["mu"] - st["cm"]) / st["cs"])
    m = T(p["m"]) if "m" in p else None
    if nocond:
        c = torch.zeros_like(c)
    va = torch.as_tensor(p["year"] == 2021, device=dev)
    tr = torch.nonzero(~va).flatten(); vi = torch.nonzero(va).flatten()
    if center:
        x1 = x1 - x1[~va].mean(0) + x0[~va].mean(0)
    torch.manual_seed(0); net = Net(w=w, depth=depth).to(dev)
    opt = torch.optim.AdamW(net.parameters(), 1e-3, weight_decay=1e-4); sch = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps)
    best, bs = 1e9, None
    for it in range(1, steps + 1):
        b = tr[torch.randint(len(tr), (1024,), device=dev)]
        l = fm_loss(net, x0[b], x1[b], c[b], None if m is None else m[b]); opt.zero_grad(); l.backward(); opt.step(); sch.step()
        if it % 1000 == 0:
            torch.manual_seed(it)
            with torch.no_grad():
                lv = float(np.mean([float(fm_loss(net, x0[vi[j:j + 8192]], x1[vi[j:j + 8192]], c[vi[j:j + 8192]], None if m is None else m[vi[j:j + 8192]])) for j in range(0, len(vi), 8192)]))
            if lv < best:
                best, bs = lv, {k: v.detach().cpu().clone() for k, v in net.state_dict().items()}
            print(f"step {it} train {float(l):.4f} val {lv:.4f}", flush=True)
    torch.save({"state": bs, "stats": st, "val": best, "w": w, "depth": depth, "nocond": nocond, "center": center}, f); print(f"wrote {f} (best val {best:.4f})")


def apply(base, n, tag, bench):
    ck = torch.load(os.path.join(ROOT, "models", "rebuild", f"frf_{base}{tag}.pt"), weights_only=False)
    net = Net(w=ck.get("w", 512), depth=ck.get("depth", 4)).to(dev); net.load_state_dict(ck["state"]); net.eval(); st = ck["stats"]
    for pre in ("", "b5_"):
        src = os.path.join(KIT, f"{pre}{bench}.npz"); out = os.path.join(KIT, f"{pre}{bench}_frf{n}{tag}.npz")
        if not os.path.exists(src) or os.path.exists(out):
            print("skip", out); continue
        z = np.load(src); X = np.concatenate([z[v].astype(np.float32) for v in VARS], -1)       # (cases, M, 132)
        okc = np.isfinite(X).all((1, 2)); Y = X.copy()
        mu = X[okc].mean(1, keepdims=True); C, M = X[okc].shape[:2]
        x0 = torch.as_tensor(((X[okc] - mu) / st["sd"]).reshape(-1, D), device=dev)
        c = torch.as_tensor(np.repeat((mu[:, 0] - st["cm"]) / st["cs"], M, 0), device=dev)
        if ck.get("nocond"):
            c = torch.zeros_like(c)
        x1 = torch.cat([integrate(net, x0[j:j + 65536], c[j:j + 65536], n) for j in range(0, len(x0), 65536)]).cpu().numpy()
        Y[okc] = mu + x1.reshape(C, M, D) * st["sd"]
        np.savez_compressed(out, case=z["case"], **{v: Y[..., i * 44:(i + 1) * 44].astype(z[v].dtype) for i, v in enumerate(VARS)})
        d = Y[okc] - X[okc]
        print(f"wrote {out}: mean shift u/v/T {[round(float(d[..., i*44:(i+1)*44].mean()), 3) for i in range(3)]}, "
              f"spread ratio u/v/T {[round(float(Y[okc][..., i*44:(i+1)*44].std(1).mean() / X[okc][..., i*44:(i+1)*44].std(1).mean()), 3) for i in range(3)]}")


def main():
    selftest()
    if "--test" in sys.argv or len(sys.argv) < 3:
        return
    arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    cmd, base = sys.argv[1], sys.argv[2]
    if cmd == "build":
        build(base, int(arg("--n", "150000")), int(arg("--k", "32")), arg("--ptag", ""))
    elif cmd == "fit":
        fit(base, int(arg("--steps", "20000")), arg("--tag", ""), arg("--ptag", ""), int(arg("--w", "512")), int(arg("--depth", "4")), "--nocond" in sys.argv, "--center" in sys.argv)
    elif cmd == "build-b5":
        build_b5(base, arg("--ptag", "_b5"))
    elif cmd == "apply":
        apply(base, int(arg("--steps-ode", "4")), arg("--tag", ""), arg("--bench", base))


if __name__ == "__main__":
    main()
