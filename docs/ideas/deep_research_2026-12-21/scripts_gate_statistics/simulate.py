"""Operating characteristics of the V3 gate and of a seed-aware rule, from ledger summaries. Run from the repo root (about 1 min).
Model: observed change of seed s in cell c = theta_c + e_sc, e ~ N(0, S_c R S_c); S from replicated same-seed pairs; the gate's CI = d +- 1.96*bse_c."""
import json, collections, sys
import numpy as np
from varcomp import L, CELLS, GATED, TARGETS, arr, families, seed_rows, train
rng = np.random.default_rng(0)
N = 40000
C = len(CELLS); G = np.array(GATED); T = np.array(TARGETS); CR = np.array([i for i in GATED if CELLS[i].startswith("crps")])
late = {k: v for k, v in train.items() if k[1].startswith("gxs_lr4nf")}; early = {k: v for k, v in train.items() if k not in late}

def replicate(fams):
    res, bse, df = [], [], 0
    for v in fams.values():
        x = np.array([arr(r)[0] for r in v.values()]); n = len(x)
        res.append((x - x.mean(0)) * np.sqrt(n / (n - 1))); df += n - 1   # each row has variance S^2
        bse += [arr(r)[1] for r in v.values()]
    res = np.concatenate(res); b = np.sqrt(np.mean(np.array(bse) ** 2, 0))
    s = np.sqrt(np.mean(res ** 2, 0)); r = np.median(s / b)
    s = np.sqrt((df * s ** 2 + 8 * (r * b) ** 2) / (df + 8))              # shrink to ratio*bse with 8 prior df
    return s, b, res / s, df
S_e, B_e, r_e, df_e = replicate(early); S_l, B_l, r_l, df_l = replicate(late)
dsw = np.array([arr(r)[0] for r in seed_rows]); S_w = np.sqrt(np.mean(dsw ** 2, 0)); B_w = np.sqrt(np.mean(np.array([arr(r)[1] for r in seed_rows]) ** 2, 0))
Z = np.concatenate([r_e, r_l, dsw / S_w]); R = np.corrcoef(Z.T); R = 0.6 * R + 0.4 * np.eye(C); Lc = np.linalg.cholesky(R)
off = np.abs(np.corrcoef(Z.T)[np.ix_(G, G)][np.triu_indices(len(G), 1)]).mean()
REG = {"early (gx22le/stkC base)": (S_e, B_e), "late (lr4nf bases)": (S_l, B_l), "unpaired seed swap": (S_w, B_w)}

def draw(theta, S, n):
    return theta + (rng.standard_normal((N, n, C)) @ Lc.T) * S

def gate(d, b):
    worse = ((d - 1.96 * b > 0) & (d > .5))[..., G].any(-1); better = (d + 1.96 * b < 0)[..., T].any(-1)
    return np.where(worse, -1, np.where(better, 1, 0))                    # -1 FAIL, 1 PASS, 0 TIE

def current(d, b):
    """rulebook 6: gate on the seed mean, plus no seed with a cell > 0.5 worse and CI > 0. Mean CI width: b * sqrt((1+1/n)/2) (assumed)."""
    n = d.shape[1]; g = gate(d.mean(1), b * np.sqrt((1 + 1 / n) / 2))
    bad = (gate(d, b) == -1).any(1)
    return np.where(bad, -1, g)

def seq26(d, b):
    """rule 2.6: seed 1 screens, only a PASS goes on to seed 2 -> verdict 1 only if both pass."""
    a = gate(d[:, 0], b); return np.where(a != 1, a, gate(d[:, 1], b))

ZF = ZP = 2.6                                                              # about max-T 5 % over 24 / 15 correlated cells, one-sided
def aware(d, b, S, final=3):
    """seed-aware rule: sd of the seed mean = sqrt(S^2/n + h^2), h = half the bootstrap se (station part that more seeds cannot remove).
    FAIL: gated cell mean > 0.5 and z > ZF. PASS: no such cell, no gated cell with mean > 0.5 and z > 1.64, and (any target z < -ZP or mean crps z < -1.96). Else next seed."""
    out = np.zeros(len(d), int); used = np.full(len(d), final)
    open_ = np.ones(len(d), bool)
    for n in range(1, final + 1):
        m = d[:, :n].mean(1); sd = np.sqrt(S ** 2 / n + (b / 2) ** 2); z = m / sd
        w = sd[CR][:, None] * sd[CR]; mc = m[:, CR].mean(1) / np.sqrt((R[np.ix_(CR, CR)] * w).mean())
        f = ((m > .5) & (z > ZF))[:, G].any(1); hold = ((m > .5) & (z > 1.64))[:, G].any(1)
        p = ~f & ~hold & ((z[:, T] < -ZP).any(1) | (mc < -1.96))
        for flag, v in ((f, -1), (p, 1)):
            k = open_ & flag; out[k] = v; used[k] = n; open_ &= ~flag
    return out, used

def scen(kind, e):
    t = np.zeros(C)
    if kind == "one crps cell better": t[CELLS.index("crps u 12-18 km")] = -e
    if kind == "all 12 crps better": t[CR] = -e
    if kind == "one tail cell worse": t[CELLS.index("tw T>q90 5-12 km")] = e
    if kind == "crps better, one tail worse": t[CR] = -e; t[CELLS.index("tw T>q90 5-12 km")] = e
    return t

if __name__ == "__main__":
    print(f"df early {df_e}, late {df_l}; mean |cell correlation| raw {off:.2f}; median S early {np.median(S_e[G]):.2f} late {np.median(S_l[G]):.2f} swap {np.median(S_w[G]):.2f}; bse {np.median(B_e[G]):.2f}/{np.median(B_l[G]):.2f}/{np.median(B_w[G]):.2f}")
    pr = lambda v: f"{100*(v==-1).mean():5.1f}/{100*(v==1).mean():5.1f}"
    for name, (S, b) in REG.items():
        print("\n##", name, "   FAIL%/PASS%"); print(f"{'scenario':36s} {'1 seed':>12s} {'2 seeds':>12s} {'3 seeds':>12s} {'screen+conf':>12s} {'aware(max3)':>12s} seeds")
        for kind, es in (("no effect", [0]), ("one crps cell better", [.3, .5, 1]), ("all 12 crps better", [.3, .5, 1]), ("one tail cell worse", [.5, 1, 1.5]), ("crps better, one tail worse", [.3, .5, 1])):
            for e in es:
                d = draw(scen(kind, e), S, 3); a, u = aware(d, b, S)
                print(f"{kind+' '+str(e):36s} {pr(gate(d[:,0], b)):>12s} {pr(current(d[:,:2], b)):>12s} {pr(current(d, b)):>12s} {pr(seq26(d, b)):>12s} {pr(a):>12s} {u.mean():.2f}")
    # self-check: the simulated null of unpaired swaps against the real ones
    act = [gate(arr(r)[0][None], arr(r)[1])[0] for r in seed_rows]
    print("\nreal seed swaps, wide targets: FAIL", act.count(-1), "PASS", act.count(1), "TIE", act.count(0))
    assert (gate(np.zeros((1, C)), B_e) == 0).all() and gate(np.full((1, C), 5.), B_e)[0] == -1 and gate(np.full((1, C), -5.), B_e)[0] == 1
