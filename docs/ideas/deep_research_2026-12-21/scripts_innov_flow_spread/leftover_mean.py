"""What could a net fed with the lagged flow add to the MEAN beyond the linear shift? Target: z, the residual after the linear mean model (cross-fitted <= 2018), place x season mean removed. ERA5 only, fit <= 2018, scored on 2019-21.
local = lagged local values, slopes pooled per zone; local+ = the same with slopes per place; products = squares and products of the first 6 scores (21 terms), ridge per place; random = 1500 random ReLU features pooled over places (as in nonlinear.py).
Printed: squared error change in % (CRPS moves by about half), best penalty per cell. Placebo = predictors of 2 years earlier. Usage (repo root): python leftover_mean.py <scratch>"""
import os, sys
D = os.path.dirname(os.path.abspath(__file__)); src = open(os.path.join(D, "nonlinear.py"), encoding="utf-8").read(); D0 = D
exec(src.split('tg = MK["spread lin"]()')[0]); tg = cen(z.reshape(NY, -1)); T2 = tg[sel].reshape(len(sel), 21, NP); say("target", tg.shape)
def show(name, ps):
    ps = [p.reshape(T2.shape) for p in ps]; txt = []
    for vn, bn in CE:
        j = [7 * VI(vn) + l for l in BL[bn]]; e = [((T2[:, j] - p[:, j]) ** 2).sum((1, 2)) for p in ps]; k = min(range(len(e)), key=lambda q: e[q].sum()); txt.append("%s %s %s [%d]" % (vn, bn, ci(e[k], (T2[:, j] ** 2).sum((1, 2))), k))
    print(name, *txt, sep="\n   ", flush=True)
o = loc(tg, L5); LB = back(L5); show("local", [ploc(o, L5, sel)]); show("local, placebo", [ploc(o, LB, sel)])
def perplace(L, lams):          # own slopes per place
    out = [np.zeros_like(T2) for _ in lams]; pb = [np.zeros_like(T2) for _ in lams]; tt = tg.reshape(NY, 21, NP)
    for p in range(NP):
        x = des(L, p, fit); G = x.T.astype(float) @ x; h = x.T @ tt[fit, :, p]
        for k, l in enumerate(lams): c = np.linalg.solve(G + l * np.eye(len(G)), h); out[k][:, :, p] = des(L, p, sel) @ c; pb[k][:, :, p] = des(LB, p, sel) @ c
    return out, pb
a, b = perplace(L5, LAM); show("local, own slopes per place", a); show("local, own slopes per place, placebo", b)
i, j = np.triu_indices(6); pp = P5[:, i] * P5[:, j]; pp = Q.std_(pp); B = pat(tg, pp); show("products of 6 patterns", [sx(pp)[sel] @ q for q in B]); show("products, placebo", [sx(back(pp))[sel] @ q for q in B])
tr = fit[60::3]; G = h = 0
for c in np.array_split(tr, 60): x = phi(feat(c, P5, L5)); G = G + (x.T @ x).astype(float); h = h + (x.T @ tg[c].reshape(len(c), 21, NP).transpose(0, 2, 1).reshape(-1, 21)).astype(float)
B = [np.linalg.solve(G + l * np.eye(len(G)), h).astype(np.float32) for l in (1e3, 1e4, 1e5, 1e6)]
exec("def pred" + src.split("def pred")[1].split("print(")[0].replace("NP, 9", "NP, 21")); show("random features", pred(P5, L5)); show("random features, placebo", pred(back(P5), LB)); say("done")
