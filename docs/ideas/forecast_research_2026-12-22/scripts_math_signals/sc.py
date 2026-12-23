"""Common part of s2: 36 even heights, full places, climatology from 2021 truth (place mean shrunk to zone + zone yearly wave)."""
from bal import *
from scipy.fft import dct, idct
E = np.flatnonzero((H >= 500) & (H % 500 == 0)); HE = H[E]
C_ = lambda x: dct(x, axis=-1, norm="ortho")
I_ = lambda x: idct(x, axis=-1, norm="ortho")


def prep(var):
    A, B = loadv(2021, var), loadv(2022, var); la = A["lat"]; ok = np.ones(400, bool)
    for S in (A, B): ok &= np.isfinite(S["sd"]).all((0, 1, 3)) & np.isfinite(S["obs"]).all((0, 2)) & np.isfinite(S["r"]).all((0, 1, 3))
    Z = (np.digitize(np.abs(la), [23.5, 60]) + 3 * (la < 0))[ok]
    for S, y in ((A, 2021), (B, 2022)):
        for k in ("r", "sd", "obs"): S[k] = S[k][..., ok, :][..., E]
        mu = []
        for m in range(1, 13):
            with np.load(f"{os.environ['FC']}/cube_{y}{m:02d}.npz") as z: mu.append(z["mu"][..., VAR[var]].reshape(len(z["valid"]), 10, 400, 44)[:, :, ok][..., E].astype(np.float32))
        S["mu"] = np.concatenate(mu); d = (S["valid"] - S["valid"].astype("datetime64[Y]")) / np.timedelta64(1, "D") * 2 * np.pi / 365.25
        S["X"] = np.c_[np.ones(len(d)), np.cos(d), np.sin(d)]; S["cl"] = np.zeros_like(S["obs"])
    for q in np.unique(Z):
        m = Z == q; w = np.linalg.lstsq(A["X"], A["obs"][:, m].mean(1), rcond=None)[0]; pm = (A["obs"][:, m] - (A["X"] @ w)[:, None]).mean(0) * .85
        for S in (A, B): S["cl"][:, m] = (S["X"] @ w)[:, None] + pm
    for S in (A, B): S["o"] = S["obs"] - S["cl"]; S["s"] = S["r"] + S["o"][:, None]          # truth and served mean as departures from climatology
    return A, B, ok, np.abs(la[ok])
