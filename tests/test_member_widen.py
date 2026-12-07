import numpy as np

from tempest.calibrate.member_widen import layer_widen, local_widen

H = np.r_[10, 100, 500, np.arange(1000, 30001, 1000)].astype(float)


def test_layer_widen_scales_layer_mean_only():
    x = np.random.default_rng(0).normal(size=(3, 8, len(H)))
    assert np.allclose(layer_widen(x, H, 1.0), x)
    y = layer_widen(x, H, 2.0)
    assert np.allclose(y.mean(1), x.mean(1))
    w = np.gradient(H) * (H <= 18000)
    lm = lambda z: ((z - z.mean(1, keepdims=True)) * w).sum(-1) / w.sum()
    assert np.allclose(lm(y), 2 * lm(x))


def test_local_widen_taper():
    x = np.random.default_rng(1).normal(size=(2, 6, len(H)))
    y = local_widen(x, H, 1.5)
    assert np.allclose(y.mean(1), x.mean(1))
    out = (H <= 3000) | (H >= 7000)
    assert np.allclose(y[..., out], x[..., out])
    j = int(np.flatnonzero(H == 5000)[0])
    assert np.allclose(y[..., j] - y[..., j].mean(1, keepdims=True), 1.5 * (x[..., j] - x[..., j].mean(1, keepdims=True)))
