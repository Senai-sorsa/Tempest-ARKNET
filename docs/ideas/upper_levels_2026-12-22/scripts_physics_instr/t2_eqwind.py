"""Ideas 8 + 26 + 29: tropical zonal wind above 34 km from SABER pressure alone (balance at the equator: u = -(d2 Phi/dy2)/beta), refereed by rocketsondes.
SABER day files 2002-2021 (|lat| < 24): ln p at fixed height; per month, ascending/descending halves (two local times) weigh the same.
Fit ln p = c0 + a1 y + a2 y2 + a3 y3 + a4 y4 (y distance from the equator); symmetric part gives u = -RT (2 a2 + 4 a4 y2) / beta. Odd part ignored,
so the answer is for the mean of north and south; the referee is therefore the mean of 8 S (Ascension) and 8.7 N (Kwajalein) month means, 1969-88.
RULE (before the run): 36-70 km rms error of the 12 month x height table at least 5 % below BOTH the served layer (filled across the equator)
and the MERRA-2 table (0r1), year-bootstrap (rockets) CI of the difference < 0. Repair: one = average of SABER and MERRA-2 tables.
Also printed: half-year (semiannual) and year wave size and phase of each table."""
from rk import *
import glob
from w1_wind import layer
H = np.arange(36, 77, 2); R, OM, RE = 287.05, 7.2921e-5, 6.371e6; be = 2 * OM / RE
acc = [[[], []] for _ in range(12)]; Tm = [[] for _ in range(12)]
for p in sorted(glob.glob("data/raw/sat_d8/saber/20[0-2][0-9]_*.npz")):
    yy, dd = os.path.basename(p)[:-4].split("_")
    if int(yy) > 2021: continue
    with np.load(p, allow_pickle=False) as s:
        la = s["lat"].astype(float); zk = s["z_km"].astype(float); lp = s["lnp_hpa"].astype(float); T = s["T"].astype(float); sec = s["sec"].astype(float); lo = s["lon"].astype(float)
    if la.ndim > 1: la, lo = la[:, 40], lo[:, 40]
    if sec.ndim > 1: sec = sec[:, 40]
    if sec.max() > 1e5: sec = sec / 1000.0
    mo = int(str(np.datetime64(yy + "-01-01") + np.timedelta64(int(dd) - 1, "D"))[5:7]) - 1; k = [int(np.argmin(abs(zk - h))) for h in H]
    ls = (sec / 3600 + lo / 15) % 24; w = np.abs(la) < 24; L = lp[w][:, k]; ok = np.isfinite(L).all(1); la, L, ls = la[w][ok], L[ok], ls[w][ok]
    if len(la) < 60: continue
    ph = np.angle(np.exp(1j * 2 * np.pi * ls / 24).mean() if 0 else np.exp(2j * 2 * np.pi * ls / 24).mean()) / 2; hf = np.cos(2 * np.pi * ls / 24 - ph) > 0
    for q_ in (0, 1):
        g = hf == bool(q_)
        if g.sum() < 30: continue
        y = np.deg2rad(la[g]) * RE / 1e6; c = np.linalg.lstsq(np.stack([y ** i for i in range(5)], 1), L[g], rcond=None)[0]; acc[mo][q_].append(c)
    Tm[mo].append(np.nanmean(T[w][ok][:, k], 0))
print("fits per month", [len(a[0]) + len(a[1]) for a in acc])
def usab(y): return np.stack([-R * np.mean(Tm[m], 0) * np.mean([np.mean(acc[m][q_], 0)[2] * 2 + 12 * 0 + 4 * np.mean(acc[m][q_], 0)[4] * y ** 2 for q_ in (0, 1)], 0) / 1e12 / be for m in range(12)])
S = usab(np.deg2rad(8.3) * RE / 1e6)
d = rockets(("U",)); zz = d["z"]; ASC, KWA = "61902", "91366"
sel = {s: d["st"] == s for s in (ASC, KWA)}; ii = [int(np.argmin(abs(zz - h))) for h in H]
def rtab(rng=None):
    o = []
    for s, g in sel.items():
        yr = np.unique(d["year"][g]); pick = yr if rng is None else rng.choice(yr, len(yr)); U = d["U"][:, ii]; t = np.full((12, len(H)), np.nan)
        cnt = np.array([(pick == y).sum() for y in range(1960, 1995)])[d["year"] - 1960] * g
        for m in range(12):
            j = (d["month"] == m) & (cnt > 0); W = cnt[j][:, None] * np.isfinite(U[j]); t[m] = np.where(W.sum(0) >= 8, (W * np.nan_to_num(U[j])).sum(0) / np.maximum(W.sum(0), 1), np.nan)
        o.append(t)
    return np.mean(o, 0)
def serv():
    o = []
    for la, lo in ((-8.0, -14.4), (8.7, 167.7)):
        L, _ = layer(dict(lat=np.full(12, la), lon=np.full(12, lo), month=np.arange(12)), "u", np.zeros(12)); K, _ = layer(dict(lat=np.full(12, la), lon=np.full(12, lo), month=np.arange(12)), "u", np.ones(12))
        keep = (K - L)[0]; p34 = None
        from w1_wind import W as WB
        lc = WB["mls_lat"].astype(float); j = np.searchsorted(lc, la) - 1; w = (la - lc[j]) / (lc[j + 1] - lc[j]); C = (1 - w) * WB["mls_u"][:, j] + w * WB["mls_u"][:, j + 1]; x = np.deg2rad(lo)
        P = C.astype(float) @ np.array([1, np.cos(x), np.sin(x), np.cos(2 * x), np.sin(2 * x)]); o.append(np.stack([np.interp(H, WB["mls_z_km"], r) for r in P]))
    return np.mean(o, 0)
def mer():
    b = np.load("models/global/upper_wind_eq_v1/upper_wind_eq.npz", allow_pickle=False); o = []
    for la, lo in ((-8.0, -14.4), (8.7, 167.7)):
        j = np.argmin(abs(b["lat"] - la)); i = np.argmin(abs((b["lon"] - lo + 180) % 360 - 180)); t = b["u"][:, :, :, j, i].mean(1)
        o.append(np.stack([np.interp(H, b["z"] / 1e3, r) for r in t]))
    return np.mean(o, 0)
E = {"served layer": serv(), "MERRA-2": mer(), "SABER balance": S}; E["SABER+MERRA-2"] = (S + E["MERRA-2"]) / 2
Q = H <= 70; ref = rtab(); rng = np.random.default_rng(0); bs = [rtab(rng) for _ in range(300)]; rms = lambda a, r, q=Q: np.sqrt(np.nanmean((a - r)[:, q] ** 2))
print("levels with rocket month means", np.isfinite(ref).sum(0).tolist(), "| rocket table sd %.1f m/s" % np.nanstd(ref[:, Q]))
for k, a in E.items():
    print(f"{k:14s} rms error 36-70 km %.1f m/s | by band" % rms(a, ref), " ".join("%.1f" % rms(a, ref, (H >= B[0]) & (H <= B[1])) for B in BANDS), "| bias", " ".join("%.1f" % np.nanmean((a - ref)[:, (H >= B[0]) & (H <= B[1])]) for B in BANDS),
          "| r %.2f" % np.corrcoef(a[:, Q][np.isfinite(ref[:, Q])], ref[:, Q][np.isfinite(ref[:, Q])])[0, 1], "|", " ".join(f"vs {r}: %.1f %% [%.1f, %.1f]" % (100 * rms(a, ref) / rms(E[r], ref) - 100, *np.percentile([100 * rms(a, b) / rms(E[r], b) - 100 for b in bs], [2.5, 97.5])) for r in ("served layer", "MERRA-2") if r != k))
print("\nhalf-year wave: size m/s @ month of first westerly peak | year wave size"); t = np.arange(12) + .5
for k, a in [("rockets", ref)] + list(E.items()):
    o = []
    for h in (40, 46, 50, 56, 60, 66, 70):
        x = a[:, list(H).index(h)]; 
        if not np.isfinite(x).all(): o.append(f"{h}: -"); continue
        c = 2 * (x * np.exp(-2j * np.pi * 2 * t / 12)).mean(); c1 = 2 * (x * np.exp(-2j * np.pi * t / 12)).mean(); o.append("%d: %4.1f@%.1f|%4.1f" % (h, abs(c), (-np.angle(c) / (2 * np.pi) * 6) % 6, abs(c1)))
    print(f"  {k:14s}", "  ".join(o))
