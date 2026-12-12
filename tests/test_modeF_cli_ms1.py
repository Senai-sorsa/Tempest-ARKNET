"""MS1 retrain CLI (opt-in --conv / --init / --lr on modeF_global train): defaults must equal train()'s own defaults."""
import inspect, sys
from unittest import mock

from tempest.forecast import modeF_global as mg


def test_train_cli_defaults_match_train_signature():
    seen = {}
    def fake_train(r, out, clim=None, **kw):
        seen.update(kw); return {"val_crps": 0.0}
    sig = inspect.signature(mg.train).parameters
    with mock.patch.object(sys, "argv", ["x", "train", "--rows", "r.npz", "--out", "o.pt"]), \
         mock.patch.object(mg.np, "load", return_value={}), mock.patch.object(mg, "train", fake_train):
        mg.main()
    assert seen["conv"] == sig["conv"].default == 0
    assert seen["lr"] == sig["lr"].default
    assert seen["init"] is None
    assert seen["col_weight"] is sig["col_weight"].default is None   # 0nc flags: off by default
    assert seen["rh_bounded"] is sig["rh_bounded"].default is False
    assert seen["swa"] == sig["swa"].default == 0


def test_col_weight_spec():
    w = mg.col_weight_spec("T:12000-18000:2,RH:12000-18000:2")
    nh = len(mg.HEIGHTS)
    assert w.shape == (len(mg.PROFILE) * nh,) and set(w.tolist()) == {1.0, 2.0}
    hit = (mg.HEIGHTS >= 12000) & (mg.HEIGHTS < 18000)
    assert (w[2 * nh:3 * nh][hit] == 2).all() and (w[:2 * nh] == 1).all()
