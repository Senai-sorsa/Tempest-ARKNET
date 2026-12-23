"""Do real satellites agree that the column below 18 km adds (almost) nothing above 34 km once 18-34 km is known, and is the whole-column
thickness gain real? Target: SABER and MLS T at 36-74 km (collocated within 3 h by the 34-80 km agent, read only), inputs MERRA-2.
Fit 2016-2021, DEV 2022-23 (look only), day bootstrap, linear in 5 latitude bands x 2 half years. Rule: the 34 km link is a real loss
if adding 9-17 km cuts the error variance of T or of the 36-70 km thickness by >= 5 % with the interval below 0 on BOTH satellites.
Part 2: same thickness question on MERRA-2 with other years held out (fit 2005-14, test 2015-19), to see if the DEV gain is only climate drift."""
from om import *
import h5py
from build_columns import interp
P = "docs/ideas/upper_levels_2026-12-22/scripts_upper_34_80/cache2/"; ZL = np.arange(9, 18) * 1000.0
def sat(k, ys):
    o = {}
    for y in ys:
        with np.load(P + f"{k}_{y}.npz") as z: d = {a: z[a] for a in ("X", "T", "lat", "lon", "day", "hour", "doy", "month", "lst")}
        L = np.full((len(d["day"]), 3, 9), np.nan, "f4")
        for day in np.unique(d["day"]):
            q = np.datetime64(int(day), "D"); assert q < np.datetime64("2024-01-01")
            with h5py.File("data/raw/merra2_d6/" + str(q).replace("-", "") + ".nc4", "r") as f:
                la, lo = f["lat"][:], f["lon"][:]
                for h in (0, 12):
                    i = np.flatnonzero((d["day"] == day) & (d["hour"] == h))
                    if not len(i): continue
                    a = np.abs(la[:, None] - d["lat"][i]).argmin(0); b = np.abs((lo[:, None] - d["lon"][i] + 180) % 360 - 180).argmin(0); A = {v: f[v][h // 12] for v in ("T", "U", "V", "H")}
                    L[i] = interp(A["H"][:, a, b], np.stack([A[v][:, a, b] for v in "TUV"]), ZL).transpose(2, 0, 1)
        d["low"] = L
        for a, v in d.items(): o.setdefault(a, []).append(v)
    return {a: np.concatenate(v) for a, v in o.items()}
def cl(d): p, s = leg(d["lat"], 6), seas(d["doy"].astype(float), 2); a = 2 * np.pi * d["lst"] / 24; return np.concatenate([cross(p, s)] + [p[:, :5] * f(k * a)[:, None] for k in (1, 2) for f in (np.cos, np.sin)], 1)
f = lambda r: "%+5.1f [%+5.1f,%+5.1f]" % tuple(100 * (x - 1) for x in r)
for k in ("saber", "mls"):
    tr, te = sat(k, range(2016, 2022)), sat(k, (2022, 2023)); zt = np.arange(34, 34 + 2 * tr["T"].shape[1], 2); zx = np.arange(18, 77, 2); hi = np.flatnonzero((zt >= 36) & (zt <= 74)); mid = np.flatnonzero((zx >= 18) & (zx <= 34))
    for d in (tr, te):
        ok = np.isfinite(d["T"][:, hi]).all(1) & np.isfinite(d["low"]).all((1, 2)) & np.isfinite(d["X"][:, :3][:, :, mid]).all((1, 2))
        for a in list(d): d[a] = d[a][ok]
        d["Y"] = np.c_[d["T"][:, hi], (200 * 34.16 * d["T"][:, hi[:18]] / d["T"][:, hi[:18]].mean(0) ** 2).sum(1)]; d["M"] = d["X"][:, :3][:, :, mid].reshape(len(d["Y"]), -1); d["L"] = d["low"].reshape(len(d["Y"]), -1)
        d["g"] = np.digitize(d["lat"], [-50, -20, 20, 50]) * 2 + ((d["month"] >= 4) & (d["month"] <= 9)); 
    c, ct = cl(tr), cl(te); an = {a: (tr[a] - (r := Ridge(c, tr[a].astype(float), 1e-4))(c), te[a] - r(ct)) for a in ("Y", "M", "L")}; E = {}
    for nm, inp in (("clim", ()), ("18-34", ("M",)), ("9-34", ("M", "L"))):
        e = an["Y"][1].copy()
        if inp:
            I, It = (np.concatenate([an[a][j] for a in inp], 1) for j in (0, 1))
            for g in range(10): a, b = tr["g"] == g, te["g"] == g; e[b] -= Ridge(I[a], an["Y"][0][a], 3e-2)(It[b])
        E[nm] = e ** 2
    rat = dayboot(te["day"]); print(k, "fit", len(tr["day"]), "dev", len(te["day"]), "days", len(np.unique(te["day"])))
    for b, j in (("T 36-48", slice(0, 7)), ("T 50-60", slice(7, 13)), ("T 62-74", slice(13, 20)), ("thickness 36-70", slice(20, 21))): print(f"  {b:16} error variance: 18-34 vs climatology {f(rat(E['18-34'][:, j].mean(1), E['clim'][:, j].mean(1)))}   adding 9-17 km {f(rat(E['9-34'][:, j].mean(1), E['18-34'][:, j].mean(1)))}")
R = np.load(C + "/anom.npz")["R"]; d = load(2005, 2021); y = d["day"].astype("datetime64[D]").astype("datetime64[Y]").astype(int) + 1970; dz = np.gradient(Z.astype(float)); Tb = d["X"][:, 0].mean(0)
print("MERRA-2 thickness of 20-70 km (all inputs true): error variance with 9-34 instead of 18-34 km inputs"); 
for nm, a, b in (("fit 2005-14, test 2015-19", y <= 2014, (y >= 2015) & (y <= 2019)), ("fit 2010-19, test 2005-09", (y >= 2010) & (y <= 2019), y <= 2009)):
    for ins, S0, S1, O in (("36-70 from 18-34 / 9-34", np.r_[ix([9]), ix(MID)], ix(np.arange(18)), np.arange(18, 36)), ("20-70 from 16-18 / 9-18", ix(TOP3), ix(LOW), np.arange(10, 36))):
        t = R[:, O] @ (100 * 34.16 * dz[O] / Tb[O] ** 2); e0, e1 = np.zeros(len(R)), np.zeros(len(R))
        for c in range(20):
            i, j = a & (d["cls"] == c), b & (d["cls"] == c)
            for S, e in ((S0, e0), (S1, e1)): e[j] = t[j] - Ridge(R[i][:, S].astype(float), t[i], 1e-3)(R[j][:, S].astype(float))
        print(" ", nm, ins, f(dayboot(d["day"][b])(e1[b] ** 2, e0[b] ** 2)), " sd %.2f %%" % e0[b].std())
