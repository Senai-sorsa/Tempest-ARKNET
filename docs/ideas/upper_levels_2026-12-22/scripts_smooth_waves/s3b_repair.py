"""S3b wave generators, second round (s3_wind.log: AR and GW beat the level spread; GW fitted a wave of about 4 km only and its third number was never searched).
usage: s3b_repair.py <gs dir> <sw dir>
 GWs    saturated-type spectrum (m/m*) / (1 + (m/m*)^4), dominant wavelength free, size exp(a + b h): 3 numbers (the one honest repair of GW)
 GWf    first GW with the short end really searched: 3 numbers
 ARw    AR with a winter term: size * exp(c * win), win = cos(2 pi (doy - 15) / 365.25) * sin(lat): 4 numbers
 ARb    AR with a random size per sounding (idea 1, heartbeat): size * exp(t g - t^2), g standard normal, one per column: 4 numbers
 sheet  idea 8: size and wavelength from SABER T 2016-21 only, wind from T by wave theory (kinetic / potential 5/3): 0 rocket numbers
RULES (before the run) as in s3_wind.py: PASS (a) 2 km and 4 km difference CRPS below 'G7 6km' (CI < 0) for u and v, (b) level CI upper < +.5 %, (c) cov90
.87-.93 in all four bands for u and v. A repair or extra number is KEPT only if it also beats AR on the 2 km or 4 km CRPS (CI < 0) for u and v and
loses on neither. sheet: worth keeping if it passes (a) without any rocket in the fit. BREAKTHROUGH >= 5 % against G7 6km AND five6.
Fit 1969-78 half the stations, score 1979-88 other half, both ways."""
from math import pi, sqrt
from scipy.special import ndtr
from sw import *
from s3_lib import *
PAR = {(a.split("|")[0], int(a.split("|")[1]), a.split("|")[2]): v for a, v in np.load(os.path.join(SW, "par3.npz")).items()}
win = np.cos(2 * np.pi * (r["doy"] - 15) / 365.25) * np.sin(np.deg2rad(r["lat"])); gn, gw_ = np.polynomial.hermite_e.hermegauss(5); gw_ = gw_ / gw_.sum()
def W_gs(p):
    x = mm / (2 * np.pi / (np.exp(p[2]) * 1e3)); F = x / (1 + x ** 4) * dm; F = F / F.sum(); s = np.exp(p[0] + p[1] * h); return s[:, None] * s[None] * np.einsum("m,ijm->ij", F, cs)
def simplex(x0, d): return np.vstack([x0] + [np.asarray(x0) + np.eye(len(x0))[j] * d[j] for j in range(len(x0))])
def crmix(x, V):
    """CRPS of a zero-mean Gaussian mixture, variances V (nodes, n, k), weights gw_"""
    A = lambda x, s: x * (2 * ndtr(x / s) - 1) + 2 * s * np.exp(-.5 * (x / s) ** 2) / sqrt(2 * pi); x0 = np.nan_to_num(x)
    o = sum(w * A(x0, np.sqrt(v)) for w, v in zip(gw_, V)) - .5 * sum(a * b * A(0., np.sqrt(v + u)) for a, v in zip(gw_, V) for b, u in zip(gw_, V)); return np.where(np.isfinite(x), o, np.nan)
def fit(fun, x0, d, k, i, kind):
    s_, R = S5r[i][k], shape(*RS[i][:2]); X = {l: df(E[i][k], l)[:, :KM - l] for l in LAG}; b = {l: np.nanmean(np.abs(X[l])) for l in LAG}; V0 = {l: dvar(s_, R, R * 0, l)[:, :KM - l] for l in LAG}; w = win[k][:, None]
    def g(p):
        W = fun(p); o = 0
        for l in LAG:
            D = dvar(np.zeros((1, 21)), R, W, l, False)[:, :KM - l]
            if kind == "b": o += np.nanmean(crmix(X[l], [V0[l] + D * np.exp(2 * (p[3] * n_ - p[3] ** 2)) for n_ in gn])) / b[l]
            else: o += np.nanmean(crps(X[l], np.sqrt(np.maximum(V0[l] + D * (np.exp(2 * p[3] * w) if kind == "w" else 1), 1e-3)))) / b[l]
        return o
    return minimize(g, x0, method="Nelder-Mead", options=dict(maxiter=110, xatol=.01, fatol=1e-5, initial_simplex=simplex(x0, d))).x
NEW = {"GWs": (W_gs, [1.6, .8, 2.3], [.3, .3, .5], ""), "GWf": (W_gw, [1.8, .8, -.5], [.3, .3, -.8], ""), "ARw": (W_ar, None, [.2, .2, .4, .4], "w"), "ARb": (W_ar, None, [.2, .2, .4, -.3], "b")}
FUN = {"AR": W_ar, "GW": W_gw, "G7 6km": W_wh, **{k: v[0] for k, v in NEW.items()}}
if __name__ == "__main__":
    # idea 8: SABER second differences of T (minus the mean) at spacing 2, 4, 6 km
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80")); import common as cm
    rg = np.random.default_rng(3); acc = {j: [] for j in (1, 2, 3)}; TM = []
    for y in range(2016, 2022):
        d = cm.load("saber", y, y); a = np.flatnonzero((np.abs(d["lat"]) >= 15) & (np.abs(d["lat"]) < 70)); a = np.sort(rg.choice(a, min(len(a), 6000), False)); d = {k_: v[a] for k_, v in d.items()}; m_ = cm.predict(d)[1][:, 0]; x = d["y"] - m_; TM.append(m_)
        for j in acc: acc[j].append(x[:, 2 * j:] - 2 * x[:, j:-j] + x[:, :-2 * j])
    TM = np.concatenate(TM).mean(0); S2 = {j: (1.4826 * np.nanmedian(np.abs(np.concatenate(v) - np.nanmedian(np.concatenate(v), 0)), 0)) ** 2 for j, v in acc.items()}
    nT = np.interp(zk, [36, 60, 80], [1., 1., 2.]); gT = np.gradient(TM, zk * 1e3); N = np.sqrt(9.81 / TM * (gT + .0098))
    def loss(p):
        W = W_gs(p); o = 0
        for j in S2:
            c = np.arange(j, 21 - j); q = W[c, c] * 4 + W[c - j, c - j] + W[c + j, c + j] - 4 * W[c, c - j] - 4 * W[c, c + j] + 2 * W[c - j, c + j] + 4 * nT[c] ** 2 + nT[c - j] ** 2 + nT[c + j] ** 2; u_ = c < KM; o += (np.log(q / S2[j])[u_] ** 2).mean()
        return o
    pT = minimize(loss, [1.2, .5, 2.2], method="Nelder-Mead", options=dict(initial_simplex=simplex([1.2, .5, 2.2], [.4, .4, .5]))).x; W_T = W_gs(pT); fac = 9.81 / N / TM * np.sqrt(5 / 6); W_sheet = W_T * fac[:, None] * fac[None]
    print("SABER 2016-21 |lat| 15-70, second-difference sd (K) of T minus model, spacing 2 / 4 / 6 km at 40 50 60 70 km:", {j: [round(float(np.interp(z_, zk[j:21 - j], np.sqrt(v))), 1) for z_ in (40, 50, 60, 70)] for j, v in S2.items()})
    print(" fit: T wave size a b, wavelength km", np.round([pT[0], pT[1], np.exp(pT[2])], 2), "loss %.3f" % loss(pT), "| T wave sd at 40 50 60 70 km", " ".join("%.1f" % W_T[j, j] ** .5 for j in (2, 7, 12, 17)), "K | wind wave sd", " ".join("%.1f" % W_sheet[j, j] ** .5 for j in (2, 7, 12, 17)), "m/s")
    for i, c in ((1, "u"), (2, "v")):
        for hn, a in (("A", half), ("B", ~half)):
            k = np.flatnonzero(a & old & (al >= 15))
            for nm, (fun, x0, d, kind) in NEW.items():
                x0 = x0 or [*PAR["AR", i, hn], .2 if kind == "w" else .4]; PAR[nm, i, hn] = fit(fun, x0, d, k, i, kind); W = fun(PAR[nm, i, hn])
                print(c, hn, nm, np.round(PAR[nm, i, hn], 2).tolist(), "wave sd 40 50 60 70 km", " ".join("%.1f" % W[j, j] ** .5 for j in (2, 7, 12, 17)), "| corr 2 4 8 12 km at 50 km", " ".join("%.2f" % (W[7, 7 + l] / np.sqrt(W[7, 7] * W[7 + l, 7 + l])) for l in (1, 2, 4, 6)))
    np.savez(os.path.join(SW, "par3b.npz"), **{f"{a}|{b}|{c}": v for (a, b, c), v in PAR.items()}, W_sheet=W_sheet, W_T=W_T, pT=pT)
    def score(nm, i, l, g):
        """-> CRPS (n, k), covered (n, k)"""
        x = df(E[i][g], l)[:, :KM - l]; s = S5r[i][g]; o, cv = np.full(x.shape, np.nan), np.full(x.shape, np.nan); R = shape(*RS[i][:2]); Z0 = R * 0
        for hn, a in (("B", half[g]), ("A", ~half[g])):
            W = W_sheet if nm == "sheet" else Z0 if nm == "five6" else FUN[nm](PAR[nm, i, hn])
            if nm == "five6": v = dvar(s[a], R6, Z0, l)
            elif nm == "G7 6km": v = dvar(np.sqrt(s[a] ** 2 + np.diag(W)), R6, Z0, l)
            else: v = dvar(s[a], R, Z0, l) + dvar(np.zeros((1, 21)), R, W, l, False) * (np.exp(2 * PAR[nm, i, hn][3] * win[g][a])[:, None] if nm == "ARw" else 1.)
            v = v[:, :KM - l]
            if nm == "ARb":
                t = PAR[nm, i, hn][3]; V = np.array([dvar(s[a], R, W * np.exp(2 * (t * n_ - t * t)), l)[:, :KM - l] for n_ in gn]); o[a] = crmix(x[a], V); c_ = np.abs(sum(w * ndtr(np.nan_to_num(x[a]) / np.sqrt(q)) for w, q in zip(gw_, V)) - .5) < .45
            else: o[a] = crps(x[a], np.sqrt(v)); c_ = np.abs(np.nan_to_num(x[a])) < 1.645 * np.sqrt(v)
            cv[a] = np.where(np.isfinite(x[a]), c_, np.nan)
        return o, cv
    ALL = ["five6", "G7 6km", "AR", "GW", *NEW, "sheet"]; Q4 = [(40, 46), (48, 56), (58, 66), (68, 70)]
    for zn, g in (("|lat|>=15", ~old & (al >= 15)), ("|lat|<15 (not fitted)", ~old & (al < 15))):
        for i, c in ((1, "u"), (2, "v")):
            print(f"\n{c}, 1979-88, unseen stations, {zn}, n {g.sum()} | CRPS % against G7 6km (value, 2 km, 4 km, 8 km) | against AR (2 km, 4 km) | cov90 value 4 bands | cov90 2 km diff"); T = {nm: {l: score(nm, i, l, g) for l in LAG} for nm in ALL}; row = lambda nm, l: np.nanmean(T[nm][l][0], 1)
            for nm in ALL: print("  %-7s" % nm, " ".join("%6.2f [%5.2f,%5.2f]" % boot_ratio(row(nm, l), row("G7 6km", l), clu[g]) for l in LAG), "|", " ".join("%5.2f [%5.2f,%5.2f]" % boot_ratio(row(nm, l), row("AR", l), clu[g]) for l in (1, 2)), "|", " ".join("%.2f" % np.nanmean(T[nm][0][1][:, bi(*b)[:KM]]) for b in Q4), "|", " ".join("%.2f" % np.nanmean(T[nm][1][1][:, bi(*b)[:KM - 1]]) for b in Q4))
