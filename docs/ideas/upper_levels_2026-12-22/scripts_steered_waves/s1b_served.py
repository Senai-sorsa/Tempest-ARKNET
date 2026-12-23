"""S1b leak repair of s1 (its simulated columns with a random size per column gave R2 .09 through the straight-line fit alone, so the 'column' set of s1 proves nothing).
Predictor now = what a member would have: the noisy 18-34 km wind and T (Xm) and the served smooth column above it (F1a, 36-60 km), which never saw the rocket above 34 km.
usage: s1b_served.py <scratch dir>. Same rows, base, controls and rule as s1: HOLDS if R2(own) - R2(other) >= .05 (range above 0) and near launch keeps half and the simulations show < a quarter; STOP if < .02."""
import sys, re; src = open("s1_ownwind.py", encoding="utf-8").read().split('"""', 2)[2]
src = src.replace("E = lg(energy(P[:, :2])); FB, FC = feats(P[:, :2], P[:, 2])", """
def served(rk):
    F, X = rk["F"], rk["Xm"]; q = lambda i, a, b: F[:, i, a:b].mean(1); hp = np.hypot
    lo = [X[:, 1, 2:5].mean(1), X[:, 2, 2:5].mean(1)]; hi = [X[:, 1, 6:9].mean(1), X[:, 2, 6:9].mean(1)]; th = X[:, 0, 6:9].mean(1) - X[:, 0, 2:5].mean(1)
    B = lo + hi + [hp(*lo), hp(*hi), hp(hi[0] - lo[0], hi[1] - lo[1]), hp(*lo) ** 2, hp(*hi) ** 2, np.clip((lo[0] * hi[0] + lo[1] * hi[1]) / (hp(*lo) * hp(*hi) + 5), -1, 1), th]
    m = [q(1, 2, 13), q(2, 2, 13)]; s = [(q(i, 9, 13) - q(i, 2, 5)) / 17 for i in (1, 2)]; az = np.arange(8) * np.pi / 4; path = np.concatenate([X[:, 1:3, 3:], F[:, 1:3, :13]], 2); a = path[:, 0, :, None] * np.cos(az) + path[:, 1, :, None] * np.sin(az); rise = (a - a[:, :1]).max(1)
    return np.stack(B, 1), np.stack(B + m + [hp(*m), hp(*m) ** 2, hp(*s), hp(*s) ** 2, np.exp(-np.maximum(rise, 0) / 15).mean(1), rise.max(1), (lo[0] * m[0] < 0) * 1., m[0] * s[0]], 1)
E = lg(energy(P[:, :2])); FB, FC = served(r)""").replace('fs = feats(Xs, P[:, 2])[nm == "column"]', 'fs = X')
src = src.replace('np.savez', '#'); exec(compile(src, "s1b", "exec"))
