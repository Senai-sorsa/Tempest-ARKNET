"""Second ensemble mean for the index-aware station shrink (wind_hard_cells.md proposal A): the 16k-base triple lr4nf4kb16_msw3{a,b,c}.
Rule set there beforehand: factors frozen from b5 of the 8k triple; v 1-5 and v 5-12 better with CI < 0; refuted if under half the v gain (v 1-5 -1.00, v 5-12 -0.85).
Fits <= 2020, DEV = 2022-23 read only. Also: split by year and by station half, and the same factors with the index part shuffled between years (does the index part carry it?)."""
src = open("docs/ideas/deep_research_2026-12-21/scripts_wind_hard_cells/w9_localmap.py", encoding="utf-8").read(); exec(src[:src.index("\ndef run(")])
last = 2020; c, k = wc.cases("dev"); q = c[k].reset_index(drop=True); t = pd.DatetimeIndex(q.time_utc); assert set(t.year) == {2022, 2023}
y = wc.bench("dev", "dev_truth", k); st = q.station.map({n: i for i, n in enumerate(C.names)}).to_numpy(); An = feat(q.lat.to_numpy(), t)
own = solve(*grams(anom(C.x, C.d, C.hr, C.y, C.ix, last), AS, C.y, C.ix, last))[0]
# wrong-year index: same station and day, indices of another year (<= 2020)
Aw = feat(q.lat.to_numpy(), t - pd.DateOffset(years=7))
cm, ca, cw = (np.full(y.shape, np.nan) for _ in range(3))
for n in range(len(q)):
    i = C.pool(st[n], t.dayofyear[n], t.hour[n], last, 30)
    if not len(i): continue
    u = np.isfinite(C.x[i]).sum(0) >= 30; f = lambda A: np.nanmean(C.x[i] + np.tensordot(A[n] - AS[i], own[st[n]], (1, 0)), 0)
    cm[n], ca[n], cw[n] = (np.where(u, z, np.nan) for z in (np.nanmean(C.x[i], 0), f(An), f(Aw)))
FA = {"u 1-5": .5, "u 5-12": .5, "v 1-5": .9, "v 5-12": .6}; FP = {"u 1-5": .4, "u 5-12": .3, "v 1-5": .6, "v 5-12": .3}
def fac(F):
    a = np.zeros((2, 23))
    for i, v in enumerate("uv"):
        for b, j in wc.BD.items(): a[i, j] = F[f"{v} {b}"]
    return a
nm = q.station.to_numpy(); bo = wc.Boot(nm); half = st % 2 == 0; M0 = {}
for fam, pat in (("8k", "lr4nf4k_msw3%s_lqm70s50_sshigh_uv"), ("16k", "lr4nf4kb16_msw3%s")):
    for r in "abc":
        X = wc.bench("dev", pat % r, k); m = X.mean(1); M0[fam, r] = m; B = wc.band(wc.fair(X, y)); out = {}
        for lab, tgt, F in (("plain", cm, FP), ("index-aware", ca, FA), ("index of 7 years earlier", cw, FA)):
            d = np.nan_to_num(fac(F) * (m - tgt)); out[lab] = wc.band(wc.fair(X - d[:, None], y)); print(fam, r, f"{lab:25s}", "  ".join(f"{z} {bo.txt(out[lab][z], B[z])}" for z in cells), flush=True)
        print(fam, r, f"{'index-aware vs plain':25s}", "  ".join(f"{z} {bo.txt(out['index-aware'][z], out['plain'][z])}" for z in cells))
        for lab, g in (("2022", t.year == 2022), ("2023", t.year == 2023), ("even stations", half), ("odd stations", ~half)):
            b2 = wc.Boot(nm[g]); print(fam, r, f"  index-aware, {lab:12s}", "  ".join(f"{z} {b2.txt(out['index-aware'][z][g], B[z][g])}" for z in cells))
a, b = M0["8k", "a"], M0["16k", "a"]; e = [np.where(np.isfinite(y), x - y, np.nan) for x in (a, b)]; g = np.isfinite(e[0])
print("rms gap of the two ensemble means, m/s", round(float(np.sqrt(np.mean((a - b)[g] ** 2))), 3), " correlation of their errors", round(float(np.corrcoef(e[0][g], e[1][g])[0, 1]), 4), round(time.time() - t0), "s")
