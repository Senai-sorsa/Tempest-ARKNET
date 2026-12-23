"""As height_spread.py but the factor is fitted per |lat| zone (0-30, 30-50, >50) and height, scored stations left out (4 folds), all heights,
on top of 'all three' of basemix_stack.py. Prints factors, main cells and the gate's tail cells. CPU, prints only. Usage: python zone_spread.py a|b|c"""
src = open(__file__.replace("zone_spread", "basemix_stack"), encoding="utf-8").read(); exec(src.split("b0 = score(X)")[0])
full = arms["all three"]; gr = np.arange(.7, 1.51, .025); zf, zd = zone(cf), zone(cd)
def fit(v, k):
    m = xf[v][k].mean(1, keepdims=True); d = xf[v][k] - m; o = yf[v][k]; g = np.ones(len(H))
    for i in range(len(H)):
        q = np.isfinite(o[:, i]); g[i] = gr[np.argmin([crps((m + s * d)[q, :, i], o[q, i]).mean() for s in gr])]
    return np.convolve(np.pad(g, 1, mode="edge"), np.ones(3) / 3, "valid")
def wide(x, vs):
    x = dict(x)
    for v in vs:
        g = np.ones((len(cd), 1, len(H)))
        for z in range(3):
            for f in range(4):
                te = (zd == z) & (fd == f)
                if te.any(): g[te] = fit(v, (zf == z) & (ff != f))
            print(v, ["0-30", "30-50", ">50"][z], "1/5/9/12/13/14/15/16/17/18 km", np.round([g[zd == z][:, 0, np.argmin(abs(H - h))].mean() for h in 1e3 * np.r_[1, 5, 9, 12:19]], 2))
        m = x[v].mean(1, keepdims=True); x[v] = m + g * (x[v] - m)
    return x
uv = wide(full, "uv"); arms = {"+zone g(uv)": uv, "+zone g(uvT)": wide(uv, "T")}
st, gi = np.unique(cd.station, return_inverse=True); R = np.random.default_rng(0).integers(0, len(st), (2000, len(st)))
exec(src[src.index("def ch(a, b)"):src.index("print(r_")])
sl = np.arange(len(cd)); al = lambda x: {**score(x), **RE.tails(x, Y, sl, cd.station.to_numpy())}
b1 = al(full); res = {k: al(a) for k, a in arms.items()}
print(r_, "change on top of all three", *(f"{k:>22s}" for k in arms))
for k in b1:
    if "p18/p1 " not in k and "tw spd " not in k: print(f"{k:26s}", *(f"{ch(res[a][k], b1[k]):>22s}" for a in arms))
