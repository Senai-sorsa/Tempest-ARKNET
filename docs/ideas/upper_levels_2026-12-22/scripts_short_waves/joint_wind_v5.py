"""Joint wind draw 36-77 km, form of v3 with one repair (s1.194): the nine belt x season cells are blended AFTER each has answered, not before.
v3 blends the covariances and then inverts the blend; its low block is badly conditioned (56-492), so 1 % more of a neighbour next to a belt centre moves the wind by .9-1.2 m/s in .2 deg of latitude.
Here: mean = sum w_k H_k (a - mm_k); leftover noise = one set of random numbers through sum w_k Q_k^(1/2) (symmetric roots; a Cholesky factor of the blend jumped up to 5.6 m/s in .2 deg for one seed), scaled to the variance of sum w_k Q_k; size factor = blend of the cells' quantile curves at one random number, so a fixed seed also changes smoothly. In a pure cell it is the draw that was scored offline.
Same bundle layout (joint_wind_v3.npz / v4.npz), same weights(), same arguments; no rounding of the weights."""
import numpy as np
from joint_wind_v3 import weights, NL, NH, IL, IH
def parts(b, noise=1.0):
    """Per cell: H (9,84,8), symmetric root of Q (9,84,84), variance (9,84)."""
    H, Q, D = [], [], []
    for C in b["C"].astype(float):
        h = np.linalg.solve(C[np.ix_(IL, IL)] + noise * np.eye(2 * NL), C[np.ix_(IL, IH)]).T; q = C[np.ix_(IH, IH)] - h @ C[np.ix_(IL, IH)]; e, U = np.linalg.eigh((q + q.T) / 2); r = (U * np.sqrt(np.maximum(e, 1e-4))) @ U.T; H.append(h); Q.append(r); D.append((r ** 2).sum(1))
    return np.array(H), np.array(Q), np.array(D)
def draw(b, lat, doy, mean_hi, mean36, low, rng, noise=1.0, pre=None):
    """As joint_wind_v3.draw: mean_hi (N,2,n,42), mean36 (N,2,n), low (N,2,n,4) -> (N,2,n,42)."""
    N, _, n, _ = low.shape; w = weights(lat, doy); H, Q, D = pre or parts(b, noise); mm = b["mm"][:, IL].astype(float); k2 = b["k2"].astype(float); out = np.empty(mean_hi.shape)
    for t in range(N):
        a = (low[t] - mean36[t][..., None]).transpose(1, 0, 2).reshape(n, -1); hm = np.tensordot(w[t], H, 1); m = a @ hm.T - np.einsum("k,khl,kl->h", w[t], H, mm)
        k = (w[t] @ k2)[rng.integers(0, k2.shape[1], n)]; r = np.tensordot(w[t], Q, 1); e = rng.standard_normal((n, 2 * NH)) @ r * np.sqrt(w[t] @ D / (r ** 2).sum(0)) * np.sqrt(k)[:, None]
        out[t] = mean_hi[t] + (m + e).reshape(n, 2, NH).transpose(1, 0, 2)
    return out
