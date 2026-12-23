"""Spread factor per HEIGHT (not per band, cf. s1.107), fitted by CRPS on b5 2019-21 of the un-mapped 3-seed pool, smoothed over 3 levels,
applied above 11 km to members about their mean, on the DEV 2022-23 full stack (after wind base mix, blend, T re-order).
Reuses the set-up of basemix_stack.py (everything before its first score call). CPU, prints only. Usage: python height_spread.py a|b|c"""
src = open(__file__.replace("height_spread", "basemix_stack"), encoding="utf-8").read(); exec(src.split("b0 = score(X)")[0])
gr = np.arange(.9, 1.41, .02)
def fit(v):
    m = xf[v].mean(1, keepdims=True); d = xf[v] - m; o = yf[v]; g = np.ones(len(H))
    for i in range(len(H)):
        k = np.isfinite(o[:, i]); g[i] = gr[np.argmin([crps((m + s * d)[k, :, i], o[k, i]).mean() for s in gr])]
    g = np.convolve(np.pad(g, 1, mode="edge"), np.ones(3) / 3, "valid"); return np.where(H > 11000, g, 1.0)
g = {v: fit(v) for v in RE.V}
wide = lambda x, vs: {**x, **{v: x[v].mean(1, keepdims=True) + g[v] * (x[v] - x[v].mean(1, keepdims=True)) for v in vs}}
full = arms["all three"]
arms = {"stack + g(uvT)": wide(X, "uvT"), "all three": full, "all three + g(uv)": wide(full, "uv"), "all three + g(uvT)": wide(full, "uvT")}
print("heights", H[H > 11000]); [print(v, np.round(g[v][H > 11000], 2)) for v in RE.V]
exec("b0 = score(X)" + src.split("b0 = score(X)")[1])
print("\nincrement of g on top of all three (paired, same CI)")
b1 = score(full); tl = lambda x: {f"tw T{s} {k}": np.nanmean(np.stack([crps(f(x["T"][..., i], q[i]), f(Y["T"][:, i], q[i])) for i in range(len(H))], 1)[:, j > 0], 1)
    for s, f, q in (("<q10", np.minimum, np.nanquantile(yf["T"], .1, 0)), (">q90", np.maximum, np.nanquantile(yf["T"], .9, 0))) for k, j in RE.BAND.items() if k.startswith("12")}
b1.update(tl(full)); r2 = {k: {**res[k], **tl(arms[k])} for k in ("all three + g(uv)", "all three + g(uvT)")}
for k in b1:
    if "12-18" in k or k in ("vario u", "vario v", "vario T", "jetmax_5_16", "minT_5_18", "p18/p1"): print(f"{k:20s}", *(f"{ch(r2[a][k], b1[k]):>22s}" for a in r2))
