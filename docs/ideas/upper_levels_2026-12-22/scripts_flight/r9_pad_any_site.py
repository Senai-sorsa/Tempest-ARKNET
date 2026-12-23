"""Pad-wind repair for ANY site: as r6, but the past balloons (2015-21) come only from OTHER stations (200 drawn at random, seed 0; no DEV station, no locked station), so no local record is needed.
Match: local time within 3 h, then the 30 nearest in (100 m speed / 1.5 m/s, T at 100 m minus 10 m / 1 K); the pick keeps the member's place as in r5. One form, no tuning.
Rules, set before the run (2022 and 2023 both): (1) gain 10-100 m CRPS at least 5 % lower, range below 0; (2) 10 m speed, u and v CRPS not worse (range not above 0); (3) gain below 5 % and above 95 % each .03-.07; (4) speeds under 1 m/s at 10 m within 25 % of the balloons'."""
import sys, os, glob; sys.path[:0] = [".", "scripts/global"]
src = open(os.path.join(os.path.dirname(__file__), "r5_pad_pieces.py"), encoding="utf8").read()
exec(open(os.path.join(os.path.dirname(__file__), "f1_landing.py"), encoding="utf8").read().split("arms = sys.argv")[0].split('sys.path[:0] = [".", "scripts/global"]')[1])
from tempest.geo.holdout import locked_mask
sp = lambda q: np.hypot(q[..., 0], q[..., 1]); d = c[dev].reset_index(drop=True) if len(c) != len(Y) else c; tm = pd.to_datetime(d["time_utc"]); hr, yr = tm.dt.hour.values, tm.dt.year.values
z = np.load(f"data/kit/rebuild/{sys.argv[1]}.npz"); X = np.stack([z["u"][dev], z["v"][dev]], -1).astype(float); TT = z["T"][dev].astype(float); N = X[:, :, 0].copy(); i1 = int(np.argmin(abs(H - 100))); done = np.ones(len(Y), bool)
own = set(st.astype(str)); fs = [f for f in sorted(glob.glob("data/igra_heights/*.npz")) if os.path.basename(f)[:-4] not in own]; fs = [fs[i] for i in np.random.default_rng(0).permutation(len(fs))]; L = []; n = 0
for f in fs:
    if n == 200: break
    with np.load(f, allow_pickle=True) as q:
        if not len(q["lat"]) or locked_mask(q["lat"][:1], q["lon"][:1])[0]: continue
        t = pd.DatetimeIndex(q["time"]); k = (t.year >= 2015) & (t.year <= 2021)
        if k.sum() < 500: continue
        hh = q["heights"]; j = [int(np.argmin(abs(hh - v))) for v in (10, 100)]; W = np.stack([np.where(q[v][k][:, j] < -9000, np.nan, q[v][k][:, j] / 10.) for v in "uvT"], -1); lt = (t[k].hour.values + q["lon"][k] / 15) % 24
    a, b = np.hypot(W[:, 0, 0], W[:, 0, 1]), np.hypot(W[:, 1, 0], W[:, 1, 1]); g = np.isfinite(W).all((1, 2)) & (b > .3) & ~((a > 25) & (a > 2.5 * b)); w = np.where(g)[0]; w = np.random.default_rng(n).permutation(w)[:1500]; W = W[w]
    L.append(np.c_[lt[w], a[w], b[w], W[:, 1, 2] - W[:, 0, 2], ((W[:, 0, 0] + 1j * W[:, 0, 1]) / (W[:, 1, 0] + 1j * W[:, 1, 1])).view(float).reshape(-1, 2)]); n += 1
L = np.concatenate(L); print("stations", n, "balloons", len(L)); from scipy.spatial import cKDTree
trees = {}; lh = (hr + np.asarray(d["lon"], float) / 15) % 24
for i in range(len(Y)):
    b0 = int(lh[i])
    if b0 not in trees: q = abs((L[:, 0] - b0 - .5 + 12) % 24 - 12) <= 3; trees[b0] = (L[q], cKDTree(np.c_[L[q, 2] / 1.5, L[q, 3]]))
    Q, tr = trees[b0]; x1, s1 = X[i, :, i1], sp(X[i, :, i1]); gm = sp(X[i, :, 0]) - s1; near = tr.query(np.c_[s1 / 1.5, TT[i, :, i1] - TT[i, :, 0]], 30)[1]; mates = np.argsort(abs(s1[None] - s1[:, None]), 1)[:, :15]
    rk = ((gm[mates] < gm[:, None]).sum(1) + .5) / 15; o = np.take_along_axis(near, np.argsort((Q[near, 1] - Q[near, 2]) / np.maximum(Q[near, 2], .3), 1), 1); e = Q[o[np.arange(len(s1)), np.minimum((rk * 30).astype(int), 29)]]; w = (e[:, 4] + 1j * e[:, 5]) * (x1[:, 0] + 1j * x1[:, 1]); N[i] = np.stack([w.real, w.imag], -1)
exec("t0, t1 =" + src.split("\nt0, t1 =")[1])
