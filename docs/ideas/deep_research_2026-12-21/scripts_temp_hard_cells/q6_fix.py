"""Q5 fixes. (1) No training: T only, levels <= 1 km, member values kept, order taken from 100 balloon profiles of OTHER stations (same 30-60 zone, +-45 d, same day/night half by solar time), paired by rank at 1250 m.
(2) No training: cap at 10.5 K/km from 300 m to 1250 m (isotonic, layer mean kept). (3) Training target: departure made statically stable from 500 m, or its shape smoothed below 1 km."""
from common import *
import tomllib, torch
from tempest.generator import train as tr
z = np.load(SC + "/st_T.npz"); X, TT, S, N = z["x"], pd.DatetimeIndex(z["t"]), z["s"], z["names"].tolist(); nh = len(H); I = lambda h: int(np.flatnonzero(H == h)[0]); A = I(1250); LV = np.arange(A); P = [(300, 500), (500, 750), (750, 1000), (1000, 1250)]
fr = {t: frame(t) for t in ("b5", "dev")}; m0 = pd.concat(fr.values()).groupby("station")[["lat", "lon"]].first(); la, lo = (np.array([m0[c].get(n, np.nan) for n in N])[S] for c in ("lat", "lon"))
def day(h, lon): return np.abs((h + lon / 15) % 24 - 14) < 6
yr, doy, dn = TT.year.to_numpy(), TT.dayofyear.to_numpy(), day(TT.hour.to_numpy(), lo); fin = np.isfinite(X[:, :A + 1]).all(1) & np.isfinite(la)
def share(T, lim=10.5): return " ".join("%.3f" % np.nanmean(np.where(np.isfinite(T[..., I(a)] + T[..., I(b)]), (T[..., I(a)] - T[..., I(b)]) / (b - a) * 1000 > lim, np.nan)) for a, b in P)
rk = lambda a: np.argsort(np.argsort(a, 0, kind="stable"), 0, kind="stable")
def reorder(x, c, last, rg):
    out = x.copy(); zt = zone(la)
    for i, r in enumerate(c.itertuples()):
        dd = np.abs((doy - r.doy + 182) % 365 - 182); k = np.flatnonzero(fin & (yr <= last) & (yr >= 2000) & (dd <= 45) & (zt == zone(np.array([r.lat]))[0]) & (dn == bool(day(r.hour, r.lon))) & (S != N.index(r.station)))
        t = X[rg.choice(k, 100, replace=len(k) < 100)][:, :A + 1].astype(float); pair = np.empty(100, int); pair[np.argsort(t[:, A], kind="stable")] = np.argsort(x[i][:, A], kind="stable"); out[i][pair[:, None], LV[None]] = np.take_along_axis(np.sort(x[i][:, :A], 0), rk(t[:, :A]), 0)
    return out
def cap(x, lim=10.5e-3, a=I(300), b=A + 1):
    s = x[..., a:b] + lim * H[a:b]; w = np.gradient(H[a:b]); L = b - a; cs = np.concatenate([np.zeros(s.shape[:-1] + (1,)), np.cumsum(s * w, -1)], -1); cw = np.r_[0, np.cumsum(w)]
    M = np.stack([np.stack([(cs[..., j + 1] - cs[..., i]) / (cw[j + 1] - cw[i]) if j >= i else np.full(s.shape[:-1], np.inf) for j in range(L)], -1) for i in range(L)], -2)   # (.., i, j) block means
    q = np.stack([np.max(np.stack([M[..., i, k:].min(-1) for i in range(k + 1)], -1), -1) for k in range(L)], -1); o = x.copy(); o[..., a:b] = q - lim * H[a:b]; return o
BD = [("0-1 km", H <= 1000), ("300-1000", (H >= 300) & (H <= 1000)), ("1-5 km", (H > 1000) & (H < 5000))]; DF = [(10, 200), (10, 500), (500, 1000), (300, 1250), (1000, 2000)]
def dcr(x, y): return np.stack([fair(x[..., I(b)][..., None] - x[..., I(a)][..., None], y[..., I(b)][:, None] - y[..., I(a)][:, None])[:, 0] for a, b in DF], 1)
for tag, b, last in (("b5", "b5_t59p_b5f", 2018), ("b5", "b5_lr4nf4k_msw3a", 2018), ("dev", "lr4nf4k_msw3a_lqm70s50_sshigh_uv", 2021), ("dev", "lr4nf4k_msw3b_lqm70s50_sshigh_uv", 2021)):
    c = fr[tag]; st = c.station.to_numpy(); x, y = load(tag, b, lev=slice(0, 30)).astype(float), load(tag, tag + "_truth", lev=slice(0, 30)).astype(float); F0, D0 = fair(x, y), dcr(x, y); HH = H[:30]
    print(f"\n{b}: share > 10.5 K/km {P}: truth {share(y)} | members {share(x)}; dry-unstable (> 9.8): truth {share(y, 9.8)} | members {share(x, 9.8)}")
    r1, r2 = reorder(x, c, last, np.random.default_rng(1)), cap(x)
    for n, t in (("re-ordered by other stations' balloons", r1), ("cap 10.5, 300-1250 m", r2), ("re-ordered, then cap", cap(r1))):
        ff, dd = fair(t, y), dcr(t, y); print(f"  {n:40s} share {share(t)} | > 9.8 {share(t, 9.8)}\n      T crps", " | ".join(f"{l} {ch(cm(ff, j[:30]), cm(F0, j[:30]), st)}" for l, j in BD), "\n      crps of T difference", " | ".join(f"{p[0]}-{p[1]} {ch(dd[:, i], D0[:, i], st)}" for i, p in enumerate(DF)))
print("\n== training-target variants (balloon <= 2021 + recipe departure, prob .7)")
c0 = tomllib.load(open("configs/rebuild/gxs_lr4nf4k_s100.toml", "rb")); rg = np.random.default_rng(0); q = np.flatnonzero(np.isfinite(X).all(1) & np.isfinite(la) & (yr >= 2005) & (yr <= 2021)); q = np.sort(rg.choice(q, 40000, replace=False)); Y = X[q].astype(float); nt = 3 * nh; zn = zone(la[q])
t = tr.depart_tables(c0["depart_bank"], ["T"], np.ones(nt), la[q], doy[q].astype(float), nt, var_scale={"T": c0["depart_var_scale"]["T"]}, scale_anom=True, scale_zmax={"T": c0["depart_scale_zmax"]["T"]}, scale_zmin={"T": c0["depart_scale_zmin"]["T"]}, scale_smooth=c0["depart_scale_smooth"])
d = np.cumsum(t["bank"][t["start"][t["key"]] + (rg.random(len(q)) * t["cnt"][t["key"]]).astype(int)][:, 2 * nh:3 * nh].astype(float), 1) * (rg.random(len(q)) < c0["depart_prob"])[:, None]
def adj(T, n2, zm): a = torch.zeros((len(T), nt), dtype=torch.float64); a[:, 2 * nh:] = torch.as_tensor(np.diff(T, axis=1, prepend=0)); return np.cumsum(tr.stab_adjust(a, torch.zeros(nt).double(), torch.ones(nt).double(), 2, nh, n2, zm).numpy()[:, 2 * nh:], 1)
def smooth(d, sg, top=1000., fade=1000.):
    K = np.exp(-.5 * ((H[:, None] - H[None]) / sg) ** 2) * np.gradient(H)[None]; K /= K.sum(1, keepdims=True); s = d @ K.T; mu, ms = d.mean(0), s.mean(0); s = mu + (s - ms) * (d.std(0) / s.std(0)); w = np.clip((top + fade - H) / fade, 0, 1); return d + w * (s - d)
hs = [10, 100, 300, 500, 750, 1000, 1500, 2000, 5000, 8000]; jx = [I(h) for h in hs]; F = lambda a: " ".join("%6.2f" % v for v in a); g = zn * 12 + TT.month.to_numpy()[q] - 1
def wsd(T): e = T - np.stack([T[g == i].mean(0) if (g == i).any() else np.zeros(nh) for i in range(36)])[g]; return e.std(0)
T0 = Y + d; s0 = wsd(T0); print("  heights", F(hs))
for n, T in (("balloon", Y), ("recipe target", T0), ("stab n2 2e-5 zmin 500", adj(T0, 2e-5, 500.)), ("stab n2 1e-7 zmin 500", adj(T0, 1e-7, 500.)), ("stab n2 -2.5e-5 zmin 500", adj(T0, -2.5e-5, 500.)), ("departure smoothed 300 m, sd kept", Y + smooth(d, 300.)), ("departure smoothed 600 m, sd kept", Y + smooth(d, 600.))): print(f"  {n:36s} share {share(T)} | sd / recipe sd {F((wsd(T) / s0)[jx])} | mean change {F((T - T0).mean(0)[jx])}")
