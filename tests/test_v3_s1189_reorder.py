"""V3 s1.189 (b): opt-in re-order of the default climate-set members (tempest/output/global_reorder.py, api.GLOBAL_REORDER)."""
import os

import numpy as np
import pandas as pd
import pytest

from tempest.output import global_reorder as gr
from tempest_arknet import api

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _bank(nb=50, L=6, seed=0):
    r = np.random.default_rng(seed)
    t = {f"t_{v}": r.normal(size=(nb, L)).cumsum(1) for v in gr.VARS}
    feat = np.concatenate([t[f"t_{v}"] for v in gr.VARS], 1) + r.normal(size=(nb, 3 * L))
    return dict(t, feat=feat, mu=feat.mean(0), sd=feat.std(0) + 1e-6, station=np.array([f"s{i % 5}" for i in range(nb)]))


def test_flag_default_off():
    assert api.GLOBAL_REORDER is False


def test_values_per_height_kept_and_order_from_templates():
    b = _bank(); r = np.random.default_rng(1)
    x = {v: r.normal(size=(20, 6)) for v in gr.VARS}
    y, used = gr.reorder(x, b)
    assert used
    for v in gr.VARS:
        np.testing.assert_array_equal(np.sort(y[v], 0), np.sort(x[v], 0))
    assert any(not np.array_equal(y[v], x[v]) for v in gr.VARS)
    # member j takes the rank of template j at every height
    q = (np.concatenate([x[v].mean(0) for v in gr.VARS]) - b["mu"]) / b["sd"]
    nb = np.argsort((((b["feat"] - b["mu"]) / b["sd"] - q) ** 2).sum(1), kind="stable")[:20]
    for v in gr.VARS:
        np.testing.assert_array_equal(np.argsort(np.argsort(y[v], 0), 0), np.argsort(np.argsort(b[f"t_{v}"][nb], 0), 0))


def test_station_left_out_and_skips():
    b = _bank(); r = np.random.default_rng(2)
    x = {v: r.normal(size=(20, 6)) for v in gr.VARS}
    _, used = gr.reorder(x, b, station="s0")   # 40 templates left
    assert used
    big = {v: r.normal(size=(45, 6)) for v in gr.VARS}
    y, used = gr.reorder(big, b, station="s0")   # 45 members > 40 templates: unchanged
    assert not used and y is big
    x["T"][3, 2] = np.nan
    y, used = gr.reorder(x, b)
    assert not used and y is x


def test_flat_layout():
    b = _bank(); r = np.random.default_rng(3); nh = 6
    x = r.normal(size=(10, 4 * nh + 3))
    y, used = gr.reorder_flat(x, nh, b)
    assert used
    np.testing.assert_array_equal(y[:, 3 * nh:], x[:, 3 * nh:])   # RH and surface columns untouched
    for k in range(3):
        np.testing.assert_array_equal(np.sort(y[:, k * nh:(k + 1) * nh], 0), np.sort(x[:, k * nh:(k + 1) * nh], 0))


READY = os.path.isdir(os.path.join(ROOT, "models", "global", "bundle_v3")) and os.path.exists(os.path.join(ROOT, api.GLOBAL_REORDER_BANK))


@pytest.mark.skipif(not READY, reason="needs models/global/bundle_v3 and the s1.189 bank")
def test_climate_set_off_bit_for_bit_on_same_values(monkeypatch):
    site = api.LaunchSite("t", 47.5, 10.3, 600.0)
    t = pd.Timestamp("2022-07-14 12:00", tz="UTC")
    a0, i0 = api._global_climate_set(site, t, 40, 7)
    calls = []
    monkeypatch.setattr(api, "_global_reorder", lambda x: calls.append(1) or (x, None))
    a1, _ = api._global_climate_set(site, t, 40, 7)
    assert not calls
    for k in ("u", "v", "T", "RH", "p"):
        np.testing.assert_array_equal(a0[k], a1[k])
    monkeypatch.undo()
    monkeypatch.setattr(api, "GLOBAL_REORDER", True)
    a2, i2 = api._global_climate_set(site, t, 40, 7)
    assert "global-member-reorder-s1189b-simschaake-full" in i2["quality"]
    assert not any("reorder" in q for q in i0["quality"])
    for k in ("u", "v", "T"):
        np.testing.assert_allclose(np.sort(a2[k], 0), np.sort(a0[k], 0), atol=1e-9)
    assert not np.array_equal(a2["u"], a0["u"])
    np.testing.assert_array_equal(a2["RH"], a0["RH"])
