"""tempest.output.v3_post: mean-swap algebra, and runtime == the adopted bench file (skipped without the local bench files)."""
import os
import numpy as np
import pytest
from tempest.output import v3_post as VP


def test_meanswap_keeps_first_seed_deviations():
    rng = np.random.default_rng(0)
    s = [{v: rng.normal(size=(3, 5, 4)).astype(np.float32) for v in VP.VARS} for _ in range(3)]
    r = VP.meanswap(s)
    for v in VP.VARS:
        mu = np.mean([x[v].astype(float).mean(1) for x in s], 0)
        assert np.allclose(r[v].mean(1), mu, atol=1e-6)
        assert np.allclose(r[v] - r[v].mean(1, keepdims=True), s[0][v] - s[0][v].mean(1, keepdims=True), atol=1e-5)


@pytest.mark.skipif(not os.path.exists(os.path.join(VP.KIT, "lr4nf4k_msw3a_lqm70s50_sshigh_uv.npz")), reason="local bench files absent")
def test_runtime_equals_bench():
    VP._test()


def test_lat_table_uses_lat_classes_and_missing_class_fails():
    import pandas as pd
    H = VP.heights(); M = 4
    cases = pd.DataFrame(dict(lat=[5.0, 45.0], lon=[0.0, 0.0], time_utc=["2022-01-15 12:00", "2022-01-15 12:00"]))
    seeds = [{v: np.zeros((2, M, len(H)), np.float32) for v in VP.VARS}]
    q = np.linspace(-1, 1, 101)
    flat = {j: (q, q) for j in range(4)}                       # identity map for the plain classes
    lat = {j: (q, q + (3.0 if j == 6 else 0.0)) for j in range(12)}   # only the mid-lat cold-day class (6) shifts
    i10 = int(np.flatnonzero(H == 10)[0])
    out = VP.apply(seeds, cases, lat, None, w=1.0, split=0.0, ss_vars=())
    assert np.allclose(out["T"][0, :, i10], 0, atol=1e-6) and np.allclose(out["T"][1, :, i10], -3.0, atol=1e-6)   # tropics untouched, mid-lat mapped
    assert np.allclose(VP.apply(seeds, cases, flat, None, ss_vars=())["T"], 0, atol=1e-6)
    with pytest.raises(AssertionError):
        VP.apply(seeds, cases, {0: (q, q)}, None, ss_vars=())
