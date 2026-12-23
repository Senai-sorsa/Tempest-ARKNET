"""T1. Mirror symmetry of the error correlation. If the north-south reflection M (v -> -v) maps northern on southern statistics, then
C_south = M C_north M, and a copula pooled over both hemispheres averages the v-u, v-T, v-RH blocks to about zero.
KILL RULE (written before the run). Fit 2021, score 2022.
 a) Fault exists only if some layer-mean v-u, v-T or v-RH correlation is >= .10 with opposite sign in the two hemispheres, both years.
 b) The mirrored copula is worth a change if the log score of 24 layer means is better (CI > 0) AND drift CRPS along the
    diagonal headings (u+v, u-v) is >= 1 % better in at least 2 of 18 cells (CI < 0) with no cell > .3 % worse.
Arms: S served; D pooled refit on 2021 (dull, same data as the rest); M mirrored pooled; Z mirrored, half zone; N not mirrored, half zone."""
from common import *
LAY = [(10, 500), (501, 2000), (2001, 5000), (5001, 9000), (9001, 12000), (12001, 18000)]
W = np.stack([layer(v, *l) for v in VAR for l in LAY]); NAM = [f"{v}{l[0]//1000}-{round(l[1]/1000, 1)}" for v in VAR for l in LAY]
zone = lambda lat: np.digitize(np.abs(lat), [20, 45])
ZN = ["0-20", "20-45", "45-90"]


def fit(d, mir, s):
    C = {}
    for b in BN:
        zz = []
        for q in range(3):
            i = np.flatnonzero(zone(d["lat"]) == q)
            z = d["r"][:, LB == b][:, :, i] / d["sd"][:, LB == b][:, :, i]
            if mir: z = z * s[i]
            zz.append(z[d["ok"][:, LB == b][:, :, i]])
        C[b] = corr(np.concatenate(zz)), [corr(z) for z in zz]
    return C


def hemi(d):
    o = {}
    for b in BN:
        for n, i in (("N", d["lat"] > 20), ("S", d["lat"] < -20)):
            r = d["r"][:, LB == b][:, :, i]; sd = d["sd"][:, LB == b][:, :, i]; k = d["ok"][:, LB == b][:, :, i]
            o[b, n] = np.corrcoef(((r / sd)[k]) @ W.T.astype(np.float32), rowvar=False)
    return o


if __name__ == "__main__":
    d = resid(2021); s = mirror(d["lat"]); lat = d["lat"]
    print("points N/S", (lat > 0).sum(), (lat < 0).sum(), "rows ok", d["ok"].mean())
    h1 = hemi(d); M = fit(d, True, s); N = fit(d, False, s)
    np.savez("docs/ideas/forecast_research_2026-12-22/scripts_math_algebra/work_copulas.npz", M=np.stack([M[b][0] for b in BN]), N=np.stack([N[b][0] for b in BN]),
             MZ=np.stack([np.stack(M[b][1]) for b in BN]))
    d = None; d = resid(2022); h2 = hemi(d)
    print("\na) layer-mean correlations: N21 S21 N22 S22 | served")
    for b in BN:
        cs = W @ CS[b] @ W.T; q = np.sqrt(np.diag(cs)); cs = cs / q / q[:, None]; c = 0
        for i in range(6, 12):
            for j in [*range(0, 6), *range(12, 24)]:
                x = [h[b, n][i, j] for h in (h1, h2) for n in "NS"]
                if min(map(abs, x)) >= .10 and x[0] * x[1] < 0 and x[2] * x[3] < 0 and x[0] * x[2] > 0:
                    c += 1; print(BN[b], NAM[i], NAM[j], " ".join(f"{t:+.2f}" for t in x), f"| {cs[i, j]:+.2f}")
        print(BN[b], "pairs with the fault:", c, "of 108")
    print("\nb) 2022 scores; CRPS change in % against the served copula")
    HD = {"u+v": (1, 1), "u-v": (1, -1)}; DL = {"0-1": (10, 1000), "0-5": (10, 5000), "0-12": (10, 12000)}
    FW = {(h, l): (a * layer("u", *DL[l]) + c * layer("v", *DL[l])) / np.hypot(a, c) for h, (a, c) in HD.items() for l in DL}
    F = np.stack(list(FW.values())); zq = zone(lat); south = lat < 0
    for b in BN:
        L = np.flatnonzero(LB == b); nt = d["r"].shape[0]; ok = d["ok"][:, L]
        ls = {k: np.zeros((nt, len(L), 400)) for k in "SDMZN"}; cr = {k: np.zeros((nt, len(L), 400, len(F))) for k in "SDMZN"}
        for q in range(3):
            for h in (0, 1):
                i = np.flatnonzero((zq == q) & (south == h)); sg = s[i[0]].astype(float); m = lambda C: sg[:, None] * C * sg
                A = dict(S=CS[b], D=N[b][0], M=m(M[b][0]), Z=m(.5 * M[b][0] + .5 * M[b][1][q]), N=.5 * N[b][0] + .5 * N[b][1][q])
                R = np.nan_to_num(d["r"][:, L][:, :, i].astype(float)); S = np.nan_to_num(d["sd"][:, L][:, :, i].astype(float), nan=1.)
                y = (R / S) @ W.T; Ry = R @ F.T
                for k, C in A.items():
                    ch = np.linalg.inv(np.linalg.cholesky(W @ C @ W.T)); t = y @ ch.T
                    ls[k][:, :, i] = -.5 * (t ** 2).sum(-1) + np.log(np.diag(ch)).sum()
                    for f in range(len(F)):
                        nz = F[f] != 0; ws = S[..., nz] * F[f][nz]
                        cr[k][:, :, i, f] = crps(Ry[..., f], np.sqrt(((ws @ C[np.ix_(nz, nz)]) * ws).sum(-1)))
        one = ok.astype(float)
        for k in "DMZN":
            print(BN[b], k, "log score gain, nats/profile: vs served %+.3f [%.3f, %.3f]" % boot(np.where(ok, ls[k] - ls["S"], 0), one),
                  "| vs pooled refit %+.3f [%.3f, %.3f]" % boot(np.where(ok, ls[k] - ls["D"], 0), one))
        for rg, pp in (("all", lat < 99), ("NH>20", lat > 20), ("SH<-20", lat < -20)):
            o2 = ok & pp
            for f, n in enumerate(FW):
                print(BN[b], f"{rg:7s}{n[0]:4s}{n[1]:5s}", " ".join("%s %+.2f [%+.2f,%+.2f]" % (k, *(100 * (np.array(boot(np.where(o2, cr[k][..., f], 0), np.where(o2, cr['S'][..., f], 0))) - 1))) for k in "DMZN"))
