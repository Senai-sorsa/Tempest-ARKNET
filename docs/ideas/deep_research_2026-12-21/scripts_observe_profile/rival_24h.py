"""Rival check (question 1): climate, the saved V3 draws, V3 + balloon update and Mode F on THE SAME 78 real balloons (2023 DEV, Mode F lead 24 h, GFS input).
Saved files only. The balloon update is fitted on 2019-21, the judged station's fold left out. Rows of 2024+ are masked right after loading.
Fair CRPS as a ratio to the station balloon climatology (clim), so every arm has the same baseline. 78 cases / 38 stations: wide intervals.
RULE set before the run: the update is a RIVAL to the forecast at 24 h if V3 + own balloon 24 h old is not worse than Mode F as served (V2net) in >= 6 of 12 cells (station-block CI reaches 0).
Not possible here: 12 h and 48 h leads (not in the saved bench)."""
import sys, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
src = open("docs/ideas/deep_research_2026-12-21/scripts_main/neighbour_balloon.py", encoding="utf8").read().split('print("cells"')[0]
src = src.replace("near = (D < 2500).any(0) & has & ~lock", "near = (D <= 0).any(0) & has & ~lock")      # own stations only
exec(src)
from tempest.profiles.to_heights import PROFILE
f = np.load(B + "final_combo/mf_mf2r_rec_ens2.npz"); w = f["lead"] == 24; full = pd.read_csv(B + "dev_cases.csv"); ii = f["idx"][w].astype(int); assert (full.year.to_numpy()[ii] == 2023).all()
pos = {c: n for n, c in enumerate(C.case)}; J = np.array([pos[c] for c in full.case.to_numpy()[ii]]); assert isj[J].all()
cols = np.concatenate([PROFILE.index(v) * NH + np.arange(NH) for v in "uvT"])
rep = np.load(B + "rk2/rep_sd_2016_2021_uvtrh.npz")["rep_sd"].reshape(-1); rb = np.load(B + "rk2/rep_bias_2016_2021_uvtrh.npz")["rep_bias"].reshape(-1)
g = np.random.default_rng(11).standard_normal((len(J), 100, len(cols))); fc, mu, sd = (f[k][w] for k in ("fc", "mu", "sd"))
S_ = lambda a, b: a[:, cols][:, None] + b[:, cols][:, None] * g
import rebuild_bench as RB
clim = np.concatenate([np.asarray(RB.load()[3][v])[ii] for v in "uvT"], -1).astype(float)
arms = {"clim": clim, "V3": X[J], "ModeF served": S_(fc + mu, sd), "ModeF + rep": S_(fc + mu + rb, np.sqrt(sd ** 2 + rep ** 2))}
has_ = np.ones(len(J), bool)
for L in (24, 12):
    P, _ = pick("own", L); ok = np.isfinite(P).any(1); new = np.full(X[J].shape, np.nan)
    for q in range(4):
        K, r, l = fit(P, ok & ~isj & (fold != q)); h = np.flatnonzero((fold[J] == q) & ok[J]); n = J[h]
        new[h] = m[n][:, None] + s[n][:, None] * ((np.nan_to_num(P[n]) @ K)[:, None] + r * E[n])
    arms[f"V3+own {L}h"] = new; has_ &= ok[J]; print("own balloon", L, "h: judged cases with it", int(ok[J].sum()), "of", len(J))
def score(x, y):          # fair CRPS on the finite members of each column (the climatology has a few missing launches)
    o = np.full(y.shape, np.nan)
    for a in range(y.shape[0]):
        for b in range(y.shape[1]):
            q = x[a, :, b]; q = np.sort(q[np.isfinite(q)]); M = len(q)
            if M >= 10 and np.isfinite(y[a, b]): o[a, b] = np.abs(q - y[a, b]).mean() - (q * (2 * np.arange(1, M + 1) - M - 1)).sum() / (M * (M - 1.))
    return o
yy = Y[J]; sc = {a: score(x, yy) for a, x in arms.items()}
good = np.logical_and.reduce([np.isfinite(v) for v in sc.values()]) & has_[:, None]; sc = {a: np.where(good, v, np.nan) for a, v in sc.items()}
print("cases used", int(good.any(1).sum()), "stations", len(np.unique(cs[J][good.any(1)]))); print("cells", " ".join(CL))
for base in ("clim", "V3", "ModeF served"):
    print(f"\nCRPS change % vs {base} [station-block 95 % CI]")
    for a in arms:
        if a == base: continue
        o = []; q = []; z = 0
        for c, i in CL.items():
            p = np.nanmean(sc[a][:, i], 1); r = np.nanmean(sc[base][:, i], 1); k = np.isfinite(p) & np.isfinite(r); b = boot(p[k], r[k], cs[J][k]); z += b[1] <= 0; o.append("%+.0f[%+.0f,%+.0f]" % b); q += [b[0]] if c in UP else []
        print(f"  {a:13s} mean9 {np.mean(q):+6.1f} | " + " ".join(o) + f" | cells not worse {z}")
