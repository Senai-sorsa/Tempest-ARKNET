"""E12 (follow-up of w1): is the wind result still there when the net gets inputs as poor as the served ones?
Each row gets 8 'members': input column = MERRA-2 + common error + member error, both with sd growing from 18 to 34 km
(u 2 -> 9, v 2 -> 6 m/s, T 0.8 -> 2 K; the 34 km values are derived from the balloon scores of the 18-34 km net, the 18 km ones guessed),
vertical length 6 km. Every member goes through the net and the api wind formula; scored as Gaussian from member mean and total sd.
Arms: weight w of the F1a mean (0, .25, .5, .75, 1), each with an sd table (latitude x season per level) fitted on 2020-21, truth MERRA-2.
Test rows DEV 2022-23, 1 in 2. Truths MERRA-2 and MLS balance wind (|lat| >= 15).
RULE (before the run): 'spread only' (served weight, fitted sd) passes if better than served with CI < 0 on BOTH truths and
coverage nearer 0.90 on MERRA-2 in all bands. A weight change is proposed only if better than spread only, CI < 0, on BOTH truths.
Also: checks the emulated layer against the real api._upper_winds with made-up members (sd at 50, 70, 85 km)."""
from common import *
from common import ZO, load, crps_g, boot_ratio, bi, BANDS, np, uf
from e1_correct import Ridge, terms
from w1_wind import layer, join, S34
B0 = uf.load(); M = 8
S0 = {"u": 2.0, "v": 2.0, "t": 0.8}; S1 = dict(S34, t=2.0)


def eps(rng, n, nl=9):
    z = np.arange(nl) * 2.0
    C = np.exp(-0.5 * ((z[:, None] - z) / 6) ** 2) + 1e-6 * np.eye(nl)
    return rng.standard_normal((n, nl)) @ np.linalg.cholesky(C).T


def run(d, seed):
    rng = np.random.default_rng(seed); n = len(d["lat"])
    com = {c: eps(rng, n) for c in "tuv"}
    r = np.linspace(0, 1, 9); acc = {c: [] for c in "uv"}
    for m in range(M):
        X = d["X"].astype(float).copy()
        for i, c in ((0, "t"), (1, "u"), (2, "v")):
            X[:, i, :9] += (com[c] + eps(rng, n)) * (S0[c] + (S1[c] - S0[c]) * r)
        _, mu, sd = uf.predict(B0, dict(d, X=X, month=d["month"].astype(int), hour=d["hour"].astype(float)))
        for i, c in ((1, "u"), (2, "v")):
            acc[c].append((mu[:, i], sd[:, i], layer(d, c, X[:, i, 8])[0]))
    return {c: tuple(np.stack([a[k] for a in acc[c]]) for k in range(3)) for c in "uv"}


def arm(o, w):
    F, s, L = o
    x = w * F + (1 - w) * L
    return x.mean(0), np.sqrt(x.var(0, ddof=1) + (w * w * s * s).mean(0))


if __name__ == "__main__":
    pick = lambda d, k: {a: v[::k] for a, v in d.items()}
    tr = pick(join(load("saber", 2020, 2021), load("mls", 2020, 2021)), 2)
    te = pick(join(load("saber", 2022, 2023), load("mls", 2022, 2023)), 2)
    print("rows fit", len(tr["lat"]), "test", len(te["lat"]))
    bw = {k: v for k, v in np.load("data/kit/v3/d8/balance_wind_dev_v2.npz", allow_pickle=False).items()}
    pos = {int(a): b for b, a in enumerate(bw["day"])}
    lo = np.deg2rad(te["lon"].astype(float)); Bf = np.stack([np.ones_like(lo), np.cos(lo), np.sin(lo), np.cos(2 * lo), np.sin(2 * lo)], 1)
    jb = np.argmin(np.abs(bw["lat"][:, None] - te["lat"][None]), 0)
    key = te["year"].astype(int) * 1000 + te["doy"].astype(int) + 1
    ot, oe = run(tr, 1), run(te, 2)
    Ft, Fe = terms(tr, False), terms(te, False)
    for i, c in ((1, "u"), (2, "v")):
        y, yt = te["X"][:, i, uf.OUT_K].astype(float), tr["X"][:, i, uf.OUT_K].astype(float)
        g = np.isfinite(yt).all(1)
        yb = np.full_like(y, np.nan)
        for r in np.flatnonzero(np.abs(te["lat"]) >= 15):
            q = pos.get(int(key[r]))
            if q is not None:
                x, z = bw[c + "c"][q, :, jb[r]] @ Bf[r], bw["z_km"][q, :, jb[r]] * 1e3
                k = np.isfinite(x) & np.isfinite(z)
                if k.sum() > 3:
                    yb[r] = np.interp(uf.geometric(ZO), z[k], x[k], left=np.nan, right=np.nan)
        w0 = 0.5 if c == "u" else 0.0
        E = {"served": arm(oe[c], w0)}
        for w in (0, .25, .5, .75, 1.0):
            m = arm(ot[c], w)[0]
            R = Ridge(Ft[g], np.log((yt - m)[g] ** 2 + 1.0), 0.01)
            f = np.sqrt((((yt - m)[g] / np.exp(0.5 * R(Ft[g]))) ** 2).mean(0))
            E[f"w{w:g}+sd"] = (arm(oe[c], w)[0], np.exp(0.5 * R(Fe)) * f)
        ref = f"w{w0:g}+sd"; q = bi(36, 70)
        for tn, yy in (("MERRA-2", y), ("balance", yb)):
            C = {n: np.where(np.isfinite(yy), crps_g(yy, *ms), np.nan) for n, ms in E.items()}
            P = {n: np.nanmean(v[:, q], 1) for n, v in C.items()}
            print(f"\n{c} truth {tn}; served sd by band", " ".join("%.1f" % np.sqrt((E["served"][1][:, bi(*B)] ** 2).mean()) for B in BANDS), " fitted sd", " ".join("%.1f" % np.sqrt((E[ref][1][:, bi(*B)] ** 2).mean()) for B in BANDS))
            for n, (m, s) in E.items():
                cov = np.where(np.isfinite(yy), np.abs(yy - m) < 1.645 * s, np.nan)
                print(f"  {n:9s} vs served %6.1f [%6.1f, %6.1f]" % boot_ratio(P[n], P["served"], te["day"]), " vs spread only %6.1f [%6.1f, %6.1f] |" % boot_ratio(P[n], P[ref], te["day"]),
                      " ".join("%6.1f" % (100 * np.nanmean(C[n][:, bi(*B)]) / np.nanmean(C["served"][:, bi(*B)]) - 100) for B in BANDS), "| cover90", " ".join("%.2f" % np.nanmean(cov[:, bi(*B)]) for B in BANDS))
    try:
        import pandas as pd
        from types import SimpleNamespace as NS
        from tempest_arknet import api
        rng = np.random.default_rng(0); z = np.arange(0, 90001.0, 1000.0)
        st = {"ext_m": np.array([34000.0]), "u": rng.normal(20, 9, (400, 1)), "v": rng.normal(0, 6, (400, 1))}
        co = {k: np.repeat(st[k], len(z), 1) for k in "uv"}
        o, _ = api._upper_winds(co, {"quality": []}, NS(lat=40.0, lon=0.0, elev_m=0.0), pd.Timestamp("2021-01-15T12", tz="UTC"), z, st, api.UPPER_WIND_EFOLD_M, None)
        print("\nreal api layer, member sd at 34 50 70 85 km: u", " ".join("%.2f" % o["u"][:, j].std() for j in (34, 50, 70, 85)), " v", " ".join("%.2f" % o["v"][:, j].std() for j in (34, 50, 70, 85)))
    except Exception as e:
        print("api check failed:", repr(e))
