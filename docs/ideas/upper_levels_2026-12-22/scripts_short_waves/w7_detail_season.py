"""WITHDRAWN: "sd" below is the F1a mean wind, not a spread; use w10_detail_fair.py.
Detail layer between the 2 km levels, 36-68 km, wind: does it help on rocket stations it was not fitted on? Usage: w6_detail.py <mid.npz> <rocket.npz> <rocket_served2.npz>
Members = served mean + sd * e, e with the 6 km Gaussian correlation (24 members, 2 km levels), straight line between levels = "line". "detail" = line + r at the odd heights,
r ~ s(z, |lat|) * lognormal patch factor; levels themselves unchanged. s and the patch factor from the rockets of the OTHER stations (5 station folds), clipped at 4 robust sd
(reports with a wrong direction make tails that are not wind). u and v independent.
SECOND FORM (the one repair, same rule): s also by season (winter Nov-Mar / summer May-Sep of the own half of the globe / Apr+Oct), patch factor from the 99 / 50 % ratio of |r| / s. Also prints the size of the whole 1 km step.
RULE (set before any number of this script): on left-out stations, 40-64 km, u and v both:
 R1 CRPS of the 1 km step at least 5 % lower than "line", 95 % CI (station-month blocks) below 0; R2 CRPS of the wind at the odd heights not worse by more than 0.5 %;
 R3 observed mid-layer |r| 50 / 90 / 99 % points over drawn ones within .8-1.25; R4 levels bit for bit (by construction). Report the 90 % range of the 1 km step next to the value of 24 perfect members (.831)."""
import sys, numpy as np
M, R, V = (dict(np.load(p, allow_pickle=True)) for p in sys.argv[1:4]); rng = np.random.default_rng(0)
mid, zc, lat, ws = M["mid"][:2], M["z"], M["lat"], M["wsen"].astype(str); st = R["station"].astype(str)
# the two readers keep slightly different flights: walk both lists (same order), accept a pair when station and layer values agree
g_ = R["Z"].astype(int); w_ = [int(np.where(g_ == h)[0][0]) for h in zc]; mr = R["U"][:, w_] - (R["U"][:, np.array(w_) - 1] + R["U"][:, np.array(w_) + 1]) / 2; pr = np.full(len(st), -1); j = 0; sm = np.char.zfill(M["sta"].astype(str), 5); sr = np.char.zfill(st, 5)
for i in range(len(st)):
    for q in range(j, min(j + 12, len(sm))):
        e = np.abs(mr[i] - mid[0, q]); e = e[np.isfinite(e)]
        if sm[q] == sr[i] and (np.median(e) < .05 if e.size else np.isfinite(mid[0, q]).sum() == 0): pr[i] = q; j = q + 1; break
print("flights", len(st), "paired", (pr >= 0).sum()); mid = np.where(pr[None, :, None] >= 0, mid[:, np.maximum(pr, 0)], np.nan); lat = R["lat"].astype(float); ws = R["wsen"].astype(str)
okS = ~np.isin(ws, ["051"]); BL = [0, 25, 50, 91]; S_ = sorted(set(st)); fold = {s: i % 5 for i, s in enumerate(sorted(S_, key=lambda s: (np.abs(np.nanmedian(lat[st == s])), s)))}; fo = np.array([fold[s] for s in st])
rob = lambda x: np.median(np.abs(x)) / .6745
mon = R["t"].astype("M8[M]").astype(int) % 12; ms = (mon + np.where(lat < 0, 6, 0)) % 12; SE = np.where(np.isin(ms, [10, 11, 0, 1, 2]), 0, np.where(np.isin(ms, [4, 5, 6, 7, 8]), 1, 2)); q_tab = np.linspace(0, 1.2, 25); z0 = np.random.default_rng(1).standard_normal((2, 400000)); q_rat = [np.quantile(x, .99) / np.quantile(x, .5) for x in (np.abs(z0[0]) * np.exp(g * z0[1]) for g in q_tab)]
def table(use):
    s = np.full((len(zc), 9), np.nan); rat = []
    for b in range(3):
        for e in range(3):
            m = use & okS & (np.abs(lat) >= BL[b]) & (np.abs(lat) < BL[b + 1]) & (SE == e); k = 3 * b + e
            for i, h in enumerate(zc):
                x = mid[:, m][..., max(i - 2, 0):i + 3].ravel(); x = np.abs(x[np.isfinite(x)])
                if x.size > 300:
                    s[i, k] = np.quantile(x, .5) / .6745
                    if 36 < h < 66: rat.append(np.quantile(x, .99) / np.quantile(x, .5))
            g = np.isfinite(s[:, k]); s[:, k] = np.interp(zc, zc[g], s[g, k])
    return s, float(np.interp(np.mean(rat), q_rat, q_tab))
G = np.asarray(R["Z"], float); lev = np.arange(36, 77, 2.); odd = np.arange(37, 68, 2)
Yv, stv = V["Y"], V["st"].astype(str); mo = V["month"].astype(int)
i2 = [int(np.where(G == h)[0][0]) for h in lev]; t_ = R["t"]; dy = t_.astype("M8[D]"); yy = t_.astype("M8[Y]").astype(int) + 1970; do = (dy - t_.astype("M8[Y]").astype("M8[D]")).astype(int); hr = (t_ - dy.astype("M8[m]")).astype(int)
A = {}
for i in range(len(st)): A.setdefault((st[i], yy[i], do[i], hr[i]), []).append(i)   # station and launch time; several cards at one minute are left out
idx = np.array([(lambda c: c[0] if len(c) == 1 else -1)(A.get((stv[j], int(V["year"][j]), int(round(V["doy"][j])), int(round(V["hour"][j] * 60))), [])) for j in range(len(stv))])
sys.path.insert(0, "../../../.."); from tempest.output import upper_f1a as uf
zo = uf.geometric(uf.Z)[uf.OUT_K] / 1000.; lev_m = lambda a: np.apply_along_axis(lambda y: np.interp(lev, zo, y), -1, a)   # served levels are pressure heights: put on 36..76 km
chk = R["U"][np.maximum(idx, 0)][:, i2] - lev_m(Yv[:, 0]); print("served heights km", zo[[0, 10, 20]].round(2), "| wind check, median |difference|", np.nanmedian(np.abs(chk[idx >= 0])).round(3))
print("served rows", len(stv), "matched", (idx >= 0).sum()); J = np.where((idx >= 0) & okS[np.maximum(idx, 0)])[0]; J = J[rng.permutation(len(J))[:6000]]; K = idx[J]
C = np.exp(-.5 * ((lev[:, None] - lev) / 6.) ** 2) + 1e-6 * np.eye(21); Lc = np.linalg.cholesky(C); n = 24
mu, sd = (lev_m(np.stack([V["u"][q][J], V["v"][q][J]], 1)) for q in (0, 1))  # (N,2,21)
E = np.einsum("ij,nkmj->nkmi", Lc, rng.standard_normal((len(J), 2, n, 21))); X = mu[:, :, None] + sd[:, :, None] * E
line = (X[..., :-1] + X[..., 1:]) / 2; T = {}; r = np.zeros_like(line); la = np.abs(lat[K]); be = 3 * np.digitize(la, BL[1:3]) + SE[K]
for f in range(5):
    s, sg = table(fo != f); m = fo[K] == f; si = s[[int(np.where(zc == h)[0][0]) for h in lev[:-1] + 1]][:, be[m]].T  # (n_f, 20)
    r[m] = si[:, None, None] * np.exp(sg * rng.standard_normal((m.sum(), 2, n, 20))) * rng.standard_normal((m.sum(), 2, n, 20)); print("fold", f, "patch", round(float(sg), 2), "s at 41/51/61 km by belt", s[[int(np.where(zc == h)[0][0]) for h in (41, 51, 61)]].round(2).tolist())
yo = np.stack([R["U"][K][:, [int(np.where(G == h)[0][0]) for h in lev[:-1] + 1]], R["V"][K][:, [int(np.where(G == h)[0][0]) for h in lev[:-1] + 1]]], 1); yl = np.stack([R["U"][K][:, i2], R["V"][K][:, i2]], 1)
def crps(x, y): x = np.sort(x, 2); w = 2 * np.arange(1, n + 1) - n - 1; return np.abs(x - y[:, :, None]).mean(2) - (x * w[None, None, :, None]).sum(2) / (n * (n - 1))
blk = np.unique(np.array([f"{a}{b}" for a, b in zip(stv[J], mo[J])]), return_inverse=True)[1]
def boot(a, b, sel):
    q = np.isfinite(a) & np.isfinite(b) & sel; A_, B_ = (np.bincount(blk, np.where(q, v, 0).sum(1), blk.max() + 1) for v in (a, b)); w = rng.multinomial(len(A_), np.full(len(A_), 1 / len(A_)), 1000); t = (w @ A_) / (w @ B_) - 1
    return f"{100*(A_.sum()/B_.sum()-1):6.2f} % [{100*np.quantile(t,.025):6.2f}, {100*np.quantile(t,.975):6.2f}]"
h = lev[:-1] + 1; ro = yo - (yl[..., :-1] + yl[..., 1:]) / 2
for a, b in ((36, 40), (40, 64), (40, 50), (50, 64), (64, 68)):
    z_ = ((h > a) & (h < b))[None]
    for c, nm in enumerate("uv"):
        up = [crps(o - X[..., :-1], yo - yl[..., :-1])[:, c] for o in (line, line + r)]; dn = [crps(X[..., 1:] - o, yl[..., 1:] - yo)[:, c] for o in (line, line + r)]
        lv = [crps(o, yo)[:, c] for o in (line, line + r)]; st1 = yo - yl[..., :-1]
        cov = [np.nanmean(np.where(np.isfinite(st1), (st1 >= np.quantile(o - X[..., :-1], .05, 2)) & (st1 <= np.quantile(o - X[..., :-1], .95, 2)), np.nan)[:, c][:, z_[0]]) for o in (line, line + r)]
        x, y = np.abs(ro[:, c][:, z_[0]]).ravel(), np.abs(r[:, c][..., z_[0]]).ravel(); x = x[np.isfinite(x)]
        print(f"{a}-{b} km {nm}: 1 km step CRPS {boot(np.stack([up[1], dn[1]]).mean(0), np.stack([up[0], dn[0]]).mean(0), z_)} | odd-height CRPS {boot(lv[1], lv[0], z_)} | 90 % range of the step {cov[0]:.2f} -> {cov[1]:.2f} | seen/drawn |r| 50/90/99 % " + " ".join(f"{np.quantile(x,q)/np.quantile(y,q):.2f}" for q in (.5, .9, .99)))
ys = np.hypot(*(np.moveaxis(yo - yl[..., :-1], 1, 0)))
for a, b in ((36, 40), (40, 50), (50, 64)):
    z_ = (h > a) & (h < b); y = ys[:, z_]; y = y[np.isfinite(y)]
    for nm, o in (("line", line), ("detail", line + r)):
        x = np.hypot(*np.moveaxis(o - X[..., :-1], 1, 0))[..., z_].ravel(); print(f"{a}-{b} km {nm}: size of the 1 km wind vector step, drawn / seen at 50/90/99/99.9 %: " + " ".join(f"{np.quantile(x,q)/np.quantile(y,q):.2f}" for q in (.5, .9, .99, .999)), "| seen", np.quantile(y, [.5, .9, .99, .999]).round(1))
