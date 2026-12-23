"""S2b: s2_shape.py repaired: A subtracts the mean per zone and level (first run did not, T values above 1); D sums the cross product over the
three wavelengths of a column (one wave packet) and skips columns without power; new: total link against control. S2 shape of the rocket residual. usage: s2b_shape.py <gs dir> <sw dir>. Rockets 1969-88, a measurement, no fit.
A correlation of rocket - (half F1a + half layer) between levels; B spectrum of 17 km windows (1 km data, parabola removed, Hann) by height, zone, local
season, against the saturated law N2/(6 m^3) (both wind components together); C turning of the hodograph with height: power turning clockwise minus
anticlockwise over their sum (upward-moving wave energy: clockwise in the north); D link of T with wind: quadrature against in-phase power, control = T
from another sounding of the same station and month; energy ratio kinetic / potential (theory 1 to about 1.7).
Written before the run: upward waves are SHOWN if the clockwise surplus north of 15 N has a station-month interval above 0 in all 3 windows; the u-T link is
SHOWN if quadrature/in-phase exceeds the control ratio by > 10 % with the interval above 0."""
import sys, os; A = [os.path.abspath(a) for a in sys.argv[1:3]]; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_geometry_stats"))
from gs import *
r = np.load(os.path.join(A[0], "rock.npz")); q = np.load(os.path.join(A[1], "prof.npz")); st = r["st"].astype(str); la = r["lat"].astype(float); mo = r["month"].astype(int)
sm = np.unique(np.char.add(np.char.add(st, "_"), (r["year"].astype(int) * 12 + mo).astype(str)), return_inverse=True)[1]; m12 = np.unique(np.char.add(st, mo.astype(str)), return_inverse=True)[1]
for s in np.unique(st): print(s, "lat %.0f n %d" % (la[st == s][0], (st == s).sum()), end="; ")
E = np.stack([r["Y"][:, i] - .5 * (r["F"][:, i + 1] + r["L"][:, i]) for i in (0, 1)] + [r["YT"] - r["F"][:, 0]], 1).astype(float)
E[np.abs(E) > 6 * 1.4826 * np.nanmedian(np.abs(E), 0)] = np.nan
E[:, 2][~np.isfinite(q["P"][:, 2][:, [min(int(round(z / 1e3)) - 20, 70) for z in uf.geometric(ZO)]])] = np.nan
print("\n\nA correlation of the residual, lag 2 4 6 8 12 16 20 km, centred 36-70 km | Gaussian 6 km (served noise):", " ".join("%.2f" % np.exp(-.5 * (l / 6) ** 2) for l in (2, 4, 6, 8, 12, 16, 20)))
zn = {"|lat|<15": np.abs(la) < 15, "15-35": (np.abs(la) >= 15) & (np.abs(la) < 35), "35-55": (np.abs(la) >= 35) & (np.abs(la) < 55), ">55": np.abs(la) >= 55}
for i, c in enumerate("uvT"):
    for k, g in zn.items():
        X = E[g, i, :18]; b_ = np.nanmean(X, 0); X = (X - b_) / np.nanstd(X, 0); print(" ", c, "%-8s" % k, " ".join("%5.2f" % np.nanmean(X[:, :18 - l] * X[:, l:]) for l in (1, 2, 3, 4, 6, 8, 10)), '| mean error at 40 50 60 70 km', ' '.join('%5.1f' % b_[a] for a in (2, 7, 12, 17)))
P = q["P"].astype(float); x = np.linspace(-1, 1, 17); B = np.linalg.qr(np.stack([x * 0 + 1, x, x * x], 1))[0]; w = np.hanning(19)[1:-1]
ft = lambda X: np.fft.fft((X - (X @ B) @ B.T) * w, axis=-1) / np.sqrt((w ** 2).sum()); lam = 17 / np.arange(1, 8)
ssn = np.where((mo + np.where(la < 0, 6, 0)) % 12 // 3 == 0, 0, 1); loc = (mo + np.where(la < 0, 6, 0)) % 12; win = np.isin(loc, (10, 11, 0, 1, 2)); summ = np.isin(loc, (4, 5, 6, 7, 8)); rng = np.random.default_rng(0)
def bootr(a, b, cl, f=lambda a, b: a / b):
    u, i = np.unique(cl, return_inverse=True); s, t = np.bincount(i, a), np.bincount(i, b); k = rng.integers(0, len(u), (500, len(u))); return f(a.sum(), b.sum()), *np.percentile(f(s[k].sum(1), t[k].sum(1)), [2.5, 97.5])
for lo in (36, 46, 54):
    W = slice(lo - 20, lo - 3); U, V, T = P[:, 0, W], P[:, 1, W], P[:, 2, W]; good = lambda X, c: np.isfinite(X).all(1) & (np.abs(np.diff(X, axis=1)).max(1) < c); o = good(U, 45) & good(V, 45)
    F = ft(U[o] + 1j * V[o]); pu, pv = np.abs(ft(U[o])) ** 2, np.abs(ft(V[o])) ** 2; k = np.arange(1, 8); acw, cw = np.abs(F[:, k]) ** 2, np.abs(F[:, -k]) ** 2  # exp(+i m z): turns anticlockwise with height
    print(f"\n{lo}-{lo+16} km, columns {o.sum()} | B wavelength km", " ".join("%.1f" % l for l in lam))
    N2 = 4.3e-4 if lo < 46 else 3.2e-4; sat = N2 / 6 / (2 * np.pi / (lam * 1000)) ** 3 / (2 * np.pi * 1000)      # m2/s2 per (cycle/km)... converted below
    sat = N2 / 6 / (2 * np.pi / (lam * 1000)) ** 3 * (2 * np.pi / 1000)                                            # F(m) dm -> per cycle/km
    print("  saturated law, u2+v2 per cycle/km:", " ".join("%6.1f" % s for s in sat))
    for kz, g in zn.items():
        for sn, h in (("winter", win), ("summer", summ)):
            j = (g & h)[o]
            if j.sum() < 60: continue
            s = 2 * (pu + pv)[j][:, k].mean(0); print(f"  {kz:8s} {sn} n {j.sum():5d} u2+v2 " + " ".join("%6.1f" % a for a in s), "| slope 8.5-3.4 km %.1f" % (np.log(s[4] / s[1]) / np.log(lam[1] / lam[4])), "| v/u power %.2f" % (pv[j][:, 1:4].sum() / pu[j][:, 1:4].sum()))
    for nm, g in (("north >15", la > 15), ("tropics", np.abs(la) < 15), ("south <-15", la < -15)):
        for sn, h in (("winter", win), ("summer", summ)):
            j = (g & h)[o]
            if j.sum() < 100: continue
            print(f"  C {nm} {sn} n {j.sum()} clockwise surplus by wavelength 17 8.5 5.7 4.2 3.4:", " ".join("%.2f" % ((cw - acw)[j].sum(0) / (cw + acw)[j].sum(0))[a] for a in range(5)), "| 8.5-4.2 km %.2f [%.2f, %.2f]" % bootr((cw - acw)[j][:, 1:4].sum(1), (cw + acw)[j][:, 1:4].sum(1), sm[o][j]))
    o2 = o & good(T, 15); ix = np.flatnonzero(o2); Fu, Fv, Ft = ft(U[ix])[:, k], ft(V[ix])[:, k], ft(T[ix])[:, k]; T0 = T[ix].mean(1)
    pr = np.arange(len(ix)); nxt = pr.copy()
    for a in np.unique(m12[ix]):
        c = pr[m12[ix] == a]; nxt[c] = np.roll(c, max(1, len(c) // 2))
    ok = nxt != pr
    def link(Ft):
        c1, c2 = (Fu * np.conj(Ft))[:, 1:4].sum(1), (Fv * np.conj(Ft))[:, 1:4].sum(1); return c1.imag ** 2 + c2.imag ** 2, c1.real ** 2 + c2.real ** 2
    a, b = link(Ft); a2, b2 = link(Ft[nxt]); nr = np.abs(Fu[:, 1:4]) ** 2 + np.abs(Fv[:, 1:4]) ** 2; pt = (np.abs(Ft[:, 1:4]) ** 2).sum(1); no = nr.sum(1) * pt; no2 = nr.sum(1) * pt[nxt]; ok &= (pt > .01) & (pt[nxt] > .01) & (nr.sum(1) > .01)
    # normalised per column so a few wild columns do not decide
    ra, rb, ca, cb = a / no, b / no, a2 / no2, b2 / no2
    print("  D columns with T %d | quadrature / in-phase power, 8.5-4.2 km: real %.2f [%.2f, %.2f], control %.2f [%.2f, %.2f]" % (ok.sum(), *bootr(ra[ok], rb[ok], sm[ix][ok]), *bootr(ca[ok], cb[ok], sm[ix][ok])))
    lk = np.ones(ok.sum()); print('    share of wind x T power that is linked: real %.3f [%.3f, %.3f], control %.3f [%.3f, %.3f]' % (*bootr((ra + rb)[ok], lk, sm[ix][ok]), *bootr((ca + cb)[ok], lk, sm[ix][ok])))
    ek = nr[:, :].mean(0); ep = (np.abs(Ft[:, 1:4]) ** 2 * (9.6 ** 2 / N2 / T0[:, None] ** 2)).mean(0); print("    kinetic / potential energy at 8.5 5.7 4.2 km (T noise included):", " ".join("%.2f" % x for x in ek / ep))
