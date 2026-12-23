"""T1: how much of the winter-pole error of the net (F1a mean fed with a PERFECT 18-34 km column = MERRA-2) can outside information explain, by source and age?
Written before the run. Rows: |lat| >= 45, winter half (all used for the fit); scored on the winter pole only (|lat| >= 50, season > .5).
Fit 2006-2021, one winter left out at a time, each hemisphere on its own; ridge strength out of (.03, .1, .3, 1, 3) x rows by the left-out score (same for all levels of a set). DEV 2022-23: fit on all of 2006-21, only looked at.
Arms are added to 'own' (= own 18-34 km column, season, latitude: the corrector that is known to be a tie).
Mode of each set: *_0 needs an analysis of the launch day (N, or F if a forecast field takes its place); *_5 and later = N with late data; clock on past dates only (N).
Truths: T of MLS and of SABER (separately; MLS fields as predictor of SABER truth = other instrument); u, v of MLS balance wind (no tides, waves 0-2 only) and MERRA-2 (second, the net was trained on it).
 ERA5 does not use MLS or SABER T, so ERA5 -> satellite is an independent check. MLS of the same day against balance wind is NOT (same data): shown only for lag >= 10 and as the ceiling.
PASS for a source (all must hold, on winters left out): CRPS at 36-70 km at least 5 % better than 'own', winter interval below 0, for T on BOTH satellites or for u or v on balance wind; no band worse by > 1 %. DEV sign the same.
KILL: less than 2 %. Interval: bootstrap over winters x hemisphere. Usage: p3_ceiling.py WP [step]"""
import sys, os
WP = os.path.abspath(sys.argv[1])
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import crps_g, bi, BANDS, np
B = [bi(*b) for b in BANDS]; Q = bi(36, 70); LAMS = (.03, .1, .3, 1, 3); C3 = np.r_[0:21:2]
SRC = {"era 10 hPa": "e10_{}", "era 1 hPa": "e1_{}", "era at site": "site_{}", "MLS field": "mls_{}", "SABER field": "sab_{}"}
def load(cols):
    out = []
    for y in range(2006, 2024):
        p = f"{WP}/f_{y}.npz"
        if os.path.exists(p):
            with np.load(p) as z: out.append({k: z[k] for k in cols})
    return {k: np.concatenate([o[k] for o in out]) for k in cols}
M = load(["eT", "eu", "ev", "mu_u", "mu_v", "own", "sea", "lat", "lon", "day", "kind", "doy", "year", "dsince", "clock", "sdT", "sdu", "sdv"])
n = len(M["day"]); S = M["lat"] < 0; mon = M["day"].astype("datetime64[D]").astype("datetime64[M]").astype(int) % 12 + 1
win = np.where(S, M["year"], M["year"] + (mon >= 7)) + 10000 * S; dev = np.where(S, M["year"] >= 2022, win >= 2023) | (M["year"] >= 2022)
pole = (abs(M["lat"]) >= 50) & (np.cos(2 * np.pi * (M["doy"] - 10) / 365.25) * np.sign(M["lat"]) > .5)
print("rows", n, "pole rows", pole.sum(), "winters fit N/S", len(np.unique(win[~dev & ~S])), len(np.unique(win[~dev & S])), "dates", len(np.unique(M["day"][~dev])), flush=True)
def fitpred(F, Y, ok, lams=LAMS):
    """left-out prediction for fit rows, full-fit prediction for DEV; one hemisphere at a time; rows not ok stay nan. Y (n, k) finite where ok."""
    best = None
    P = {l: np.full(Y.shape, np.nan, np.float32) for l in lams}
    for h in (False, True):
        tr = np.flatnonzero(ok & ~dev & (S == h)); te = np.flatnonzero(ok & dev & (S == h))
        if len(tr) < 500: continue
        f = F[tr].astype(np.float64); m, s = f.mean(0), f.std(0) + 1e-6; f = np.c_[np.ones(len(tr)), (f - m) / s]; y = Y[tr].astype(np.float64)
        A, b = f.T @ f, f.T @ y; I = np.eye(f.shape[1]); I[0, 0] = 0
        for w in np.unique(win[tr]):
            i = win[tr] == w; g = f[i]; a, c = A - g.T @ g, b - g.T @ y[i]
            for l in lams: P[l][tr[i]] = g @ np.linalg.solve(a + l * (~i).sum() * I, c)
        if len(te):
            g = np.c_[np.ones(len(te)), (F[te] - m) / s]
            for l in lams: P[l][te] = g @ np.linalg.solve(A + l * len(tr) * I, b)
    q = ok & ~dev & pole; e = {l: np.nanmean((Y[q] - P[l][q]) ** 2) for l in lams}; l = min(e, key=e.get); return P[l], l
def crps(Y, P, q):
    """spread = left-out rms per level, latitude third and hemisphere, from fit winters"""
    c = np.full(Y.shape, np.nan)
    for h in (False, True):
        for a, b in ((45, 58), (58, 70), (70, 91)):
            i = (S == h) & (abs(M["lat"]) >= a) & (abs(M["lat"]) < b); t = i & q & ~dev
            if t.sum() < 30: continue
            s = np.sqrt(np.nanmean((Y[t] - P[t]) ** 2, 0)); c[i & q] = crps_g(Y[i & q], P[i & q], s)
    return c
def boot(a, b, w, nb=1000):
    k = np.isfinite(a) & np.isfinite(b); a, b, w = a[k], b[k], w[k]; u, i = np.unique(w, return_inverse=True); A, C = np.bincount(i, a), np.bincount(i, b); r = np.random.default_rng(0).integers(0, len(u), (nb, len(u)))
    q = 100 * (A[r].sum(1) / C[r].sum(1) - 1); return 100 * (A.sum() / C.sum() - 1), *np.percentile(q, [2.5, 97.5])
def line(nm, Y, P, Pb, q, l):
    """printed: 4 bands CRPS % vs own, 36-70 km with interval, share of the own error variance explained, DEV"""
    c, b = crps(Y, P, q), crps(Y, Pb, q); f, d = q & ~dev, q & dev; r = lambda i, K: 100 * (np.nanmean(c[i][:, K]) / np.nanmean(b[i][:, K]) - 1)
    v = [100 * (1 - np.nanmean((Y - P)[f][:, K] ** 2) / np.nanmean((Y - Pb)[f][:, K] ** 2)) for K in B]; m, lo, hi = boot(np.nanmean(c[f][:, Q], 1), np.nanmean(b[f][:, Q], 1), win[f])
    print(f"  {nm:26s} l {l:<4} | " + " ".join(f"{r(f, K):+6.1f}" for K in B) + f" | {m:+6.1f} [{lo:+.1f}, {hi:+.1f}] | var " + " ".join(f"{x:+5.0f}" for x in v) + " | DEV " + " ".join(f"{r(d, K):+6.1f}" for K in B) + (f" {r(d, Q):+6.1f}" if d.any() else ""), flush=True)
if __name__ == "__main__":
    X0 = np.c_[M["own"], M["sea"]]; lags = {"e": (0, 5, 10, 15, 20, 30), "m": (0, 10, 20, 30)}
    miss = lambda nm: load([nm])[nm]
    for tn, Y, kinds in (("T on MLS", M["eT"], (0,)), ("T on SABER", M["eT"], (1,)), ("u on balance wind", M["eu"], (0,)), ("v on balance wind", M["ev"], (0,)), ("u on MERRA-2", M["mu_u"], (0,)), ("v on MERRA-2", M["mu_v"], (0,))):
        col = np.isfinite(Y[np.isin(M["kind"], kinds)]).mean(0) > .5; Y = np.where(col, Y, 0)   # levels without truth: counted as nan below
        base_ok = np.isin(M["kind"], kinds) & np.isfinite(Y).all(1); raw = np.zeros(Y.shape, np.float32)
        Yn = np.where(col, Y, np.nan); P0, l0 = fitpred(X0, Y, base_ok)
        q = base_ok & pole; print(f"\n{tn}: rows {(q & ~dev).sum()} winters {len(np.unique(win[q & ~dev]))} DEV rows {(q & dev).sum()} winters {len(np.unique(win[q & dev]))}; rms error of the net by band " + " ".join("%.1f" % np.sqrt(np.nanmean(Yn[q & ~dev][:, K] ** 2)) for K in B) + "\n   columns: CRPS % against 'own' at 36-46, 48-56, 58-66, 68-76 | 36-70 km [winters] | variance explained % | DEV")
        line("net alone (no corrector)", Yn, raw, P0, q, 0)
        def arm(nm, F):
            ok = base_ok & np.isfinite(F).all(1)
            if (ok & pole & ~dev).sum() < 800: print("  ", nm, "too few rows", (ok & pole & ~dev).sum()); return
            pb, _ = fitpred(X0, Y, ok); p, l = fitpred(np.c_[X0, F], Y, ok); line(nm + ("" if ok[q].mean() > .97 else f" ({100 * ok[q].mean():.0f}% rows)"), Yn, p, pb, ok & pole, l)
        arm("(e) days since reversal", M["clock"])
        for s, t in SRC.items():
            for L in lags["m" if "field" in s else "e"]:
                try: F = miss(t.format(L))
                except KeyError: continue
                arm(f"{s}, {L} d", F)
        a = lambda L: np.c_[miss(f"e10_{L}"), miss(f"e1_{L}"), miss(f"site_{L}"), M["clock"]]
        for L in (0, 5, 10): arm(f"all ERA5 {L} d + clock", a(L))
        arm("ERA5 5 d + MLS 10 d + clock", np.c_[a(5), miss("mls_10")])
