"""TEST A, the referee. Lidar nights (4 sites, 2002-2021 only) against SABER and MLS passes near them, and SABER against MLS.
Lidar match: |dlat| <= 3, |dlon| <= 15 deg, |dt| <= 6 h, all matches of a night averaged. Pair match: 2 deg, 8 deg, 2 h.
SABER - MLS is repeated with SABER smoothed by a Gaussian of the MLS vertical width (4 km at 34 km to 12 km at 80 km, guessed
from the published 15 km at the top). Night clusters. No tuning; descriptive, so no pass rule except:
DECISION (before the run): an instrument is called 'nearer to the lidar' in a band if its mean |site bias| is smaller by > 0.5 K
with the night-bootstrap CI of the difference above 0. Else 'undecided'. Resolution explains the disagreement if smoothing
removes at least half of the rms level bias SABER - MLS."""
import glob
import sys
sys.path.insert(0, "../scripts_upper_34_80")
from common import *
from common import ZX, np, os
import f1a_lidar_judge as LJ
import f1a_mls_judge as J
from tempest.geo.holdout import locked_mask
E, RE = J.E, 6_356_766.0
OUT = os.path.join(ROOT, "docs/ideas/upper_levels_2026-12-22/scripts_other_fields/")
LAT = {"haute.provence": (43.92, 5.7), "hohenpeissenberg": (47.8, 11.0), "table.mountain.ca": (34.38, -117.68), "mauna.loa.hi": (19.5, -155.6)}
assert not locked_mask([v[0] for v in LAT.values()], [v[1] for v in LAT.values()]).any()
with np.load("data/raw/ndacc_lidar_T.npz") as z:
    L = {k: z[k] for k in z.files}
ly = L["time"].astype("datetime64[Y]").astype(int) + 1970
st = np.append(L["prof_start"], len(L["z_m"]))


def itp(h, x):
    k = np.isfinite(h) & np.isfinite(x); h, x = h[k], x[k]
    if len(h) < 8: return np.full(len(ZX), np.nan)
    o = np.argsort(h); return np.interp(ZX, h[o], x[o], left=np.nan, right=np.nan)


w = np.interp(ZX, [34e3, 80e3], [4e3, 12e3]) / 2.355
K = np.exp(-0.5 * ((ZX[:, None] - ZX) / w[:, None]) ** 2)
smooth = lambda x: np.where(np.isfinite(x), (np.nan_to_num(x) @ K.T) / np.maximum(np.isfinite(x) @ K.T, 1e-9), np.nan)
R = {k: [] for k in ("site", "inst", "night", "month", "year", "d", "lst")}; P = {k: [] for k in ("lat", "month", "year", "day", "d", "ds")}
for f in sorted(glob.glob("data/raw/sat_d8/saber/*.npz")):
    y, doy = int(os.path.basename(f)[:4]), int(f[-7:-4])
    if y > 2021: continue
    t0 = np.datetime64(f"{y}-01-01T00:00:00") + np.timedelta64(doy - 1, "D"); S = {}
    with np.load(f) as z:
        T = np.where((z["T"] > 100) & (z["T"] < 380), z["T"], np.nan).astype(float); zz = z["z_km"] * 1e3
        g = z["yyyyddd"] == y * 1000 + doy
        S["saber"] = (z["lat"][g], (z["lon"][g] + 180) % 360 - 180, z["sec"][g] / 3600, T[g], np.broadcast_to(RE * zz / (RE + zz), T.shape)[g])
    m = f.replace("saber", "mls")
    if os.path.exists(m):
        with np.load(m) as z:
            if "T" in z.files:
                d = {k: z[k] for k in z.files}; g = E.screen(d)
                T = np.where((d["T_prec"] > 0) & (d["T"] > 120) & (d["T"] < 360), d["T"], np.nan).astype(float)
                hr = (E.TAI93 + d["time_tai93"].astype("timedelta64[s]") - t0).astype("timedelta64[s]").astype(float) / 3600
                S["mls"] = (d["lat"][g], d["lon"][g], hr[g], T[g], d["gph_m"][g].astype(float))
    lt = (L["time"].astype("datetime64[s]") - t0).astype(float) / 3600
    N = {}
    for i in np.flatnonzero((lt > -6) & (lt < 30) & np.isin(L["site"], list(LAT)) & (ly <= 2021)):
        x = LJ.lidar_on_gph(L["z_m"][st[i]:st[i + 1]], L["T_K"][st[i]:st[i + 1]], ZX); x = np.where((x > 150) & (x < 320), x, np.nan)
        N.setdefault((str(L["site"][i]), int(np.floor((lt[i] + LAT[str(L["site"][i])][1] / 15 - 12) / 24))), []).append((lt[i], x))
    for (s, n), v in N.items():
        x = np.nanmean([a[1] for a in v], 0); h = np.mean([a[0] for a in v]); la, lo = LAT[s]
        for k, (a, b, c, T, H) in S.items():
            q = np.flatnonzero((abs(a - la) <= 3) & (abs((b - lo + 180) % 360 - 180) <= 15) & (abs(c - h) <= 6))
            if len(q) and np.isfinite(x).sum() > 5:
                for a_, b_ in dict(site=s, inst=k, night=y * 1000 + doy + n, month=int(str(t0)[5:7]) - 1, year=y, lst=np.mean((c[q] + lo / 15) % 24), d=np.nanmean([itp(H[j], T[j]) for j in q], 0) - x).items(): R[a_].append(b_)
    if "mls" in S:
        a, b, c, T, H = S["saber"]; A, B, C, TT, HH = S["mls"]; r = np.random.default_rng(y * 1000 + doy); n = 0
        for i in r.permutation(len(a)):
            q = np.flatnonzero((abs(A - a[i]) <= 2) & (abs((B - b[i] + 180) % 360 - 180) <= 8) & (abs(C - c[i]) <= 2))
            if len(q):
                x = itp(H[i], T[i]); u = np.nanmean([itp(HH[j], TT[j]) for j in q[:4]], 0)
                for a_, b_ in dict(lat=a[i], month=int(str(t0)[5:7]) - 1, year=y, day=y * 1000 + doy, d=x - u, ds=smooth(x[None])[0] - u).items(): P[a_].append(b_)
                n += 1
            if n >= 25: break
R, P = ({k: np.array(v) for k, v in q.items()} for q in (R, P))
np.savez_compressed(OUT + "a_referee.npz", **{"r_" + k: v for k, v in R.items()}, **{"p_" + k: v for k, v in P.items()})
rng = np.random.default_rng(0); BB = [(34, 46), (48, 56), (58, 66), (68, 76)]
print("lidar nights matched:", {(s, k): int(((R["site"] == s) & (R["inst"] == k)).sum()) for s in LAT for k in ("saber", "mls")}, "| SABER-MLS pairs", len(P["d"]))
print("level km      ", " ".join("%5d" % (z / 1e3) for z in ZX[:22:2]))
for k in ("saber", "mls"):
    for s in LAT:
        q = (R["site"] == s) & (R["inst"] == k)
        for nm, w_ in (("all", q), ("NDJF", q & np.isin(R["month"], (10, 11, 0, 1))), ("MJJA", q & np.isin(R["month"], (4, 5, 6, 7)))):
            print(f"{k:5s} - lidar {s[:8]:8s} {nm:4s} {w_.sum():4d}", " ".join("%5.1f" % v for v in np.nanmean(R["d"][w_][:, :22:2], 0)))
print("SABER - MLS          ", " ".join("%5.1f" % v for v in np.nanmean(P["d"][:, :22:2], 0)))
print("SABER smoothed - MLS ", " ".join("%5.1f" % v for v in np.nanmean(P["ds"][:, :22:2], 0)))
a, b = np.nanmean(P["d"][:, :22], 0), np.nanmean(P["ds"][:, :22], 0); print("rms level bias %.2f -> smoothed %.2f K" % (np.sqrt((a * a).mean()), np.sqrt((b * b).mean())))
for lo, hi in BB:
    z = (ZX >= lo * 1e3) & (ZX <= hi * 1e3); D = []
    for it in range(501):
        o = []
        for k in ("saber", "mls"):
            v = []
            for s in LAT:
                x = R["d"][(R["site"] == s) & (R["inst"] == k)][:, z]
                if len(x) < 15: continue
                if it: x = x[rng.integers(0, len(x), len(x))]
                v.append(np.abs(np.nanmean(x, 0)).mean())
            o.append(np.mean(v))
        D.append(o)
    D = np.array(D); e = D[1:, 1] - D[1:, 0]
    print(f"{lo}-{hi} km mean |site bias| SABER {D[0,0]:.2f} MLS {D[0,1]:.2f} | MLS minus SABER {D[0,1]-D[0,0]:+.2f} [{np.percentile(e,2.5):+.2f}, {np.percentile(e,97.5):+.2f}]")
