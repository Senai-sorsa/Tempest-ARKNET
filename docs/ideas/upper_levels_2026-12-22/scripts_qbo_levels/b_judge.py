"""Applies the rule of a_fit.py. CRPS change in % against q2same (as shipped) and q2prev, seeds pooled, 95 % interval over months.
Arm 3: base net q2same, tropical net blended in at 15-25 deg: blend30 = net trained within 30 deg, blendq7 = the q7 net trained everywhere.
Noise line: q2same seed s against the mean of the other seeds of q2same = what 'no change' looks like. Usage: b_judge.py <judge|2021|dev> <seed...>"""
from q import *
W = sys.argv[1]; SE = list(map(int, sys.argv[2:])); I = {"judge": te, "2021": te[y[te] == 2021], "dev": dev}[W]
X, Y = xy(I); print(W, "rows", len(I), "tropics", (LA[I] <= 20).sum(), "| two patterns hold", EV[:3].round(3)); C = {}
for s in SE:
    P = {a: net(a, s)(inp(a, X, I)) for a in ("q2same", "q2prev", "q7", "fade7", "fade7s", "phasefade", "phase2", "trop30")}
    P["blend30"], P["blendq7"] = mix(I, P.pop("trop30"), P["q2same"]), mix(I, P["q7"], P["q2same"])
    for a, (m, sd) in P.items(): C[a, s] = crps_g(Y, m, sd).astype("f4")
R = np.random.default_rng(0); al = LA[I]; H = np.asarray(EXT_M)
Z0 = [("tropics", al <= 20, "u", b) for b in ((27, 34), (19, 26), (19, 22), (23, 26), (27, 30), (32, 34))] + [("tropics", al <= 20, v, (19, 34)) for v in "Tv"]
Z0 += [(n, m, v, (19, 34)) for n, m in (("15-25", (al > 15) & (al <= 25)), ("20-55", (al > 20) & (al <= 55)), ("above 55", al > 55)) for v in "uTv"]
RES = {}
for n, m, v, (a0, a1) in Z0:
    c = VARS.index(v) * E + np.flatnonzero((H >= a0 * 1000) & (H <= a1 * 1000)); u, k = np.unique(mon[I][m], return_inverse=True); w = R.integers(0, len(u), (1000, len(u)))
    S = {q: np.bincount(k, np.nansum(x[m][:, c], 1)) for q, x in C.items()}; cnt = np.isfinite(Y[m][:, c]).sum(); T = lambda a: sum(S[a, s] for s in SE)
    ns = [100 * (S["q2same", s].sum() / np.mean([S["q2same", r].sum() for r in SE if r != s]) - 1) for s in SE] if len(SE) > 1 else [0]
    print(f"\n{n} {v} {a0}-{a1} km, months {len(u)}: q2same {T('q2same').sum()/len(SE)/cnt:.3f}, seed noise " + " ".join(f"{x:+.1f}" for x in ns))
    for a in ("q2prev", "q7", "fade7", "fade7s", "phasefade", "phase2", "blend30", "blendq7"):
        A, L = T(a), ""
        for r in ("q2same", "q2prev"):
            B = T(r); q = np.percentile(100 * (A[w].sum(1) / B[w].sum(1) - 1), [2.5, 97.5]); d = 100 * (A.sum() / B.sum() - 1); L += f" | vs {r} {d:+6.2f} [{q[0]:+.1f}, {q[1]:+.1f}]"
            if r == "q2same": RES[a, n, v, a0, a1] = d, q[1]
        print(f"  {a:10s}{L} | seeds " + " ".join(f"{100*(S[a,s].sum()/S['q2same',s].sum()-1):+.1f}" for s in SE))
print("\nRULE")
for a in ("q7", "fade7", "fade7s", "phasefade", "phase2", "blend30", "blendq7"):
    d, hi = RES[a, "tropics", "u", 27, 34]; oth = {k[1:]: x[0] for k, x in RES.items() if k[0] == a and k[1:] in [("tropics", "u", 19, 26), ("tropics", "T", 19, 34), ("tropics", "v", 19, 34)] + [(z, v, 19, 34) for z in ("20-55", "above 55") for v in "uTv"]}
    wz = max(oth, key=oth.get); ok = d <= -5 and hi < 0 and oth[wz] <= 1; kill = d > -2 or max(x for k, x in oth.items() if k[0] == "20-55") > 1
    print(f"{a:10s} gain {d:+.1f}, worst other {oth[wz]:+.2f} at {wz[:2]} {wz[2]}-{wz[3]}: {'PASS' if ok else 'KILL' if kill else 'between'}")
