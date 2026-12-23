"""Found by t8: tropical T at 34 km in 2020-21 misses by 1.9 spreads. Which stations? For every station-year with 60+ values: mean and size of z against the served-net copy, T at 28, 30, 34 km, all latitudes. Also how a value differs from the 32 km value of the same balloon."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts_qbo_levels"))
from q import *
H = np.asarray(EXT_M); print({k: (v.dtype, v.shape) for k, v in M.items()} if isinstance(M, dict) else M.dtype)
ids = next(k for k in ("st", "sid", "station", "stn", "si") if k in (M if isinstance(M, dict) else M.dtype.names)); ST = np.asarray(M[ids])
I = np.sort(np.r_[te, dev]); X, Y = xy(I); m, sd = net("q2same", 0)(X); Z = (Y - m) / sd
for v in ("T", "u", "v"):
    for h in (24, 30, 32, 34):
        c = VARS.index(v) * E + int(np.flatnonzero(H == h * 1000)[0]); z = Z[:, c]; ok = np.isfinite(z); k = ST[I].astype(str); key = np.char.add(np.char.add(k, "_"), y[I].astype(str)); u, inv = np.unique(key[ok], return_inverse=True)
        n = np.bincount(inv); mu = np.bincount(inv, z[ok]) / n; b = np.bincount(inv, np.abs(z[ok]) > 3.09) / n; o = np.argsort(-b * (n >= 60))[:8]
        la = np.bincount(inv, M["lat"][I][ok]) / n; tot = np.bincount(inv, np.abs(z[ok]) > 3.09).sum()
        print(v, h, f"all beyond {100*tot/ok.sum():.2f}% |", " | ".join(f"{u[j]} lat {la[j]:.0f} n {n[j]} mean {mu[j]:+.1f} beyond {100*b[j]:.0f}% ({100*b[j]*n[j]/tot:.0f}% of all)" for j in o), flush=True)
print("== T 34 km, |lat| <= 20, 2020-21: stations by number of values beyond; T minus T(32 km) of the same balloon")
c4, c2 = [VARS.index("T") * E + int(np.flatnonzero(H == h * 1000)[0]) for h in (34, 32)]; g_ = (LA[I] <= 20) & (y[I] >= 2020) & (y[I] <= 2021) & np.isfinite(Z[:, c4]); s_ = ST[I][g_]; zz = Z[g_][:, c4]; dT = (Y[g_][:, c4] - Y[g_][:, c2]); z2 = Z[g_][:, c2]; ta = Y[g_][:, c4]
print("n", g_.sum(), "stations", len(np.unique(s_)))
for k in sorted(np.unique(s_), key=lambda k: -(np.abs(zz[s_ == k]) > 3.09).sum())[:8]:
    a = s_ == k; print(k, "lat %.1f lon %.1f" % (M["lat"][I][g_][a][0], M["lon"][I][g_][a][0]), "n", a.sum(), "beyond", (np.abs(zz[a]) > 3.09).sum(), "z34 deciles", np.quantile(zz[a], [.1, .5, .9]).round(1), "z32", np.nanquantile(z2[a], [.1, .5, .9]).round(1), "T34-T32", np.nanquantile(dT[a], [.05, .5, .95]).round(1), "months", np.unique(M["time"][I][g_][a][np.abs(zz[a]) > 3.09].astype("datetime64[M]")).astype(str)[:12])
print("== all rows (every group), 34 km T step from 32 km under -5 K or over 20 K, by year and by station")
A_ = np.flatnonzero(np.isfinite(M["lat"])); Xa, Ya = xy(A_); d = Ya[:, c4] - Ya[:, c2]; f = np.isfinite(d); bad = f & ((d < -5) | (d > 20)); print("bad", bad.sum(), "of", f.sum())
print({int(k): f"{(bad & (y == k)).sum()}/{(f & (y == k)).sum()}" for k in np.unique(y)}); u, n = np.unique(ST[bad], return_counts=True); o = np.argsort(-n)[:12]
print([(int(u[j]), int(n[j]), int((f & (ST == u[j])).sum()), float(M["lat"][ST == u[j]][0].round(1))) for j in o])
