f = "docs/ideas/deep_research_2026-12-21/scripts_open_checks/s245_ridge.py"; s = open(f, encoding="utf-8").read()
def r(a, b):
    global s; assert s.count(a) == 1, (s.count(a), a[:70]); s = s.replace(a, b)
r("Y = np.concatenate([Z, np.log(Z * Z + 0.05)], 1);", """z_ = lambda v, h: Z[:, "uvT".index(v) * len(HS) + HS.index(h)]; TURN = ((100, 500), (100, 2000), (500, 2000))   # turning product u_lo v_hi - v_lo u_hi, a joint moment
Y = np.concatenate([Z, np.log(Z * Z + 0.05), np.stack([np.clip(z_("u", a) * z_("v", b) - z_("v", a) * z_("u", b), -8, 8) for a, b in TURN], 1)], 1);""")
r("XX, XY = np.zeros((6, p, p), np.float32), np.zeros((6, p, Y.shape[1])); TX, TY", "TX, TY")
r("   # XX[f] = rows held out of fold f's fit", "")
r("""    q = np.arange(i, min(i + 8000, len(Y))); x = X(q); TX += x.T @ x; TY += x.T @ Y[q]
    for f in range(6):
        h = (fy[q] == f) | (sf[q] == f); XX[f] += x[h].T @ x[h]; XY[f] += x[h].T @ Y[q][h]
""", "    q = np.arange(i, min(i + 8000, len(Y))); x = X(q); TX += x.T @ x; TY += x.T @ Y[q]\n")
s = s.replace("8000):", "4000):").replace("i + 8000", "i + 4000")
r("def err(rows, beta, by, ng):                                # squared error summed per group\n    out = {o: np.zeros((ng, Y.shape[1])) for o in beta}",
  "def err(rows, beta):                                # squared error summed per cell and per year\n    out = {o: (np.zeros((nc, Y.shape[1])), np.zeros((31, Y.shape[1]))) for o in beta}")
r("M = sp.csr_matrix((np.ones(len(q)), (by[q], np.arange(len(q)))), (ng, len(q)))", "M, M2 = (sp.csr_matrix((np.ones(len(q)), (k[q], np.arange(len(q)))), (g_, len(q))) for k, g_ in ((ci, nc), (yr - 1991, 31)))")
r("for o, (ix, b) in beta.items(): out[o] += M @ ((Y[q] - (x if len(ix) == p else x[:, ix]) @ b) ** 2).astype(float)", "for o, (ix, b) in beta.items(): e = ((Y[q] - x[:, ix] @ b) ** 2).astype(float); out[o][0][:] += M @ e; out[o][1][:] += M2 @ e")
r("gid = ci * 31 + (yr - 1991)\n", "")
r("    g, h = TX - XX[f], TY - XY[f]; beta", """    g, h = TX.copy(), TY.copy(); ho = np.flatnonzero((fy == f) | (sf == f))      # training rows = all rows minus the held-out ones
    for i in range(0, len(ho), 4000): x = X(ho[i:i + 4000]); g -= x.T @ x; h -= x.T @ Y[ho[i:i + 4000]]
    beta""")
r("for o, q in err(r, beta, gid, nc * 31).items(): q = q.reshape(nc, 31, -1); EC[o][f] += q.sum(1); EY[o] += q.sum(0)", "for o, q in err(r, beta).items(): EC[o][f] += q[0]; EY[o] += q[1]")
r("IN = {o: q.reshape(nc, 31, -1).sum(0) for o, q in err(np.arange(len(Y)), beta, gid, nc * 31).items()}", "IN = {o: q[1] for o, q in err(np.arange(len(Y)), beta).items()}")
r("allz = np.ones(nc, bool)\n", """allz = np.ones(nc, bool)
print(f"\\n{SPLIT}, turning product of z at (lower, upper) height, squared error %")
for zn, zz in (("all", allz), ("NH > 20", zc == 0), ("tropics", zc == 1), ("SH < -20", zc == 2)):
    for a, b_ in (("H1", "A"), ("H1", "Q"), ("B", "A")):
        t = []
        for k, hh in enumerate(TURN): (n1, _, w), (n0, _, _) = picked(a, [6 * nh + k], zz), picked(b_, [6 * nh + k], zz); j = np.random.default_rng(2).integers(0, len(n1), (1000, len(n1))); t.append("%s %+.2f [%+.2f,%+.2f] %d/6" % (hh, 100 * (n1.sum() / n0.sum() - 1), *np.percentile(100 * (n1[j].sum(1) / n0[j].sum(1) - 1), [2.5, 97.5]), sum(x == a for x in w)))
        print(f"  {zn}: {a} vs {b_} " + " | ".join(t))
print("  mean turning product by zone: " + " | ".join(zn + " " + " ".join("%+.3f" % v for v in Y[(np.abs(lat) > 20) & ((lat > 0) == p_)][:, 6 * nh:].mean(0)) for zn, p_ in (("NH", True), ("SH", False))), flush=True)
""")
r('say("done")', 'import psutil; say("done, peak memory MB", psutil.Process().memory_info().peak_wset >> 20)')
open(f, "w", encoding="utf-8", newline="\n").write(s)
