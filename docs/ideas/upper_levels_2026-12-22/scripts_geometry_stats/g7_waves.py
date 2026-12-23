"""G7 (idea 8.3) and G8 (cross-breed). usage: g7_waves.py <work dir>
G7: MERRA-2 and balance wind are smooth, a rocketsonde sees the real small waves (and its own noise). sd^2 = five^2 + (c0 exp(c1 h))^2, h = (z-55)/20,
2 numbers each for u and v, fitted by minimum CRPS on rockets 1969-78 at one half of the stations, scored on 1979-88 at the OTHER half (both ways).
Means: half F1a, half layer for u and v. RULE (before the run): PASS if |lat|>=15 CRPS 36-70 km beats the five-number spread, station-month CI < 0,
for u and v, and the 90 % range holds 0.87-0.93 of the values in all four bands (new ability: honest range against real wind, new place, later decade).
Reported, not hidden: cost on DEV against MERRA-2 and balance wind, |lat|<15, and the share outside the 99 % band. One repair allowed.
G8: v = half F1a + half layer with five-number spread against v = quarter F1a with the zone x season table (the earlier proposal). Spread fitted on
MERRA-2 2016-21. PASS if better, CI < 0, on rockets |lat|>=15 AND on DEV balance wind, and no worse on DEV MERRA-2 (CI upper end <= 0)."""
import contextlib, io, zlib
from gs import *
from scipy.optimize import minimize
with contextlib.redirect_stdout(io.StringIO()):
    import g1_spread as g1
f, e = g1.f, g1.e
r = {k: v.astype(float) if v.dtype.kind == "f" else v for k, v in np.load(os.path.join(sys.argv[1], "rock.npz")).items()}
st = r["st"].astype(str); clu = np.unique(np.char.add(np.char.add(st, "_"), (r["year"] * 12 + r["month"]).astype(str)), return_inverse=True)[1]
al = np.abs(r["lat"]); names = sorted(set(st), key=lambda s: zlib.crc32(s.encode())); half = np.isin(st, names[::2]); old = r["year"] <= 1978
h = (ZO / 1e3 - 55) / 20
mean = lambda d, i, w: w * d["F"][:, i] + (1 - w) * d["L"][:, i - 1]
out = lambda y, m, s: " ".join("%.1f" % (100 * np.nanmean(np.where(np.isfinite(y), np.abs(y - m) > 2.576 * s, np.nan)[:, bi(*B)])) for B in BANDS)
for i, c in ((1, "u"), (2, "v")):
    b = g1.fit(g1.feat(f, i), f["Y"][:, i - 1] - mean(f, i, .5)); sr, se = g1.sdv(g1.feat(r, i), b), g1.sdv(g1.feat(e, i), b)
    y, m = r["Y"][:, i - 1], mean(r, i, .5); add = lambda s, p: np.sqrt(s ** 2 + np.exp(2 * (p[0] + p[1] * h)))
    P, sw = [], np.full_like(sr, np.nan)
    for a in (half, ~half):
        k = np.flatnonzero(a & old & (al >= 15)); assert len(k) > 500, len(k)
        k = k[::2]; Y0, S0, ok = (y - m)[k], sr[k], np.isfinite(y[k])
        p = minimize(lambda p: crps_g(Y0[ok], 0., add(S0, p)[ok]).mean(), [1.5, .3], method="Nelder-Mead", options=dict(maxiter=150)).x
        P.append(p); sw[~a] = add(sr, p)[~a]
    print(f"\n{c}: extra sd m/s at 40 50 60 70 km, two halves:", " / ".join(" ".join("%.1f" % np.exp(p[0] + p[1] * (z - 55) / 20) for z in (40, 50, 60, 70)) for p in P))
    C5, CW = score(y, m, sr), score(y, m, sw)
    for zn, g in (("|lat|>=15", al >= 15), ("|lat|<15", al < 15)):
        g = g & ~old; print(f" rockets 1979-88, station not used, {zn}: {g.sum()} soundings {len(set(st[g]))} stations")
        line("waves vs five", CW[g], C5[g], clu[g], cover(y[g], m[g], sw[g])); print("  five", cover(y[g], m[g], sr[g]), "| % outside 99 % band five", out(y[g], m[g], sr[g]), "waves", out(y[g], m[g], sw[g]))
    pm = np.mean(P, 0); me = mean(e, i, .5)
    for tn, ye in (("MERRA-2", e["Y"][:, i - 1]), ("balance", e["yb"][:, i - 1])): line("DEV " + tn, score(ye, me, add(se, pm)), score(ye, me, se), e["day"], cover(ye, me, add(se, pm)))
    if i == 2:
        print("\nG8 v: w .5 five vs w .25 table")
        q = f["Y"][:, 1] - mean(f, 2, .25); tr_, te = table(f, q * q, r)[0], table(f, q * q, e)[0]
        for zn, g in (("rockets |lat|>=15", al >= 15), ("rockets |lat|<15", al < 15)): line(zn, C5[g], score(y, mean(r, 2, .25), tr_)[g], clu[g])
        for tn, ye in (("DEV MERRA-2", e["Y"][:, 1]), ("DEV balance", e["yb"][:, 1])):
            A = score(ye, me, se); line(tn, A, score(ye, mean(e, 2, .25), te), e["day"], cover(ye, me, se)); line(tn + " vs served", A, score(ye, e["L"][:, 1], np.sqrt(e["Lv"][:, 1])), e["day"])
