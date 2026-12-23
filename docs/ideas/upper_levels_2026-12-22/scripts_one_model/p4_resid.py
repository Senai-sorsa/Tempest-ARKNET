"""Can the present chain get the analogue form's gain just by using REAL error columns as noise? Same rows, inputs, link means as 'chain' in p2_forms.
 real      both links' noise = residual columns of one and the same random training row of the class (keeps any tie between the links)
 real2     as real, but the two links draw different rows (tests whether the tie across 34 km matters)
 regime    as real, row picked among the 20 % of the class nearest in the link inputs' leading size (own 16-18 km T, U, V + QBO of that member)
PASS RULE (before running): worth a plan row if a form beats 'prod' (wiring as served) by >= 2 % CRPS in a band or >= 5 % on a joint measure,
interval below 0, nothing worse by > 1 %. Also shown against 'chain'. DEV 2022-23 look only, day bootstrap."""
import os
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "p2_forms.py"), encoding="utf-8").read(); exec(src[:src.index("\nS = {}; pr = run")])
def real(kind):
    g = np.random.default_rng(5); out = np.zeros((n, M, D), "f4"); out[:, :, L_] = lowM
    for a, b in cl_:
        Q, q_ = tr["slow"][a][:, :2], np.repeat(te["slow"][b][:, :2], M, 0); I1 = np.c_[R[a][:, T3], Q].astype(float)
        r1, e1 = solve(I1, R[a][:, MI].astype(float)); r2, e2 = solve(R[a][:, M18].astype(float), R[a][:, UPi].astype(float)); N = len(b) * M
        x1 = np.c_[out[b][:, :, T3].reshape(N, -1), q_]
        if kind == "regime":
            w = I1.std(0) + 1e-6; w[9:] *= .5; A, B = (I1 / w).astype("f4"), (x1 / w).astype("f4"); A2 = (A ** 2).sum(1); k = np.empty(N, int); m = len(a) // 5
            for i in range(0, N, 1000): d = A2[None] - 2 * B[i:i + 1000] @ A.T; p = np.argpartition(d, m, 1)[:, :m]; k[i:i + 1000] = p[np.arange(len(p)), g.integers(0, m, len(p))]
        else: k = g.integers(0, len(a), N)
        k2 = g.integers(0, len(a), N) if kind == "real2" else k
        y1 = r1(x1) + e1[k]; y2 = r2(np.c_[out[b][:, :, T3[[2, 5, 8]]].reshape(N, -1), y1]) + e2[k2]
        out[b[:, None, None], np.arange(M)[None, :, None], MI[None, None]] = y1.reshape(len(b), M, -1); out[b[:, None, None], np.arange(M)[None, :, None], UPi[None, None]] = y2.reshape(len(b), M, -1)
    return out
assert list(M18[:3]) == list(T3[[2, 5, 8]])
z = np.load(C + f"/p2_{MODE}.npz"); O = ["real", "real2", "regime"]; S = {k: score(real(k)) for k in O}; rat = dayboot(te["day"]); g = lambda r: "%+6.1f[%+5.1f,%+5.1f]" % tuple(100 * (x - 1) for x in r)
print(f"MODE {MODE} n {n}; % change versus prod:", O, "| versus chain:", O)
for k in S["real"]: print(f"{k:24}", *[g(rat(S[m][k], z["prod|" + k])) for m in O], "|", *[g(rat(S[m][k], z["chain|" + k])) for m in O])
