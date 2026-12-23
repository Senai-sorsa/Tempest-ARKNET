"""G2 (idea 8.1, 8.2): wind climatology correction learnt from old rocketsondes, pooled over stations. usage: g3_tropics.py <work dir>
Mean = half F1a + half layer (u and v). Residual rocket - mean, 1969-78, is fitted by (1, 3 season waves) x (1, lat, lat^2) shared by all stations plus
a station part x season that is shrunk hard (partial pooling); fields per level, only place and date used. Strengths chosen by leaving stations out
within 1969-78. Test 1979-88, |lat| < 25 is the main zone, all other rows reported. Two arms: 'pooled' = shared + station part; 'new place' = station removed from the fit.
RULE (before the run): PASS if u, |lat| < 25, 36-70 km CRPS falls >= 5 % with CI < 0 (station-month) for 'pooled', AND 'new place' is better with CI < 0,
AND the shared field does not make MERRA-2 DEV 2022-23 |lat| < 25 worse by > 1 % (launches were near noon in the 1970s, so the field may be tide or old decades)."""
import contextlib, io
from gs import *
with contextlib.redirect_stdout(io.StringIO()): import g1_spread as g1
f, dv = g1.f, g1.e; r = {k: v.astype(float) if v.dtype.kind == "f" else v for k, v in np.load(os.path.join(sys.argv[1], "rock.npz")).items()}
clu = np.unique(np.char.add(np.char.add(r["st"].astype(str), "_"), (r["year"] * 12 + r["month"]).astype(str)), return_inverse=True)[1]
al, early = np.abs(r["lat"]), r["year"] <= 1978; st = np.unique(r["st"])


def sea(d):
    a = 2 * np.pi * d["doy"] / 365.25; return np.stack([np.ones_like(a)] + [t(k * a) for k in (1, 2, 3) for t in (np.cos, np.sin)], 1)


def design(d, stn=None):
    H, x = sea(d), d["lat"] / 40; F = np.concatenate([H * p[:, None] for p in (np.ones_like(x), x, x * x)], 1)
    S = np.concatenate([H * (stn == s)[:, None] for s in st], 1) if stn is not None else np.zeros((len(x), 7 * len(st))); return F, S


def fit(F, S, E, lf, ls):
    A = np.concatenate([F, S], 1); L = np.diag(np.r_[np.full(F.shape[1], lf), np.full(S.shape[1], ls)]); B = np.zeros((A.shape[1], 21))
    for k in range(21):
        o = np.isfinite(E[:, k]); e = np.clip(E[o, k], -80, 80)
        if o.sum() > 50: B[:, k] = np.linalg.solve(A[o].T @ A[o] + L, A[o].T @ e)
    return B


F, S = design(r, r["st"]); Fd, Sd = design(dv)
for i, c in ((1, "u"), (2, "v")):
    mm = lambda d: .5 * d["F"][:, i] + .5 * d["L"][:, i - 1]
    b = g1.fit(g1.feat(f, i), f["Y"][:, i - 1] - mm(f)); y, m, s = r["Y"][:, i - 1], mm(r), g1.sdv(g1.feat(r, i), b); E = y - m
    best = None
    for lf in (100, 1000, 5000):
        for ls in (300, 3000):
            P = np.zeros_like(y)
            for x in st:
                t = early & (r["st"] != x); g = r["st"] == x; P[g] = F[g] @ fit(F[t], S[t], E[t], lf, ls)[:21]
            v = np.nanmean(score(y, m + P, s)[early][:, Q]); best = min(best or (9e9,), (v, lf, ls, P), key=lambda q: q[0])
    _, lf, ls, P0 = best; B = fit(F[early], S[early], E[early], lf, ls); P1 = F @ B[:21] + S @ B[21:]
    C0, C1, Cn = score(y, m, s), score(y, m + P1, s), score(y, m + P0, s); print(f"\n{c}: strengths {lf} {ls}")
    for zn, z in (("|lat|<25", al < 25), ("|lat|<15", al < 15), ("25-50", (al >= 25) & (al < 50)), (">=50", al >= 50)):
        g = z & ~early; print(f" {zn} 1979-88 n {g.sum()} stations {len(np.unique(r['st'][g]))} CRPS now", " ".join("%.1f" % np.nanmean(C0[g][:, bi(*B_)]) for B_ in BANDS))
        for k, C in (("pooled", C1), ("new place", Cn)):
            ok = [np.nanmean(C[q][:, Q]) < np.nanmean(C0[q][:, Q]) for x in st if (q := g & (r["st"] == x)).sum() >= 100]; line(k, C[g], C0[g], clu[g], f"stations better {sum(ok)}/{len(ok)}")
    yd, md, sd = dv["Y"][:, i - 1], mm(dv), g1.sdv(g1.feat(dv, i), b); lst = (dv["hour"] + dv["lon"] / 15) % 24
    for nm, g in (("MERRA-2 DEV |lat|<25", np.abs(dv["lat"]) < 25), ("  same, 9-15 h local", (np.abs(dv["lat"]) < 25) & (np.abs(lst - 12) < 3)), ("MERRA-2 DEV 25-60 N", (dv["lat"] > 25) & (dv["lat"] < 60))):
        line(nm, score(yd, md + Fd @ B[:21], sd)[g], score(yd, md, sd)[g], dv["day"][g])
