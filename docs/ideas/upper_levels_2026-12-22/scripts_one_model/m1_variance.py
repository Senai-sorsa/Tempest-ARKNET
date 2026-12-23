"""How much of each height is explained by what? Fit 2005-2021, scored on DEV 2022-23 columns (look only). Written before running:
- 'worth having' = at least 5 % of the anomaly variance AND the day-bootstrap interval above 0.
- the 18 km link loses information if 9-18 km explains >= 5 points more than 16-18 km; same for the 34 km link and 9-34 versus 20-34.
Regressions are linear inside 20 classes (5 latitude bands x own-hemisphere season), ridge 1e-3."""
from om import *
tr, te = load(2005, 2021), load(2022, 2023); print("fit rows", len(tr["day"]), "dev rows", len(te["day"]), "dev days", len(np.unique(te["day"])))
Y, Yt = flat(tr["X"]), flat(te["X"]); mu = Y.mean(0); rat = dayboot(te["day"])
A, At = f_clim(tr), f_clim(te); cl = Ridge(A, Y, 1e-5); R, Rt = Y - cl(A), Yt - cl(At); A = Y = None
def sc(e2, b2, h, v): i = ix(h, (v,)); return rat(e2[:, i].mean(1), b2[:, i].mean(1))
HB = {"20-26": np.flatnonzero((Z >= 20) & (Z <= 26)), "28-34": np.flatnonzero((Z >= 28) & (Z <= 34)), "36-48": np.flatnonzero((Z >= 36) & (Z <= 48)), "50-60": np.flatnonzero((Z >= 50) & (Z <= 60)), "62-74": np.flatnonzero(Z >= 62)}
LB = {"9-12": np.arange(4), "13-15": np.arange(4, 7), "16-18": TOP3}
f = lambda r: "%5.1f [%5.1f,%5.1f]" % tuple(100 * (1 - q) for q in (r[0], r[2], r[1]))
print("\nA. % of total variance explained by place+season+solar time"); T0 = (Yt - mu) ** 2
for n, h in {**LB, **HB}.items(): print(n, *[f(sc(Rt ** 2, T0, h, v)) for v in range(3)])
print("\nB. % of the remaining (anomaly) variance explained by slow state"); S = {}
for n, c in (("QBO", [0, 1]), ("ENSO", [2]), ("solar", [3]), ("vortex", [4, 5]), ("all", range(6))):
    r = Ridge(f_slow(tr, c), R, 1e-3); S[n] = Rt - r(f_slow(te, c)); 
    if n == "all": Rs, Rst = R - r(f_slow(tr, c)), S[n]
    for b, h in {**LB, **HB}.items(): print(f"{n:7}{b:6}", *[f(sc(S[n] ** 2, Rt ** 2, h, v)) for v in range(3)])
np.savez(C + "/anom.npz", R=R.astype("f4"), Rt=Rt.astype("f4"), Rs=Rs.astype("f4"), Rst=Rst.astype("f4"))
def fitcls(I, O):
    P = np.zeros((len(Rt), len(O)))
    for c in range(20): m, q = tr["cls"] == c, te["cls"] == c; P[q] = Ridge(R[m][:, I], R[m][:, O], 1e-3)(Rt[q][:, I])
    return (Rt[:, O] - P) ** 2
def table(name, sets, H):
    print("\n" + name)
    E = {}
    for n, I in sets.items():
        e = np.full(Rt.shape, np.nan); O = ix(np.unique(np.concatenate(list(H.values())))); e[:, O] = fitcls(I, O); E[n] = e
    for b, h in H.items():
        for n in sets: print(f"{b:6}{n:10}", *[f(sc(E[n], Rt ** 2, h, v)) for v in range(3)])
    return E
up = {k: HB[k] for k in ("36-48", "50-60", "62-74")}
E1 = table("C. 18-34 km from below (link 1)", {"18 only": ix([9]), "16-18": ix(TOP3), "9-18": ix(LOW)}, {k: HB[k] for k in ("20-26", "28-34")})
E2 = table("D. above 34 km from below (link 2)", {"16-18": ix(TOP3), "9-18": ix(LOW), "34 only": ix([17]), "20-34": ix(MID), "9-34": ix(np.arange(18))}, up)
E3 = table("E. 9-18 km from above", {"20-22": ix([10, 11]), "20-34": ix(MID), "20-74": ix(np.arange(10, NZ)), "36-74": ix(UP)}, LB)
print("\nF. by class: anomaly variance explained in U (T): 20-26 from 16-18 / 9-18, 28-34 from the same, 50-60 from 20-34 / 9-34")
for c in range(20):
    q = te["cls"] == c; g = lambda E, h, v: 100 * (1 - E[q][:, ix(h, (v,))].mean() / (Rt[q][:, ix(h, (v,))] ** 2).mean())
    print(f"{BAND[c // 4]:8}{SEAS[c % 4]:7}", *["%4.0f/%4.0f (%4.0f/%4.0f)" % (g(E[a], HB[b], 1), g(E[z], HB[b], 1), g(E[a], HB[b], 0), g(E[z], HB[b], 0)) for E, a, z, b in ((E1, "16-18", "9-18", "20-26"), (E1, "16-18", "9-18", "28-34"), (E2, "20-34", "9-34", "50-60"))])
print("\nG. number of independent patterns (anomaly / its sd, EOFs on fit years): share kept on DEV by k patterns, and effective number 1/sum(p^2)")
for n, h in (("9-18", LOW), ("20-34", MID), ("36-74", UP), ("9-74", np.arange(NZ))):
    i = ix(h); sd = R[:, i].std(0); w, V = np.linalg.eigh(np.cov((R[:, i] / sd).T)); V = V[:, ::-1]; p = w[::-1] / w.sum(); K = Rt[:, i] / sd; q = ((K @ V) ** 2).sum(0) / (K ** 2).sum()
    print(f"{n:6} dims {len(i):3} eff {1 / (p ** 2).sum():5.1f}  k for 80/90/95/99 % on DEV:", *[int(np.searchsorted(np.cumsum(q), t) + 1) for t in (.8, .9, .95, .99)])
