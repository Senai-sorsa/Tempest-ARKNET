"""Any-date test above 34 km: the spread of outcomes, not the skill for a known column. Usage: a2_score.py <coldir> <rocket_served2.npz>
Arms (all from the same 51 columns of other years, 2005-2021): f1a = each column 18-34 km through F1a (mean + curve, own sd; 4 normal points each); clim = the MERRA-2 values at the
target heights themselves (+ curve for T); f1a_true = F1a on the true column of the day (T only; what every judge so far scored). Scores: pairs of the same source column left out (fair).
QUESTION AND RULE (before the run): f1a must not be worse than clim. If clim beats f1a by >= 2 % in CRPS 36-70 km (CI below 0) on SABER and on lidar (T) or on rockets (u), the served any-date
chain loses information above 34 km and a fix gets a row; otherwise the chain is as good as its own climate and closed for this question."""
import glob, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import *
DR, RK = sys.argv[1:3]; B = uf.load(); CR = np.load(os.path.join(HERE, "..", "scripts_wind_referee", "curve_fit.npz"))["curve"]; ZQ = np.array([-1.15, -.32, .32, 1.15])
F = [np.load(f) for f in sorted(glob.glob(os.path.join(DR, "c_*.npz")))]; X = np.concatenate([f["X"] for f in F]); ID = np.concatenate([f["id"] for f in F]); P = F[0]["P"]
o = np.lexsort((ID[:, 2], ID[:, 1], ID[:, 0])); X, ID = X[o], ID[o]; assert len(X) == 51 * len(P) and (ID[::51, 0] == np.arange(len(P))).all(); n = len(P); p = P[ID[:, 0]]
d = dict(X=X, lat=p[:, 2], lon=p[:, 3], hour=p[:, 5] * 12., month=(p[:, 4] // 3).astype(int), doy=(p[:, 4] % 3 * 10 + np.array([0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334])[(p[:, 4] // 3).astype(int)]).astype(int), year=np.full(len(X), 2015))
ok1 = np.isfinite(X[:, :3][:, :, uf.IN_K]).all((1, 2)); print("columns", len(X), "finite inputs", ok1.mean().round(4)); d["X"] = np.nan_to_num(X.astype(float), nan=0.0) if not ok1.all() else X.astype(float)
MU, SDV = [], []
for a in range(0, len(X), 20000):
    _, m, s = uf.predict(B, {k: v[a:a + 20000] for k, v in d.items()}); MU.append(m.astype(np.float32)); SDV.append(s.astype(np.float32))
MU, SDV = np.concatenate(MU), np.concatenate(SDV); MU[:, 0] += CR; D6 = X[:, :3][:, :, uf.OUT_K].copy(); D6[:, 0] += CR; MU, SDV, D6 = (a.reshape(n, 51, 3, 21) for a in (MU, SDV, D6))
def crps_fair(E, y):                       # E (n, comp, q, 21), y (n, 21): CRPS with pairs of one component left out; nan members skipped
    c, q = E.shape[1:3]; g = np.isfinite(E); e = np.where(g, E, 0.0); N = g.sum((1, 2)); a = (abs(e - y[:, None, None]) * g).sum((1, 2)) / np.maximum(N, 1)
    f = np.sort(np.where(g, E, np.inf).reshape(len(y), c * q, 21), 1); M = f.shape[1]; k = np.arange(M)[None, :, None]; fin = np.isfinite(f); f0 = np.where(fin, f, 0.0); tot = 2 * (f0 * (2 * k - N[:, None] + 1) * fin).sum(1)
    s = np.sort(e, 2); same = 2 * (s * (2 * np.arange(q) - q + 1)[None, None, :, None]).sum((1, 2)); Np = N * (N - q); return np.where(N > 30 * q, a - 0.5 * (tot - same) / np.maximum(Np, 1), np.nan)
def judge(name, y, day, i, v, extra=None, wh=None):
    lat = P[i, 2]; mon = P[i, 4] // 3; win = (abs(lat) > 40) & np.isin((mon + 6 * (lat < 0)) % 12, [10, 11, 0, 1, 2, 3])
    Ef = MU[i][:, :, v][:, :, None] + SDV[i][:, :, v][:, :, None] * ZQ[None, None, :, None]; Ec = D6[i][:, :, v][:, :, None]; Cf, Cc = [], []
    for a in range(0, len(i), 2000): Cf.append(crps_fair(Ef[a:a + 2000].astype(float), y[a:a + 2000])); Cc.append(crps_fair(Ec[a:a + 2000].astype(float), y[a:a + 2000]))
    Cf, Cc = np.concatenate(Cf), np.concatenate(Cc); bad = ~np.isfinite(Cf + Cc + y); Cf[bad] = np.nan; Cc[bad] = np.nan
    lo, hi = np.nanquantile(Ef.reshape(len(i), -1, 21), [.05, .95], 1); l2, h2 = np.nanquantile(Ec.reshape(len(i), -1, 21), [.05, .95], 1); mf, mc = Ef.mean((1, 2)), np.nanmean(Ec, (1, 2)); sf, sc = Ef.std((1, 2)), np.nanstd(Ec, (1, 2))
    for t, q in (("all", np.ones(len(i), bool)), ("winter>40", win), ("other", ~win)):
        if q.sum() < 80: continue
        print(f"{name} {t} n {q.sum()}")
        for h in BANDS + [(36, 70)]:
            k = bi(*h); g = ~bad[q][:, k]; w = lambda a: float(np.sum(a[q][:, k] * g) / g.sum())
            r = boot_ratio(np.nanmean(Cf[q][:, k], 1), np.nanmean(Cc[q][:, k], 1), day[q]); ex = "" if extra is None else f" | true column vs clim {100 * (np.nanmean(extra[q][:, k]) / np.nanmean(Cc[q][:, k]) - 1):+.1f}"
            z = lambda a: np.where(np.isfinite(a), a, 0); inn = lambda a, b: float((((y >= a) & (y <= b))[q][:, k] * g).sum() / g.sum())
            print(f"  {h[0]}-{h[1]} km f1a vs clim {r[0]:+.1f} [{r[1]:+.1f},{r[2]:+.1f}] % | bias f1a {w(z(mf - y)):+.2f} clim {w(z(mc - y)):+.2f} | spread {w(z(sf)):.1f} {w(z(sc)):.1f} | in 90 % {inn(lo, hi):.3f} {inn(l2, h2):.3f}{ex}", flush=True)
def truecol(s, k): q = {a: b[k] for a, b in s.items()}; _, m, sd = predict(q); return crps_g(q["y"], m[:, 0] + CR, sd[:, 0])
s = load("saber", 2022, 2023); i = np.where(P[:, 0] == 0)[0]; k = P[i, 1].astype(int); y = np.where((s["y"][k] > 150) & (s["y"][k] < 330), s["y"][k], np.nan); judge("SABER T", y, s["day"][k], i, 0, truecol(s, k))
s = load("lidar", 2022, 2023); i = np.where(P[:, 0] == 1)[0]; k = P[i, 1].astype(int); y = np.where((s["y"][k] > 150) & (s["y"][k] < 330), s["y"][k], np.nan); judge("lidar T", y, s["day"][k], i, 0, truecol(s, k))
r = np.load(RK); sl = np.clip(np.floor(r["doy"].astype(float) / 365.25 * 36).astype(int), 0, 35); hh = (r["hour"] >= 6) & (r["hour"] < 18); i0 = np.where(P[:, 0] == 2)[0]
key = {tuple(np.round(P[a, 2:6], 1)): a for a in i0}; i = np.array([key[tuple(np.round([float(np.round(a, 1)), float(np.round(b, 1)), c, e], 1))] for a, b, c, e in zip(r["lat"], r["lon"], sl, hh)])
day = r["year"].astype(int) * 100 + r["month"].astype(int)
sb = np.random.default_rng(0).permutation(len(i))[:8000]; sb.sort()
for v, nm in ((1, "u"), (2, "v")): judge(f"rockets {nm} (raw F1a, no half blend)", r["Y"][sb][:, v - 1].astype(float), day[sb], i[sb], v)
