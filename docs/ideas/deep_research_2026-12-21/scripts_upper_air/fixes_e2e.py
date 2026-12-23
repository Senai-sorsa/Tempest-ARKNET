"""Q2: do dr.01 (50/50 quantile blend with the base above 11 km) and dr.02 (T re-ordering, corrected version of final_stack.py) help at 19-34 km?
DEV 2022-23 look; the re-ordering is fitted on b5 2019-21 with the own station left out; the blend has no fitted number. Usage: fixes_e2e.py a|b|c
Relative CRPS change against the same members without the fix, %, paired station bootstrap; same extension noise in every arm, 2 seeds averaged."""
from ua import *
s = sys.argv[1]; c, ix, ot, oe, _ = rows("dev"); X = members("dev", s, ix); Bs = {v: np.sort(q, 1) for v, q in members("dev", s, ix, "i5e_base.npz").items()}; sd = c.station.to_numpy(); ld = c.lat.abs().to_numpy()
cf, yf, xf = PS.load("b5_cases.csv", "b5_truth.npz", BENCH["b5"] % s, 2021); sf, la = cf.station.to_numpy(), cf.lat.abs().to_numpy()
ef = PS.std(xf["T"]); rf = (yf["T"] - xf["T"].mean(1)) / xf["T"].std(1, ddof=1); YT = np.load(B + "dev_truth.npz")["T"][ix].astype(float)
bl = PS.blend(X, Bs)
def shift(T):
    E = PS.std(T); d = np.zeros_like(E)
    for q in np.unique(sd):
        m = sd == q; w = np.exp(-.5 * ((la - ld[m][0]) / 10) ** 2) * (sf != q); w[w < 1e-3] = 0; d[m] = E[m] @ PS.fit(ef, rf, w)
    return PS.apply(T, d * np.clip((55 - ld) / 10, 0, 1)[:, None, None] * np.clip((H - 1000) / 1000, 0, 1))
A = {"stack": X, "blend": bl, "reorder": {**X, "T": shift(X["T"])}, "both": {**bl, "T": shift(bl["T"])}}
print(f"msw3{s}: {len(c)} DEV balloons, {len(set(sd))} stations; truth and balloon row agree at 18 km T within {np.nanmax(np.abs(YT[:, IC[2]] - ot['T'][:, 2])):.2f} K")
lay = lambda t, z: np.exp(-9.80665 / 287.05 * np.trapezoid(1 / t, z, axis=-1)); i0 = int(np.flatnonzero(H == 1000)[0]); i18 = IC[2]
def sc(x):
    o = {}
    for v in VARS: o[f"{v} 18"] = cr(x[v][:, :, i18:i18 + 1], ot[v][:, 2:])[:, 0]
    for seed in (11, 12):
        e = ext(c, {v: x[v][:, :, IC] for v in VARS}, seed)
        for v in VARS:
            q = cr(e[v], oe[v])
            for b in BD: o[f"{v} {b}"] = o.get(f"{v} {b}", 0) + band(q, b) / 2
        for z in (22, 30, 34):
            j = EXT_M <= z * 1000; zz = np.r_[H[i0:i18 + 1], EXT_M[j]]; t = np.concatenate([x["T"][:, :, i0:i18 + 1], e["T"][:, :, j]], 2); y = np.concatenate([YT[:, i0:i18 + 1], oe["T"][:, j]], 1)
            o[f"p{z}/p1"] = o.get(f"p{z}/p1", 0) + cr(lay(t, zz), lay(y, zz)) / 2; k = zz >= 18000
            o[f"p{z}/p18"] = o.get(f"p{z}/p18", 0) + cr(lay(t[..., k], zz[k]), lay(y[:, k], zz[k])) / 2
    return o
S = {k: sc(x) for k, x in A.items()}; ch = PS.boots(sd)
for k in S["stack"]: print(f"{k:9s} n {np.isfinite(S['stack'][k]).sum():4d}  " + "  ".join(f"{a} {ch(S[a][k], S['stack'][k])}" for a in ("blend", "reorder", "both")), flush=True)
