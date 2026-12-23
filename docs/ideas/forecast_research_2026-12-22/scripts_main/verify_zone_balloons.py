"""Does a correlation table per latitude zone still give better largest-shear forecasts when BALLOONS are the truth and the served balloon layers are on?
(math_dynamics_geometry.md idea 1, -8 % against ERA5. Balloons hold more fine shear than ERA5, so smoother members could lose here.) Separate code.
Truth: 00/12 UTC balloons at the shared 400 places, launch within 1 h, |station - grid ground| <= 150 m, no held-out station (asserted), 2022. Fits: 2021 only.
Members: 100 per case, mean and spread as served (net + rep_bias, rep_sd, s150), same random numbers in every arm; only the correlation of u, v differs:
  S served table | Z ERA5 residuals 2021 per lead x zone | B balloon residuals 2021 per lead group x zone | G balloon residuals 2021 per lead group, one for the globe
Score: fair ensemble CRPS of the largest 1 km vector shear, 0-12 km and 0-18 km, over exactly the layers the balloon has (at least 80 % of them). "cal" = shift and spread factor of
the output fitted on 2021 balloons for that arm, so a gain of an arm that stays after cal is information and not a repaired bias.
RULE (before the run): Z stays alive if Z/S <= -3 % with the interval below 0 for days 4-10 at 0-12 km. If B passes and Z does not, the table must come from balloons.
Limit: 2022 was already used by the report's tests; balloons are a new truth, the weather is not new."""
import os
import numpy as np
import fclib as F
from tempest.geo import global_store as gs
from tempest.ingest.igra_to_heights import load as igra

H = np.asarray(F.HEIGHTS, float); M = 100; t = np.load("models/global/modeF_v2_full/tables.npz"); UV = np.arange(88)
print("tables", {k: t[k].shape for k in t.files})
d = np.load(gs.HRES + "/points.npz"); HELD = set(d["held_igra"].tolist())
with np.load(os.environ["FC"] + "/cube_202201.npz") as z: ST = d["igra"][z["point"]]
assert not HELD & set(ST.tolist())
s150 = np.tile(t["s150"], 2) if "s150" in t.files else np.ones(88)
W = np.zeros((44, 44)); K = []   # layer h_i .. h_i + 1 km, linear in height
for i, h in enumerate(H):
    if h + 1000 > 18000: break
    j = np.searchsorted(H, h + 1000); a = (h + 1000 - H[j - 1]) / (H[j] - H[j - 1]); W[i, j] += a; W[i, j - 1] += 1 - a; W[i, i] -= 1; K.append(i)
W = W[K]; TOP = H[K] + 1000


def balloons(valid, oro):
    o = np.full((len(valid), 400, 88), np.nan, np.float32)
    for p, s in enumerate(ST):
        f = f"data/igra_heights/{s}.npz"
        if not os.path.exists(f): continue
        q = igra(f); tm = np.asarray(q["time"]).astype("datetime64[h]")
        if not len(tm): continue
        for i, w in enumerate(valid):
            dt = np.abs((tm - w).astype(int)); k = int(np.argmin(dt)); dz = float(q["elev"][k]) - float(oro[p])
            if dt[k] > 1 or not abs(dz) <= 150: continue
            for n, c in enumerate("uv"):
                x = np.asarray(q[c][k, :44], float); ok = np.isfinite(x)
                if ok.sum() < 5: continue
                y = np.interp(H - dz, H[ok], x[ok], left=np.nan, right=np.nan); y[[np.abs(H[ok] - h).min() > max(300, .1 * h) for h in H - dz]] = np.nan
                if dz > 0: y[H < dz + 10] = np.nan
                o[i, p, n * 44:n * 44 + 44] = y
    return o


def corr(z):
    """Correlation from possibly gappy rows, made positive definite."""
    g = np.isfinite(z); x = np.where(g, z, 0).astype(float); n = (g.T.astype(float) @ g); m = (x.T @ g) / np.maximum(n, 1); c = (x.T @ x) / np.maximum(n, 1) - m * m.T
    s = np.sqrt(np.diag(c)); c = c / s[:, None] / s; w, v = np.linalg.eigh((c + c.T) / 2); c = (v * np.maximum(w, 1e-4)) @ v.T; s = np.sqrt(np.diag(c)); return c / s[:, None] / s


Y = {}
for y in (2021, 2022):
    c = F.load(y); v = c["valid"].astype("datetime64[h]"); assert (v.astype("datetime64[Y]").astype(int) + 1970 == y).all()
    ob = balloons(v, c["oro"]); era = c["obs"][..., UV]; ob[np.abs(ob - era) > 40] = np.nan
    mu, sd = c["mu"][..., UV], c["sd"][..., UV]; fc = c["err"][..., UV] + era[:, None]
    zE = (c["err"][..., UV] + mu) / sd if y == 2021 else None
    m = (fc + mu + t["rep_bias"][UV]) * s150; s = np.sqrt(sd ** 2 + t["rep_sd"][UV] ** 2) * s150
    zone = np.where(np.abs(c["lat"]) < 23.5, 0, np.where(c["lat"] > 0, 1, 2)); good = np.isfinite(m).all((1, 3)) & np.isfinite(ob).any(-1)
    n, p = np.nonzero(good); Y[y] = dict(n=n, p=p, ob=ob[n, p], m=m[n, :, p], s=s[n, :, p], z=zone[p], zE=zE, zone=zone)
    print(y, "soundings", len(n), "stations", len(np.unique(p)), "by zone (tropics, north, south)", np.bincount(zone[p], minlength=3), flush=True)
A, B = Y[2021], Y[2022]; grp = lambda l: 1 if l < 3 else 2 if l < 6 else 3
zb = (A["m"] - A["ob"][:, None]) / A["s"]; ch = lambda c: np.linalg.cholesky(c + 1e-6 * np.eye(88)); T = {}
for l in range(10):
    T["S", l] = [ch(t["C"][grp(l)][:88, :88].astype(float))] * 3; q = [i for i in range(10) if grp(i) == grp(l)]
    g = ch(corr(zb[:, q].reshape(-1, 88))); T["G", l] = [g] * 3; T["Z", l], T["B", l] = [], []
    for k in range(3):
        x = A["zE"][:, l][:, A["zone"] == k].reshape(-1, 88); T["Z", l].append(ch(corr(x[np.isfinite(x).all(1)])))
        x = zb[A["z"] == k][:, q].reshape(-1, 88); T["B", l].append(ch(corr(x)) if (A["z"] == k).sum() >= 100 else g)


def out(x, top, have):
    """Largest 1 km shear over the layers in `have` (case, layer); x (case, member, 88)."""
    a = np.hypot(x[..., :44] @ W.T, x[..., 44:] @ W.T); return np.where((have & (TOP <= top))[:, None], a, -1).max(-1)


def crps(x, y):
    x = np.sort(x, 1); n = x.shape[1]; return np.abs(x - y[:, None]).mean(1) - (x * (2 * np.arange(1, n + 1) - n - 1)).sum(1) / (n * (n - 1))


E, R = {}, {}
for y, P in Y.items():
    rng = np.random.default_rng(y); need = np.abs(W) > 0
    f = np.isfinite(P["ob"][:, :44]) & np.isfinite(P["ob"][:, 44:]); have = np.stack([f[:, w].all(1) for w in need], 1); o0 = np.nan_to_num(P["ob"])
    for top in (12000, 18000):
        keep = (have & (TOP <= top)).sum(1) >= .8 * (TOP <= top).sum(); R[y, top] = keep, out(o0[:, None], top, have)[:, 0]
    for l in range(10):
        g = rng.standard_normal((len(P["n"]), M, 88))
        for k in "SZBG":
            z = np.empty_like(g)
            for q in range(3): z[P["z"] == q] = g[P["z"] == q] @ T[k, l][q].T
            x = P["m"][:, l, None] + P["s"][:, l, None] * z
            for top in (12000, 18000): E[y, top, k, l] = out(x, top, have)
for top in (12000, 18000):
    (ka, ya), (kb, yb) = R[2021, top], R[2022, top]; C = {}; print(f"\nlargest 1 km shear 0-{top // 1000} km, soundings {ka.sum()} / {kb.sum()}, balloon mean {yb[kb].mean():.2f} m/s")
    for l in range(10):
        for k in "SZBG":
            a, b = E[2021, top, k, l], E[2022, top, k, l]; ma, mb = a.mean(1, keepdims=True), b.mean(1, keepdims=True); C[k, l] = crps(b, yb)
            sh = np.median(ya[ka] - ma[ka, 0]); gr = np.arange(.5, 1.8, .05); r = gr[np.argmin([crps((ma + sh + q * (a - ma))[ka], ya[ka]).mean() for q in gr])]
            C[k + "cal", l] = crps(mb + sh + r * (b - mb), yb)
    for tx, ls in (("d1-3", range(3)), ("d4-6", range(3, 6)), ("d7-10", range(6, 10)), ("d4-10", range(3, 10))):
        for zn, w in (("all", kb), ("tropics", kb & (B["z"] == 0)), ("north", kb & (B["z"] == 1)), ("south", kb & (B["z"] == 2))):
            if w.sum() < 50: continue
            f = lambda k: np.bincount(B["n"][w], np.mean([C[k, l][w] for l in ls], 0), 61)[:, None]; r = lambda a, b: "{:+.1f} [{:+.1f},{:+.1f}]".format(*(100 * (np.array(F.boot(f(a), f(b))) - 1)))
            ms = " ".join(f"{k} {np.mean([E[2022, top, k, l][w].mean() for l in ls]):.2f}" for k in "SZBG"); hi = np.mean([(yb[w] > np.quantile(E[2022, top, "S", l][w], .95, 1)).mean() for l in ls])
            print(f"{tx:6s}{zn:8s} n={w.sum():4d} obs {yb[w].mean():.2f} members {ms} | Z/S {r('Z', 'S')} B/S {r('B', 'S')} G/S {r('G', 'S')} B/Z {r('B', 'Z')} | cal: S/S {r('Scal', 'S')} Zcal/Scal {r('Zcal', 'Scal')} Bcal/Scal {r('Bcal', 'Scal')} | above S p95 {hi:.3f}", flush=True)
