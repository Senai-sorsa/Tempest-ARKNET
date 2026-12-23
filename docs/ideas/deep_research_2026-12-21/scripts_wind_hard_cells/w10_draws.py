"""Key rows of w8 / w9 on all three stack draws a, b, c; station climatology + own index maps against the stack on the same cases; station shrink (dr.21) toward an index-aware target.
Maps and climatology <= 2018 for b5, <= 2020 for DEV; shrink factors fitted on b5, read on DEV."""
src = open("docs/ideas/deep_research_2026-12-21/scripts_wind_hard_cells/w9_localmap.py", encoding="utf-8").read(); exec(src[:src.index("\ndef run(")])
AS_ = np.round(np.arange(.1, 1.01, .1), 1); Q = {}; CRED = dict(zip(cells, (.11, .11, .07, .09)))   # w1: finite-ensemble credit of the stack, %
for tag, last in (("b5", 2018), ("dev", 2020)):
    c, k = wc.cases(tag); q = c[k].reset_index(drop=True); t = pd.DatetimeIndex(q.time_utc); y = wc.bench(tag, tag + "_truth", k); st = q.station.map({n: i for i, n in enumerate(C.names)}).to_numpy(); An = feat(q.lat.to_numpy(), t)
    GS, BS = grams(anom(C.x, C.d, C.hr, C.y, C.ix, last), AS, C.y, C.ix, last); GP, BP = grams(anom(P, pd_, ph, py, pix, last), AP, py, pix, last); D_ = np.stack([dist(la[s], lo[s], pla, plo) for s in range(44)])
    w = np.where((D_ < 1500) & (D_ >= 60), np.exp(-(D_ / 500) ** 2 / 2), 0); own = solve(GS, BS)[0]; near = solve(np.einsum("sp,pqij->sqij", w, GP), np.einsum("sp,pqij->sqij", w, BP))[0]
    cm, ca, f0, f1 = (np.full(y.shape, np.nan) for _ in range(4))
    for n in range(len(q)):
        i = C.pool(st[n], t.dayofyear[n], t.hour[n], last, 30); g = np.isfinite(C.x[i]).sum(0) if len(i) else np.zeros(y.shape[1:])
        if not len(i): continue
        mv = np.tensordot(An[n] - AS[i], own[st[n]], (1, 0)); u = g >= 30; cm[n] = np.where(u, np.nanmean(C.x[i], 0), np.nan); ca[n] = np.where(u, np.nanmean(C.x[i] + mv, 0), np.nan)
        for o, z in ((f0, C.x[i]), (f1, C.x[i] + mv)): o[n] = np.where(u, wc.fair(z[None], y[n][None])[0], np.nan)
    z7 = np.load(wc.S + f"neutral_{tag}_s100.npz"); O = z7["O"][..., wc.J]; Rd, Rb = O[0] - O[2], O[0] - O[3]; M = np.einsum("nq,nqvl->nvl", An, near[st]); Mo = np.einsum("nq,nqvl->nvl", An, own[st]); Q[tag] = {}; bo = wc.Boot(q.station.to_numpy())
    for r in "abc":
        X = wc.bench(tag, f"lr4nf4k_msw3{r}_lqm70s50_sshigh_uv" if tag == "dev" else f"b5_lr4nf4k_msw3{r}", k); m = X.mean(1); F0 = wc.fair(X, y); B = wc.band(F0); R = {"base": B}
        for nm, d in {"index response out, v rule half": -Rb / 2, "near500 swapped (primary)": M - Rd, "near500 swapped, half": (M - Rd) / 2, "own swapped, half": (Mo - Rd) / 2}.items(): R[nm] = wc.band(wc.fair(X + d[:, None], y))
        for nm, d in (("shrink to climatology", m - cm), ("shrink to climatology + indices", m - ca)):
            d = np.where(np.isfinite(d), d, 0)
            for a in AS_: R[nm, a] = wc.band(wc.fair(X - (a * d)[:, None], y))
        Q[tag][r] = R; h = np.isfinite(f0) & np.isfinite(f1) & np.isfinite(F0); b = wc.band(np.where(h, F0, np.nan))
        for nm, f in (("station climatology", f0), ("station climatology + own index maps", f1)): fb = wc.band(np.where(h, f, np.nan)); print(f"{tag} {r} {nm:37s} vs stack (> 0 stack better, credit out)", "  ".join(f"{z} {bo.txt(fb[z], b[z], -CRED[z])}" for z in cells), flush=True)
        for nm in R:
            if isinstance(nm, str) and nm != "base": print(f"{tag} {r} {nm:37s}", "  ".join(f"{z} {bo.txt(R[nm][z], B[z])}" for z in cells), flush=True)
    st_dev = q.station.to_numpy()
bo = wc.Boot(st_dev); print("\nshrink, factor from b5 (mean of a, b, c) -> DEV a, b, c")
rel = lambda R, k_, z: 100 * (np.nanmean(R[k_][z]) / np.nanmean(R["base"][z]) - 1); pick = {}
for z in cells:
    for nm in ("shrink to climatology", "shrink to climatology + indices"):
        cv_ = [np.mean([rel(R, (nm, a), z) for R in Q["b5"].values()]) for a in AS_]; a = AS_[int(np.argmin(cv_))]; pick[nm, z] = a
        print(f"{z:7s} {nm:32s} a={a} b5 {min(cv_):+.2f} -> DEV", "  ".join(bo.txt(R[nm, a][z], R["base"][z]) for R in Q["dev"].values()))
    print(f"{z:7s} index-aware against plain shrink", "  ".join(bo.txt(R["shrink to climatology + indices", pick["shrink to climatology + indices", z]][z], R["shrink to climatology", pick["shrink to climatology", z]][z]) for R in Q["dev"].values()))
print(round(time.time() - t0), "s")
