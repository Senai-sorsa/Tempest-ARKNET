"""Item 3. Climatology shrink and local-sd gain on top of the recipe of record, against the older station-bank shrink (RV1 V3).
Fit on b5 2019-21 (3-seed mean swap, before lapse map and SimSchaake) with the scored stations left out (4 station folds), read on DEV 2022-23 of the
full stack. Parameters per variable x band: shrink a_grid toward the 1-degree <=2020 climatology mean, a_bank toward the station's own 1991-2020
balloon mean (same month, launch hour), g = exponent of (local sd / reference sd) on the departures, normalised to keep the mean log spread.
Sampling-noise correction: the ensemble mean comes from 300 draws, so var/300 is taken off both moments of the shrink fit; the score credit that a
shrink earns only by damping that noise is printed. Usage: s3_shrink_gain.py a|b|c"""
import sys; sys.path.insert(0, "docs/ideas/deep_research_2026-12-21/scripts_open_checks")
from oc import *
import rebuild_exp as RE
from tempest.geo import clim_global as cg
r_ = sys.argv[1]; tab = cg.load("models/global/clim_1deg_le2020.npz"); nm = [str(x) for x in tab["names"]]
def get(tag, name):
    c, k = cases(tag); allc = pd.read_csv(K + tag + "_cases.csv").case.astype(str).tolist(); mu, sd = cg.predict(tab, c.lat.to_numpy(), c.lon.to_numpy(), pd.to_datetime(c.time_utc).to_numpy())
    X, Y = load(name, k, allc), truth(tag, k); z = np.load(K + tag + "_clim.npz"); assert list(z["case"]) == allc
    I = {v: [nm.index(f"{v}_{int(h)}") for h in H] for v in V}
    return c, X, Y, {v: mu[:, I[v]] for v in V}, {v: sd[:, I[v]] for v in V}, {v: np.nanmean(z[v][k].astype(float), 1) for v in V}
B, Dv = get("b5", f"b5_lr4nf4k_msw3{r_}"), get("dev", f"lr4nf4k_msw3{r_}_lqm70s50_sshigh_uv")
us = np.unique(np.r_[B[0].station, Dv[0].station]); fo = dict(zip(us, np.random.default_rng(0).permutation(len(us)) % 4)); fb, fd = B[0].station.map(fo).to_numpy(), Dv[0].station.map(fo).to_numpy()
W = lambda x: x                                                                        # bands are hard steps in height, as RV1 V3
def fit(v, m, tr, use):
    y, em, s = B[2][v][tr][:, m], B[1][v][tr].mean(1)[:, m].astype(float), B[1][v][tr].std(1, ddof=1)[:, m]; sd = B[4][v][tr][:, m]; q = s**2 / 300 / sd**2
    r = (y - em) / sd; E = [(em - t[v][tr][:, m]) / sd for t in (B[3], B[5])]; ix = [i for i, u in enumerate(("grid", "bank")) if u in use]; a = np.zeros(2)
    if ix:
        ok = np.isfinite(r) & np.isfinite(E[1]) & np.isfinite(E[0]); A = np.array([[(E[i][ok] * E[j][ok] - q[ok]).sum() for j in ix] for i in ix]); a[ix] = np.linalg.solve(A, [(-r[ok] * E[i][ok] - q[ok]).sum() for i in ix])
    g = 0.
    if "sd" in use:
        L = np.log(sd / sd_ref[v][m]); ok = np.isfinite(r); t = np.log(np.abs((r * sd)[ok]) + 1e-3) - np.log(s[ok]); g = np.linalg.lstsq(np.c_[np.ones(ok.sum()), L[ok]], t, rcond=None)[0][1]
    return a, g
sd_ref = {v: np.exp(np.log(B[4][v]).mean(0)) for v in V}
def apply(use, vs=V):
    out, par = {}, {}
    for v in V:
        x = Dv[1][v]; em = x.mean(1).astype(float); sh, f = np.zeros_like(em), np.ones_like(em)
        if v in vs:
            for b, m in BAND.items():
                for q in range(4):
                    a, g = fit(v, m, fb != q, use); te = np.flatnonzero(fd == q); par.setdefault((v, b), []).append((*a, g)); J = np.ix_(te, m)
                    sh[J] = a[0] * (Dv[3][v][J] - em[J]) + a[1] * np.where(np.isfinite(Dv[5][v][J]), Dv[5][v][J] - em[J], 0)
                    L = g * np.log(Dv[4][v][J] / sd_ref[v][m]); f[J] = np.exp(L - np.mean(g * np.log(B[4][v][:, m] / sd_ref[v][m])))
        out[v] = ((em + sh)[:, None] + (x - em[:, None]) * f[:, None]).astype(np.float32)
    return out, par
c, X, Y = Dv[:3]; st = c.station.to_numpy(); bt = Boot(st)
def score(x):
    o = {}
    for s in range(0, len(c), 128):
        for k, q in RE.scores(x, Y, np.arange(s, min(len(c), s + 128))).items(): o.setdefault(k, []).append(q)
    o = {k: np.concatenate(q) for k, q in o.items()}; o.update(RE.tails(x, Y, np.arange(len(c)), st)); return o
ARMS = {"bank uv (RV1 V3)": ({"bank"}, "uv"), "bank uvT": ({"bank"}, V), "grid uvT": ({"grid"}, V), "sd uvT": ({"sd"}, V), "grid+sd": ({"grid", "sd"}, V), "bank+sd": ({"bank", "sd"}, V), "bank+grid+sd": ({"grid", "bank", "sd"}, V)}
b0 = score(X); res = {}
for k, (use, vs) in ARMS.items():
    x, p = apply(use, vs); res[k] = score(x); print(f"{k}: mean over folds (a_grid, a_bank, g) " + "; ".join(f"{v} {b} {np.mean(q,0).round(2).tolist()}" for (v, b), q in p.items()), flush=True)
    if k == "bank+grid+sd": print("  noise credit of the shrink, % CRPS:", {f"{v} {b}": round(float(50 * (1 - (1 - np.mean(q, 0)[:2].sum())**2) * (X[v].var(1)[:, BAND[b]].mean() / 300) / np.nanmean((X[v].mean(1) - Y[v])[:, BAND[b]]**2)), 3) for (v, b), q in p.items()})
print(r_, "n", len(c), " " * 8, *(f"{k:>22s}" for k in ARMS))
for q in b0: print(f"{q:18s}", *(f"{bt.fmt(res[k][q], b0[q]):>22s}" for k in ARMS), flush=True)
print("increment over 'bank uvT': bank+sd, bank+grid+sd; increment of sd over grid")
for q in b0:
    if q.startswith("crps"): print(f"{q:18s}", bt.fmt(res["bank+sd"][q], res["bank uvT"][q]), bt.fmt(res["bank+grid+sd"][q], res["bank uvT"][q]), bt.fmt(res["grid+sd"][q], res["grid uvT"][q]))
