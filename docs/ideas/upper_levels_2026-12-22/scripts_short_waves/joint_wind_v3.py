"""Third form: carried to 77 km, no fade at 64-68 km, spikes left out of the fit, links above 70 km by distance (w13_top.py; bundle joint_wind_v3.npz, hi 36..77, C (9,92,92)). Above 77 km hold the 77 km departure. Second form of joint_wind.py (s1.182): no jump at the equator, finer weight rounding (z1_equator.py). Joint wind draw 36-64 km (numpy only). Bundle joint_wind.npz: lo (28..34 km, step 2), hi (36..64, step 1), C (9,66,66) covariance of [u lo, u hi, v lo, v hi] departures
from the served mean (belt x season, belts <25 / 25-50 / >50 deg, seasons winter / summer / Apr+Oct of the own half of the globe), mm (9,66) mean departure (0 at hi), k2 (9,199) size factors squared.
weights(): straight-line change with |lat| between belt centres and with the month between mid-seasons, so nothing jumps at a border."""
import numpy as np
LATC = np.array([15., 37.5, 62.5]); NL, NH = 4, 42; IL = np.r_[0:NL, NL + NH:2 * NL + NH]; IH = np.r_[NL:NL + NH, 2 * NL + NH:2 * (NL + NH)]
def weights(lat, doy):
    """(N,9) weights of the cells, rows sum to 1."""
    a = np.clip(np.abs(lat), LATC[0], LATC[-1]); wb = np.stack([np.interp(a, LATC, np.eye(3)[b]) for b in range(3)], 1)
    p = np.clip(.5 + np.asarray(lat, float) / (2 * LATC[0]), 0, 1)[:, None]   # share of the northern calendar: both halves mix within 15 deg, no jump at the equator
    m = np.asarray(doy, float) / 30.44 % 12                                      # 0.5 = mid January
    xs = np.array([-2.5, .5, 3.5, 6.5, 9.5, 12.5]); ps = np.array([2, 0, 2, 1, 2, 0]); sw = lambda m: np.stack([np.interp(m, xs, (ps == s).astype(float)) for s in range(3)], 1); ws = p * sw(m) + (1 - p) * sw((m + 6) % 12)
    return (wb[:, :, None] * ws[:, None]).reshape(len(a), 9)
def draw(b, lat, doy, mean_hi, mean36, low, rng, noise=1.0, groups=None):
    """mean_hi (N,2,n,42) each member's served mean wind; mean36 (N,2,n) its value at 36 km; low (N,2,n,4) the member's own wind at 28,30,32,34 km. Returns (N,2,n,42)."""
    N, _, n, _ = low.shape; w = weights(lat, doy); out = np.empty_like(mean_hi); q = np.round(w, 3 if groups is None else groups); q /= q.sum(1, keepdims=True); U, iv = np.unique(q, axis=0, return_inverse=True); iv = iv.ravel()
    for j, wj in enumerate(U):
        t = np.where(iv == j)[0]; C = np.tensordot(wj, b["C"].astype(float), 1); mm = wj @ b["mm"]
        H = C[np.ix_(IH, IL)] @ np.linalg.inv(C[np.ix_(IL, IL)] + noise * np.eye(2 * NL)); Q = C[np.ix_(IH, IH)] - H @ C[np.ix_(IL, IH)]; Q = (Q + Q.T) / 2 + 1e-4 * np.eye(2 * NH)
        A = (low - mean36[..., None])[t].transpose(0, 2, 1, 3).reshape(len(t), n, -1) - mm[IL]; c = rng.choice(9, (len(t), n), p=wj); k = b["k2"][c, rng.integers(0, b["k2"].shape[1], (len(t), n))]
        e = rng.standard_normal((len(t), n, 2 * NH)) @ np.linalg.cholesky(Q).T * np.sqrt(k)[..., None]
        out[t] = mean_hi[t] + (A @ H.T + e).reshape(len(t), n, 2, NH).transpose(0, 2, 1, 3)
    return out
