"""Do rocket winds side with SABER or MLS? Usage: ref.py <zm.npz> <rocket.npz>
Thermal wind in a steady west-east flow: (f + 2 u tan(lat)/a) du/dlnp = (R/a) dT/dlat. For each station (25-60 deg) and month the wind is stepped up from the rockets' own mean wind at 10 hPa with
MLS T and with SABER T. y = rocket mean change of u from 10 hPa minus the MLS one, x = SABER one minus MLS one; slope of y on x: 0 = MLS has the right latitude pattern, 1 = SABER has.
RULE (before the run): station bootstrap 95 % range of the slope wholly above .5 = SABER nearer, wholly below .5 = MLS nearer, else undecided; asked for 5-1 hPa and for 1-0.1 hPa.
Known limits: rockets are 1969-88 and at one longitude (standing waves add noise, and perhaps a shift); a fault that is equal at all latitudes cannot be seen."""
import sys, numpy as np
z = np.load(sys.argv[1]); G, LAT = z["G"], z["LAT"]; r = np.load(sys.argv[2]); st, la, U, L = r["station"], r["lat"], r["U"].astype(float), r["LNP"].astype(float); mo = r["t"].astype("M8[M]").astype(int) % 12
g0 = np.argmin(abs(G - np.log(10.))); g = G[g0:]; rng = np.random.default_rng(0); A, RD = 6.371e6, 287.05
rows = []
for s in np.unique(st):
    q = st == s; l0 = float(np.nanmedian(la[q]))
    if not 25 <= abs(l0) <= 60: continue
    for m in range(12):
        i = np.where(q & (mo == m))[0]; P = np.full((len(i), len(g)), np.nan)
        for a, k in enumerate(i):
            o = np.isfinite(U[k]) & np.isfinite(L[k]) & (abs(U[k]) < 200)
            if o.sum() > 15: P[a] = np.interp(-g, -L[k][o], U[k][o], left=np.nan, right=np.nan)
        P = P - P[:, :1] + np.nanmean(P[:, 0]) if len(i) else P
        n = np.isfinite(P).sum(0)
        if len(i) == 0 or n[0] < 15: continue
        ur = np.where(n >= 15, np.nanmean(P, 0), np.nan); W = {}
        for ins in ("mls", "saber"):
            T = z[ins][m][:, g0:]; w = abs(LAT - l0) <= 12.5
            if w.sum() < 4: continue
            X = np.stack([np.ones(w.sum()), np.radians(LAT[w] - l0), np.radians(LAT[w] - l0) ** 2], 1); dT = np.linalg.lstsq(X, np.where(np.isfinite(T[w]), T[w], np.nan), rcond=None)[0][1] if np.isfinite(T[w]).all() else np.full(len(g), np.nan)
            u = np.empty(len(g)); u[0] = ur[0]; f = 2 * 7.292e-5 * np.sin(np.radians(l0))
            for k in range(1, len(g)): u[k] = u[k-1] + RD / A * .5 * (dT[k] + dT[k-1]) / (f + 2 * u[k-1] * np.tan(np.radians(l0)) / A) * (g[k] - g[k-1])
            W[ins] = u
        if len(W) == 2: rows.append((s, l0, m, n, ur, W["mls"], W["saber"]))
S = np.array([x[0] for x in rows]); us = np.unique(S); R, M, B = (np.stack([x[j] for x in rows]) for j in (4, 5, 6)); print("station-months", len(rows), "stations", len(us), [(str(s), round(float(la[st == s][0])), int((S == s).sum())) for s in us])
def boot(fn, n=2000):
    v = [fn(np.concatenate([np.where(S == s)[0] for s in rng.choice(us, len(us))])) for _ in range(n)]; return np.nanpercentile(v, [2.5, 97.5]).round(2)
for nm, hi, lo in (("5-1 hPa", 5, 1), ("1-0.1 hPa", 1, .1), ("1-0.3 hPa", 1, .3), ("0.3-0.1 hPa", .3, .1)):
    k = (g <= np.log(hi) + .01) & (g >= np.log(lo) - .01)
    def sl(i, c=False):
        x, y = (B - M)[i][:, k], (R - M)[i][:, k]; o = np.isfinite(x) & np.isfinite(y); x, y = x[o], y[o]
        if c: x, y = x - x.mean(), y - y.mean()
        return (x * y).sum() / (x * x).sum()
    a = np.arange(len(S)); o = np.isfinite((B - M + R)[:, k]); e = lambda Q: np.sqrt(np.mean((Q - R)[:, k][o] ** 2))
    print(f"{nm}: slope {sl(a):.2f} {boot(sl)} | with free offset {sl(a, True):.2f} {boot(lambda i: sl(i, True))} | rms to rockets m/s: MLS {e(M):.1f}, SABER {e(B):.1f}, average {e((M+B)/2):.1f} | mean error MLS {np.mean((M-R)[:, k][o]):+.1f}, SABER {np.mean((B-R)[:, k][o]):+.1f} | size of x {np.sqrt(np.mean((B-M)[:, k][o]**2)):.1f} | cells {o.sum()}")
    for s in us:
        i = np.where(S == s)[0]
        if np.isfinite((B - M + R)[i][:, k]).sum() > 20: print(f"    {s} lat {la[st == s][0]:.0f}: slope {sl(i):+.2f}  rms MLS {np.sqrt(np.nanmean((M-R)[i][:, k]**2)):.1f} SABER {np.sqrt(np.nanmean((B-R)[i][:, k]**2)):.1f}")
