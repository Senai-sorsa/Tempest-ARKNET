"""Score table of the shared-state arms on the judged stations and left-out blocks. Usage: s2_score.py <arm ...>, arms: kf, zon (rival, idea 7), net2, gate. Interval: resampled years."""
from s1_kf import *
i, r, Y, mu, sd, held, src = load_base(); bk = block(M["yr"][i]); la, dy = M["lat"][i], DAY[i]; j = np.flatnonzero(held); yj = M["yr"][i][j]; cb = crps_g(Y[j], mu[j], sd[j]); lt = la[j]; mo = M["mo"][i][j]
ZN = {"all": lt > -99, "S of 50 S": lt < -50, "50-15 S": (lt >= -50) & (lt < -15), "tropics": np.abs(lt) < 15, "15-50 N": (lt >= 15) & (lt < 50), "N of 50 N": lt >= 50, "N of 50 N, Nov-Mar": (lt >= 50) & np.isin(mo, (11, 12, 1, 2, 3))}
def arm(n):
    P = np.zeros((len(j), 4, 42), "f4"), np.zeros((len(j), 4, 42), "f4"); 
    for f in range(6):
        w = bk[j] == f; q = np.load(os.path.join(SS, f"kf_{f}.npz"))
        if n == "kf":
            m_, e_ = q["m"], q["e"]
            for l in range(4): P[0][w, l], P[1][w, l] = apply(mu[j][w], sd[j][w], q["V"], m_[j][w, l], e_[j][w, l])
        elif n in ("net2", "gate"):
            z = np.load(os.path.join(SS, f"{n}_{f}.npz")); assert (z["i"] == i[j][w]).all(); P[0][w], P[1][w] = z["mu"], z["sd"]
        elif n == "zon":
            z, e = project(r, q["V"], q["N"]); s_ = src & (e[:, 0] < 1e5); b = np.clip((la + 90) // 5, 0, 35).astype(int); S, N = np.zeros((ND + 1, 38, K)), np.zeros((ND + 1, 38)); np.add.at(S, (dy[s_] + 1, b[s_] + 1), z[s_]); np.add.at(N, (dy[s_] + 1, b[s_] + 1), 1); S, N = np.cumsum(S, 0), np.cumsum(N, 0); S, N = S[:, :-2] + S[:, 1:-1] + S[:, 2:], N[:, :-2] + N[:, 1:-1] + N[:, 2:]
            for l, L in enumerate(LAGS):
                e1 = np.clip(dy[j] - L + 1, 0, ND); e0 = np.clip(e1 - 20, 0, ND); x = ((S[e1, b[j]] - S[e0, b[j]]) / (N[e1, b[j]] - N[e0, b[j]] + 5)[:, None]) @ q["V"].T; o = ~w; R = r[j]; k = np.nansum(R[o] * x[o], 0) / np.sum(np.where(np.isfinite(R[o]), x[o] ** 2, 0), 0); P[0][w, l] = mu[j][w] + sd[j][w] * k * x[w]; P[1][w, l] = sd[j][w] * np.sqrt(np.nanmean((R[o] - k * x[o]) ** 2, 0) / np.nanmean(R[o] ** 2, 0))
    return P
def hold(x): return round(float((np.abs(x) < 1.645).sum() / np.isfinite(x).sum()), 3)
def cell(d, b, m, c): return boot(np.nansum((d - b)[m][:, c], 1), yj[m], np.nansum(b[m][:, c], 1))
if __name__ == "__main__":
    print("judged rows", len(j), "stations", len(np.unique(M["st"][i][j])), {k: (int(m.sum()), len(np.unique(M["st"][i][j][m]))) for k, m in ZN.items()})
    q = (Y[j] - mu[j]) / sd[j]; print("base: 90 % band holds", [hold(q[:, a * E:a * E + E]) for a in range(3)])
    for n in sys.argv[1:]:
        P = arm(n); C = [crps_g(Y[j], P[0][:, l], P[1][:, l]) for l in range(4)]; C = [np.where(np.isfinite(cb), c, np.nan) for c in C]; np.savez(os.path.join(SS, f"score_{n}.npz"), C=np.stack(C, 1).astype("f4"))
        print(f"\n== {n}: CRPS change against base, %, [95 % interval]; delays 1, 5, 10, 30 days"); uc = np.concatenate([cols("u", b) for b in ("23-26", "27-30", "32-34")])
        print("MAIN u 23-34 km all zones  ", "  ".join("%+.1f [%+.1f, %+.1f]" % cell(C[l], cb, ZN["all"], uc) for l in range(4)))
        for zn, m in ZN.items():
            for a, v in enumerate(VARS): print(f"{zn:20s} {v} 19-34 ", "  ".join("%+.1f [%+.1f, %+.1f]" % cell(C[l], cb, m, np.arange(a * E, a * E + E)) for l in range(4)), " | delay 1 by band", " ".join("%+.1f" % cell(C[0], cb, m, cols(v, b))[0] for b in BAND))
        q = [(Y[j] - P[0][:, l]) / P[1][:, l] for l in range(4)]; print("90 % band holds u v T, delay 1 / 30:", [[hold(q[l][:, a * E:a * E + E]) for a in range(3)] for l in (0, 3)])
        print("u 23-34 km, delay 1, by block:", " ".join(f"{100 * (np.nansum(C[0][bk[j] == f][:, uc]) / np.nansum(cb[bk[j] == f][:, uc]) - 1):+.1f}" for f in range(6)))
