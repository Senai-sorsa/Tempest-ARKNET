"""Is the top of each rocket wind profile contaminated? Usage: top.py <rocket_served2.npz> <rocket.npz>
Obs minus served blend (u, v), grouped by km below the highest wind level of that sounding, inside the same station x season-half x 2 km height cell x wind sensor
(cell mean of soundings that reach >= 8 km higher = reference). RULE (before the run): contaminated if the mean speed-like offset |u or v| within 0-2 km of the top is >= 3 m/s
with station bootstrap 95 % range off 0, and shrinks towards 0 by 6-8 km. Also rms ratio of that group to the reference."""
import sys, numpy as np, warnings; warnings.simplefilter("ignore")
d = np.load(sys.argv[1]); r = np.load(sys.argv[2]); H = np.arange(36, 77, 2); Y = d["Y"].astype(float); B = np.stack([d["u"].mean(0), d["v"][0]], 1).astype(float); st, mo, la, ws = d["st"], d["month"].astype(int) + 1, d["lat"], d["wsen"]
# the top is taken from the served2 levels (2 km grid): highest level with u
f = np.isfinite(Y[:, 0]); top = np.where(f.any(1), H[20 - np.argmax(f[:, ::-1], 1)], -99); print("wind sensor codes", dict(zip(*np.unique(ws, return_counts=True)))); print("tops km 5 25 50 75 95 %:", np.percentile(top[top > 0], [5, 25, 50, 75, 95]))
E = Y - B; hf = np.isin(mo, [10, 11, 12, 1, 2, 3]); key = np.char.add(np.char.add(st.astype(str), ws.astype(str)), hf.astype(int).astype(str)); uk, ki = np.unique(key, return_inverse=True); dist = top[:, None] - H; rng = np.random.default_rng(0); us, si = np.unique(st, return_inverse=True); bins = ((0, 0), (2, 2), (4, 4), (6, 6), (8, 99))
for lab, lv in (("44-58 km", (H >= 44) & (H <= 58)), ("60-70 km", (H >= 60) & (H <= 70))):
    for c in (0, 1):
        R = np.full(E.shape[::2], np.nan); S0 = R.copy()
        for k in range(len(uk)):
            i = np.where(ki == k)[0]
            for h in np.where(lv)[0]:
                m = i[(dist[i, h] >= 8) & np.isfinite(E[i, c, h])]
                if len(m) >= 10: R[i, h] = E[m, c, h].mean(); S0[i, h] = E[m, c, h].std()
        A = E[:, c] - R; print(f"\n{'uv'[c]} {lab}: offset from soundings that go >= 8 km higher, m/s")
        for a, b in bins[:4]:
            q = (dist >= a) & (dist <= b) & lv & np.isfinite(A); n = q.sum(1); x = np.bincount(si, np.where(q, A, 0).sum(1), len(us)); w = np.bincount(si, n, len(us)); j = rng.integers(0, len(us), (2000, len(us))); bs = x[j].sum(1) / w[j].sum(1)
            print(f"  {a} km below top: n {q.sum():6d} mean {x.sum()/w.sum():+.1f} [{np.nanpercentile(bs, 2.5):+.1f}, {np.nanpercentile(bs, 97.5):+.1f}]  sd ratio {np.sqrt(np.mean(A[q]**2))/np.sqrt(np.mean(S0[q]**2)):.2f} | " + " ".join(f"{us[s]}:{x[s]/w[s]:+.0f}" for s in range(len(us)) if w[s] >= 40))
