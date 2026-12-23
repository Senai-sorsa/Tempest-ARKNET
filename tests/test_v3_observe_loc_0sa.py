"""V3 0sa-b (blueprint P1-4): observe_pad height taper (OBS_LOC_Z 10-14 km); loc_z=False is the old 0p1 update."""
import numpy as np

from tempest.calibrate.engmf import hybrid_update
from tempest.output import stack_atmosphere as SA


def _members(H, n=2, m=20, seed=3):
    r = np.random.default_rng(seed)
    base = {"u": 5.0 + 0.002 * H, "v": -2.0 + 0.0005 * H, "T": 290.0 - 0.0065 * H}
    X = {v: base[v][None, None, :] + r.normal(0, 1.0, (n, m, len(H))).cumsum(-1) * 0.3 for v in SA.VARS}
    rd = {v: X[v][:, :, 0].mean(1) + d for v, d in zip(SA.VARS, (1.5, -1.0, 0.6))}
    return X, rd


def test_taper_shape():
    H = np.array([10.0, 5000.0, 10000.0, 12000.0, 14000.0, 18000.0])
    t = SA._height_taper(H, SA.OBS_LOC_Z)[:len(H), 0]
    assert np.allclose(t, [1, 1, 1, 0.5, 0, 0]) and SA._height_taper(H[:3], SA.OBS_LOC_Z) is None
    assert SA.OBS_LOC_Z == (10000.0, 14000.0)


def test_low_grid_bit_for_bit_and_old_path_pinned():
    H = np.array([10.0, 500.0, 1500.0, 3000.0, 8000.0])
    X, rd = _members(H)
    a, b = SA.observe_pad(X, rd, heights=H), SA.observe_pad(X, rd, heights=H, loc_z=False)
    assert all(np.array_equal(a[v], b[v]) for v in SA.VARS)            # all heights below 10 km: taper is None


def test_taper_matches_judge_arm():
    H = np.array([10.0, 500.0, 1500.0, 5000.0, 11000.0, 13000.0, 16000.0])
    X, rd = _members(H)
    new, old = SA.observe_pad(X, rd, heights=H), SA.observe_pad(X, rd, heights=H, loc_z=False)
    nh = len(H)
    a = np.tile(np.where(H <= SA.OBS_Z[0], 1.0, np.where(H >= SA.OBS_Z[1], 0.0,
                0.5 * (1 + np.cos(np.pi * (H - SA.OBS_Z[0]) / (SA.OBS_Z[1] - SA.OBS_Z[0]))))), 3)
    lc = SA._height_taper(H, SA.OBS_LOC_Z)
    for i in range(2):
        y = np.array([rd[v][i] for v in SA.VARS])
        Z = hybrid_update(np.concatenate([X[v][i] for v in SA.VARS], 1), [0, nh, 2 * nh], y, SA.OBS_SD, SA.OBS_BETA,
                          np.random.default_rng([i, 14]), a, loc=lc)
        for k, v in enumerate(SA.VARS):
            assert np.allclose(new[v][i], Z[:, k * nh:(k + 1) * nh])
    for v in SA.VARS:
        assert np.allclose(new[v][:, :, -1], X[v][:, :, -1])               # 16 km: no update with the taper
        assert not np.allclose(old[v][:, :, -1], X[v][:, :, -1])           # the old update moves it
