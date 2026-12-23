"""Does the seven-level tropical net (s1.174) take away the 2022-23 tropical wind miss of t4_cells (mean +.5 spreads, 1-2 % beyond the 99.8 % range)? Rows <= 20 deg, three seeds pooled.
Arms: q2same = as shipped (small copy, fit to 2014), blend30 = s1.174. By period: mean z, size, share beyond 99.8 % (right .20). Then monthly mean z of 2022-23 at 28 km. Look only, no rule.   (runs from scripts_qbo_levels through q.py)"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts_qbo_levels"))
from q import *
H = np.asarray(EXT_M); HK = (20, 24, 28, 30, 34)
for nm, I0 in (("2015-19", te[(y[te] >= 2015) & (y[te] < 2020)]), ("2020-21", te[y[te] >= 2020]), ("2022-23", dev)):
    I = I0[LA[I0] <= 20]; X, Y = xy(I); Z = {"q2same": [], "blend30": []}
    for s in range(3):
        b = net("q2same", s)(X); t = mix(I, net("trop30", s)(inp("trop30", X, I)), b)
        for a, (m, sd) in (("q2same", b), ("blend30", t)): Z[a].append((Y - m) / sd)
    for v in ("u", "T"):
        for a in Z:
            print(nm, len(I), v, a, " | ".join(f"{h}: mean {np.nanmean(q_):+.2f} size {np.nanstd(q_):.2f} beyond {100*np.nanmean(np.where(np.isfinite(q_), np.abs(q_) > 3.09, np.nan)):.2f}%" for h in HK for q_ in [np.concatenate([z[:, VARS.index(v) * E + int(np.flatnonzero(H == h * 1000)[0])] for z in Z[a]])]), flush=True)
    if nm == "2022-23":
        for v, h in (("u", 28), ("u", 24), ("T", 28)):
            for a in Z:
                c = VARS.index(v) * E + int(np.flatnonzero(H == h * 1000)[0]); q_ = np.nanmean([z[:, c] for z in Z[a]], 0); print("monthly mean z", v, h, a, " ".join(f"{np.nanmean(q_[mon[I] == k]):+.1f}" for k in np.unique(mon[I])))
