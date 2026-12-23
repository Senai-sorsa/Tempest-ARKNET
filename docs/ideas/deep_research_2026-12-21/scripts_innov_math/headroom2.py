"""headroom.py with more pairs for its two weak rows. XYS: same station, day of year within 30, one case in 2019-21 and one in DEV. IDX: cases of 2019-21 and 2022-23 together, other station, same zone,
> 3000 km apart, within 4 days (the net's daily indices are 5-day means). NEAR: same, but under 1500 km and within 1 day: real weather, shows the method sees a signal that exists. DEV is a diagnostic. Same rule as headroom.py."""
from headroom import *
D = {}
for n, a in dict(dev=("dev_cases.csv", "dev_truth.npz", "lr4nf4k_msw3a_lqm70s50_sshigh_uv.npz", 2023), b5=("b5_cases.csv", "b5_truth.npz", "b5_lr4nf4k_msw3a.npz", 2021)).items():
    c, Y, X = load(*a); D[n] = (c, {v: (Y[v] - X[v].mean(1)) / X[v].std(1, ddof=1) for v in RE.V})
c = pd.concat([D["b5"][0], D["dev"][0]], ignore_index=True); M = meta(c); st = M["st"]; nb = len(D["b5"][0]); late = np.arange(len(c)) >= nb
same = st[:, None] == st[None]; dt = np.abs(M["d"][:, None] - M["d"][None]); dy = np.abs(M["y"][:, None] - M["y"][None]); dy = np.minimum(dy, 365 - dy)
ang = np.arccos(np.clip(M["x"] @ M["x"].T, -1, 1)) * 6371; z = M["z"][:, None] == M["z"][None]
K = {"XYS": same & (dy <= 30) & (late[:, None] != late[None]), "IDX": ~same & z & (ang > 3000) & (dt <= 4), "NEAR": ~same & (ang < 1500) & (dt <= 1)}
for lab, tr in (("MEAN", lambda r: r), ("SPREAD", lograt)):
    print(lab, {k: int(q.sum()) for k, q in K.items()})
    for v in RE.V:
        for b, j in BD.items():
            r = np.concatenate([tr(D["b5"][1][v][:, j]), tr(D["dev"][1][v][:, j])]); print(f"{v} {b:9s}", "  ".join("%s %+5.1f [%+5.1f,%+5.1f]" % (k, *share(r, r, q, st, st)[:3]) for k, q in K.items()), flush=True)
