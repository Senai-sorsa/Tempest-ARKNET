"""Does the same-day MLS correction still help when GFS (24 h lead, to 47 km) is already used? 24 dates 2019-21, SABER rows of g1_rows.py (12 UTC +- 3 h), MLS passes >= LAG h old.
Usage: m3_on_gfs.py <m1 dir> <g24 dir> <lag h>
Arms (all fitted without the judged date and dates within 45 days): blend = chain + b + w1 GFS + w2 gfs34 (as g2_score); blend+sat = the same + w3 x smoothed MLS departure; gfs34+sat = gfs34 + b + w3.
One spread factor per height per arm. MLS departures minus their own 10 deg x season mean of all days OUTSIDE the judged year.
RULE (before the run): sat adds if SABER T CRPS 50-70 km of blend+sat is >= 5 % under blend, date CI below 0."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import *
import glob, re, datetime as DT
SAT, G, LAG = sys.argv[1], sys.argv[2], float(sys.argv[3]); L, W, A = 5., 12., 12.
M = [np.load(os.path.join(SAT, f"mls_{y}.npz")) for y in range(2016, 2022)]; M = {k: np.concatenate([m[k] for m in M]) for k in M[0].files}
ok = np.isfinite(M["r"]); r0 = np.nan_to_num(M["r"]).astype("f4"); yrM = (1970 + M["day"] / 365.2425).astype(int)
c = (np.clip((M["lat"] + 90) // 10, 0, 17) * 4 + (M["doy"] // 91.4).clip(0, 3)).astype(int)
R = []; dates = sorted(re.search(r"r_(\d{8})_24", f)[1] for f in glob.glob(f"{G}/r_????????_24.npz"))
num = lambda s: (DT.date(int(s[:4]), int(s[4:6]), int(s[6:])) - DT.date(1970, 1, 1)).days
for q, dt in enumerate(dates):
    d = np.load(f"{G}/r_{dt}_24.npz"); k = d["kind"] == 1; D0 = DT.date(int(dt[:4]), int(dt[4:6]), int(dt[6:])); doy = D0.timetuple().tm_yday; j = np.flatnonzero(M["day"].astype(int) == num(dt))
    if not k.any() or not len(j): print("skip", dt, k.sum(), len(j)); continue
    z = np.load(f"data/raw/sat_d8/saber/{D0.year}_{doy:03d}.npz"); la, lo = d["lat"][k], (d["lon"][k] + 180) % 360 - 180; zl = (z["lon"] + 180) % 360 - 180; own = z["yyyyddd"] == D0.year * 1000 + doy
    dist = np.nan_to_num((la[:, None] - z["lat"][None]) ** 2 + (lo[:, None] - zl[None]) ** 2, nan=1e9) + np.where(own, 0, 1e6)[None]; i = dist.argmin(1); assert dist[np.arange(len(i)), i].max() < 1e-3; t = z["sec"][i] / 3600
    f = yrM != D0.year; B = np.stack([np.bincount(c[f], r0[f, h] * ok[f, h], 72) / np.maximum(np.bincount(c[f], ok[f, h] * 1., 72), 1) for h in range(21)], 1); r = np.where(ok[j], r0[j] - B[c[j]], 0)
    age = t[:, None] - M["t"][j][None]; dl = (lo[:, None] - M["lon"][j][None] + 180) % 360 - 180; dp = la[:, None] - M["lat"][j][None]; x = dl * np.cos(np.radians(la))[:, None]
    w = np.where((age >= LAG) & (abs(dp) < 3 * L) & (abs(x) < 3 * W), np.exp(-.5 * (dp / L) ** 2 - .5 * (x / W) ** 2 - (age - LAG) / A), 0); h = (w @ r) / (w @ ok[j].astype(float) + 1.)
    R.append(dict(y=d["y"][k][:, 0, 9:], ch=d["m_chain"][k][:, 0], g3=d["m_gfs34"][k][:, 0, 9:], gf=d["m_gfs"][k][:, 0], sd=d["s_gfs34"][k][:, 0, 9:], h=h, lat=la, q=np.full(k.sum(), q), n=w.sum(1)))
R = {k: np.concatenate([x[k] for x in R]).astype(float) for k in R[0]}; q = R["q"].astype(int); day = np.array([num(s) for s in dates]); w0 = np.cos(np.radians(R["lat"]))
print("rows", len(q), "dates", len(np.unique(q)), "lag", LAG, "| share with passes near:", np.mean(R["n"] > .5).round(2))
FAC = np.exp(np.linspace(np.log(.4), np.log(3), 25)); ARMS = ("gfs34", "gfs34+sat", "blend", "blend+sat"); o = {a: np.full(R["y"].shape, np.nan) for a in ARMS}; w3 = {a: [] for a in ARMS}
for e in np.unique(q):
    te, tr = q == e, np.abs(day[q] - day[e]) > 45
    for z in range(21):
        iz = min(9 + z, 14); y, C0 = R["y"][:, z], R["g3"][:, z]; one = np.ones(len(q)); p1 = R["gf"][:, iz] - R["ch"][:, iz]; p2 = R["ch"][:, 9 + z] - C0; h = R["h"][:, z]      # index 14 = 46 km
        for a, P in (("gfs34", [one]), ("gfs34+sat", [one, h]), ("blend", [one, p1, p2]), ("blend+sat", [one, p1, p2, h])):
            P = np.stack(P, 1); k = tr & np.isfinite(y) & np.isfinite(P).all(1) & np.isfinite(C0); H = (P[k] * w0[k, None]).T @ P[k]; dg = np.diag(H).copy(); dg[0] = 0
            b = np.linalg.solve(H + .05 * np.diag(dg) + 1e-9 * np.eye(len(H)), (P[k] * w0[k, None]).T @ (y - C0)[k]); m, s = C0 + P @ b, R["sd"][:, z]
            f = FAC[np.argmin([np.average(crps_g(y[k], m[k], f * s[k]), weights=w0[k]) for f in FAC])]; o[a][te, z] = crps_g(y[te], m[te], f * s[te]); w3[a].append(b[-1])
B7 = BANDS + [(50, 70)]; al = np.ones(len(q), bool); hi = abs(R["lat"]) >= 25
def show(nm, a, b, k): print(f"  {nm:26s}", " | ".join("{}-{} {:+.1f} [{:+.1f},{:+.1f}]".format(*h, *boot_ratio(np.nanmean(o[a][:, bi(*h)], 1)[k], np.nanmean(o[b][:, bi(*h)], 1)[k], q[k])) for h in B7), flush=True)
for a, b in (("gfs34+sat", "gfs34"), ("blend", "gfs34"), ("blend+sat", "blend")): show(f"{a} vs {b}", a, b, al); show("   |lat| >= 25", a, b, hi)
for a in ("gfs34+sat", "blend+sat"): print("  weight of the satellite term, 36-76 step 4,", a, np.array(w3[a]).reshape(-1, 21).mean(0)[::2].round(2))
