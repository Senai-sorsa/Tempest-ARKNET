"""Search of the 19-34 km balloon rows for station-quarters whose values cannot be real: |mean z| > 3 with at least 6 values, at any height and variable (z against the net copy fitted to 2014 on train stations). T profile of the found stations by height. Diagnosis."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts_qbo_levels"))
from q import *
H = np.asarray(EXT_M) / 1000; A = np.arange(len(y)); X, Y = xy(A); m, sd = net("q2same", 0)(X); Z = (Y - m) / sd; ST = np.asarray(M["st"]).astype(int); q = mon // 3; key = ST * 1000 + q; u, inv = np.unique(key, return_inverse=True); f = np.isfinite(Z)
n = np.stack([np.bincount(inv, f[:, c]) for c in range(3 * E)], 1); mu = np.stack([np.bincount(inv, np.where(f[:, c], Z[:, c], 0)) for c in range(3 * E)], 1) / np.maximum(n, 1); b = (n >= 6) & (np.abs(mu) > 3)
print("station-quarters", len(u), "with a bad cell", b.any(1).sum()); s = u // 1000
for v in range(3):
    c = slice(v * E, (v + 1) * E); print(VARS[v], "bad station-quarters by height", dict(zip(H.astype(int).tolist(), b[:, c].sum(0).tolist())), "| bad values", int((n[:, c] * b[:, c]).sum()), "of", int(n[:, c].sum()))
t = {k: b[s == k].sum() for k in np.unique(s[b.any(1)])}
for k in sorted(t, key=lambda k: -t[k])[:25]:
    j = np.flatnonzero((s == k) & b.any(1)); i = np.isin(inv, j); qs = u[j] % 1000; w = np.flatnonzero(ST == k)[0]
    lab = [f"{VARS[c // E]}{int(H[c % E])}" for c in np.flatnonzero(b[j].any(0))]
    print(f"st {k} lat {M['lat'][w]:.1f} lon {M['lon'][w]:.1f} grp {g[w]} quarters {len(j)}/{(s == k).sum()} from {1970 + qs.min() / 4:.2f} to {1970 + qs.max() / 4:.2f} rows {i.sum()} | cells {lab[0]}..{lab[-1]} ({len(lab)}) | T miss K by height", " ".join(f"{int(h)}:{x:+.0f}" for h, x in zip(H, np.nanmedian((Y - m)[i][:, VARS.index('T') * E:VARS.index('T') * E + E], 0)) if np.isfinite(x)))
