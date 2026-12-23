"""Base nets for the shared-state tests: judged stations and year blocks that the earlier study did not use.
Judged stations: a random quarter of the 2 degree boxes of the other stations (grp 0/1), by latitude band. Training and the state use only stations
farther than 1 degree from every judged station. Blocks are shifted. Each net predicts every grp 0/1 row of its left-out block.
Writes <SS>/base_<f>.npz: i (row), mu, sd (n, 42), held (bool), src (bool). Years <= 2021 only. Usage: s0_base.py <fold 0-5 ...>"""
import os, sys
sys.path[:0] = [".", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_strat_18_34")]
from lib import *
import time
SS = os.environ["SS"]
BL = [(1993, 1997), (1998, 2002), (2003, 2007), (2008, 2012), (2013, 2017), (2018, 2021)]
def block(y): return np.select([(y >= a) & (y <= b) for a, b in BL], range(6), 5)   # 1991-92 go with 2018-21
def stations():
    """row masks: held (judged), src (allowed in training and state)"""
    g = (M["grp"] <= 1); st = np.unique(M["st"][g]); f = {s: k for k, s in enumerate(st)}; k = np.array([f.get(s, -1) for s in M["st"]]); r = np.flatnonzero(g)
    n = np.bincount(k[r]); la, lo = np.bincount(k[r], M["lat"][r]) / n, np.bincount(k[r], M["lon"][r]) / n
    box = np.floor(la / 2) * 1000 + np.floor(lo / 2); ub, kb = np.unique(box, return_inverse=True); bla = np.array([la[kb == b].mean() for b in range(len(ub))])
    R = np.random.default_rng(2212); hb = np.zeros(len(ub), bool)
    for a, b in ((-91, -50), (-50, -15), (-15, 15), (15, 50), (50, 91)): j = np.flatnonzero((bla >= a) & (bla < b)); hb[R.choice(j, max(3, round(len(j) / 4)), replace=False)] = True
    h = hb[kb]; A = np.stack([np.cos(np.radians(la)) * np.cos(np.radians(lo)), np.cos(np.radians(la)) * np.sin(np.radians(lo)), np.sin(np.radians(la))], 1)
    near = (A @ A[h].T).max(1) > np.cos(np.radians(1.0)); s = ~h & ~near
    return g & h[k], g & s[k], la, h, s
if __name__ == "__main__":
    from nets import fit, torch
    torch.set_num_threads(4); held, src, la, h, s = stations(); bk = block(M["yr"])
    print("stations by band, all / judged / source:", [(int(((la >= a) & (la < b)).sum()), int((h & (la >= a) & (la < b)).sum()), int((s & (la >= a) & (la < b)).sum())) for a, b in ((-91, -50), (-50, -15), (-15, 15), (15, 50), (50, 91))], flush=True)
    thin = (M["yr"] < 2021) | (np.random.default_rng(1).random(len(M["yr"])) < 0.3)      # 2021 has 3-4 times more rows a year
    for f in map(int, sys.argv[1:]):
        o = os.path.join(SS, f"base_{f}.npz")
        if os.path.exists(o): continue
        t0 = time.time(); tr = np.flatnonzero(src & (bk != f) & thin); te = np.flatnonzero((M["grp"] <= 1) & (bk == f)); assert M["yr"][te].max() <= 2021
        X, Y = xy(tr); p = fit(X, Y, epochs=20, seed=f); X2, Y2 = xy(te); mu, sd = p(X2); np.savez(o, i=te, mu=mu, sd=sd, held=held[te], src=src[te])
        c = crps_g(Y2, mu, sd)[held[te]]; print(f, len(tr), len(te), int(held[te].sum()), " ".join(f"{v}{b} {np.nanmean(c[:, cols(v, b)]):.3f}" for v in VARS for b in BAND), f"{time.time()-t0:.0f}s", flush=True)
