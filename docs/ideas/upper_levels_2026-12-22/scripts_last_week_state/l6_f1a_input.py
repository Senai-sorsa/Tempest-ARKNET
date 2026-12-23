"""Idea 3: old state into F1a's INPUT (18-34 km) or onto its OUTPUT? T at 36-76 km against MLS and SABER. Usage: l6_f1a_input.py <cache dir>
Step 1: correct the chain's T, u, v at 20-34 km with its own error L days ago (zonal mean, waves 1, 2 with free shift, rest; season terms; per 15 deg band), fitted on ERA5 of the day,
2004-14 only (fit years get left-out-block predictions); ln p at 34 km recomputed from the corrected T. Step 2: run F1a on it. Step 3: same bias, tide, own and spread refit for all arms.
Arms: own = today's chain; in{L} = F1a on corrected inputs; perfect = F1a on ERA5 of the same day at 18-34 km (upper limit of any input fix, not usable live);
 out{L} = output correction of l3 (B arm); both{L}.
QUESTION, RULE (before the run): fit <= 2014, judge 2015-21. An arm is "better" if its CRPS at 34-50 km is lower by at least 1 point of the own arm on BOTH instruments;
if both{L} does not beat out{L} by 1 point, use the simpler output correction."""
import os, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 4)); W0 = sys.argv[1] = os.path.abspath(sys.argv[1]); os.chdir(ROOT); sys.path.insert(1, ROOT)
from lw import *
from l2_feat_h import H as SH, A0
from tempest.output import upper_f1a as FA
Bm = FA.load(); cl = np.load(W + "/clim.npz"); cE, cC = cl["E"][..., :9], cl["C"][..., :9]; LS = (5, 10); Rd, G0 = 287.05, 9.80665
lon = z["lon"].astype(float) % 360; A = np.clip((84 - lat.astype(float)) / 6, 0, 27.999); B = lon / 10; i, j = A.astype(int), B.astype(int) % 36; A, B = (A - i)[:, None, None, None], (B - B.astype(int))[:, None, None, None]
dates = np.load(W + "/g_2004.npz")["date"]; dy = {y: A0(np.load(f"{W}/g_{y}.npz")["date"]) for y in range(2003, 2024)}; dates = np.concatenate(list(dy.values())); yd = np.repeat(list(dy), [len(v) for v in dy.values()]); fst = {y: np.flatnonzero(yd == y)[0] for y in dy}; cache = {}
def year(y):
    if y not in cache:
        for k in [k for k in cache if k < y - 1]: cache.pop(k)
        g = np.load(f"{W}/g_{y}.npz"); h = SH(A0(g["date"])).astype("f4"); E = g["E"][..., :9].astype("f4"); C = g["C"][..., :9].astype("f4"); cache[y] = (E, E - C, E - C - np.tensordot(h, cE - cC, (1, 0)))
    return cache[y]
def split(f):
    Q = np.fft.rfft(f, axis=1); o = [np.broadcast_to(f.mean(1, keepdims=True), f.shape)]
    for k in (1, 2):
        for ph in (1, 1j): g = np.zeros_like(Q); g[:, k] = Q[:, k] * ph; o.append(np.fft.irfft(g, 36, axis=1))
    g = Q.copy(); g[:, :3] = 0; return np.stack(o + [np.fft.irfft(g, 36, axis=1)], 2)
def at(g, r): j2 = (j[r] + 1) % 36; return (g[i[r], j[r]] * (1 - B[r]) + g[i[r], j2] * B[r]) * (1 - A[r]) + (g[i[r] + 1, j[r]] * (1 - B[r]) + g[i[r] + 1, j2] * B[r]) * A[r]
now = np.zeros((n, 2, 3, 9), "f4"); old = {L: np.zeros((n, 6, 3, 9), "f4") for L in LS}
for d in np.unique(day):
    r = np.flatnonzero(day == d)
    for L in (0, *LS):
        c = np.flatnonzero((d - dates >= max(L - 1, 0)) & (d - dates <= L + (3 if L else 0))); q = c[abs(d - dates[c] - L).argmin()]; E, D, Da = year(yd[q]); m = q - fst[yd[q]]
        if L: old[L][r] = at(split(Da[m]), r)
        else: now[r] = at(np.stack([E[m], D[m]], 2), r)
mo = mon % 12; doy = (D_ - D_.astype("M8[Y]").astype("M8[D]")).astype(int); lo = (lon + 180) % 360 - 180
def f1a(X9):
    """X9 (n, 3 [T u v], 9 levels 18-34 km) -> T mean at 36-76 km"""
    out = np.zeros((n, 21), "f4")
    for s in range(0, n, 20000):
        q = slice(s, s + 20000); X = np.zeros((len(lat[q]), 5, 30), "f4"); X[:, :3, FA.IN_K] = X9[q]; T = X9[q][:, 0]; ia = np.abs(Bm["o3_lat"][None] - lat[q][:, None]).argmin(1); io = np.abs((Bm["o3_lon"][None] - lo[q][:, None] + 180) % 360 - 180).argmin(1); hi = ((hr[q] >= 6) & (hr[q] < 18)).astype(int)
        X[:, 3, FA.IN_K] = Bm["o3"][mo[q], hi, :, ia * Bm["o3_lon"].size + io]; X[:, 4, FA.K34] = lnp18 [q] - (G0 / Rd * 1000. * (1 / T[:, 1:] + 1 / T[:, :-1])).sum(1); assert 6 < np.median(X[:, 4, FA.K34]) < 7
        out[q] = FA.predict(Bm, {"X": X, "lat": lat[q].astype("f4"), "lon": lo[q].astype("f4"), "month": mo[q].astype(int), "doy": doy[q].astype("f4"), "hour": hr[q]})[1][:, 0]
    return out
# ln p at 18 km: from ERA5's own 100 hPa height at the place, one hydrostatic step with the row's 17 km T
import eccodes as ec
H100 = np.zeros(n)
for y in range(2004, 2024):
    o = {}
    with open(f"data/raw/era5_ml_z/{y}.grib", "rb") as f:
        while (g := ec.codes_grib_new_from_file(f)) is not None:
            if ec.codes_get(g, "level") == 100 and ec.codes_get(g, "hour") == 0: o[A0(np.array([ec.codes_get(g, "date")]))[0]] = ec.codes_get_values(g).reshape(91, 180)[3:88:3, ::5] / G0
            ec.codes_release(g)
    for d in np.unique(day[yr == y]): r = np.flatnonzero(day == d); H100[r] = at(o[d][:, :, None, None, None], r)[:, 0, 0, 0]
lnp18 = np.log(1e4) - (18000. - H100) * G0 / Rd / z["top"][:, 1].astype(float)
X0 = z["mB"][:, :, :9].astype("f4"); t0 = f1a(X0); print("check: my F1a call against the cached chain T at 36-76 km, rms", np.sqrt(((t0 - z["mB"][:, 0, 9:]) ** 2).mean()).round(2), "K")
base = {"own": t0, "perfect": f1a(now[:, 0])}
for L in LS:
    Xc = X0.copy()
    for v in range(3):
        for k in range(1, 9):
            y = now[:, 1, v, k]; x = np.c_[np.ones((n, 1)), cs, sn, sea(old[L][:, :, v, k]), sea(top)].astype("f8"); add = np.zeros(n)
            for b in np.unique(band):
                g = np.flatnonzero(band == b); m = FIT[g]; fo = (yr[g] - 2004) // 3; xx = x[g]; mu, sc = xx[m].mean(0), xx[m].std(0) + 1e-6; mu[0], sc[0] = 0, 1; xx = (xx - mu) / sc
                S_ = lambda a: np.linalg.solve(xx[a].T @ xx[a] + .02 * a.sum() * np.eye(xx.shape[1]), xx[a].T @ y[g][a]); add[g] = xx @ S_(m)
                for f in range(4): h = m & (fo == f); add[g[h]] = xx[h] @ S_(m & (fo != f))
            Xc[:, v, k] += add
    j_ = JUD; print(f"input fix age {L}: rms against ERA5 of the day at 20-34 km, 2015-21, before -> after:", " ".join(f"{c} {np.sqrt(((X0 - now[:, 0])[j_, v, 1:] ** 2).mean()):.2f}->{np.sqrt(((Xc - now[:, 0])[j_, v, 1:] ** 2).mean()):.2f}" for v, c in enumerate("Tuv")), flush=True); base[f"in{L}"] = f1a(Xc)
def cols(L):
    def g(k): f = np.asarray(F(L)[:, :, min(k, 16)], "f4"); return {"own": own(k), "S": sea(f[:, [0, 1, 2, 3, 4, 5, 12]]), "D": sea(f[:, 6:12])}
    return g
R = {}
full = lambda t: np.c_[z_mB[:, :9], t].astype("f4")
for nm, L, ar in (("own", 5, {"own": ["own"], "out5": ["own", "S", "D"]}), ("own", 10, {"out10": ["own", "S", "D"]}), ("in5", 5, {"in5": ["own"], "both5": ["own", "S", "D"]}), ("in10", 10, {"in10": ["own"], "both10": ["own", "S", "D"]}), ("perfect", 5, {"perfect": ["own"]})): R.update(run(cols(L), ar, full(base[nm]))[0])
for kd, kn in ((0, "MLS"), (1, "SABER")):
    for ln in ("34-50", "50-65", "65-76"):
        ks = LAY[ln] & (Z >= 36); m = JUD & (kind == kd); print(kn, ln, "vs own |", " | ".join(f"{a} {ratio(R[a], R['own'], m, ks)}" for a in R if a != "own"))
