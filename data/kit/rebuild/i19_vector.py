"""I19: joint (u, v) energy score per level (wind vector) and of the vector shear between adjacent levels, per height band,
model / Earth-GRAM 2026 ratio, DEV 2022-23 only, ratios only.
Rule (set before the run): PASS if the wind-vector ES ratio is < 1 with a station-block bootstrap 95 % CI below 1 in >= 3 of
the 4 bands (0-1 / 1-5 / 5-12 / 12-18 km). Shear ES reported with the same CI, not gated.
usage: i19_vector.py [model=ra78h_tz1k] [gram=dev_gram26m]"""
import sys, numpy as np
sys.path[:0] = [".", "scripts/global"]
import rebuild_bench as RB
from tempest.profiles.to_heights import HEIGHTS

def es(xu, xv, yu, yv):
    """members (M, L) x2, obs (L,) x2 -> (L,) energy score of the 2-D vector at each level."""
    a = np.hypot(xu - yu, xv - yv).mean(0)
    b = np.hypot(xu[:, None] - xu[None], xv[:, None] - xv[None]).mean((0, 1))
    return a - 0.5 * b

_x = np.random.default_rng(0).standard_normal((50, 1)); _z = np.zeros((50, 1))
assert np.allclose(es(_x, _z, np.zeros(1), np.zeros(1)), np.mean(np.abs(_x)) - 0.5 * np.mean(np.abs(_x - _x.T)))   # 1-D case = CRPS
arm = sys.argv[1] if len(sys.argv) > 1 else "ra78h_tz1k"; gr = sys.argv[2] if len(sys.argv) > 2 else "dev_gram26m"
c, y, _, _ = RB.load(); dev = np.where(c.year.isin([2022, 2023]).to_numpy())[0]; assert not c.year.iloc[dev].isin([2024, 2025, 2026]).any()
mo, g = RB.load_model(arm, c), RB.load_model(gr, c); Hh = np.asarray(HEIGHTS, float); Hm = 0.5 * (Hh[1:] + Hh[:-1])
band = lambda h: np.digitize(h, [1000.5, 5000.5, 12000.5]); names = ["0-1", "1-5", "5-12", "12-18"]
W = np.full((len(dev), 2, 44), np.nan); SH = np.full((len(dev), 2, 43), np.nan)
for i, j in enumerate(dev):
    yu, yv = y["u"][j], y["v"][j]; dz = np.diff(Hh) / 1000
    for k, m in enumerate((mo, g)):
        W[i, k] = es(m["u"][j], m["v"][j], yu, yv)
        SH[i, k] = es(np.diff(m["u"][j]) / dz, np.diff(m["v"][j]) / dz, np.diff(yu) / dz, np.diff(yv) / dz)   # per km
st = c.station.to_numpy()[dev]; S = np.unique(st); rng = np.random.default_rng(19); boot = [rng.choice(len(S), len(S)) for _ in range(1000)]
wins = 0
for lab, X, bb in (("wind vector", W, band(Hh)), ("vector shear", SH, band(Hm))):
    for b in range(4):
        a = np.nanmean(X[:, :, bb == b], 2); ok = np.isfinite(a).all(1)
        ps = np.array([a[ok & (st == x)].sum(0) for x in S]); r = ps[:, 0].sum() / ps[:, 1].sum()
        q = np.percentile([ps[i, 0].sum() / ps[i, 1].sum() for i in boot], [2.5, 97.5])
        if lab == "wind vector" and q[1] < 1: wins += 1
        print(f"{lab:12s} {names[b]:5s} km: ES ratio {r:.3f} CI [{q[0]:.3f}, {q[1]:.3f}]", flush=True)
print(f"{arm} vs {gr}: wind-vector bands won {wins}/4 -> {'PASS' if wins >= 3 else 'FAIL'}; n cases {len(dev)}")
