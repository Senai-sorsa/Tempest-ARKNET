"""p2 failed because the common share was fitted on likeness (in-sample years make it too large). Here the share is fitted on what is judged: the size of the difference
between two places / two times on 2020-21: variance = f one seed + (1 - f) s1.184 = mean square miss. Everything else as p2 (its `cases` and `judge` are used).
A score table on 2020-21 (blend of the two draws, share 0/.25/.5/.75) shows the CRPS is flat to about 1 % between 0 and .5, so no share can lower the score much further.
Rules, set before the judge run of this form: (1) size .85-1.15 in every cell; (2) mean CRPS at most .5 % worse than s1.184, no cell worse than one seed with range above 0; (3) spread at one place within 3 %.
Disclosed: 2022-23 seen three times (p1, p2, size table). Usage: fit <D> <L> <S> <out>; then p2_common_part.py cases judge / judge."""
import sys; import numpy as np
LV = np.array([19., 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 32, 34]); HV = np.arange(36., 77, 2)
def share(d, iv, ih):
    t = d["Y"][:, 1, iv, ih] - d["Y"][:, 0, iv, ih]; q = {a: (lambda x: x[:, 1] - x[:, 0])(d[a][:, :, iv, :, ih].astype(float)) for a in ("off", "on")}
    v = {a: q[a].var(1, ddof=1).mean() for a in q}; m = ((t - q["on"].mean(1)) ** 2).mean() - v["on"] / q["on"].shape[1]
    return float(np.clip((v["on"] - m) / (v["on"] - v["off"]), .02, .95))
D, L, H = (dict(np.load(p)) for p in sys.argv[2:5]); fd, fl = (np.array([[share(d, v, h) for h in range(3)] for v in range(3)]) for d in (D, L)); fh = np.array([share(H, 0, h) for h in range(4)])
less = fl < fd; f0 = np.where(less, fd, (fd + fl) / 2); tau = np.where(less, np.clip(30 / np.maximum(-np.log(np.minimum(fl / f0, .999)), 1e-3), 6, 2000), 2000.)
print("share, space:", fd.round(2).tolist(), "\nshare, lags:", fl.round(2).tolist(), "\nT 40-70 km:", fh.round(2).tolist(), "\nused:", f0.round(2).tolist(), tau.round(0).tolist())
ip = lambda a: np.stack([np.interp(LV, [20, 24, 30], r) for r in a]); one = np.ones(21)
np.savez(sys.argv[5], f=ip(f0), tau=ip(tau), fh=np.stack([np.interp(HV, [40, 50, 60, 70], fh), f0[0, 2] * one, f0[1, 2] * one]), tauh=np.stack([tau[2, 2] * one, tau[0, 2] * one, tau[1, 2] * one]))
