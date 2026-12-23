"""PX4 (2026-12-09, value probe after PX3 0j0): is the missing 12-18 km / troposphere coupling worth score?
Per variable and per 12-18 km level j: member deviation d_j = beta_j D + e_j, where D = the member's deviation averaged over a source
band (u, v: 5-12 km; T: 1-5 km, the largest PX3 deficits). New d'_j = a_j e_j + g_j D with g_j set so corr(d'_j, D) equals the
obs-residual corr(r_j, R) and a_j so var(d'_j) = var(d_j). Ensemble mean and per-level member variance are unchanged.
All coefficients are fit on B5 (<= 2021 cases) only; the transform is applied to every case of the S2 bench and saved as
data/kit/rebuild/px4_s2c.npz for scoring on DEV 2022-23 with dev_vs.py.
Rule (set before): worth a model-side route if vario u / v / T or a 12-18 km CRPS cell is >= 0.3 pt better (block CI < 0) and no
cell is > 0.3 pt worse (CI > 0). Read-only on inputs, CPU; fit <= 2021, score DEV only, no 2024-26 data."""
import os, sys
import numpy as np
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
from tempest.profiles.to_heights import HEIGHTS
H = np.asarray(HEIGHTS, float); K = "data/kit/rebuild/"
UP = np.flatnonzero((H >= float(os.environ.get("PX4_UPLO", 12000))) & (H <= 18000))   # variant 2 (0j1): PX4_UPLO=14000 keeps the 12-14 km jet levels as they are
SRC = {"u": (H >= 5000) & (H < 12000), "v": (H >= 5000) & (H < 12000), "T": (H >= 1000) & (H < 5000)}
MODEL = os.environ.get("PX4_MODEL", "s2_gx19b_i17c")


def fit(X, Y, src):
    """X (n, M, L) members, Y (n, L) obs (fit side) -> {j: (beta, a, g)} for j in UP."""
    m = np.nanmean(X, 1); d = X - m[:, None]; r = Y - m
    D = np.nanmean(d[..., src], 2); R = np.nanmean(r[:, src], 1)
    co = {}
    for j in UP:
        k = np.isfinite(d[..., j]).all(1) & np.isfinite(D).all(1) & np.isfinite(r[:, j]) & np.isfinite(R)
        dj, Dk = d[k, :, j].ravel(), D[k].ravel()
        s2, sd2, c = Dk.var(), dj.var(), np.mean(dj * Dk)
        rho = np.corrcoef(r[k, j], R[k])[0, 1]
        beta = c / s2; se2 = sd2 - c * c / s2
        g = rho * np.sqrt(sd2 * s2) / s2
        a = np.sqrt(max(sd2 - g * g * s2, 0.0) / se2)
        co[j] = (beta, a, g)
    return co


def apply(X, src, co):
    X = X.copy(); m = np.nanmean(X, 1, keepdims=True); d = X - m; D = np.nanmean(d[..., src], 2)
    for j, (beta, a, g) in co.items():
        e = d[..., j] - beta * D
        X[..., j] = m[:, 0, j][:, None] + a * e + g * D
    return X


def main():
    rng = np.random.default_rng(0)
    # selfcheck: if obs corr equals member corr, the transform is the identity (a = 1, g = beta)
    n, M = 20000, 8; Z = rng.normal(size=(n, M + 1, 44)); Z[..., UP] += 0.5 * Z[..., SRC["u"]].mean(-1, keepdims=True)
    co = fit(Z[:, :M], Z[:, M], SRC["u"])
    assert all(abs(a - 1) < 0.1 and abs(g - b) < 0.1 for b, a, g in co.values()), co
    Xt = apply(Z[:, :M], SRC["u"], co); assert np.allclose(Xt.mean(1), Z[:, :M].mean(1))
    zb, tb, zs = np.load(K + f"b5_{MODEL}.npz"), np.load(K + "b5_truth.npz"), np.load(K + f"{MODEL}.npz")
    assert list(zb["case"]) == list(tb["case"]) and max(int(s.split("|")[1][:4]) for s in tb["case"]) <= 2021
    out = {"case": zs["case"]}
    yr = np.array([s.split("|")[1][:4] for s in tb["case"]])
    fy = os.environ.get("PX4_FITYRS")   # 0j3 robustness, opt-in: e.g. "2019,2020"; unset = all B5 years (as before)
    sel = np.isin(yr, fy.split(",")) if fy else np.ones(len(yr), bool)
    for v in ("u", "v", "T"):
        co = fit(zb[v][sel].astype(float), tb[v][sel].astype(float), SRC[v])
        if fy:   # compare with an independent fit on the left-out B5 years
            co2 = fit(zb[v][~sel].astype(float), tb[v][~sel].astype(float), SRC[v])
            print(v, "max |g fit - g left-out| =", f"{max(abs(co[j][2] - co2[j][2]) for j in UP):.3f}", "max |a diff| =", f"{max(abs(co[j][1] - co2[j][1]) for j in UP):.3f}")
        print(v, "beta / a / g at", ", ".join(f"{H[j] / 1000:.1f} km {b:+.2f} / {a:.2f} / {g:+.2f}" for j, (b, a, g) in list(co.items())[::4]))
        Xn = apply(zs[v].astype(float), SRC[v], co)
        assert np.allclose(np.nanmean(Xn, 1), np.nanmean(zs[v].astype(float), 1), atol=1e-4)
        out[v] = Xn.astype(np.float32)
    f_ = K + "px4_s2c" + os.environ.get("PX4_TAG", "") + ".npz"; np.savez(f_, **out); print("wrote", f_)


if __name__ == "__main__":
    main()
