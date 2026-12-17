"""V3 0sa (blueprint P1-4): Gaspari-Cohn vertical localisation for the opt-in pad update (stack_atmosphere.observe_pad).

observe_pad runs tempest.calibrate.engmf.hybrid_update with loc=None. The V3-14 fit (B5 2021) picked Lz = inf from a
Gaussian taper grid, but it scored only 0-1 km; localisation acts mainly aloft. Here every u / v / T x band cell
(0-18 km, L.compare) is scored.
Arms: the production update (beta OBS_BETA, blend OBS_Z, OBS_SD, loc None) vs the same update with a Gaspari-Cohn taper
(half-width c = 1500 / 3000 / 6000 m, distance from the 10 m observed level).
Rule (set before): pick c on FIT B5 2021 (the most cells better with CI < 0 and none worse; ties -> larger c). No c
qualifies -> FAIL. Then DEV 2022-23 once: PASS if no cell is worse (CI > 0) and >= 1 cell is better -> opt-in
stack_atmosphere.OBS_LOC_C. Else FAIL (loc None stays).
    python -I scripts/global/v3_14_loc_0sa.py"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
os.chdir(ROOT)
import numpy as np
import v3_10_lowwind as L
import v3_14_engmf as E14
from tempest.calibrate.engmf import hybrid_update
from tempest.output.stack_atmosphere import OBS_BETA, OBS_SD, OBS_Z

H, V = L.H, L.V
NH = len(H)
OBS = [0, NH, 2 * NH]
A = np.tile(np.where(H <= OBS_Z[0], 1.0, np.where(H >= OBS_Z[1], 0.0,
                                                   0.5 * (1 + np.cos(np.pi * (H - OBS_Z[0]) / (OBS_Z[1] - OBS_Z[0]))))), 3)
C_GRID = (1500.0, 3000.0, 6000.0)
if os.environ.get("LOC_CUT"):          # 0sa-b variant: taper 1 below z1, cosine to 0 at z2 (km pairs "8:12,10:14,5:12")
    C_GRID = tuple(tuple(1e3 * float(x) for x in pr.split(":")) for pr in os.environ["LOC_CUT"].split(","))


def gaspari_cohn(d, c):
    """Gaspari & Cohn 1999 eq. 4.10, half-width c (support 2c); d >= 0."""
    r = np.abs(np.asarray(d, float)) / c
    f = np.zeros_like(r)
    a, b = r <= 1, (r > 1) & (r < 2)
    x = r[a]
    f[a] = -0.25 * x**5 + 0.5 * x**4 + 0.625 * x**3 - 5 / 3 * x**2 + 1
    x = r[b]
    f[b] = x**5 / 12 - 0.5 * x**4 + 0.625 * x**3 + 5 / 3 * x**2 - 5 * x + 4 - 2 / (3 * x)
    return f


def loc_for(c):
    if c is None:
        return None
    if isinstance(c, tuple):
        z1, z2 = c
        t = np.where(H <= z1, 1.0, np.where(H >= z2, 0.0, 0.5 * (1 + np.cos(np.pi * (H - z1) / (z2 - z1)))))
    else:
        t = gaspari_cohn(H - H[0], c)
    return np.tile(t, 3)[:, None] * np.ones((1, 3))


def arm(F, y, c):
    lc = loc_for(c)
    return E14.run(F, y, lambda X, yi, g: hybrid_update(X, OBS, yi, OBS_SD, OBS_BETA, g, A, loc=lc))


def selftest():
    assert abs(gaspari_cohn(0.0, 1.0) - 1) < 1e-12 and gaspari_cohn(2.0, 1.0) == 0 and gaspari_cohn(5.0, 1.0) == 0
    g = gaspari_cohn(np.linspace(0, 2, 2001), 1.0)
    assert np.all(np.diff(g) <= 1e-12) and abs(gaspari_cohn(1.0, 1.0) - 0.2083333) < 1e-6   # 5/24 at r = 1
    print("selftest ok", flush=True)


def main():
    selftest()
    B = "data/kit/rebuild/"
    cb, rb, clb, yb = L.load(B + "b5_gx22le_s100.npz", B + "b5_clim.npz", B + "b5_truth.npz", B + "b5_cases.csv", (2021,))
    assert cb.year.max() <= 2021
    Fb = L.final(rb, clb); ys = E14.unobs(yb); st = cb.station.to_numpy()
    print(f"== FIT B5 2021: {len(cb)} cases", flush=True)
    base = arm(Fb, yb, None)
    pick = None
    for c in C_GRID:
        better, worse = L.compare(base, arm(Fb, yb, c), ys, st, f"FIT taper {c} m vs loc None")
        print(f"  c {c}: better {len(better)} worse {len(worse)}", flush=True)
        if not worse and better and (pick is None or len(better) >= pick[1]):
            pick = (c, len(better))
    if pick is None:
        print("\nRULE FAIL: no c on FIT has better cells without worse ones -> loc None stays", flush=True)
        return
    c = pick[0]
    print(f"\nchosen c {c} m", flush=True)
    D = "data/kit/cmp/"
    cd, raw, C, y = L.load(D + "cmp_v2raw.npz", D + "cmp_clim.npz", D + "cmp_truth.npz", D + "cmp_cases.csv", (2022, 2023))
    assert set(cd.year) <= {2022, 2023}
    F = L.final(raw, C); ys = E14.unobs(y); st = cd.station.to_numpy()
    better, worse = L.compare(arm(F, y, None), arm(F, y, c), ys, st, f"DEV taper {c} m vs loc None")
    ok = bool(better) and not worse
    print(f"\nRULE {'PASS' if ok else 'FAIL'}: DEV better {better} worse {worse}", flush=True)


if __name__ == "__main__":
    main()
