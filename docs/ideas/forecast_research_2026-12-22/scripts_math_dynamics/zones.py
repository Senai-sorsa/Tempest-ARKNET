"""Test D: what must the vertical correlation table depend on? Follow-up of test C, where the served table (pooled over the globe per lead bin) gave too much shear
and an own table per lead x zone removed most of it. Marginals mu, sd as served; only the correlation changes. Fit 2021, score 2022 (2022 was already seen in test C).
Tables: lead (pooled, own lead) | zone (3) | lat6 (|lat| edge 15, 23.5, 40, 60 by hemisphere merged to 6 groups) | zone x half year | zone x tercile of the served sd (mean log sd of u, v at 3-12 km)
Scores: closed-form CRPS of 1 km shear, layer differences, layer means; log score; all against the SERVED table.
KILL RULE (written before this run): a table is worth building if it cuts CRPS by >= 5 % (CI < 0) in >= 3 of the 6 shear and layer-difference cells on days 3-7 and makes no layer-mean cell worse by > 1 %.
A finer table than 'zone' must add >= 1 % in 3 cells over 'zone', else take 'zone'."""
import numpy as np
import fclib as F, tangent as TG
from tangent import H, D, W, nm, cellsn
fs = np.load("models/global/modeF_v2_full/tables.npz")["C"][:, :D, :D].astype(float); I = 1e-4 * np.eye(D)
A21, zone, _, lat = TG.load(2021); A22, _, _, _ = TG.load(2022)
al = np.abs(lat); lat6 = np.select([al < 15, al < 23.5, (al < 40) & (lat > 0), (al < 40) & (lat < 0), lat > 0], [0, 1, 2, 3, 4], 5)
val = {y: F.load(y, keep=())["valid"].astype("datetime64[M]").astype(int) % 12 for y in (2021, 2022)}; jj = np.isin
hv = (H >= 3000) & (H <= 12000); ks = np.r_[np.flatnonzero(hv), 44 + np.flatnonzero(hv)]
print("% CRPS against the served table, minus = better, * = 95 % interval off 0; ls = log score, nats per column")
print(" " * 12 + " ".join(f"{c[:12]:>12s}" for c in cellsn) + "      ls")
print("points per zone", np.bincount(zone), "per lat6", np.bincount(lat6))
for l in TG.LE:
    a, b = A21[l], A22[l]; (na, pa), (nb, pb) = np.nonzero(a["ok"]), np.nonzero(b["ok"]); za, zb, sb = a["z"][a["ok"]], b["z"][b["ok"]], b["s"][b["ok"]]
    qa, qb = np.log(a["s"][a["ok"]][:, ks]).mean(1), np.log(sb[:, ks]).mean(1); day = l + 1
    ref_c, ref_l = TG.score(zb, sb, fs[1 if day <= 3 else 2 if day <= 6 else 3] + I)
    ter_a, ter_b = np.zeros(len(na), int), np.zeros(len(nb), int)
    for k in range(3):
        e = np.quantile(qa[zone[pa] == k], [1 / 3, 2 / 3]); ter_a[zone[pa] == k] = np.searchsorted(e, qa[zone[pa] == k]); ter_b[zone[pb] == k] = np.searchsorted(e, qb[zone[pb] == k])
    hy = lambda y, n: jj(val[y][n], [4, 5, 6, 7, 8, 9]).astype(int)
    G = {"lead": (0 * na, 0 * nb), "zone": (zone[pa], zone[pb]), "lat6": (lat6[pa], lat6[pb]), "zone x half": (zone[pa] * 2 + hy(2021, na), zone[pb] * 2 + hy(2022, nb)),
         "zone x sd": (zone[pa] * 3 + ter_a, zone[pb] * 3 + ter_b)}
    for tag, (ga, gb) in G.items():
        c, ll = np.zeros_like(ref_c), np.zeros_like(ref_l)
        for g in np.unique(gb):
            j = gb == g; c[j], ll[j] = TG.score(zb[j], sb[j], np.cov(za[ga == g].T) + I)
        line = f"d{day} {tag:11s}"
        for cc in cellsn:
            f = nm == cc; n, m = np.bincount(nb, c[:, f].mean(1)), np.bincount(nb, ref_c[:, f].mean(1)); q = F.boot(n[:, None], m[:, None]); line += f" {100 * (q[0] - 1):+11.2f}{'*' if q[1] > 1 or q[2] < 1 else ' '}"
        print(line + f" {np.mean(ll - ref_l):+8.2f}", flush=True)
