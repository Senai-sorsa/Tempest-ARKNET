"""S4. Two checks, 36 even heights, ERA5 truth, fits on 2021, scores on 2022.
A (n-widths / optimal recovery): how many numbers carry the served mean? CRPS rise when the mean (as departure from climatology) is rebuilt from k numbers:
  EOF = k projections (best possible linear), PICK = k greedily chosen heights + least-squares map, LINE = k even heights joined by straight lines (dull).
  Kill rule: a compact forecast is worth offering only if PICK with k <= 8 costs <= 1 % CRPS for T, u and v in every lead group AND LINE with the same k costs at least 1 % more than PICK somewhere.
B (resolution certificate): thinnest layer D whose difference (value at top minus bottom) the served mean explains by >= 50 % of the variance around climatology, looked up by variable x zone x lead.
  Table chosen on 2021. Baseline: the same table by variable x lead only (no zone).
  Kill rule: alive only if at least 90 % of the promised zone cells reach >= .40 in 2022, and the zone table's mean abs miss from 2022's own answer (in steps of D) is lower than the baseline's.
C (does it vary by day?): cases split in thirds by the promised share 1 - sdD^2 / climatological variance (sdD from net sd + served copula; climatological variance per height x zone from 2021).
  Kill rule: per-forecast certificate alive only if top minus bottom third of real explained share >= .10 in 2022 in at least two thirds of variable x lead-group cells at D = 2 km, computed within zone."""
from sc import *
CC = np.load("models/global/modeF_v2_full/tables.npz")["C"]; DS = (1, 2, 4, 6, 8, 12); KS = (3, 4, 5, 6, 8, 10, 12, 16)
ZN = ("trop", "mid", "polar"); hit = tot = 0; mz = mb_ = nm = 0; good = cells = 0; okA = {}
for var in ("T", "u", "v", "RH"):
    A, B, ok, la = prep(var); e = VAR[var].start + E; Z = np.digitize(la, [23.5, 60])
    a, b = A["s"].reshape(-1, 36), B["s"].reshape(-1, 36); m0 = a.mean(0); am = a - m0; bm = b - m0; Cv = am.T @ am / len(am)
    base = crps(B["r"], B["sd"]); V = np.linalg.eigh(Cv)[1][:, ::-1]; pick = []; R = Cv.copy()
    for _ in range(16):
        j = int(np.argmax((R ** 2).sum(0) / np.maximum(np.diag(R), 1e-6) * (~np.isin(np.arange(36), pick)))); pick.append(j); R = R - np.outer(R[:, j], R[j]) / R[j, j]
    print(f"{var} A greedy heights (km): " + " ".join(f"{HE[j]/1e3:g}" for j in pick[:8]))
    for k in KS:
        p = np.array(pick[:k]); q = np.unique(np.round(np.linspace(0, 35, k)).astype(int))
        rec = {"EOF": bm @ V[:, :k] @ V[:, :k].T, "PICK": bm[:, p] @ np.linalg.solve(Cv[np.ix_(p, p)], Cv[p])}
        W = np.stack([np.interp(HE, HE[q], np.eye(k)[i]) for i in range(k)]); full = (B["s"] + B["cl"][:, None]).reshape(-1, 36); rec["LINE"] = full[:, q] @ W - full + bm
        txt = []
        for n, x in rec.items():
            c = crps(B["r"] + (x - bm).reshape(B["r"].shape), B["sd"])
            for ln, ls in LEADS.items():
                d = 100 * (c[:, ls].mean() / base[:, ls].mean() - 1); okA[var, n, k, ln] = d; txt.append(f"{d:6.2f}")
        print(f"{var} A k={k:2d} CRPS rise % d1/2-3/4-6/7-10 | EOF {' '.join(txt[:4])} | PICK {' '.join(txt[4:8])} | LINE {' '.join(txt[8:])}")
    sh = {}
    for S, y in ((A, 2021), (B, 2022)):
        for z in range(4):
            i = Z == z if z < 3 else Z < 3
            for l in range(10):
                for n in DS:
                    df = lambda x: x[..., n:] - x[..., :-n]; o, r = df(S["o"][:, i]), df(S["r"][:, l][:, i]); sh[y, z, l, n] = 1 - (r ** 2).mean() / (o ** 2).mean()
    thin = lambda y, z, l: next((i for i in range(len(DS)) if min(sh[y, z, l, n] for n in DS[i:]) >= .5), len(DS))
    lab = lambda i: f"{DS[i]*.5:g}" if i < len(DS) else ">6"
    for z in range(3):
        P, Q, T = [thin(2021, z, l) for l in range(10)], [thin(2021, 3, l) for l in range(10)], [thin(2022, z, l) for l in range(10)]
        for l in range(10):
            if P[l] < len(DS): tot += 1; hit += sh[2022, z, l, DS[P[l]]] >= .4
            mz += abs(P[l] - T[l]); mb_ += abs(Q[l] - T[l]); nm += 1
        print(f"{var} B {ZN[z]:5s} thinnest layer km, day 1-10: promised 2021 {' '.join(f'{lab(i):>3s}' for i in P)} | 2022 {' '.join(f'{lab(i):>3s}' for i in T)} | share 2022 at 1 km " + " ".join(f"{sh[2022, z, l, 2]:.2f}" for l in range(10)))
    n = 4; df = lambda x: x[..., n:] - x[..., :-n]
    vc = np.stack([(df(A["o"][:, Z == z]) ** 2).mean((0, 1)) for z in range(3)])[Z]
    for ln, ls in LEADS.items():
        real = np.zeros((3, 2))
        for l in np.arange(10)[ls]:
            C = CC[1 if l < 3 else 2 if l < 6 else 3][np.ix_(e, e)]; s = B["sd"][:, l]; pr = 1 - (s[..., n:] ** 2 + s[..., :-n] ** 2 - 2 * np.diagonal(C, n) * s[..., n:] * s[..., :-n]) / vc
            r2, o2 = df(B["r"][:, l]) ** 2, df(B["o"]) ** 2
            for z in range(3):
                i = Z == z; t = np.digitize(pr[:, i], np.quantile(pr[:, i], [1 / 3, 2 / 3]))
                for g_ in range(3): real[g_] += (r2[:, i][t == g_].sum() / vc[i].mean(), o2[:, i][t == g_].sum() / vc[i].mean())
        s = 1 - real[:, 0] / real[:, 1]; cells += 1; good += s[2] - s[0] >= .10; print(f"{var} C {ln:5s} 2 km layers, real share by promised third low/mid/high: {s[0]:.2f} {s[1]:.2f} {s[2]:.2f} | error variance {' '.join(f'{x:.0f}' for x in real[:, 0]/real[:, 0].mean()*100)} | signal variance {' '.join(f'{x:.0f}' for x in real[:, 1]/real[:, 1].mean()*100)}")
print(f"B promised cells >= .40 in 2022: {hit}/{tot}; mean miss in steps zone table {mz/nm:.2f} baseline {mb_/nm:.2f}")
print(f"C cells with spread >= .10: {good}/{cells}")
for k in KS: print(f"A k={k} worst T/u/v: PICK {max(okA[v,'PICK',k,l] for v in 'Tuv' for l in LEADS):.2f} LINE {max(okA[v,'LINE',k,l] for v in 'Tuv' for l in LEADS):.2f} EOF {max(okA[v,'EOF',k,l] for v in 'Tuv' for l in LEADS):.2f}")
