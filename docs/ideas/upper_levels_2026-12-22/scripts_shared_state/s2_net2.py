"""Idea 2: state net, second version. Inputs: the 21 of the shipped net + the filter's 8 numbers at the column's own place + the share of doubt removed (8).
One net for all delays: every training column gets a random delay of 1, 5, 10 or 30 days. Training columns never see their own station (two halves, s1_kf.py).
RULE (before the run): same PASS as s1_kf.py; it replaces the filter only if it is also at least 1 % better than the filter on u at 23-34 km with no zone x variable worse than the filter by 1 %.
Writes <SS>/net2_<f>.npz: i, mu, sd (n, 4 delays, 42) for the judged rows of block f."""
from s1_kf import *
from nets import fit, torch
if __name__ == "__main__":
    torch.set_num_threads(4); held, src, *_ = stations(); i = np.sort(np.concatenate([np.load(os.path.join(SS, f"base_{f}.npz"))["i"] for f in range(6)])); bk = block(M["yr"][i]); R = np.random.default_rng(1); thin = (M["yr"][i] < 2021) | (R.random(len(i)) < .3); held, src = held[i], src[i]
    for f in map(int, sys.argv[1:]):
        o = os.path.join(SS, f"net2_{f}.npz")
        if os.path.exists(o): continue
        t0 = time.time(); q = np.load(os.path.join(SS, f"kf_{f}.npz")); m, e, pi = q["m"], q["e"], q["pinf"]; tr = np.flatnonzero(src & (bk != f) & thin); te = np.flatnonzero(held & (bk == f)); l = R.integers(0, 4, len(tr)); X, Y = xy(i[tr]); p = fit(np.c_[X, m[tr, l], e[tr, l] / pi[tr]].astype("f4"), Y, epochs=20, seed=f); X2, Y2 = xy(i[te])
        P = [p(np.c_[X2, m[te, a], e[te, a] / pi[te]].astype("f4")) for a in range(4)]; np.savez(o, i=i[te], mu=np.stack([a[0] for a in P], 1), sd=np.stack([a[1] for a in P], 1)); c = [crps_g(Y2, *a) for a in P]; print(f, len(tr), len(te), [" ".join(f"{v}{b} {np.nanmean(x[:, cols(v, b)]):.3f}" for v in "uT" for b in ("23-26", "27-30")) for x in c], f"{time.time() - t0:.0f}s", flush=True)
