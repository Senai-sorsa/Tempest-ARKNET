"""Part 1, cause of the tropical T kinks at 17 and 18 km. Measurement only. b5 + dev-look, |lat| < 25.
Kink = T(z+1) - 2 T(z) + T(z-1). Split the member kink into ensemble-mean and member part; compare variance with balloon kinks; then where the member part comes from: error correlation between neighbouring heights (independent noise per level makes kinks)."""
from co import *
for nm in ("b5", "dev"):
    c, X, tp, ot, oe, B = cases(nm, "a"); m = np.abs(c.lat.to_numpy()) < 25; iz = [int(np.flatnonzero(H == z * 1000)[0]) for z in range(10, 19)]; S = ext(c, tp, 11); So = ext(c, {v: np.repeat(ot[v][:, None], 100, 1) for v in VARS}, 11)
    T = np.concatenate([X["T"][:, :, iz], S["T"]], 2)[m]; X = None; O = B[m, 2]; mu = T.mean(1); k = lambda A, j: A[..., j + 1] - 2 * A[..., j] + A[..., j - 1]
    Tp = np.concatenate([np.repeat(O[:, None, :9], 100, 1), So["T"][m]], 2)
    print(f"\n== {nm} n {m.sum()} tropics: z | mean kink balloon, chain | sd: balloon, chain all, member part, mean part, real-top | median |kink| balloon, chain, ratio | rms err of mean T, member sd")
    for z in range(13, 25):
        j = z - 10; ok = np.isfinite(O[:, j - 1:j + 2]).all(1); o, t, u, p = k(O[ok], j), k(T[ok], j), k(mu[ok], j), k(Tp[ok], j)
        print(f"{z} | {o.mean():+.2f} {t.mean():+.2f} | {o.std():.2f} {t.std():.2f} {(t-u[:,None]).std():.2f} {u.std():.2f} {p.std():.2f} | {np.median(abs(o)):.2f} {np.median(abs(t)):.2f} x{np.median(abs(t))/np.median(abs(o)):.2f} | {np.sqrt(np.mean((mu[ok]-O[ok])[:, j]**2)):.2f} {(T[ok]-mu[ok][:,None])[:,:,j].std():.2f}")
    d = (T - mu[:, None]).reshape(-1, T.shape[2]); e = O - mu
    print("neighbour correlation z,z+1: members|balloon " + " ".join(f"{z}:{np.corrcoef(d[:, z-10], d[:, z-9])[0,1]:.2f}|{pd.Series(e[:, z-10]).corr(pd.Series(e[:, z-9])):.2f}" for z in range(13, 25)))
    print("two apart z,z+2:              " + " ".join(f"{z}:{np.corrcoef(d[:, z-10], d[:, z-8])[0,1]:.2f}|{pd.Series(e[:, z-10]).corr(pd.Series(e[:, z-8])):.2f}" for z in range(13, 24)))
