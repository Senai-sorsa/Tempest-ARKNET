"""H10 (MASTER_PLAN §4.3b, OPEN-06): vertical power-spectrum scorer for bench arms against the DEV 2022-23 balloons.

On the bench's uniform 500 m part (2.0-18.0 km, 33 heights, native: no interpolation), each profile is linearly detrended,
Hann-windowed and Fourier transformed. Mean power per vertical wavelength band, model members (all cases x members) over
balloons (all cases): 1 = the right amount of variability at that scale; < 1 = too smooth, > 1 = too noisy.
Only cases where the balloon and the arm are finite at all 33 heights are used. 2024 rows are never read.
    python scripts/global/h10_spectra.py t46c_wind_half t59h_balloon_uv_tbank dev_gram dev_gram24m
"""
import os, sys
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import earthgram_global as EG
import rebuild_bench as RB

DZ = 500.0
BANDS = [(8000, 16001), (3000, 8000), (1000, 3000)]        # vertical wavelength (m)


def psd(x):
    """x (..., n) profiles on a uniform grid -> (..., n // 2 + 1) power, linear trend removed, Hann window."""
    n = x.shape[-1]
    t = np.arange(n) - (n - 1) / 2
    a = x.mean(-1, keepdims=True)
    b = (x * t).sum(-1, keepdims=True) / (t * t).sum()
    return np.abs(np.fft.rfft((x - a - b * t) * np.hanning(n), axis=-1)) ** 2


def main(arms):
    c = pd.read_csv(RB.CASES)
    z = np.load(os.path.join(RB.OUT, "dev_truth.npz")); assert list(z["case"]) == c.case.tolist()
    H = EG.heights()
    j = np.flatnonzero(H >= 2000)
    assert np.allclose(np.diff(H[j]), DZ) and len(j) == 33
    dev = c.year.isin([2022, 2023]).to_numpy()
    lam = np.r_[np.inf, len(j) * DZ / np.arange(1, len(j) // 2 + 1)]   # wavelength per rfft bin
    rows = []
    for a in arms:
        m = RB.load_model(a, c)
        for v in EG.VARS:
            y, x = z[v][:, j].astype(float), m[v][:, :, j]
            ok = dev & np.isfinite(y).all(1) & np.isfinite(x).all((1, 2))
            po, pm = psd(y[ok]).mean(0), psd(x[ok]).mean((0, 1))
            r = dict(arm=a, var=v, n=int(ok.sum()))
            for lo, hi in BANDS:
                k = (lam >= lo) & (lam < hi)
                r[f"{lo / 1000:g}-{hi // 1000} km"] = pm[k].sum() / po[k].sum()
            rows.append(r)
    df = pd.DataFrame(rows)
    print("power ratio model / balloon by vertical wavelength, 2-18 km, DEV 2022-23 (1 ideal; < 1 too smooth):")
    print(df.to_string(index=False, float_format="%.3f"))
    return df


if __name__ == "__main__":
    _x = np.random.default_rng(0).normal(size=(4000, 33))
    _p = psd(_x).mean(0)[2:]; assert _p.std() / _p.mean() < 0.1         # white noise -> flat spectrum
    main(sys.argv[1:] or ["t46c_wind_half", "t59h_balloon_uv_tbank", "dev_gram", "dev_gram24m"])
