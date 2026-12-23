"""Second run of a5_learned_shape.py. Usage: a7_shape_rocket.py <coldir> <saber|lidar|rocket> [rocket.npz]
First run: SABER passes the step rule, lidar fails it (2 km step +1.6 / +3.6 %), steep layers about 4 x the observed share.
Set before this run: lidar profiles are 22-48 h apart (a6_step_truth.log), so probably one mean per night that lost part of the short waves; rocketsonde T (1969-88, one instant, another sensor) has 2-8 km steps like SABER.
Third judge "rocket": sensors 010 and 060, any-date mode only, 36-60 km. One repair, arm KCa = KC with no layer steeper than 9.8 K/km (the upper level is warmed).
RULE: KCa passes if on SABER (both modes) and on rockets: CRPS of the 2 km step >= 5 % below sdk with the CI below 0; T CRPS not worse by > 0.5 %; energy score not worse (CI above 0 = fail). The lidar failure stays logged."""
from a5_learned_shape import *


def rockets(f):
    r = np.load(f); g = np.isin(r["tsen"].astype(str), ["010", "060"]); t = r["t"][g]; T = r["T"][g].astype(float); zk = r["Z"] * 1000.
    x = uf.geometric(ZO); i = np.searchsorted(zk, x) - 1; w = (x - zk[i]) / (zk[i + 1] - zk[i]); y = T[:, i] * (1 - w) + T[:, i + 1] * w
    dd = t.astype("M8[D]"); mo = t.astype("M8[M]").astype(int) % 12; doy = (dd - t.astype("M8[Y]").astype("M8[D]")).astype(int); h = (t.astype("M8[m]") - dd).astype(int) / 60.
    y[:, ZO > 60000] = np.nan; k = np.isfinite(y).sum(1) >= 9
    return dict(y=y[k], lat=r["lat"][g][k], lon=r["lon"][g][k], month=mo[k], doy=doy[k], hour=h[k], day=t.astype("M8[M]").astype(int)[k])


def adjust(E):
    E = E.copy()
    for j in range(1, 21):
        E[:, :, j] = np.maximum(E[:, :, j], E[:, :, j - 1] - 19.6)
    return E


if __name__ == "__main__":
    s = load("saber", 2016, 2021); _, m, sd = predict(s); y = ok(s["y"]); c = cell(s["lat"], s["month"].astype(int)); r = (y - m[:, 0] - CR) / sd[:, 0]
    for q in range(6):
        r[c == q] -= np.nanmean(r[c == q], 0)
    KG = cov(r); LC = np.stack([chol(.8 * cov(r[c == q]) + .2 * KG) for q in range(6)])
    L6 = np.linalg.cholesky(np.exp(-.5 * ((ZO[:, None] - ZO[None]) / 6000.) ** 2) + 1e-9 * np.eye(21)); rk = KIND == "rocket"
    D = rockets(sys.argv[3]) if rk else load(KIND, 2022, 2023); F = [np.load(f) for f in sorted(glob.glob(os.path.join(DR, "c_*.npz")))]
    P = F[0]["P"]; X = np.concatenate([f["X"] for f in F]); ID = np.concatenate([f["id"] for f in F])
    q = np.where(P[:, 0] == dict(saber=0, lidar=1, rocket=2)[KIND])[0]; g = np.isin(ID[:, 0], q); X, ID = X[g], ID[g]
    o = np.lexsort((ID[:, 2], ID[:, 1], ID[:, 0])); X, ID = X[o], ID[o]; assert (ID[::51, 0] == q).all()
    p = P[ID[:, 0]]; MD = np.array([0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]); mo = (p[:, 4] // 3).astype(int); n = len(q); k = P[q, 1].astype(int)
    _, ma, sa = uf.predict(uf.load(), dict(X=np.nan_to_num(X), lat=p[:, 2], lon=p[:, 3], hour=p[:, 5] * 12., month=mo, doy=(p[:, 4] % 3 * 10 + MD[mo]).astype(int)))
    if rk:                                     # each rocket takes the nearest place of its season slot; 2000 at random
        sl = np.minimum(D["month"] * 3 + np.minimum((D["doy"] - MD[D["month"]]) // 10, 2), 35); A = P[q]
        print("places", len(q), "slots", np.unique(A[:, 4]).size, "hour codes", np.unique(A[:, 5]), "| rockets", len(sl)); RI = np.sort(np.random.default_rng(0).permutation(len(sl))[:6000]); pl = []; dist = []
        for a in RI:
            ds = np.hypot(A[:, 2] - D["lat"][a], ((A[:, 3] - D["lon"][a] + 180) % 360 - 180) * np.cos(np.radians(D["lat"][a]))) + 1e3 * (A[:, 4] != sl[a]) + 5 * (A[:, 5] != (6 <= D["hour"][a] < 18)); pl.append(ds.argmin()); dist.append(ds.min())
        g = np.array(dist) < 3; print("rockets with a place within 3 deg, same slot and half day", g.mean().round(3)); RI, pl = RI[g][:2000], np.array(pl)[g][:2000]
        ix = (pl[:, None] * 51 + np.arange(51)).ravel(); X, ma, sa = X[ix], ma[ix], sa[ix]; n, k = len(RI), RI
    T34a, p34a = (X[:, v, uf.K34].reshape(n, 51).astype(float) for v in (0, 4)); d = {a: b[k] for a, b in D.items()}
    if not rk:
        _, mt, st = predict(d)
    y = ok(d["y"]); lr = d.get("lr", np.full(y.shape, np.nan)); cc = cell(d["lat"], d["month"].astype(int)); day = d["day"]; ys = np.where(np.isfinite(y).sum(0) > 20, np.nanstd(y, 0), 1.)
    eps = np.random.default_rng(1).standard_normal((n, 102, 21))
    for mode in ("any-date",) if rk else ("live", "any-date"):
        if mode == "live":
            m0, s0 = (np.repeat(v[:, None, 0], 102, 1) for v in (mt, st)); T0, p0 = (np.repeat(d["X"][:, v, uf.K34].astype(float)[:, None], 102, 1) for v in (0, 4))
        else:
            m0, s0 = (np.repeat(v[:, 0].reshape(n, 51, 21), 2, 1) for v in (ma, sa)); T0, p0 = np.repeat(T34a, 2, 1), np.repeat(p34a, 2, 1)
        kc = np.einsum("nmk,nlk->nml", eps, LC[cc]); res = {}
        for a, e in dict(base=eps @ L6.T, sdk=(eps @ L6.T) * SK, KC=kc, KCa=kc).items():
            E = m0 + CR + s0 * e; E = adjust(E) if a == "KCa" else E; o = {}; lo, hi = np.quantile(E, [.05, .95], 1); inn = np.where(np.isfinite(y), (y >= lo) & (y <= hi), np.nan)
            cr = crps(E, y); o["T"] = np.nanmean(cr[:, bi(36, 70)], 1); o["cov"] = [np.nanmean(inn[:, bi(*h)]) for h in BANDS]
            for l in (1, 2, 4):
                dy = y[:, l:] - y[:, :-l]; dE = E[:, :, l:] - E[:, :, :-l]; o[f"d{2*l}"] = np.nanmean(crps(dE, dy)[:, :18 - l], 1)
                g = np.isfinite(dy); o[f"r{2*l}"] = dE.var(1)[g].mean() / ((dy - dE.mean(1)) ** 2)[g].mean()
            o["energy"] = energy(E, y, ys); o["lnrho"] = np.nanmean(crps(dens(E, T0, p0), lr)[:, bi(36, 70)], 1)
            g = np.isfinite(np.diff(y, axis=1)); o["steep"] = float((np.diff(E, axis=2) / 2 < -9.81).mean(1)[g].mean()); res[a] = o
        dy = np.diff(y, axis=1) / 2; print(f"\n{KIND} {mode} n {n}; observed layers steeper than 9.8 K/km {(dy < -9.8)[np.isfinite(dy)].mean():.4f}; (change vs sdk [95 % CI] %)")
        for a, o in res.items():
            f = lambda v: "-" if not np.isfinite(o[v]).any() else f"{np.nanmean(o[v]):.4g}" + ("" if a == "sdk" else " ({:+.1f} [{:+.1f},{:+.1f}])".format(*boot_ratio(o[v], res["sdk"][v], day)))
            print(f"  {a:4s} T {f('T')} | d2 {f('d2')} | d4 {f('d4')} | d8 {f('d8')} | energy {f('energy')} | lnrho {f('lnrho')}")
            print(f"       step var drawn/seen 2,4,8 km {o['r2']:.2f} {o['r4']:.2f} {o['r8']:.2f} | T in 90 % {np.round(o['cov'], 3)} | steep {o['steep']:.4f}", flush=True)
