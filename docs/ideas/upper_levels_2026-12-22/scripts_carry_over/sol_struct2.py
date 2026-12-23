"""Part 2, F-H: vertical structure and pressure. Same means and sds as today, only the noise vector (3 variables x 14 heights) changes.
shipped = one Gaussian 42 x 42 matrix for the world. cop3 = the same, fitted per |lat| band (known idea dr.28, here as yardstick). boot = REAL standardised error vectors of whole balloon columns (far stations 1991-2018, same |lat| band, same season half: day of year within 45 days in the hemisphere's own calendar).
clim = real columns of the station itself (<= 2018), rescaled to nothing: pressure yardstick only.
schaake = today's member values re-ordered at each height by the ranks of real station columns 10-34 km (needs >= 30 columns).
v2: complete to 30 km (not 34) counts as whole; 32 and 34 km keep the shipped noise; v1 found Schaake/clim never usable (2,508 columns reach 34 km complete). PASS (set before running v1, unchanged), on b5: (1) CRPS of the 10 -> 30 km ln p step at least 5 % lower than shipped with station CI < 0 pooled or in a band, or kink sd ratios of T at 20-28 km inside 0.85-1.15 in all three bands, and (2) no variable x band CRPS worse by > 1 % with CI > 0. DEV look only."""
from nets import *; from stack import ship
F = big("fit", False); ok = np.isfinite(F["A"][:, :3, :21]).all((1, 2)); print("complete real columns", ok.sum(), "of", len(ok)); X = features(F["lat"], F["lon"], F["t"], F["elev"], split_top(F["A"]), SE.qbo_at(TAB, F["t"]))[ok]
mu, sd = ship(X); Zr = ((F["A"][ok][:, :3, 9:] - F["A"][ok][:, :3, 8:9]).reshape(len(X), -1) - mu) / sd; la = F["lat"][ok]; lbF = lat_band(la); dF = (pd.DatetimeIndex(F["t"][ok]).dayofyear.to_numpy() + np.where(la < 0, 183, 0)) % 366; X = mu = sd = None
G_ = big("fit", True); okc = None; Ls = []
for b in range(3): C_ = pd.DataFrame(np.clip(Zr[lbF == b], -5, 5)).corr().to_numpy(); w_, Q_ = np.linalg.eigh(C_); C_ = (Q_ * np.maximum(w_, 1e-3)) @ Q_.T; C_ /= np.sqrt(np.outer(np.diag(C_), np.diag(C_))); Ls.append(np.linalg.cholesky(C_ + 1e-6 * np.eye(42)))
F = {k: np.concatenate([F[k][ok], G_[k][np.isfinite(G_["A"][:, :3, :21]).all((1, 2))]]) for k in ("A", "t", "s", "lat", "lon", "elev")}; G_ = None; okc = np.ones(len(F["t"]), bool)
G = 9.80665
for nm in ("b5", "dev"):
    c, XX, tp, ot, oe, B = cases(nm, "a"); n = len(c); lb = lat_band(c.lat); st = c.station.to_numpy(); iz = [int(np.flatnonzero(H == z * 1000)[0]) for z in range(10, 19)]; low = np.stack([XX[v][:, :, iz] for v in VARS], 2); XX = None; r = lambda x: np.repeat(np.asarray(x), 100)
    x = features(r(c.lat).astype(float), r(c.lon).astype(float), r(c.t), r(c.elev_), {k: tp[k].reshape(n * 100, 3) for k in VARS}, SE.qbo_at(TAB, r(c.t))); mu, sd = ship(x); mu, sd = mu.reshape(n, 100, 3, E) + low[:, :, :, 8:9], sd.reshape(n, 100, 3, E)
    R = np.random.default_rng(11); g = R.standard_normal((n * 100, 42)); N = {"shipped": (g @ EXT.L.T).reshape(n, 100, 3, E), "cop3": np.stack([g[i * 100:(i + 1) * 100] @ Ls[lb[i]].T for i in range(n)]).reshape(n, 100, 3, E)}
    dc = (pd.DatetimeIndex(c.t).dayofyear.to_numpy() + np.where(c.lat < 0, 183, 0)) % 366; bt = np.empty((n, 100, 42), "f4")
    for i in range(n): k = np.flatnonzero((lbF == lb[i]) & (np.abs((dF - dc[i] + 183) % 366 - 183) <= 45)); bt[i] = np.clip(Zr[R.choice(k, 100)], -5, 5)
    bt = bt.reshape(n, 100, 3, E); N["boot"] = np.where(np.isfinite(bt), bt, N["cop3"]); V = {k: np.concatenate([low, mu + sd * z], 3).astype("f4") for k, z in N.items()}; cl = clim_cols(c, {k: F[k][okc] for k in ("A", "t", "s", "lat", "lon", "elev")}, win=45)[:, :, :3]; sh = V["shipped"].copy(); full = np.isfinite(cl).all((1, 2, 3))
    cr_ = np.where(np.isfinite(cl), cl, np.nanmean(cl, 1, keepdims=True)); good = np.isfinite(cl[..., :21]).all((1, 2, 3))
    q = np.argsort(np.argsort(cr_[good], 1), 1); sh[good, :, :, :21] = np.take_along_axis(np.sort(V["shipped"][good], 1), q, 1)[..., :21]; V["schaake"] = sh; V["clim"] = np.where(good[:, None, None, None], cr_, np.nan); O = B[:, :3]
    off = 273.15 if np.nanmean(O[:, 2]) < 100 else 0.
    def th(T):
        o = np.zeros(T.shape[:-1] + (23,)); 
        for j in range(1, 23): o[..., j] = o[..., j - 1] - G * (6371 / (6371 + (Z[j] + Z[j - 1]) / 2)) ** 2 * (Z[j] - Z[j - 1]) * 1000 / 287.05 * .5 * (1 / (T[..., j] + off) + 1 / (T[..., j - 1] + off))
        return 100 * o
    lo = 100 * (B[:, 3] - B[:, 3, :1]); k2 = lambda A, j: A[..., j + 1] - 2 * A[..., j] + A[..., j - 1]; res = {}
    print(f"\n=== {nm} a; Schaake used in {good.mean():.0%} of cases")
    for k, A in V.items(): L_ = th(A[:, :, 2]); res[k] = (np.stack([cr(A[:, :, i], O[:, i]) for i in range(3)], 1), cr(L_, lo), L_.var(1), (L_.mean(1) - lo) ** 2)
    for k, A in V.items():
        a, l, sv, se = res[k]; a0, l0 = res["shipped"][:2]; print("--", k)
        for b in (0, 1, 2, 3):
            m = lb == b if b < 3 else lb >= 0; ch = boots(st[m]); w = lambda i, s: ch(np.nanmean(a[m][:, i, s], 1), np.nanmean(a0[m][:, i, s], 1)); ok_ = lambda j: np.isfinite(lo[m][:, j])
            print(f" {(*BN, 'all')[b]:6s} CRPS 19-30 u {w(0, slice(9, 21))} v {w(1, slice(9, 21))} T {w(2, slice(9, 21))} | lnp step 10-24 {ch(l[m][:, 14], l0[m][:, 14])} 10-30 {ch(l[m][:, 20], l0[m][:, 20])} spread/rms at 30 {np.sqrt(np.nanmean(sv[m][ok_(20)][:, 20]) / np.nanmean(se[m][ok_(20)][:, 20])):.2f} | kink sd ratio T " + " ".join(f"{z}:{np.nanstd(k2(A[m][:, :, 2], z-10)[np.isfinite(k2(O[m][:, 2], z-10))])/np.nanstd(k2(O[m][:, 2], z-10)):.2f}" for z in (18, 20, 22, 24, 26, 28)) + " v " + " ".join(f"{z}:{np.nanstd(k2(A[m][:, :, 1], z-10)[np.isfinite(k2(O[m][:, 1], z-10))])/np.nanstd(k2(O[m][:, 1], z-10)):.2f}" for z in (20, 24, 28)))
