"""Part 1: a second instrument. Radio-occultation temperature (2006-2021, cosmic1 + cosmic2) where there are few balloons.
Net input: T at 16-18 km from RO itself, u and v at 16-18 km from the monthly climatology (RO has no wind), elevation 0, height above sea level. The cost of that swap is measured first on comparison balloons below 300 m.
RULE: issue = T bias far from balloons minus T bias near stations (same latitude band) > 0.8 K with CI (days) clear of 0, or cov90 outside .85-.95 far away but not near."""
from lib import *
import glob
from tempest.geo import clim_global as cg
from strat_ext import qbo_table, qbo_at
P = lambda t: f"{t[0]:+.2f} [{t[1]:+.2f},{t[2]:+.2f}]"; TAB = qbo_table(); C = cg.load("models/global/clim_1deg_le2020.npz"); nm = [str(x) for x in C["names"]]; IX = [nm.index(f"{v}_{h}") for v in "uv" for h in (16000, 17000, 18000)]
def wind(lat, lon, t):
    o = [cg.predict(C, lat[a:a + 4000], lon[a:a + 4000], t[a:a + 4000])[0][:, IX] for a in range(0, len(lat), 4000)]; return np.concatenate(o)
off = 273.15 if np.nanmean(get("T", np.arange(2000), IC)) < 100 else 0.0; print("cache T in Celsius:", off > 0)
def go(lat, lon, t, elev, T3, w, qb): X = features(lat, lon, t, elev, {"u": w[:, :3], "v": w[:, 3:], "T": T3}, qb); mu, sd = EXT.predict(X); return (mu[:, 2 * E:] + T3[:, 2:3]), sd[:, 2 * E:]
BL = {"tropics <20": (0, 20), "20-50": (20, 50), "50-90 N": (50, 90), "50-90 S": (-90, -50)}
inb = lambda la, b: (la >= b[0]) & (la <= b[1]) if b[0] >= 50 or b[0] < 0 else (np.abs(la) >= b[0]) & (np.abs(la) < b[1])
i = np.flatnonzero((M["grp"] == 2) & (M["yr"] >= 2006) & (M["yr"] <= 2021) & (M["elev"] < 300)); i = np.sort(np.random.default_rng(0).permutation(i)[:15000]); X, Y = xy(i); ok = np.isfinite(X).all(1); i, X, Y = i[ok], X[ok], Y[ok]
yb = Y[:, 2 * E:] + X[:, 18:19]; m0, s0 = go(M["lat"][i], M["lon"][i], M["time"][i], M["elev"][i], X[:, 16:19], X[:, 10:16], X[:, 19:]); m1, s1 = go(M["lat"][i], M["lon"][i], M["time"][i], M["elev"][i], X[:, 16:19], wind(M["lat"][i], M["lon"][i], M["time"][i]), X[:, 19:])
HB = {"19-24": range(0, 6), "25-30": range(6, 12), "32-34": range(12, 14)}; print("\ncost of climatological winds, comparison balloons: T bias (K), rmse, cov90 with real wind -> with climatology")
cv = lambda y, m, s: np.mean((np.abs(y - m) < 1.645 * s)[np.isfinite(y)])
for b, q in BL.items():
    k = inb(M["lat"][i], q)
    for h, c in HB.items(): c = list(c); y = yb[k][:, c]; print(f"  {b:12s} {h}: bias {np.nanmean(y-m0[k][:, c]):+.2f} -> {np.nanmean(y-m1[k][:, c]):+.2f}  rmse {np.sqrt(np.nanmean((y-m0[k][:, c])**2)):.2f} -> {np.sqrt(np.nanmean((y-m1[k][:, c])**2)):.2f}  cov {cv(y, m0[k][:, c], s0[k][:, c]):.3f} -> {cv(y, m1[k][:, c], s1[k][:, c]):.3f}")
F = [f for s in ("cosmic1", "cosmic2") for f in sorted(glob.glob(f"data/raw/ro_d7_40km/{s}/*.npz")) if int(os.path.basename(f)[:4]) <= 2021]; A = []
for f in F:
    z = np.load(f)
    if len(z["lat"]) == 0: print("empty file skipped"); continue
    q = np.unique(np.linspace(0, len(z["lat"]) - 1, 400).astype(int)); H0 = z["z"] if "z" in z.files else np.arange(8000, 40001, 500); hi = [int(np.argmin(np.abs(H0 - x))) for x in (16000, 17000, 18000, *EXT_M)]
    t = np.array([np.datetime64(f"{int(y):04d}-{int(m):02d}-{int(d):02d}") for y, m, d in zip(*(np.broadcast_to(z[k], len(z["lat"]))[q] for k in ("year", "month", "day")))]) .astype("datetime64[m]") + (np.broadcast_to(z["hour"], len(z["lat"]))[q].astype(float) * 60).astype("timedelta64[m]")
    A.append((z["lat"][q].astype(float), z["lon"][q].astype(float), t, z["T"][q][:, hi].astype(float) - off))
la, lo, t, T = (np.concatenate([a[k] for a in A]) for k in range(4)); lo = (lo + 180) % 360 - 180; ok = np.isfinite(T).all(1) & (T > 150 - off).all(1) & (T < 330 - off).all(1) & np.isfinite(la + lo); la, lo, t, T = la[ok], lo[ok], t[ok], T[ok]; print("\nRO profiles", len(la), "files", len(F), "years", t.min(), t.max())
j = np.unique(M["st"], return_index=True)[1]; j = j[np.isin(M["grp"][j], (0, 1, 2))]; v3 = lambda a, b: np.stack([np.cos(np.radians(a)) * np.cos(np.radians(b)), np.cos(np.radians(a)) * np.sin(np.radians(b)), np.sin(np.radians(a))], 1); dist = 6371 * np.arccos(np.clip((v3(la, lo) @ v3(M["lat"][j], M["lon"][j]).T).max(1), -1, 1))
low = j[M["elev"][j] < 300]; dl = 6371 * np.arccos(np.clip((v3(la, lo) @ v3(M["lat"][low], M["lon"][low]).T).max(1), -1, 1)); near, far = dl < 300, dist > 1000
m, s = go(la, lo, t, 0.0, T[:, :3], wind(la, lo, t), qbo_at(TAB, t)); y = T[:, 3:]; day = t.astype("datetime64[D]").astype(int)
print("T, RO minus model (K): near a low station (<300 km) | far (>1000 km) | far minus near; cov90 near / far; rmse near / far")
R = np.random.default_rng(1)
for b, q in BL.items():
    k = inb(la, q)
    for h, c in HB.items():
        c = list(c); e = (y - m)[:, c].mean(1); a, f = k & near, k & far; bn, bf = boot(e[a], day[a]), boot(e[f], day[f]); u = np.unique(day[k]); D_ = []
        ix = {d: (np.flatnonzero(a & (day == d)), np.flatnonzero(f & (day == d))) for d in u}; sa = np.array([[e[p].sum(), len(p), e[r].sum(), len(r)] for p, r in ix.values()]); w = R.multinomial(len(u), np.full(len(u), 1 / len(u)), 400) @ sa; D_ = w[:, 2] / w[:, 3] - w[:, 0] / w[:, 1]
        print(f"  {b:12s} {h}: {P(bn)} | {P(bf)} | {bf[0]-bn[0]:+.2f} [{np.percentile(D_, 2.5):+.2f},{np.percentile(D_, 97.5):+.2f}] ; {cv(y[a][:, c], m[a][:, c], s[a][:, c]):.3f} / {cv(y[f][:, c], m[f][:, c], s[f][:, c]):.3f} ; {np.sqrt(np.mean((y-m)[a][:, c]**2)):.2f} / {np.sqrt(np.mean((y-m)[f][:, c]**2)):.2f}  n {a.sum()} / {f.sum()}")
w = pd.DatetimeIndex(t).month.to_numpy(); print("\nfar from balloons by season, T 25-30 km:")
for b, q in BL.items(): print(f"  {b:12s}", "  ".join(f"{sn} {P(boot((y-m)[k][:, 6:12].mean(1), day[k]))}" for sn, ms in (("DJF", (12, 1, 2)), ("MAM", (3, 4, 5)), ("JJA", (6, 7, 8)), ("SON", (9, 10, 11))) for k in [inb(la, q) & far & np.isin(w, ms)]))
rg = np.diff(T[:, 2 + 0:15], axis=1); print("\nroughness of T at 24-30 km (rms second difference), RO far, by band:", {b: round(float(np.diff(T[inb(la, q) & far][:, 8:15], 2, axis=1).std()), 2) for b, q in BL.items()}, "| near:", {b: round(float(np.diff(T[inb(la, q) & near][:, 8:15], 2, axis=1).std()), 2) for b, q in BL.items()})
