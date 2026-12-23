"""G1 / G6 carried to an outside reference: rocketsondes 1969-88 (never used in a fit). usage: g2_transfer.py <work dir>
Spread rules and the two-number F1a weight are those fitted on MERRA-2 2016-21 in g1_spread.py, unchanged. Scores against rocket wind, 36-70 km,
clusters = station-month. RULE (before the run): (a) five-number spread beats served, CI < 0, for |lat| >= 15 and < 15, u and v; (b) it beats the
zone x season table, CI < 0, for |lat| >= 15; (c) F1a weight for u: which fixed w is best, reported with stations better (>= 200 soundings); a weight is
proposed only if CI < 0 against w = .5 at >= 80 % of stations. (d) same for v against w = 0. Limits: launches near local noon, 1-3 m/s sensor noise and real small waves."""
import contextlib, io
from gs import *
with contextlib.redirect_stdout(io.StringIO()):
    import g1_spread as g1
f = g1.f; r = dict(np.load(os.path.join(sys.argv[1], "rock.npz"))); r = {k: v.astype(float) if v.dtype.kind == "f" else v for k, v in r.items()}
clu = np.unique(np.char.add(np.char.add(r["st"].astype(str), "_"), (r["year"] * 12 + r["month"]).astype(str)), return_inverse=True)[1]
al = np.abs(r["lat"])
for i, c in ((1, "u"), (2, "v")):
    y = r["Y"][:, i - 1]; mw = lambda d, w: w * d["F"][:, i] + (1 - w) * d["L"][:, i - 1]; w0 = .5 if i == 1 else 0.
    srv = r["su"] if i == 1 else np.sqrt(r["Lv"][:, 1]); S, T, M = {}, {}, {}
    for w in (0, .25, .5, .75, 1.):
        e = f["Y"][:, i - 1] - mw(f, w); S[w] = g1.sdv(g1.feat(r, i), g1.fit(g1.feat(f, i), e)); T[w] = table(f, e * e, r)[0]; M[w] = mw(r, w)
    C = {"served": score(y, M[w0], srv), "table": score(y, M[w0], T[w0])} | {f"five w{w:g}": score(y, M[w], S[w]) for w in M}
    if i == 1: b = g1.fit(g1.feat(f, 1), f["Y"][:, 0] - g1.mw(f)); C["G6 weight"] = score(y, g1.mw(r), g1.sdv(g1.feat(r, 1), b))
    base = f"five w{w0:g}"
    for zn, g in (("|lat|<15", al < 15), ("15-40", (al >= 15) & (al < 40)), (">=40", al >= 40), ("|lat|>=15", al >= 15)):
        print(f"\n{c} {zn}: {g.sum()} soundings, {len(np.unique(r['st'][g]))} stations | bias layer", " ".join("%.1f" % np.nanmean((M[0] - y)[g][:, bi(*B)]) for B in BANDS), "| f1a", " ".join("%.1f" % np.nanmean((M[1.] - y)[g][:, bi(*B)]) for B in BANDS),
              "| rms layer", " ".join("%.1f" % np.sqrt(np.nanmean((M[0] - y)[g][:, bi(*B)] ** 2)) for B in BANDS), "| f1a", " ".join("%.1f" % np.sqrt(np.nanmean((M[1.] - y)[g][:, bi(*B)] ** 2)) for B in BANDS))
        print("  served", cover(y[g], M[w0][g], srv[g]), "five", cover(y[g], M[w0][g], S[w0][g]))
        line("table vs served", C["table"][g], C["served"][g], clu[g]); line("five vs served", C[base][g], C["served"][g], clu[g]); line("five vs table", C[base][g], C["table"][g], clu[g])
        for k in C:
            if k in ("served", "table", base): continue
            P, R = np.nanmean(C[k][:, Q], 1), np.nanmean(C[base][:, Q], 1); b = [P[g & (r["st"] == s)].mean() < R[g & (r["st"] == s)].mean() for s in np.unique(r["st"][g]) if (g & (r["st"] == s)).sum() >= 200]
            line(f"{k} vs {base}", C[k][g], C[base][g], clu[g], f"| stations better {sum(b)}/{len(b)}")
