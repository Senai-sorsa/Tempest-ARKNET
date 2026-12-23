"""Follow-up of g7_waves.py, no new choice: unrounded cover90 for the G7 rule, and the whole package (half F1a, five numbers, wave term) against the
served wind on rockets 1979-88 at stations not used for the wave term, per station and per half. usage: g8_check.py <work dir>"""
import contextlib, io
with contextlib.redirect_stdout(io.StringIO()):
    import g7_waves as g
from gs import *
r, st, clu, al = g.r, g.st, g.clu, g.al
for i, c in ((1, "u"), (2, "v")):
    b = g.g1.fit(g.g1.feat(g.f, i), g.f["Y"][:, i - 1] - g.mean(g.f, i, .5)); sr = g.g1.sdv(g.g1.feat(r, i), b); y, m = r["Y"][:, i - 1], g.mean(r, i, .5); sw = np.full_like(sr, np.nan)
    for a in (g.half, ~g.half):
        k = np.flatnonzero(a & g.old & (al >= 15))[::2]; ok = np.isfinite(y[k])
        p = g.minimize(lambda p: crps_g((y - m)[k][ok], 0., np.sqrt(sr[k] ** 2 + np.exp(2 * (p[0] + p[1] * g.h)))[ok]).mean(), [1.5, .3], method="Nelder-Mead", options=dict(maxiter=150)).x
        sw[~a] = np.sqrt(sr ** 2 + np.exp(2 * (p[0] + p[1] * g.h)))[~a]
    srv = r["su"] if i == 1 else np.sqrt(r["Lv"][:, 1]); C, S = score(y, m, sw), score(y, m if i == 1 else r["L"][:, 1], srv)
    for zn, q in (("|lat|>=15", al >= 15), ("|lat|<15", al < 15)):
        q = q & ~g.old; cv = np.where(np.isfinite(y), np.abs(y - m) < 1.645 * sw, np.nan)
        print(c, zn, "cover90 unrounded", " ".join("%.4f" % np.nanmean(cv[q][:, bi(*B)]) for B in BANDS), "| served", cover(y[q], m[q] if i == 1 else r["L"][q, 1], srv[q]))
        d = [np.nanmean(C[q & (st == s)][:, Q]) < np.nanmean(S[q & (st == s)][:, Q]) for s in sorted(set(st[q])) if (q & (st == s)).sum() >= 100]
        line("package vs served", C[q], S[q], clu[q], f"| stations better {sum(d)}/{len(d)}")
