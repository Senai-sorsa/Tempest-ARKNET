"""S3. s2 found that the served mean keeps detail of under 2 km wavelength at days 5-10 that is noise (truth on served slope .2-.5; worse than climatology), while CRPS per height hardly notices.
Does damping it per vertical scale help what a user reads off as shear and lapse rate?
Score: Gaussian CRPS of the difference over 500 m, 1 km and 2 km, mean from the arm, variance exactly from net sd + served copula (no sampling), 2022 ERA5; fits on 2021.
Arms: 0 served. V = served + one spread factor per height x lead (dull). G = V + shift and scale of the served departure per height x lead (dull).
S = served departure damped by one slope per vertical wavelength x lead, + the same spread factor. F = as S with separate weights for raw forecast and net shift. H = shear itself regressed per height x lead (not usable for members, shows the ceiling).
Kill rule (before the run): alive only if S or F vs G <= -2 % with interval below 0 for 500 m or 1 km differences of at least two of u, v, T in both d4-6 and d7-10; 5 % counts as large."""
from sc import *
CC = np.load("models/global/modeF_v2_full/tables.npz")["C"]
for var in ("T", "u", "v"):
    A, B, ok, la = prep(var); e = VAR[var].start + E; out = {}
    for l in range(10):
        C = CC[1 if l < 3 else 2 if l < 6 else 3][np.ix_(e, e)]; a, b = A["s"][:, l], B["s"][:, l]; m = {"0": (a, b), "V": (a, b)}
        G = [np.empty_like(a), np.empty_like(b)]
        for h in range(36):
            w = np.polyfit(a[..., h].ravel(), A["o"][..., h].ravel(), 1); G[0][..., h], G[1][..., h] = np.polyval(w, a[..., h]), np.polyval(w, b[..., h])
        m["G"] = G; ho = C_(A["o"]); ca, cb, ma, mb = C_(a), C_(b), C_(A["mu"][:, l]), C_(B["mu"][:, l]); S = [np.empty_like(a), np.empty_like(b)]; F = [np.empty_like(a), np.empty_like(b)]
        for k in range(36):
            y = ho[..., k].ravel(); w = np.polyfit(ca[..., k].ravel(), y, 1); S[0][..., k], S[1][..., k] = np.polyval(w, ca[..., k]), np.polyval(w, cb[..., k])
            x = np.c_[np.ones(y.size), ca[..., k].ravel(), ma[..., k].ravel()]; w = np.linalg.lstsq(x, y, rcond=None)[0]
            F[0][..., k], F[1][..., k] = w[0] + w[1] * ca[..., k] + w[2] * ma[..., k], w[0] + w[1] * cb[..., k] + w[2] * mb[..., k]
        m["S"], m["F"] = [I_(x) for x in S], [I_(x) for x in F]
        for n in (1, 2, 4):
            df = lambda x: x[..., n:] - x[..., :-n]; c = np.diagonal(C, n)
            sg = [np.sqrt(np.maximum(s[..., n:] ** 2 + s[..., :-n] ** 2 - 2 * c * s[..., n:] * s[..., :-n], 1e-8)) for s in (A["sd"][:, l], B["sd"][:, l])]
            da, db, oa, ob = df(a), df(b), df(A["o"]), df(B["o"]); R = [np.empty_like(da), np.empty_like(db)]
            for h in range(36 - n):
                w = np.polyfit(da[..., h].ravel(), oa[..., h].ravel(), 1); R[0][..., h], R[1][..., h] = np.polyval(w, da[..., h]) - oa[..., h], np.polyval(w, db[..., h]) - ob[..., h]
            for k in "0VGSFH":
                ra, rb = R if k == "H" else (df(m[k][0]) - oa, df(m[k][1]) - ob)
                q = 1 if k == "0" else np.sqrt(((ra / sg[0]) ** 2).mean((0, 1)))
                out.setdefault((n, k), []).append(crps(rb, sg[1] * q).astype(np.float32))
    for n in (1, 2, 4):
        c = {k: np.stack(out[n, k], 1) for k in "0VGSFH"}; mid = (HE[n:] + HE[:-n]) / 2
        for ln, ls in LEADS.items():
            for zn, z in (("all", la < 91), ("trop", la < 23.5), ("mid", (la >= 23.5) & (la <= 60)), ("polar", la > 60)):
                f = lambda k, d, j=slice(None): g(boot(c[k][:, ls][:, :, z][..., j], c[d][:, ls][:, :, z][..., j]))
                print(f"{var} {n*.5:g} km {ln:5s} {zn:5s} CRPS {c['0'][:, ls][:, :, z].mean():.3f} | V/0 {f('V','0')} | G/V {f('G','V')} | S/G {f('S','G')} | F/G {f('F','G')} | H/G {f('H','G')}" + (" | F/G by band " + " ".join(f('F', 'G', (mid > lo * 1e3) & (mid <= hi * 1e3)) for lo, hi in ((0, 5), (5, 12), (12, 18))) if zn == "all" else ""))
