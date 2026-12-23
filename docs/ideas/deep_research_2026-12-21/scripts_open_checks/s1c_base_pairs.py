"""Item 1b. Does the 16k-step base verdict rest on one base pair? Every base file holds 4 independently initialised nets, and bench draw j comes from
net j % 4 (Sampler.__call__, sample.py:178), so 16k vs 8k has 4 base pairs. Bands: 3-seed pooled mean per member, seed spread kept (mean swap).
Columns: pooled change with station CI; the 4 member-pair changes; delete-one-member jackknife SE of the pooled change; CI with both errors.
Usage: s1c_base_pairs.py dev|b5"""
import sys; sys.path.insert(0, "docs/ideas/deep_research_2026-12-21/scripts_open_checks")
from oc import *
tag = sys.argv[1]; pre = "b5_" if tag == "b5" else ""
c, k = cases(tag); allc = pd.read_csv(K + tag + "_cases.csv").case.astype(str).tolist(); Y = truth(tag, k); bt = Boot(c.station.to_numpy())
thr = np.nanquantile(np.hypot(*(np.load(K + "b5_truth.npz")[v] for v in "uv")), .9, axis=0).astype(np.float32); G = np.arange(100) % 4
def swap(base):
    X = [load(f"{pre}gxs_lr4nf4k{base}_s{s}", k, allc) for s in (100, 200, 300)]; out = []
    mk = {v: np.stack([np.mean([x[v][:, G == g].mean(1) for x in X], 0) for g in range(4)], 1) for v in V}      # per member, over 3 seeds
    for x in X: out.append({v: x[v] - np.stack([x[v][:, G == g].mean(1) for g in range(4)], 1)[:, G] + mk[v][:, G] for v in V})
    return out
A, B = swap("b16"), swap("")
def scores(x, keep):
    j = np.isin(G, keep); o = {v: crps(x[v][:, j], Y[v]) for v in V}
    o["tw spd"] = crps(np.maximum(np.hypot(x["u"][:, j], x["v"][:, j]), thr), np.maximum(np.hypot(Y["u"], Y["v"]), thr)); return o
def allscores(keep):
    r = []
    for S in (A, B):
        z = [scores(x, keep) for x in S]; r.append({f"{q} {b}": np.nanmean(np.mean([s[q] for s in z], 0)[:, m], 1) for q in z[0] for b, m in BAND.items()})
    return r
full = allscores([0, 1, 2, 3]); one = [allscores([g]) for g in range(4)]; jk = [allscores([h for h in range(4) if h != g]) for g in range(4)]
print(tag, "n", len(c), "stations", len(bt.u), "\n16k base vs 8k base, % (<0 = 16k better)")
for q in full[0]:
    p, r = bt.ratio(full[0][q], full[1][q]); m = [bt.ratio(o[0][q], o[1][q])[0] for o in one]; j = np.array([bt.ratio(o[0][q], o[1][q])[0] for o in jk])
    se = np.sqrt(3 / 4 * ((j - j.mean()) ** 2).sum()); t = np.hypot(se * 3.18, 1.96 * r.std())
    print(f"{q:13s} {p:+.2f} [{np.percentile(r,2.5):+.2f},{np.percentile(r,97.5):+.2f}] | members {' '.join(f'{z:+.2f}' for z in m)} | jack SE {se:.2f} | both errors [{p-t:+.2f},{p+t:+.2f}]", flush=True)
