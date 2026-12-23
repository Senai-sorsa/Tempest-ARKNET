"""Part 2, experiment family C/D: which extra inputs should the layer above 18 km get? Fit: far stations 1991-2018 only (same station rule as strat_v2). All variants: same small net (2 x 256, CRPS loss), same rows, same seed.
PASS (set before running), chain on b5 (2019-21, seed a members) against `base`: pooled CRPS of u or T over 19-30 km at 50-90 lat (vortex) or 0-25 lat (QBO) at least 5 % lower with station CI < 0,
  and no variable x band (19-22, 23-26, 27-30, 32-34) pooled over all stations worse by > 1 % with CI > 0. DEV 2022-23 is a look only.
Variants (letters add up): base = the shipped 21 inputs; V = polar-cap 50 hPa T anomaly of the hemisphere (5-day mean ending 2 days before, the recipe's own timing; 10-day mean ending 15 and 45 days before) + AO/AAO same timing;
 Q = equatorial wind at 70 50 40 30 20 15 10 hPa, same month as the qbo30/qbo50 inputs of today; L = qbo30 / qbo50 of 2, 4 ... 14 months before (known in every year, stands in for the missing upper levels); W = own u v T at 12-15 km; N = top 16-18 removed (direct; absolute targets); J = noise on the top inputs while training (3 m/s, 1.5 K).
Index files were cut to <= 2023 before reading. Usage: nets.py <letters|base> [seed] -> CACHE/net_<v>_<seed>.npz (mu, sd on b5 / dev members and on the balloon's own top) """
from co import *
import torch, time
from tempest.output.strat_ext import features
torch.set_num_threads(2)
def _ser(f):
    x = pd.read_fwf(f, widths=[4, 3, 3, 7], header=None, names=["y", "m", "d", "v"]); x = x[x.v > -90]; return pd.Series(x.v.to_numpy(float), pd.to_datetime(dict(year=x.y, month=x.m, day=x.d))).asfreq("D")
def tables():
    d = pd.read_csv(f"{CACHE}/co_vx_le2023.csv", parse_dates=["date"]).set_index("date").asfreq("D"); assert d.index.year.max() <= 2023; doy = np.minimum(d.index.dayofyear, 365); out = {}
    for h, c in zip("NS", ("T50_NH", "T50_SH")):
        f = d.index.year <= 2018; cl = d[c][f].groupby(doy[f]).mean(); cl = pd.concat([cl.iloc[-15:], cl, cl.iloc[:15]]).rolling(31, center=True).mean().iloc[15:-15]; a = d[c] - cl.reindex(doy).to_numpy()
        am = _ser(f"{CACHE}/co_{'ao' if h == 'N' else 'aao'}_le2023.txt").reindex(d.index)
        out[h] = pd.DataFrame({"v5": a.rolling(5, min_periods=3).mean().shift(2), "v15": a.rolling(10, min_periods=8).mean().shift(15), "v45": a.rolling(10, min_periods=8).mean().shift(45), "am": am.rolling(5, min_periods=3).mean().shift(2)}).fillna(0)
    r, y = {}, 0   # Singapore monthly wind, file ends 2021-11: December 2021 repeats November; no DEV score for Q
    for ln in open(f"{CACHE}/co_sing_le2023.txt"):
        p = ln.split()
        if len(p) == 1: y = int(p[0])
        elif len(p) > 1 and p[0] != "hPa" and int(p[0]) in (10, 15, 20, 30, 40, 50, 70): r.update({(pd.Timestamp(y, m + 1, 1), int(p[0])): float(a) / 10 for m, a in enumerate(p[1:])})
    q = pd.Series(r).unstack().sort_index(); assert q.index.year.max() <= 2023; q.loc[pd.Timestamp(2021, 12, 1)] = q.loc[pd.Timestamp(2021, 11, 1)]
    from tempest.ingest.indices import load; x = load()[["qbo30", "qbo50"]]; x = x[x.index.year <= 2023]; lag = pd.concat([x.shift(k) for k in (2, 4, 6, 8, 10, 12, 14)], axis=1); return out, q.interpolate(axis=1, limit_direction="both"), lag
VT, QT, LT = tables()
def extra(v, lat, t, wide):
    t = pd.DatetimeIndex(t); L = []
    if "V" in v:
        a = VT["N"].reindex(t.normalize()).to_numpy(); b = VT["S"].reindex(t.normalize()).to_numpy(); x = np.where((lat >= 0)[:, None], a, b); L += [x, x * np.clip((np.abs(lat) - 20) / 40, 0, 1)[:, None]]
    if "Q" in v: q = QT.reindex(t.to_period("M").to_timestamp()).to_numpy(); L += [q, q * np.exp(-(lat / 15) ** 2)[:, None]]
    if "L" in v: q = LT.reindex(t.to_period("M").to_timestamp()).to_numpy(); L += [q, q * np.exp(-(lat / 15) ** 2)[:, None]]
    if "W" in v: L.append(wide)
    return L
def inputs(v, lat, lon, t, elev, top, wide):
    X = features(lat, lon, t, elev, top, SE.qbo_at(TAB, t))
    if "N" in v: X = np.delete(X, np.s_[10:19], 1)
    return np.concatenate([X, *extra(v, np.asarray(lat, float), t, wide)], 1).astype("f4")
def crps_t(mu, ls, y):
    s = torch.exp(ls); z = (y - mu) / s; n = torch.distributions.Normal(0., 1.); return s * (z * (2 * n.cdf(z) - 1) + 2 * torch.exp(n.log_prob(z)) - 0.5641896)
def fit(X, Y, noise=None, seed=0, width=256, depth=2, epochs=20, bs=4096, lr=2e-3):
    torch.manual_seed(seed); xm, xs = X.mean(0), np.maximum(X.std(0), 1e-3); rm, rs = np.nanmean(Y, 0), np.nanstd(Y, 0); k = Y.shape[1]
    A = torch.tensor((X - xm) / xs); B = torch.tensor(np.nan_to_num((Y - rm) / rs).astype("f4")); W = torch.tensor(np.isfinite(Y)); L, n = [], X.shape[1]
    for _ in range(depth): L += [torch.nn.Linear(n, width), torch.nn.SiLU()]; n = width
    net = torch.nn.Sequential(*L, torch.nn.Linear(n, 2 * k)); opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-4); S = epochs * (len(A) // bs); sch = torch.optim.lr_scheduler.OneCycleLR(opt, lr, total_steps=S)
    for ep in range(epochs):
        p = torch.randperm(len(A))
        for j in range(len(A) // bs):
            b = p[j * bs:(j + 1) * bs]; x = A[b]; y = B[b]
            if noise is not None: # one shift common to 16-18 km per variable; the absolute target is kept, so the change target moves by -shift
                e = torch.randn(len(b), 3); x = x.clone(); x[:, 10:19] += e.repeat_interleave(3, 1) * noise[0]; y = y - e.repeat_interleave(E, 1) * noise[1]
            opt.zero_grad(); o = net(x); c = crps_t(o[:, :k], o[:, k:].clamp(-6, 3), y); ((c * W[b]).sum() / W[b].sum()).backward(); opt.step(); sch.step()
    def pred(X2):
        with torch.no_grad(): o = torch.cat([net(torch.tensor((X2[i:i + 20000] - xm) / xs)) for i in range(0, len(X2), 20000)]).numpy()
        return (o[:, :k] * rs + rm).astype("f4"), (np.exp(np.clip(o[:, k:], -6, 3)) * rs).astype("f4")
    return pred
def split_top(A): return {v: A[:, i, 6:9].astype(float) for i, v in enumerate(VARS)}
if __name__ == "__main__":
    v = sys.argv[1]; seed = int(sys.argv[2]) if len(sys.argv) > 2 else 0; L = "" if v == "base" else v; t0 = time.time(); out = f"{CACHE}/net_{v}_{seed}.npz"; assert not os.path.exists(out)
    F = big("fit", False); wd = F["A"][:, :3, 2:6].reshape(len(F["t"]), -1); m = np.isfinite(wd).all(1); X = inputs(L, F["lat"], F["lon"], F["t"], F["elev"], split_top(F["A"]), wd)[m]
    Y = F["A"][:, :3, 9:] - (0 if "N" in L else F["A"][:, :3, 8:9]); Y = Y.reshape(len(Y), -1)[m]; F = wd = None
    noise = None
    if "J" in L: sd3 = np.array([3., 3., 1.5]); xs = np.maximum(X.std(0), 1e-3); rs = np.nanstd(Y, 0); noise = (torch.tensor((np.repeat(sd3, 3) / xs[10:19]).astype("f4")), torch.tensor((np.repeat(sd3, E) / rs).astype("f4")))
    p = fit(X, Y, noise, seed); n0 = X.shape; X = Y = None; R = {}
    for nm in ("b5", "dev")[:1 if "Q" in L else 2]:
        for s in "abc" if nm == "b5" and seed == 0 else "a":
            c, XX, tp, ot, oe, B = cases(nm, s); n, M = len(c), 100; r = lambda x: np.repeat(np.asarray(x), M); iw = [int(np.flatnonzero(H == h)[0]) for h in (12000, 13000, 14000, 15000)]
            w = np.stack([XX[k][:, :, iw] for k in VARS], 2).reshape(n * M, 12); XX = None
            mu, sd = p(inputs(L, r(c.lat).astype(float), r(c.lon).astype(float), r(c.t), r(c.elev_), {k: tp[k].reshape(n * M, 3) for k in VARS}, w)); base = 0 if "N" in L else np.stack([tp[k][:, :, 2] for k in VARS], 2).reshape(n * M, 3)[:, :, None]
            R[f"{nm}_{s}_mu"], R[f"{nm}_{s}_sd"] = (mu.reshape(-1, 3, E) + base).reshape(n, M, 3, E).astype("f4"), sd.reshape(n, M, 3, E)
        bw = np.nan_to_num(B[:, :3, 2:6]).reshape(n, 12); mu, sd = p(inputs(L, c.lat.to_numpy(float), c.lon.to_numpy(float), c.t.to_numpy(), c.elev_.to_numpy(float), ot, bw)); R[f"{nm}_o_mu"], R[f"{nm}_o_sd"] = mu.reshape(-1, 3, E) + (0 if "N" in L else np.stack([ot[k][:, 2] for k in VARS], 1)[:, :, None]), sd.reshape(-1, 3, E)
    np.savez(out, **R); print(v, seed, "fit rows, inputs", n0, f"{time.time()-t0:.0f}s")
