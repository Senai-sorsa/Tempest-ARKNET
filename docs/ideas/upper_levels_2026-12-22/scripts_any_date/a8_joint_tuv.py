"""Do T, u and v move together above 34 km? One rocket measures all three, so the joint covariance can be measured. Usage: a8_joint_tuv.py <rocket.npz>
Anomaly = value minus the mean of station x season (min 12 rockets); short waves = anomaly minus its own 10 km running mean. Prints the correlation of T with u and v at the same level and 2-6 km above / below.
Members of today draw T, u and v above 34 km with separate noise. RULE before the run: a joint draw is worth building only if a short-wave cross correlation is at least .2 with the same sign in both halves of the stations."""
import sys
import numpy as np
r = np.load(sys.argv[1]); g = np.isin(r["tsen"].astype(str), ["010", "060"]); z = r["Z"].astype(float); T, U, V = (r[k][g].astype(float) for k in "TUV"); lat = r["lat"][g]; st = np.unique(r["station"][g], return_inverse=True)[1]
mo = r["t"][g].astype("M8[M]").astype(int) % 12; key = st * 4 + ((mo + 1) % 12) // 3; k = (z >= 24) & (z <= 62); z = z[k]; A = []
for y in (T, U, V):
    y = y[:, k].copy()
    for c in np.unique(key):
        i = key == c; m = np.nanmean(y[i], 0) if i.sum() >= 12 else np.nan; y[i] -= m
    A.append(y)
ker = np.ones(11) / 11
sm = lambda y: np.apply_along_axis(lambda q: np.convolve(q, ker, "valid"), 1, y)
B = [y[:, 5:-5] - sm(y) for y in A]; zb = z[5:-5]; W = [y[:, 5:-5] for y in A]
print("rockets", g.sum(), "stations", st.max() + 1); half = st % 2


def cc(a, b):
    k = np.isfinite(a) & np.isfinite(b); a, b = a[k], b[k]; return ((a - a.mean()) * (b - b.mean())).mean() / a.std() / b.std() if k.sum() > 300 else np.nan


for nm, Q in (("short waves (under ~10 km)", B), ("whole anomaly", W)):
    print("\n" + nm + "; pairs: corr(T at z, wind at z+lag); two station halves")
    for la0, la1, ln in ((-90, 25, "|lat| < 25"), (25, 50, "25-50"), (50, 90, "50-90")):
        w = (abs(lat) >= max(la0, 0)) & (abs(lat) < la1)
        for b0, b1 in ((30, 42), (42, 56)):
            jj = np.where((zb >= b0) & (zb < b1))[0]; s = f"  {ln:10s} {b0}-{b1} km"
            for v, vn in ((1, "u"), (2, "v")):
                s += f" | {vn}"
                for lag in (-5, -3, -2, 0, 2, 3, 5):
                    j = jj[(jj + lag >= 0) & (jj + lag < len(zb))]; c = [cc(Q[0][w & (half == h)][:, j].ravel(), Q[v][w & (half == h)][:, j + lag].ravel()) for h in (0, 1)]; s += f" {lag:+d}:{c[0]:+.2f}/{c[1]:+.2f}"
            print(s)
