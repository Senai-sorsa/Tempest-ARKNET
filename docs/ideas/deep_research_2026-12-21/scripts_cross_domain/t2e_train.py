"""Training balloons <= 2021: raw step sizes, same layout as t2d (memmap, sampled rows)."""
from common import *
np.set_printoptions(linewidth=230, precision=2, suppress=True)
S = [0, 5, 10, 15, 20, 25, 28, 30, 33, 36, 37, 38, 39, 40, 41, 42]; p = "data/train/rebuild_balloon_ft_uvrhT1kdb.npz"
t, yr = mm(p, "target"), np.asarray(mm(p, "year")); r = np.sort(np.random.default_rng(0).choice(np.flatnonzero(yr <= 2021), 20000, replace=False)); a = np.asarray(t[r], dtype=np.float32)
from tempest.generator.train import PROFILE, HEIGHTS
print(PROFILE, len(HEIGHTS), a.shape)
for v in "uvT":
    j = PROFILE.index(v) * 44; d = a[:, j + 1:j + 44]; d = d[np.isfinite(d).all(1)]; m = np.median(np.abs(d), 0); print(v, len(d), "med|d|", m[S], " rms/med", (np.sqrt((d**2).mean(0)) / m)[S], " zero share", (d == 0).mean(0)[S])
