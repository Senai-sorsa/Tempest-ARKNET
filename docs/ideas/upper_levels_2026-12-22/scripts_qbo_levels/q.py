"""Shared: rows, QBO levels, arms, saved nets. Needs env S34 (folder of s34_rows.npz) and QB (work folder)."""
import os, sys, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts_strat_18_34"))
from lib import *
from nets import fit
import torch
torch.set_num_threads(2)
QB = os.environ["QB"]; y, g, LA = M["yr"], M["grp"], abs(M["lat"])
tr = np.flatnonzero((g == 0) & (y <= 2014))
te = np.flatnonzero((g <= 1) & (y >= 2015) & (y <= 2021)); _t = LA[te] <= 20
te = np.sort(np.r_[te[_t], np.random.default_rng(0).choice(te[~_t], 60000, replace=False)])   # same rows as w11
dev = np.flatnonzero(g == 3)                                                                   # 2022-23, look only
_q = np.load("data/kit/v3/indices/qbo_f107_to2023.npz"); YM0 = int(_q["ym"][0]); mon = M["time"].astype("datetime64[M]").astype(int); i0 = mon + 23640 - YM0
LV = (10, 15, 20, 40, 70, 30, 50); T7 = np.column_stack([_q[f"u{l}"] for l in LV]).astype("f4")   # (444 months, 7); the last two columns are the shipped pair
N14 = 2014 * 12 + 12 - YM0; assert YM0 == 1987 * 12                                             # months up to 2014-12
QM, QS = T7[:N14].mean(0), T7[:N14].std(0); _u, _s, PV = np.linalg.svd((T7[:N14] - QM) / QS, full_matrices=False); PV = PV[:2]; EV = (_s ** 2 / (_s ** 2).sum())
PS = (((T7[:N14] - QM) / QS) @ PV.T).std(0)
fade = lambda i: np.exp(-(M["lat"][i] / 18) ** 2)[:, None].astype("f4")
def phase(L): return ((((L - QM) / QS) @ PV.T) / PS).astype("f4")
def inp(arm, X, i, L=None):
    """net input of an arm; L (n, 7) = QBO levels to use, default the month before the launch"""
    L = T7[i0[i] - 1] if L is None else L; B = X[:, :-2]
    if arm == "q2same": return X
    if arm == "q2prev": return np.c_[B, L[:, 5:]]
    if arm in ("q7", "trop30"): return np.c_[B, L]
    if arm == "fade7": return np.c_[B, L[:, 5:], L[:, :5] * fade(i)]        # arm 1
    if arm == "fade7s": return np.c_[X, L[:, :5] * fade(i)]                 # arm 1 read literally: shipped pair (launch month) kept, five extra from last month
    if arm == "phasefade": return np.c_[B, phase(L) * fade(i)]              # arm 2, literal
    if arm == "phase2": return np.c_[B, phase(L)]                           # arm 2 without the fade: same number of inputs as shipped
    raise KeyError(arm)
def save(p, path):
    d = {n: c.cell_contents for n, c in zip(p.__code__.co_freevars, p.__closure__)}
    torch.save({k: d[k] for k in ("net", "xm", "xs", "rm", "rs", "k")}, path)
def net(arm, s):
    d = torch.load(os.path.join(QB, f"n_{arm}_{s}.pt"), weights_only=False)
    def pred(X2):
        with torch.no_grad(): o = torch.cat([d["net"](torch.tensor(((X2[a:a + 20000] - d["xm"]) / d["xs"]).astype("f4"))) for a in range(0, len(X2), 20000)]).numpy()
        k = d["k"]; return (o[:, :k] * d["rs"] + d["rm"]).astype("f4"), (np.exp(np.clip(o[:, k:], -6, 3)) * d["rs"]).astype("f4")
    return pred
def wt(i, a=15.0, b=25.0):
    """blend weight of the tropical net: 1 up to a degrees, 0 from b degrees"""
    t = np.clip((b - LA[i]) / (b - a), 0, 1); return (t * t * (3 - 2 * t))[:, None].astype("f4")
def mix(i, p, base): w = wt(i); return w * p[0] + (1 - w) * base[0], w * p[1] + (1 - w) * base[1]
