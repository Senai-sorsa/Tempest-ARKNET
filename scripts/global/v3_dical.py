"""V3 s1.52 (2026-12-18): DI-Cal v2, one-sided spread inflation below 2.5 km by distribution shift, training-free and opt-in.
Per variable v (u, v, T): members x -> mu + a (x - mu), a = 1 + taper(z) (a0 - 1 + beta * |mu - mu_clim| / sd_clim), a0 >= 1, beta >= 0
(so the spread is never shrunk), taper 1 below 1.5 km, linear to 0 at 2.5 km. mu, mu_clim, sd_clim per case and level (members /
station climatology ensemble dev_clim.npz). a0, beta grid-fitted per variable on one DEV year (CRPS below 2.5 km) and applied to the
other (2022 fit -> 2023, 2023 fit -> 2022): the written arm is fully cross-fitted. dpd is not on the bench (u, v, T only), so the
log1p(dpd) branch is not built here.
Usage (repo root): python scripts/global/v3_dical.py BASE [--vars T] [--out NAME]   -> data/kit/rebuild/<NAME or BASE_dical>.npz; --test self-check."""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np
import pandas as pd

A0 = [1.0, 1.03, 1.06, 1.1, 1.15, 1.2]
BETA = [0.0, 0.05, 0.1, 0.2, 0.3]


def taper(H):
    return np.clip((2500.0 - H) / 1000.0, 0.0, 1.0)


def inflate(x, xc, H, a0, beta):
    """x members (n, M, L), xc climatology ensemble (n, Mc, L) -> inflated copy; a >= 1 everywhere."""
    assert a0 >= 1 and beta >= 0
    mu = np.nanmean(x, 1, keepdims=True)
    sd = np.maximum(np.nan_to_num(np.nanstd(xc, 1, keepdims=True)), 0.1)   # some stations have a near-constant climatology ensemble
    shift = np.clip(np.nan_to_num(np.abs(mu - np.nanmean(xc, 1, keepdims=True)) / sd), 0.0, 2.0)
    a = 1.0 + taper(H) * (a0 - 1.0 + beta * shift)
    return mu + a * (x - mu)


def cov90(x, y):
    lo, hi = np.nanquantile(x, [0.05, 0.95], axis=1)
    c = ((y >= lo) & (y <= hi)).astype(float); c[~np.isfinite(y)] = np.nan
    return c


def fitv(x, xc, y, H):
    """-> (a0, beta) minimising mean CRPS on levels below 2.5 km."""
    import earthgram_global as EG
    q = H < 2500
    best = None
    for a0 in A0:
        for b in BETA:
            s = np.nanmean(EG.crps(inflate(x[..., q], xc[..., q], H[q], a0, b), y[:, q]))
            if best is None or s < best[0]:
                best = (s, a0, b)
    return best[1], best[2]


def selftest():
    rng = np.random.default_rng(0)
    H = np.array([10.0, 1000, 2000, 3000])
    x = rng.normal(0, 1, (50, 40, 4)); xc = rng.normal(0, 1, (50, 60, 4))
    assert np.allclose(inflate(x, xc, H, 1.0, 0.0), x)                     # a0 = 1, beta = 0: identity
    w = inflate(x, xc, H, 1.2, 0.1)
    assert np.allclose(w[..., 3], x[..., 3])                                # nothing at or above 2.5 km
    assert np.allclose(w.mean(1), x.mean(1))                                # member mean kept
    assert (w.std(1)[:, :3] >= x.std(1)[:, :3] - 1e-12).all()               # one-sided: spread never shrinks
    assert np.allclose(w.std(1)[:, 0] / x.std(1)[:, 0] >= 1.2 - 1e-9, True)
    xc0 = xc.copy(); xc0[0] = 5.0                                           # constant climatology: shift capped, no blow-up
    assert np.abs(inflate(x, xc0, H, 1.0, 0.3) - x).max() < 10
    y = rng.normal(0, 2, (50, 4))                                           # truth wider than members -> fit inflates
    a0, b = fitv(x, xc, y, H); assert a0 > 1 or b > 0
    print("v3_dical selftest ok")


def main():
    selftest()
    if "--test" in sys.argv or len(sys.argv) < 2:
        return
    import rebuild_bench as RB, earthgram_global as EG
    base = sys.argv[1]; H = EG.heights().astype(float)
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else f"{base}_dical"
    c = pd.read_csv(RB.CASES)
    z = np.load(os.path.join(RB.OUT, base + ".npz")); assert list(z["case"]) == c.case.tolist()
    y = np.load(os.path.join(RB.OUT, "dev_truth.npz")); cl = np.load(os.path.join(RB.OUT, "dev_clim.npz"))
    assert list(y["case"]) == list(cl["case"]) == c.case.tolist()
    f = os.path.join(RB.OUT, out + ".npz"); assert not os.path.exists(f), f"{f} exists (new tag needed)"
    yr = c.year.to_numpy()   # the case list also has locked 2024 rows: only 2022 / 2023 rows are read or changed
    res = {}
    vs = sys.argv[sys.argv.index("--vars") + 1].split(",") if "--vars" in sys.argv else ["u", "v", "T"]
    for v in ("u", "v", "T"):
        x = z[v].astype(float); xc = cl[v].astype(float); w = x.copy()
        if v not in vs:
            res[v] = z[v]; continue
        t = np.where(np.isin(yr, [2022, 2023])[:, None], y[v], np.nan).astype(float)
        for fy, jy in [(2022, 2023), (2023, 2022)]:
            fs, js = yr == fy, yr == jy
            a0, b = fitv(x[fs], xc[fs], t[fs], H)
            w[js] = inflate(x[js], xc[js], H, a0, b)
            c0, c1 = cov90(x[js], t[js]), cov90(w[js], t[js])
            for lo, hi in [(0, 1000), (1000, 2500)]:
                q = (H >= lo) & (H < hi)
                print(f"{v} fit {fy} judge {jy}: a0 {a0} beta {b}; cov90 {lo / 1000:g}-{hi / 1000:g} km {np.nanmean(c0[:, q]):.3f} -> {np.nanmean(c1[:, q]):.3f}", flush=True)
        res[v] = w.astype(z[v].dtype)
    np.savez_compressed(f, case=z["case"], **res)
    print(f"wrote {f} (cross-fitted 2022 <-> 2023)")


if __name__ == "__main__":
    main()
