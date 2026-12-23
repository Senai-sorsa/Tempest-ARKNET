"""Q1b: the 34 km join strat_ext -> F1a, with the recipe members and the run-time F1a net (upper_f1a.predict, f1a_api_v1). Usage: join34.py a|b|c
Inputs as api._f1a_temp builds them (T, u, v at 18-34 km geopotential, O3 climatology, ln p at 34 km); two shortcuts: ln p starts from the standard
pressure at the station height, and the api's own global member set is replaced by the recipe members. Wind: F1a's raw u, v draw (the api serves u half
F1a, half layer, and v from the layer only, both starting at the member's 34 km value).
Reference: balloons stop at 34 km, so MERRA-2 columns at MLS spots of 2022-23 (same month +-1, |lat| within 7.5 deg, same hemisphere, up to 5 a case).
MERRA-2 is a smooth analysis: real air has larger kinks, so an excess against it is an upper limit of the fault.
Control: the same F1a net fed those MERRA-2 columns = the kink made by the net's noise alone, no strat_ext in it.
Part 2: how much of the 36-76 km T variance still comes from the 18-34 km input (what a better 18 km top could change)."""
from ua import *
from tempest.output import upper_f1a as uf
s = sys.argv[1]; c, ix, ot, oe, _ = rows("dev"); M = 24; n = len(c); BU = uf.load(); Z = uf.Z; ZO = Z[uf.OUT_K]; st = c.station.to_numpy(); t = pd.DatetimeIndex(c.t)
R = np.exp(-.5 * ((ZO[:, None] - ZO[None]) / 6000.) ** 2) + 1e-9 * np.eye(ZO.size); LC = np.linalg.cholesky(R).T
def f1a(X, lat, lon, mo, doy, hr, seed):
    d = dict(X=X, lat=lat.astype("f4"), lon=(((lon + 180) % 360) - 180).astype("f4"), month=mo.astype(int), doy=doy.astype("f4"), hour=hr.astype(float)); _, mu, sd = uf.predict(BU, d)
    return mu, sd, np.stack([mu[:, i] + sd[:, i] * (np.random.default_rng([seed, 34 + i]).standard_normal((len(X), ZO.size)) @ LC) for i in range(3)], 1)
def chain(top, seed=11):
    """-> X (n, M, 5, 30)"""
    e = ext(c, top, seed); X = np.zeros((n, M, 5, Z.size)); zg = uf.geometric(Z[uf.IN_K])
    for i in range(n):
        zk = c.elev_[i] + np.r_[18000., EXT_M]; k = np.stack([np.column_stack([top[v][i, :, 2], e[v][i]]) for v in ("T", "u", "v")], 1)
        X[i, :, :3][:, :, uf.IN_K] = np.apply_along_axis(lambda r: np.interp(zg, zk, r), 2, k); X[i, :, 3, uf.IN_K] = uf.o3_column(BU, c.lat[i], c.lon[i], t.month[i] - 1, t.hour[i])[:, None]
        z18, T0 = zk[0], 288.15 - .0065 * c.elev_[i]; p0 = 101325 * (T0 / 288.15) ** 5.2559; tm = full[i] if top is mt else np.repeat(full[i].mean(0)[None], M, 0); zz = np.r_[H, 18000 + (zg[1:] - zg[0])] + c.elev_[i]
        tt = np.concatenate([tm, X[i, :, 0, uf.IN_K].T[:, 1:]], 1); X[i, :, 4, uf.K34] = (np.log(p0) - np.trapezoid(9.72 / 287.05 / tt, zz, axis=1))[:]
    return X
mem = members("dev", s, ix); full = mem["T"][:, :M]; mt = {v: mem[v][:, :M][:, :, IC] for v in VARS}; ob = {v: np.repeat(ot[v][:, None], M, 1) for v in VARS}
rep = lambda x: np.repeat(np.asarray(x), M); W = (rep(c.lat), rep(c.lon), rep(t.month - 1), rep(t.dayofyear - 1), rep(t.hour))
Xc = chain(mt); mu, sd, dr = f1a(Xc.reshape(-1, 5, Z.size), *W, 0)
z = np.load("data/kit/v3/f1a/shift_mls_cache_2223.npz"); assert set(z["year"]) <= {2022, 2023}; ok = np.isfinite(z["X"][:, :3]).all((1, 2)); print("MERRA-2 columns 2022-23 with full 18-76 km:", ok.sum())
XM, la, lo, mm, dy, hh = (z[k][ok].astype(float) for k in ("X", "lat", "lon", "month", "doy", "hour")); pick, own = [], []; rng = np.random.default_rng(1)
for i in range(n):
    q = np.flatnonzero((np.abs(la - c.lat[i]) < 7.5) & (np.minimum((mm - t.month[i] + 1) % 12, (t.month[i] - 1 - mm) % 12) <= 1)); q = rng.permutation(q)[:5]; pick.append(q); own += [i] * len(q)
pick, own = np.concatenate(pick), np.array(own); print(f"msw3{s}: {n} cases x {M} members; {len(pick)} reference columns for {len(set(own))} cases")
Xr = XM[pick].copy(); Xr = np.repeat(Xr, 5, 0); gg = [np.repeat(q[pick], 5) for q in (la, lo, mm, dy, hh)]; _, _, drr = f1a(np.nan_to_num(Xr), *gg, 5)
P = {"MERRA-2": XM[pick][:, :3], "F1a on MERRA-2": np.concatenate([Xr[:, :3][:, :, uf.IN_K], drr], 2), "chain": np.concatenate([Xc.reshape(-1, 5, Z.size)[:, :3][:, :, uf.IN_K], dr], 2)}
print("\nstep and kink: mean, sd, share beyond the MERRA-2 q01/q99 (2 % by construction)")
for i, v in enumerate(("T", "u", "v")):
    for nm, f in [(f"step {a}->{a + 2}", (lambda x, a=a: x[:, i, int((a - 16) / 2)] - x[:, i, int((a - 18) / 2)])) for a in (30, 32, 34, 36)] + [(f"kink {a}", (lambda x, a=a: x[:, i, int((a - 16) / 2)] - 2 * x[:, i, int((a - 18) / 2)] + x[:, i, int((a - 20) / 2)])) for a in (30, 32, 34, 36, 38, 44)]:
        q = np.percentile(f(P["MERRA-2"]), [1, 99]); print(f"{v} {nm:12s} " + "  ".join(f"{k}: {f(x).mean():+6.2f} {f(x).std():5.2f} {100 * ((f(x) < q[0]) | (f(x) > q[1])).mean():5.1f}%" for k, x in P.items()), flush=True)
Xo = chain(ob); mo, so, _ = f1a(Xo.reshape(-1, 5, Z.size), *W, 0); mu, sd, mo, so = (x[:, 0].reshape(n, M, -1) for x in (mu, sd, mo, so))
print("\nT: sd from the net's own noise | from the 18-34 km input: recipe top, balloon top | total sd if the top were perfect, change % | mean shift |recipe - balloon top| K")
for z0 in (36, 40, 46, 56, 66, 76):
    j = int((z0 - 36) / 2); r = lambda a: np.sqrt(a.mean()); a, b, d = r(sd[..., j] ** 2), r(mu[..., j].var(1, ddof=1)), r(mo[..., j].var(1, ddof=1)); T1, T0 = np.hypot(a, b), np.hypot(r(so[..., j] ** 2), d)
    print(f"{z0} km  {a:.2f} | {b:.2f}, {d:.2f} | {T0:.2f} vs {T1:.2f} ({100 * (T0 / T1 - 1):+.1f}%) | {np.abs(mu[..., j].mean(1) - mo[..., j].mean(1)).mean():.2f}")
