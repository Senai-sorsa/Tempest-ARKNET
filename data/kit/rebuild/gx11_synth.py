"""GX11 synthetic: interpolating ensemble members between two anchor columns A, B to the midpoint M.
Field = world mean mu + member deviation, both separable GPs: horizontal Matern-3/2 (L_h 20 km), vertical exp (Lz 2 km) on the
44 Tempest heights; truth at M = mu + its own deviation. Methods per member: linear 0.5 (A + B); VP = mean-interp +
anomaly-interp / sqrt(w^2 + (1-w)^2 + 2 w (1-w) rho_AB); simple kriging; kriging + residual GP noise.
Scores: midpoint member sd / true marginal sd, CRPS vs truth M (mean over levels), shear (adjacent-level difference) sd ratio."""
import sys, numpy as np
sys.path.insert(0, ".")
from tempest.profiles.to_heights import HEIGHTS

H = np.asarray(HEIGHTS, float) / 1000.0; NZ = len(H)
Lh, Lz, a_mu, a_dev, m, S = 20.0, 2.0, 0.8, 0.6, 50, 1500

def matern32(d, L):
    r = np.sqrt(3) * np.abs(d) / L
    return (1 + r) * np.exp(-r)

Cz = np.exp(-np.abs(H[:, None] - H[None, :]) / Lz); Lzc = np.linalg.cholesky(Cz + 1e-9 * np.eye(NZ))

def gp3(D, n, rng, amp):
    """n draws of (A, M, B) columns, horizontal positions 0, D/2, D: (n, 3, NZ)."""
    x = np.array([0.0, D / 2, D]); Ch = matern32(x[:, None] - x[None, :], Lh); Lc = np.linalg.cholesky(Ch + 1e-12 * np.eye(3))
    z = rng.standard_normal((n, 3, NZ))
    return amp * np.einsum("ij,njk,lk->nil", Lc, z, Lzc)

def crps_ens(ens, y):
    """ens (m, NZ), y (NZ) -> mean over levels of the fair ensemble CRPS."""
    e1 = np.abs(ens - y).mean(0); mm = ens.shape[0]
    e2 = np.abs(ens[:, None] - ens[None]).sum((0, 1)) / (mm * (mm - 1))
    return float((e1 - 0.5 * e2).mean())

def run(D, rng):
    rho = matern32(D, Lh); rhoM = matern32(D / 2, Lh)
    k = np.linalg.solve(np.array([[1, rho], [rho, 1]]), np.array([rhoM, rhoM]))   # simple-kriging weights (zero-mean GP)
    resid = np.sqrt(max(1 - k @ np.array([rhoM, rhoM]), 0.0))
    vp = 1 / np.sqrt(0.5 + 0.5 * rho)                                         # w = 0.5
    tot = np.sqrt(a_mu ** 2 + a_dev ** 2)
    out = {k_: [[], [], []] for k_ in ("linear", "VP", "kriging", "kriging+noise", "VPK")}
    for _ in range(S):
        mu = gp3(D, 1, rng, a_mu)[0]; dev = gp3(D, m + 1, rng, a_dev); f = mu + dev   # members 0..m-1, truth = row m
        A, B, y = f[:m, 0], f[:m, 2], f[m, 1]
        mA, mB = A.mean(0), B.mean(0)
        noise = gp3(D, m, rng, 1.0)[:, 1] * a_dev * resid   # within-ensemble spread is the deviation part only
        ests = {"linear": 0.5 * (A + B), "VP": 0.5 * (mA + mB) + vp * 0.5 * ((A - mA) + (B - mB)),
                "kriging": k[0] * A + k[1] * B, "kriging+noise": k[0] * A + k[1] * B + noise,
                "VPK": k[0] * mA + k[1] * mB + vp * 0.5 * ((A - mA) + (B - mB))}   # v2: kriged mean + variance-preserving anomaly
        trueM = f[:m, 1]
        for k_, e in ests.items():
            out[k_][0].append(e.std(0, ddof=1) / trueM.std(0, ddof=1))
            out[k_][1].append(crps_ens(e, y))
            out[k_][2].append(np.diff(e, axis=1).std(0, ddof=1) / np.diff(trueM, axis=1).std(0, ddof=1))
    ref = np.array(out["kriging+noise"][1])   # paired SE of the CRPS difference vs kriging+noise
    return {k_: (np.mean(v[0]), np.mean(v[1]), np.mean(v[2]), np.mean(np.array(v[1]) - ref), np.std(np.array(v[1]) - ref) / np.sqrt(S)) for k_, v in out.items()}

if __name__ == "__main__":
    # self-check: VP and kriging+noise must keep the marginal variance in expectation
    rng = np.random.default_rng(0)
    for D in (10.0, 20.0, 40.0, 80.0):
        r = run(D, rng)
        print(f"D {D:4.0f} km (rho_AB {matern32(D, Lh):.3f}):")
        for k_, (sd, c, sh, dc, ce) in r.items():
            print(f"   {k_:14s} midpoint sd ratio {sd:.3f}  CRPS {c:.4f}  vs kriging+noise {dc:+.4f} +- {ce:.4f}  shear sd ratio {sh:.3f}", flush=True)
