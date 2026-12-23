"""Do real forecasts at 50 hPa help 19-34 km winds and temperature? Usage: fc50_score.py <s34_rows.npz> <fc50.npz>
All arms get the same recalibration: ridge per latitude zone and lead, fit on 2016-2019, non-comparison stations; spread from fit residuals by season half.
 A = the present join: strat_v2_fit2021 fed with the forecast's own 16-18 km + those values, season, QBO
 B = A + forecast u, v, T, height of 50 hPa at the place
 C = B + 8 patterns (PCs) of the forecast's 50 hPa field over the whole globe (polar vortex, planetary waves, tropics)
Judge: 2020-21, comparison stations (never fitted). Gaussian CRPS, bootstrap by valid date (dates are the scarce unit).
PASS (set before the run): B or C at least 5 % better than A in u and T at 19-22 km outside the tropics at leads <= 120 h, upper end of the
95 % interval below 0; "new ability" if a gain >= 5 % survives at 27-34 km. KILL: gain < 5 % everywhere above 19 km.
Known bias: A's 18 km value is interpolated between 100 and 50 hPa, so A already holds part of the 50 hPa news; gains are a lower limit."""
import os, sys, numpy as np
os.environ["S34"] = os.path.dirname(os.path.abspath(sys.argv[1])); sys.path.insert(0, "docs/ideas/upper_levels_2026-12-22/scripts_strat_18_34")
import lib as L
D = np.load(sys.argv[2]); ok = np.isfinite(D["top"]).all((1, 2)) & np.isfinite(D["h50"]).all(1); row, lead, top, h50, rec = (D[k][ok] for k in ("row", "lead", "top", "h50", "rec"))
yr, g, lat = L.M["yr"][row], L.M["grp"][row], L.M["lat"][row]; FT = D["FT"].astype("datetime64[D]"); fy = FT.astype("datetime64[Y]").astype(int) + 1970; day = FT[rec].astype(int)
F = D["F"]; w = 2 * np.pi * (FT - FT.astype("datetime64[Y]")).astype(int) / 365.25; S = np.column_stack([np.ones(len(w)), np.cos(w), np.sin(w), np.cos(2 * w), np.sin(2 * w)]).astype("f4"); tr = fy <= 2019; pcs = []; cw = np.sqrt(np.cos(np.radians(D["plat"])).clip(0.05))[None].astype("f4"); NP = 8
for v in range(3):
    X = F[:, v]; X = (X - S @ np.linalg.lstsq(S[tr], X[tr], rcond=None)[0]) * cw; pcs.append((X / X[tr].std()).astype("f4"))
X = np.concatenate(pcs, 1); ev, U = np.linalg.eigh(X[tr] @ X[tr].T); PC = X @ (X[tr].T @ U[:, -NP:] / np.sqrt(ev[-NP:])); PC /= PC[tr].std(0); print("records", len(F), "dates", len(set(FT)), f"{NP} patterns explain", round(float(ev[-NP:].sum() / ev.sum()), 2), flush=True)
tp = {v: top[:, k] for k, v in enumerate(L.VARS)}; mu0, sd0 = L.EXT.predict(L.features(lat, L.M["lon"][row], L.M["time"][row], L.M["elev"][row], tp, L.M["qbo"][row]))
base = mu0 + np.concatenate([np.repeat(tp[v][:, -1:], L.E, 1) for v in L.VARS], 1); Y = np.concatenate([L.get(v, row, L.IE) for v in L.VARS], 1)
dd = 2 * np.pi * L.M["doy"][row] / 365.25; sea = np.column_stack([np.cos(dd), np.sin(dd), np.cos(2 * dd), np.sin(2 * dd)]); lo = np.radians(L.M["lon"][row]); pl = np.column_stack([lat / 90, np.sin(lo), np.cos(lo)])
fa = np.column_stack([top.reshape(len(row), 9), sea, L.M["qbo"][row], pl]); fb = np.column_stack([h50[:, :3], h50[:, 3:] / 1000]); fc = PC[rec]
wv = np.column_stack([fc * np.cos(lo)[:, None], fc * np.sin(lo)[:, None], fc])            # a pattern acts through its phase at this longitude
arms = {"A": [fa], "B": [fa, fb], "C": [fa, fb, wv]}; zone = np.where(np.abs(lat) <= 20, 1, np.where(lat > 0, 0, 2)); half = (np.isin(L.M["mo"][row], [11, 12, 1, 2, 3, 4]) ^ (lat < 0)).astype(int)
C = {k: np.full(Y.shape, np.nan, "f4") for k in [*arms, "S"]}
for zn in range(3):
    for ld in (24, 48, 72, 120, 168, 240):
        q = (zone == zn) & (lead == ld); a, b = np.flatnonzero(q & (yr <= 2019) & (g != 2)), np.flatnonzero(q & (yr >= 2020))
        for k, fs in arms.items():
            X = np.column_stack(fs); m, s = X[a].mean(0), X[a].std(0) + 1e-6; X = np.clip((X - m) / s, -5, 5)
            for j in range(Y.shape[1]):
                e = np.column_stack([np.ones(len(X)), (base[:, j] - base[a, j].mean()) / base[a, j].std(), X]); y = Y[:, j] - base[:, j]; i = a[np.isfinite(y[a])]
                if len(i) < 300: continue
                H = e[i]; R = 0.03 * len(i) * np.eye(H.shape[1]); R[0, 0] = 0; be = np.linalg.solve(H.T @ H + R, H.T @ y[i]); r = y[i] - H @ be; sd = np.array([r[half[i] == h].std() if (half[i] == h).sum() > 50 else r.std() for h in (0, 1)])
                C[k][b, j] = L.crps_g(Y[b, j], base[b, j] + e[b] @ be, sd[half[b]])
        C["S"][b] = L.crps_g(Y[b], base[b], sd0[b])
for lab, gq in (("comparison stations (judge)", g == 2), ("all other stations, 2020-21", g != 2)):
    print("\n" + lab)
    for zn, znm in enumerate(("north > 20", "tropics", "south < -20")):
        for lg in ((24, 48), (72, 120), (168, 240)):
            q = np.flatnonzero(gq & (yr >= 2020) & (zone == zn) & np.isin(lead, lg)); print(f"{znm:11s} {lg} n {len(q):6d} st {len(set(L.M['st'][row][q])):3d} dates {len(set(day[q]))}")
            if len(q) < 50: continue
            for v in L.VARS:
                for bd in L.BAND:
                    c = L.cols(v, bd); A = np.nanmean(C["A"][q][:, c], 1); o = []
                    for k in ("B", "C"):
                        m, l_, h_ = L.boot(np.nanmean(C[k][q][:, c], 1), day[q], A); o.append(f"{k} {m - 100:+.1f} [{l_ - 100:+.1f},{h_ - 100:+.1f}]")
                    print(f"   {v} {bd} A {np.nanmean(A):.2f} (as shipped {np.nanmean(C['S'][q][:, c]):.2f}) | " + " | ".join(o), flush=True)
