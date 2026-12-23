"""Wind spread at 36-76 km (E7). The served v is the layer only, so its spread is just the 34 km knot spread fading with a
30 km e-fold; the served u is half an F1a draw plus half the layer. Is the 90 % band honest, and is adding spread worth it?
Emulated from the api formulas (Gaussian): knot = MERRA-2 34 km value + error, error sd = member sd = 9 m/s (u), 6 m/s (v),
taken from the balloon score of the 18-34 km net at 32-34 km (CRPS 5.4 / 3.4 m/s), so knots are not perfect.
Truth: MERRA-2 winds (smooth: a real wind varies more, so the test is kind to a narrow band). Second truth: MLS balance
winds 2022-23 (no tides, no waves shorter than wave 2: far too smooth, reported only).
Fit: spread tables on 2016-21 rows (log variance on latitude x season terms per level). Test: DEV 2022-23, look only.
Arms per component: served; +sd (served mean, extra independent spread so the total matches the fitted error variance);
 half+sd (half F1a mean, fitted spread); f1a (F1a mean and own sd); layer+sd.
PASS (set before the run): 36-70 km CRPS better than served, day CI below 0, 90 % coverage nearer 0.90 in all four bands,
no band worse by > 1 %. BREAKTHROUGH >= 5 %."""
from common import *
from common import ZO, load, predict, crps_g, boot_ratio, bi, BANDS, np, uf
from e1_correct import Ridge, terms

W = {k: v for k, v in np.load("models/global/upper_wind_v2/upper_wind.npz", allow_pickle=False).items()}
S34 = {"u": 9.0, "v": 6.0}


def layer(d, c, knot):
    """api._upper_wind_clim + knot offset e-fold 30 km, vectorised, on geometric heights."""
    lc, zg = W["mls_lat"].astype(float), W["mls_z_km"] * 1e3
    la, lo = d["lat"].astype(float), np.deg2rad(d["lon"].astype(float))
    j = np.clip(np.searchsorted(lc, la) - 1, 0, len(lc) - 2)
    w = np.clip((la - lc[j]) / (lc[j + 1] - lc[j]), 0, 1)[:, None, None]
    C = W[f"mls_{c}"].astype(float)
    m = d["month"].astype(int)
    q = (1 - w) * C[m, j] + w * C[m, j + 1]
    B = np.stack([np.ones_like(lo), np.cos(lo), np.sin(lo), np.cos(2 * lo), np.sin(2 * lo)], 1)
    p = np.einsum("nzk,nk->nz", q, B)
    z = uf.geometric(ZO)
    P = np.stack([np.interp(z, zg, r) for r in p])
    keep = np.exp(-(z - 34e3) / 30e3)
    return P + (knot - p[:, 0])[:, None] * keep, keep


def arms(d, i, c, seed):
    rx, mu, sd = predict(d)
    T34 = d["X"][:, i, uf.K34].astype(float)
    knot = T34 + S34[c] * np.random.default_rng(seed).standard_normal(len(T34))
    L, keep = layer(d, c, knot)
    s_l = np.broadcast_to(S34[c] * keep, L.shape)
    if c == "u":
        m, s = 0.5 * mu[:, i] + 0.5 * L, np.sqrt((0.5 * sd[:, i]) ** 2 + (0.5 * s_l) ** 2)
    else:
        m, s = L, s_l
    return {"served": (m, s), "f1a": (mu[:, i], sd[:, i]), "half": (0.5 * mu[:, i] + 0.5 * L, None), "layer": (L, None)}


def join(a, b):
    k = [x for x in a if x in b]
    return {x: np.concatenate([a[x], b[x]]) for x in k}


if __name__ == "__main__":
    tr = join(load("saber", 2016, 2021), load("mls", 2016, 2021))
    te = join(load("saber", 2022, 2023), load("mls", 2022, 2023))
    bw = {k: v for k, v in np.load("data/kit/v3/d8/balance_wind_dev_v2.npz", allow_pickle=False).items()}
    assert bw["day"].max() < 2024000
    Ft, Fe = terms(tr, False), terms(te, False)
    for i, c in ((1, "u"), (2, "v")):
        A, E = arms(tr, i, c, 1), arms(te, i, c, 2)
        yt, y = tr["X"][:, i, uf.OUT_K].astype(float), te["X"][:, i, uf.OUT_K].astype(float)
        good = np.isfinite(yt).all(1)
        # balance wind at the same day / latitude / longitude (12 UTC-ish), |lat| >= 15
        yb = np.full_like(y, np.nan)
        key = te["year"].astype(int) * 1000 + te["doy"].astype(int) + 1
        lo = np.deg2rad(te["lon"].astype(float))
        Bf = np.stack([np.ones_like(lo), np.cos(lo), np.sin(lo), np.cos(2 * lo), np.sin(2 * lo)], 1)
        jb = np.argmin(np.abs(bw["lat"][:, None] - te["lat"][None]), 0)
        pos = {int(a): b for b, a in enumerate(bw["day"])}
        zq = uf.geometric(ZO)
        for r in np.flatnonzero(np.abs(te["lat"]) >= 15):
            q = pos.get(int(key[r]))
            if q is None:
                continue
            x, z = bw[c + "c"][q, :, jb[r]] @ Bf[r], bw["z_km"][q, :, jb[r]] * 1e3
            o = np.isfinite(x) & np.isfinite(z)
            if o.sum() > 3:
                yb[r] = np.interp(zq, z[o], x[o], left=np.nan, right=np.nan)
        for nm, src in (("served+sd", "served"), ("half+sd", "half"), ("layer+sd", "layer")):
            e2 = np.log((yt - A[src][0])[good] ** 2 + 1.0)
            r = Ridge(Ft[good], e2, 0.01)
            s = np.exp(0.5 * r(Ft[good]))
            f = np.sqrt((((yt - A[src][0])[good] / s) ** 2).mean(0))
            E[nm] = (E[src][0], np.exp(0.5 * r(Fe)) * f)
        for tn, yy in (("MERRA-2", y), ("balance", yb)):
            C = {n: np.where(np.isfinite(yy), crps_g(yy, m, s), np.nan) for n, (m, s) in E.items() if s is not None}
            q = bi(36, 70)
            print(f"\n{c} DEV truth {tn}: served CRPS by band", " ".join("%.2f" % np.nanmean(C["served"][:, bi(*B)]) for B in BANDS),
                  "| served own sd", " ".join("%.1f" % np.sqrt((E["served"][1][:, bi(*B)] ** 2).mean()) for B in BANDS),
                  "| rms error", " ".join("%.1f" % np.sqrt(np.nanmean((yy - E["served"][0])[:, bi(*B)] ** 2)) for B in BANDS))
            for n, (m, s) in E.items():
                if s is None:
                    continue
                cov = np.where(np.isfinite(yy), np.abs(yy - m) < 1.645 * s, np.nan)
                rr = boot_ratio(np.nanmean(C[n][:, q], 1), np.nanmean(C["served"][:, q], 1), te["day"])
                print(f"  {n:10s} {'%6.1f %% [%6.1f, %6.1f]' % rr} |", " ".join("%6.1f" % (100 * np.nanmean(C[n][:, bi(*B)]) / np.nanmean(C["served"][:, bi(*B)]) - 100) for B in BANDS), "| cover90", " ".join("%.2f" % np.nanmean(cov[:, bi(*B)]) for B in BANDS))
        if c == "v" or c == "u":
            eq = np.abs(te["lat"]) < 15
            print("  |lat|<15, MERRA-2: served rms error", " ".join("%.1f" % np.sqrt(np.nanmean((y - E["served"][0])[eq][:, bi(*B)] ** 2)) for B in BANDS), "f1a", " ".join("%.1f" % np.sqrt(np.nanmean((y - E["f1a"][0])[eq][:, bi(*B)] ** 2)) for B in BANDS),
                  "served bias", " ".join("%.1f" % np.nanmean((E["served"][0] - y)[eq][:, bi(*B)]) for B in BANDS))
