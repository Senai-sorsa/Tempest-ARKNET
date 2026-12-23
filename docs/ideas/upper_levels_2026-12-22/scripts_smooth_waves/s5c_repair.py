"""S5c the join: which instrument is right at 28-32 km, and one repair. usage: s5c_repair.py <gs dir> <sw dir> <folder with s34_rows.npz>
(1) D2 size (as s5) of rockets 1969-78 / 1979-88 and of balloons 1991-2004 / 2010-2021 (satellite-tracked era) at 25-45 deg, by season half. No rule: a caveat test.
(2) repair "carried": F1a and layer means of each member as served (they carry the 34 km offset), fresh five-number smooth part, and the SABER wave above 34 km drawn
GIVEN the wave part of the member's own departure at 28-34 km (best linear split of wave and smooth part). The s5 form "joined" also carried the smooth part a second time.
RULE as in s5: D2 size at 34 and 36 km over mean(30, 40) within 15 % of the reference, u and v; correlation D2 32-38 km within .1. Reference = rockets, and,
because (1) questions them below 34 km, also the balloon form: D2 at 28-32 from balloons, 38+ from rockets, straight line between (written before the run)."""
import contextlib, io
with contextlib.redirect_stdout(io.TextIOWrapper(io.BytesIO(), encoding="utf-8")): from s5_join import *
f = lambda x: " ".join("%5.2f" % v for v in x); IL = [int(np.flatnonzero(sl.H == h)[0]) for h in range(26000, 35000, 2000)]
print("(1) D2 sd at 28 30 32 km, 25-45 deg, no noise removed"); wr = np.cos(2 * np.pi * (r["doy"] - 15) / 365.25) * np.sign(r["lat"]); wb = np.cos(2 * np.pi * (M_["doy"] - 15) / 365.25) * np.sign(M_["lat"]); ab = np.abs(M_["lat"]); BR = {}
for i, c in ((0, "u"), (1, "v")):
    for hn, sg in (("winter half", 1), ("summer half", -1)):
        for a, b in ((1969, 1978), (1979, 1988)):
            q = (al >= 25) & (al < 45) & (wr * sg > 0) & (r["year"] >= a) & (r["year"] <= b); d = D(P[q, i][:, gz - 20].astype(float))[:, :3]; print("  %s %s rockets  %d-%d n %5d" % (c, hn, a, b, np.isfinite(d[:, 1]).sum()), f(rb(d)))
        for a, b in ((1991, 2004), (2010, 2021)):
            q = np.flatnonzero((M_["grp"] == 2) & (ab >= 25) & (ab < 45) & (wb * sg > 0) & (M_["yr"] >= a) & (M_["yr"] <= b)); d = D(sl.get(c, np.sort(rng.choice(q, min(len(q), 60000), False)), IL).astype(float)); print("  %s %s balloons %d-%d n %5d" % (c, hn, a, b, np.isfinite(d[:, 1]).sum()), f(rb(d)))
    BR[c] = rb(D(sl.get(c, i0, IL).astype(float)))
print("(2) D2 sd at centres", zc.tolist())
for i, c in ((1, "u"), (2, "v")):
    dr = D(Rk[c]); nse = 4 * nn[1:-1] ** 2 + nn[:-2] ** 2 + nn[2:] ** 2; sr = np.sqrt(rb(dr) ** 2 - nse); sb2 = sr.copy(); sb2[:3] = BR[c]; sb2[3:5] = np.interp([34, 36], [32, 38], [sb2[2], sr[5]]); rat = lambda s: np.array([s[3], s[4]]) / ((s[1] + s[6]) / 2)
    b9 = low[c][:, :, 4:9]; eb = low[c][:, :, 5:9] - lm[c][:, :, 5:9]; vb = eb.std(1); wA = np.sqrt(np.diag(W_s2)); wz = np.r_[wA[0] * np.exp(np.log(wA[7] / wA[0]) / 14 * (zlow - 36)), wA]; Wa = wz[:, None] * wz[None] * np.exp(-DA / np.exp(pT[2])); Ra = (RS[i][0] + (1 - RS[i][0]) * np.exp(-.5 * (DA / RS[i][1]) ** 2))[:4, :4]
    fd = dict(F=F.mean(1), L=L.mean(1), S=np.sqrt((S ** 2).mean(1)), Xm=np.stack([low[v].mean(1) for v in ("T", "u", "v")], 1)); s5 = g1.sdv(g1.feat(fd, i), B5[i]); up = mean(dict(F=F.reshape(-1, 3, 21), L=L.reshape(-1, 2, 21)), i).reshape(n, M, 21) + s5[:, None] * (rng.standard_normal((n, M, 21)) @ ch(shape(*RS[i][:2])))
    for q in range(n):
        s0 = np.sqrt(np.maximum(vb[q] ** 2 - wz[:4] ** 2, .3 * vb[q] ** 2)); C = s0[:, None] * s0[None] * Ra + Wa[:4, :4] + .05 * np.eye(4); G_ = Wa[4:, :4] @ np.linalg.inv(C); up[q] += eb[q] @ G_.T + rng.standard_normal((M, 21)) @ ch(Wa[4:, 4:] - G_ @ Wa[:4, 4:])
    MEM["carried", c] = np.concatenate([b9, up[:, :, :6]], 2); print(c, "rockets     ", f(sr), "| ratio 34 36: %.2f %.2f" % tuple(rat(sr)), "| corr 32-38 %.3f 32-36 %.3f 34-38 %.3f" % (corr(dr, 32, 38), corr(dr, 32, 36), corr(dr, 34, 38))); print(c, "balloon form", f(sb2), "| ratio 34 36: %.2f %.2f" % tuple(rat(sb2)))
    for nm in ("served", "sheet2", "joined", "carried"):
        d = D(MEM[nm, c]).reshape(n * M, -1); s = rb(d); k = rat(s); co = corr(d, 32, 38); print(c, "%-12s" % nm, f(s), "| ratio 34 36: %.2f %.2f" % tuple(k), "| corr 32-38 %.3f 32-36 %.3f 34-38 %.3f" % (co, corr(d, 32, 36), corr(d, 34, 38)), "| no jump: rockets %s, balloon form %s | connected %s" % (*(["FAIL", "PASS"][int((np.abs(k / rat(x) - 1) < .15).all())] for x in (sr, sb2)), ["FAIL", "PASS"][int(abs(co - corr(dr, 32, 38)) < .1)]))
