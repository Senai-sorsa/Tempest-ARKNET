"""V3 s1.43 (2026-12-18): member tropopause warp, training-free and opt-in (P-02 v2 rebuilt as an overlay).
Per member: kink height zk = level in 5-17 km with the largest drop of lapse (1 km below minus 1 km above). The source height map
z_src(z) = z + b r(z) + A sin(pi (z - zk) / D) on |z - zk| < D (zero displacement at zk, stretch 1 + A pi / D at zk, so the transition
is squeezed) with r = 1 on zk +- D and a linear ramp to 0 at 2.5 km and 18 km (b > 0 moves the tropopause down). T is warped in
dry-static form (T + g z / cp), u and v with it; below 2.5 km and from 18 km nothing changes; stretch is checked inside [0.20, 2.50].
A and b are fitted on b5 (2019-21) members vs sonde: kink ratio to 1, tropopause height bias to 0.
Usage (repo root): python scripts/global/v3_trop_warp.py BASE [--A 100 --b 200] [--out NAME]   (no --A/--b: grid fit on b5)
  writes data/kit/rebuild/<NAME or BASE_twA{A}b{b}>.npz (dev layout); score with v3_e_score.py.   --test: self-check only."""
import os, sys
ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import numpy as np
import pandas as pd

GCP = 9.80665 / 1004.0
Z0, Z1, D = 2500.0, 18000.0, 2000.0


def kink(T, H):
    """T (..., L) -> (kink height zk (...), kink size K/km (...)); NaN where no 5-17 km level is usable."""
    i = np.flatnonzero((H >= 5000) & (H <= 17000))
    zb = H[i] - 1000.0; za = H[i] + 1000.0
    lap_b = (_at(T, H, zb) - T[..., i]) / 1.0      # K per km over the 1 km below
    lap_a = (T[..., i] - _at(T, H, za)) / 1.0
    jump = lap_b - lap_a
    ok = np.isfinite(jump).any(-1)
    j = np.argmax(np.where(np.isfinite(jump), jump, -np.inf), -1)
    zk = np.where(ok, H[i][j], np.nan)
    return zk, np.where(ok, np.take_along_axis(jump, j[..., None], -1)[..., 0], np.nan)


def _at(T, H, z):
    """values at heights z that lie on the grid H (the 2.5-18 km grid is 500 m, so zk +- 1 km is a grid level)."""
    idx = np.searchsorted(H, z); assert np.allclose(H[idx], z)
    return T[..., idx]


def zsrc(H, zk, A, b):
    """(n,) kink heights -> (n, L) source heights; rows with NaN zk get the identity."""
    z = H[None, :]; k = np.where(np.isfinite(zk), zk, 0.5 * (Z0 + Z1))[:, None]
    r = np.clip(np.minimum((z - Z0) / np.maximum(k - D - Z0, 1.0), (Z1 - z) / np.maximum(Z1 - k - D, 1.0)), 0.0, 1.0)
    s = np.where(np.abs(z - k) < D, A * np.sin(np.pi * (z - k) / D), 0.0)
    out = z + b * r + s
    return np.where(np.isfinite(zk)[:, None], out, z)


def apply(u, v, T, H, A, b):
    """(n, M, L) members -> warped copies (u, v, T); T in K."""
    n, M, L = T.shape
    zk, _ = kink(T, H)
    zs = zsrc(H, zk.reshape(-1), A, b)
    st = np.diff(zs, axis=1) / np.diff(H)[None, :]
    assert st.min() >= 0.2 and st.max() <= 2.5, (st.min(), st.max())
    th = (T + GCP * H).reshape(-1, L); uu = u.reshape(-1, L); vv = v.reshape(-1, L)
    o = [np.empty_like(a) for a in (uu, vv, th)]
    for r in range(th.shape[0]):
        for a, w in zip((uu, vv, th), o):
            ok = np.isfinite(a[r])
            w[r] = np.interp(zs[r], H[ok], a[r][ok]) if ok.sum() >= 2 else a[r]
            w[r][~ok] = np.nan
    uw, vw, tw = (x.reshape(n, M, L) for x in o)
    return uw, vw, tw - GCP * H


def stats(T, Y, H):
    """members (n, M, L), truth (n, L) -> kink ratio member / truth, zt bias m (rebuild_user_score.trop), superadiabatic share 2.5-18 km."""
    import rebuild_user_score as US
    _, km = kink(T, H); _, ky = kink(Y[:, None, :], H)
    zt = US.trop(T); zy = US.trop(Y[:, None, :])[:, 0]
    q = H >= Z0
    lap = -np.diff(T[..., q], axis=-1) / np.diff(H[q]) * 1000
    return np.nanmean(km) / np.nanmean(ky), np.nanmean(np.nanmean(zt, 1) - zy), np.nanmean(lap > 9.77)


def selftest():
    H = np.array([10.0, 500, 1000, 2000] + list(range(2500, 18001, 500)))
    T = np.where(H < 11000, 288 - 6.5e-3 * H, 288 - 6.5e-3 * 11000)[None, None, :] + np.zeros((3, 2, 1))
    u = (H / 1000.0)[None, None, :] + np.zeros((3, 2, 1)); v = u.copy()
    uw, vw, tw = apply(u, v, T, H, 0.0, 0.0)
    assert np.allclose(tw, T) and np.allclose(uw, u)                       # A = b = 0 is the identity
    zk, kk = kink(T, H); assert np.allclose(zk, 11000) and np.allclose(kk, 6.5)
    uw, vw, tw = apply(u, v, T, H, 150.0, 300.0)
    assert np.allclose(tw[..., H < Z0], T[..., H < Z0]) and np.allclose(tw[..., -1], T[..., -1])   # nothing below 2.5 km or at 18 km
    assert np.allclose(uw[..., H < Z0], u[..., H < Z0])
    assert np.nanmax(tw) <= T.max() + 1e-9 and np.nanmin(tw) >= T.min() - 1e-9 - GCP * 1000   # dry-static warp stays near the source range
    zs = zsrc(H, np.array([11000.0]), 0.0, 300.0)
    assert np.isclose(zs[0, H == 11000][0], 11300.0)                     # b moves the source up -> the feature appears lower
    assert np.allclose(zsrc(H, np.array([np.nan]), 150.0, 300.0), H[None, :])
    print("v3_trop_warp selftest ok")


def main():
    selftest()
    if "--test" in sys.argv or len(sys.argv) < 2:
        return
    import rebuild_bench as RB, earthgram_global as EG
    base = sys.argv[1]; H = EG.heights().astype(float)
    cb = pd.read_csv(os.path.join(RB.OUT, "b5_cases.csv")); assert cb.year.max() <= 2021
    zb = np.load(os.path.join(RB.OUT, f"b5_{base}.npz")); yb = np.load(os.path.join(RB.OUT, "b5_truth.npz"))
    assert list(zb["case"]) == cb.case.tolist() == list(yb["case"])
    Tb = zb["T"].astype(float); Yb = yb["T"].astype(float)
    if "--A" in sys.argv:
        A = float(sys.argv[sys.argv.index("--A") + 1]); b = float(sys.argv[sys.argv.index("--b") + 1])
    else:
        best = None
        for A in [0.0, 50.0, 100.0, 150.0, 200.0]:
            for b in [0.0, 100.0, 200.0, 300.0]:
                _, _, tw = apply(zb["u"].astype(float), zb["v"].astype(float), Tb, H, A, b)
                kr, zbias, sa = stats(tw, Yb, H)
                cost = abs(kr - 1) / 0.05 + abs(zbias) / 100.0
                print(f"b5 fit A {A:.0f} b {b:.0f}: kink ratio {kr:.3f}, zt bias {zbias:+.0f} m, superadiabatic {sa:.4f}, cost {cost:.2f}", flush=True)
                if best is None or cost < best[0]:
                    best = (cost, A, b)
        _, A, b = best
        print(f"b5 fit chosen A {A:.0f} b {b:.0f}")
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else f"{base}_twA{A:.0f}b{b:.0f}"
    c = pd.read_csv(RB.CASES)
    z = np.load(os.path.join(RB.OUT, base + ".npz")); assert list(z["case"]) == c.case.tolist()
    f = os.path.join(RB.OUT, out + ".npz"); assert not os.path.exists(f), f"{f} exists (new tag needed)"
    T = z["T"].astype(float)
    uw, vw, tw = apply(z["u"].astype(float), z["v"].astype(float), T, H, A, b)
    np.savez_compressed(f, case=z["case"], u=uw.astype(z["u"].dtype), v=vw.astype(z["v"].dtype), T=tw.astype(z["T"].dtype))
    dev = c.year.isin([2022, 2023]).to_numpy()
    y = np.load(os.path.join(RB.OUT, "dev_truth.npz"))["T"].astype(float)
    k0 = stats(T[dev], y[dev], H); k1 = stats(tw[dev], y[dev], H)
    print(f"wrote {f}: A {A:.0f} b {b:.0f}; DEV kink ratio {k0[0]:.3f} -> {k1[0]:.3f}, zt bias {k0[1]:+.0f} -> {k1[1]:+.0f} m, "
          f"superadiabatic share 2.5-18 km {k0[2]:.4f} -> {k1[2]:.4f}; max |dT| below 2.5 km {np.nanmax(np.abs(tw - T)[..., H < Z0]):.2e}")


if __name__ == "__main__":
    main()
