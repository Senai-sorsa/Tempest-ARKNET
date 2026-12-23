"""What if the QBO is only guessed? Judge months 2015-21, tropics (<= 20 deg) and the rest, nets of a_fit.py (three seeds, 1 in 8 rows; a first run with 12 members and 1 in 4 rows was stopped unread, too slow).
Each row gets K = 8 'members', each with its own QBO levels and the net's own spread; the score is the exact CRPS of that 8-part mixture, u at 19-26 and 27-34 km, T at 19-34 km.
Guesses, all seven levels drawn together, the two-level net gets the 30 and 50 hPa values of the same draw:
 past   = the seven levels of a random year 1987-2014, same calendar month (far future, no index);
 h1..h12 = linear forecast from the seven levels h + 1 months before the launch, fitted on months up to 2014, plus a residual drawn from a past month.
 stale h = the levels of h months ago used as if they were current.
RULE (before the run): the extra levels stay on for a guess type if tropical u at 27-34 km is better than two guessed levels with the interval below 0 and 19-26 km is no more than 1 % worse; else they must be switched off there.
Usage: c_guess.py <seed...>"""
from q import *
from scipy.stats import norm
SE = list(map(int, sys.argv[1:])); I = te[::8]; X, Y = xy(I); K = 8; rng = np.random.default_rng(5); H = np.asarray(EXT_M)
um, ui = np.unique(i0[I], return_inverse=True); cal = np.arange(len(T7)) % 12
def far(): return np.stack([T7[rng.choice(np.flatnonzero(cal[:N14] == cal[j]), K)] for j in um - 1])         # (months, K, 7); target = month before the launch
def lin(h):
    a = np.arange(3, N14 - h); F = lambda t: np.c_[np.ones(len(t)), T7[t], T7[t - 3]]; A = F(a); W = np.linalg.solve(A.T @ A + 100 * np.eye(15), A.T @ T7[a + h]); r = T7[a + h] - A @ W
    r *= np.sqrt(len(a) / (len(a) - 45)); j = um - 1 - h; return (F(j) @ W)[:, None] + r[rng.integers(0, len(a), (len(um), K))], np.sqrt((r ** 2).mean(0))
def A_(m, s): z = m / s; return m * (2 * norm.cdf(z) - 1) + 2 * s * norm.pdf(z)
def mixcrps(y_, m, s):
    a = np.mean([A_(y_ - m[k], s[k]) for k in range(len(m))], 0); b = 0
    for k in range(len(m)):
        for l in range(k, len(m)): b = b + (1 if k == l else 2) * A_(m[k] - m[l], np.hypot(s[k], s[l]))
    return a - b / (2 * len(m) ** 2)
KIND = {"true": np.repeat(T7[um - 1][:, None], 1, 1), "past": far()}
for h in (1, 3, 6, 12): KIND[f"h{h}"], e = lin(h); print(f"linear forecast {h} months: fit error m/s", dict(zip(LV, e.round(1))))
for h in (1, 3): KIND[f"stale{h}"] = T7[um - 1 - h][:, None]
al = LA[I]; tm = al <= 20; cu = np.r_[np.arange(E), np.arange(2 * E, 3 * E)]; assert VARS[0] == "u" and VARS[2] == "T"
print("rows", len(I), "tropics", tm.sum(), flush=True); S = {}
for s in SE:
    N = {a: net(a, s) for a in ("q2same", "q2prev", "q7", "fade7", "phase2", "trop30")}
    for kn, D in KIND.items():
        O = {a: [] for a in ("q2prev", "q7", "fade7", "phase2", "blend30")}
        for k in range(D.shape[1]):
            L = D[ui, k].astype("f4"); b = N["q2prev"](inp("q2prev", X, I, L))
            for a in O: O[a].append(tuple(x[:, cu] for x in (b if a == "q2prev" else mix(I, N["trop30"](inp("trop30", X, I, L)), b) if a == "blend30" else N[a](inp(a, X, I, L)))))
        for a, o in O.items(): S[a, kn, s] = np.concatenate([mixcrps(Y[q0:q0 + 4000][:, cu], [x[0][q0:q0 + 4000] for x in o], [x[1][q0:q0 + 4000] for x in o]) for q0 in range(0, len(I), 4000)]).astype("f4")
        print("done", s, kn, flush=True)
R = np.random.default_rng(0)
for n, m, c in (("tropics u 27-34", tm, np.flatnonzero(H >= 27000)), ("tropics u 19-26", tm, np.flatnonzero(H <= 26000)), ("tropics T 19-34", tm, E + np.arange(E)), ("20-55 u 19-34", (al > 20) & (al <= 55), np.arange(E)), ("above 55 u 19-34", al > 55, np.arange(E))):
    u, k = np.unique(um[ui][m], return_inverse=True); w = R.integers(0, len(u), (1000, len(u))); q = {z: np.bincount(k, np.nansum(x[m][:, c], 1)) for z, x in S.items()}; cnt = np.isfinite(Y[m][:, cu][:, c]).sum(); print("\n" + n + "   change against the two-level net (month before the launch) given the same guess")
    t = sum(q["q2prev", "true", s] for s in SE)
    for kn in KIND:
        B = sum(q["q2prev", kn, s] for s in SE); L = f"  {kn:7s} two levels {B.sum()/len(SE)/cnt:.2f} ({100*(B.sum()/t.sum()-1):+.0f} % vs true)"
        for a in ("q7", "fade7", "phase2", "blend30"): A = sum(q[a, kn, s] for s in SE); b = np.percentile(100 * (A[w].sum(1) / B[w].sum(1) - 1), [2.5, 97.5]); L += f" | {a} {100*(A.sum()/B.sum()-1):+5.1f} [{b[0]:+.1f}, {b[1]:+.1f}]"
        print(L)
