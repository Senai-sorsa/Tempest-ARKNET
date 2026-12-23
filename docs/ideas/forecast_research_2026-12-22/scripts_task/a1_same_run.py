"""A1. Error memory measured on real same-run pairs (West Texas and Denver boxes, HRES starts at 00 UTC, leads 24..168 h step 24, 2016-2021 fit, 2022 look).
Points differ between leads, so a pair = same start, two leads, points closer than 60 km (the error field is much wider than that, so this slightly UNDERSTATES memory).
Dull baseline forecast f = a + b*fc per region x lead x height x season half (fit years), error e = obs - f.
(1) corr(e_L, e_L+24k).  (2) Identity check: cov(e_L, truth at the later time) must equal cov(e_L, e_L+24k) if e_L is not tied to the forecast for the later time.
KILL RULE (before the run): the 24 h memory is worth building if corr >= 0.45 for u, v or T in at least one band at lead 24 -> 48 h (variance cut 20 %, CRPS cut ~10 %).
The identity is accepted for global use if both covariances agree within 0.10 in correlation units in every band."""
import numpy as np
from tempest.profiles.to_heights import HEIGHTS as H
B = {"0-1": (0, 1000), "1-5": (1001, 5000), "5-12": (5001, 12000), "12-18": (12001, 18000)}; VN = "u v T RH".split()
def get(reg, ys):
    o = []
    for y in ys:
        a = np.load(f"data/{reg}/{y}.npz"); v = a["valid"].astype("datetime64[h]"); k = v < np.datetime64("2023-01-01"); L = a["lead_hours"]
        mo = v.astype("datetime64[M]").astype(int) % 12
        o.append([x[k] for x in (v, L, a["lat"], a["lon"], a["hres"], a["obs"], np.isin(mo, (4, 5, 6, 7, 8, 9)))])
    return [np.concatenate(x) for x in zip(*o)]
rows = {}
for reg in ("modeF_ens", "modeF_ens_denver"):
    tr, te = get(reg, range(2016, 2022)), get(reg, [2022]); out = []
    par = {}
    for L in range(24, 169, 24):
        for s in (0, 1):
            m = (tr[1] == L) & (tr[6] == s); x, y = tr[4][m], tr[5][m]; mx, my = x.mean(0), y.mean(0); b = ((x - mx) * (y - my)).mean(0) / ((x - mx) ** 2).mean(0); par[L, s] = mx, my, b
    for nm, D in (("fit 2016-21", tr), ("look 2022", te)):
        v, L, la, lo, x, y, s = D; f = np.empty_like(x)
        for (l, q), (mx, my, b) in par.items():
            m = (L == l) & (s == q); f[m] = my + b * (x[m] - mx)
        an = y - np.stack([par[l, q][1] for l, q in zip(L, s)]); e = y - f; st = v - L.astype("timedelta64[h]")
        for t in np.unique(st):
            i = np.flatnonzero(st == t)
            for a in i:
                c = i[(L[i] > L[a]) & (np.hypot(la[i] - la[a], (lo[i] - lo[a]) * .83) * 111 < 60)]
                for d in c: out.append((nm, t, L[a], L[d] - L[a], e[a], e[d], an[d], f[d] - (y[d] - an[d])))
    rows[reg] = out
rng = np.random.default_rng(0)
for nm in ("fit 2016-21", "look 2022"):
    P = [r for reg in rows for r in rows[reg] if r[0] == nm]; t = np.array([r[1] for r in P]); L0 = np.array([r[2] for r in P]); lag = np.array([r[3] for r in P])
    e1, e2, x2, f2 = (np.stack([r[k] for r in P]).astype(np.float32) for k in (4, 5, 6, 7))
    print(f"\n### {nm}: pairs {len(P)}, starts {len(np.unique(t))}")
    for ls in ((24,), (48,), (72, 96), (120, 144)):
        for l0, ln in (((24,), "24"), ((48, 72), "48-72"), ((96, 120, 144), "96-144")):
            m = np.isin(lag, ls) & np.isin(L0, l0)
            if m.sum() < 40: continue
            u, inv = np.unique(t[m], return_inverse=True); line = f"lag {str(ls):11s} from lead {ln:6s} n {m.sum():4d}/{len(u):3d} "
            for k, vn in enumerate(VN[:4]):
                for bn, (lo, hi) in B.items():
                    h = (H >= lo) & (H <= hi); a, b, x, f = (q[m][:, k][:, h] for q in (e1, e2, x2, f2))
                    a, b, x, f = a - a.mean(0), b - b.mean(0), x - x.mean(0), f - f.mean(0); sc = np.sqrt((a ** 2).mean(0) * (b ** 2).mean(0))
                    c = ((a * b).mean(0) / sc).mean(); i = ((a * x).mean(0) / sc).mean()
                    line += f"| {vn}{bn} {c:+.2f}/{i:+.2f} "
            print(line)
print("cells: true same-run correlation / correlation from the identity (truth at the later time only)")
