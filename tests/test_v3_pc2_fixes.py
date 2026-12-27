"""PC2 brief section 3, items 1, 2 and 4: flow refiner without --center, ONI of the last complete season, member-lapse site shift."""
import ast
import os

import numpy as np
import pandas as pd
import pytest

from tempest.ingest import indices
from tempest.output import site_shift as ss
from tempest.profiles.to_heights import HEIGHTS, PROFILE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H, NH = np.asarray(HEIGHTS, float), len(HEIGHTS)


def test_flow_refiner_split_does_not_depend_on_center():
    """tr / vi (train and check rows) were set only under `if center:`; they must be assigned at the function's top level."""
    src = open(os.path.join(ROOT, "scripts", "global", "v3_flow_refiner.py"), encoding="utf-8").read()
    fit = next(f for f in ast.parse(src).body if isinstance(f, ast.FunctionDef) and f.name == "fit")
    top = {t.id for s in fit.body if isinstance(s, ast.Assign) for t in s.targets if isinstance(t, ast.Name)}
    assert {"tr", "vi"} <= top


def _table():
    i = pd.date_range("2000-01-01", periods=24, freq="MS")
    return pd.DataFrame({k: np.arange(24.0) + 100 * j for j, k in enumerate(indices.COLS)}, index=i)


def test_oni_last_complete_season():
    """Month t gets the season centred on t-2 (months t-3 .. t-1): the last one complete before t starts. Others untouched."""
    t = _table(); c = indices.oni_complete(t)
    assert c.loc["2000-06-01", "oni"] == t.loc["2000-04-01", "oni"]
    assert c["oni"].isna().sum() == 2 and c[["qbo30", "qbo50", "wwv"]].equals(t[["qbo30", "qbo50", "wwv"]])
    assert t.loc["2000-06-01", "oni"] == 5.0                      # the input table is not changed
    gap = t.drop(pd.Timestamp("2000-04-01"))                      # a missing month stays missing, not the row two lines up
    assert np.isnan(indices.oni_complete(gap).loc["2000-06-01", "oni"])


def _phys(n=6, seed=0):
    rng = np.random.default_rng(seed)
    x = np.zeros((n, len(PROFILE) * NH + 3)); a = {v: PROFILE.index(v) * NH for v in PROFILE}
    x[:, a["u"]:a["u"] + NH] = rng.normal(5, 3, (n, NH)); x[:, a["v"]:a["v"] + NH] = rng.normal(0, 3, (n, NH))
    lapse = rng.uniform(4e-3, 8e-3, (n, 1))
    x[:, a["T"]:a["T"] + NH] = 285 - lapse * H + rng.normal(0, .4, (n, NH))
    x[:, a["RH"]:a["RH"] + NH] = rng.uniform(20, 95, (n, NH))
    j = len(PROFILE) * NH
    x[:, j], x[:, j + 1], x[:, j + 2] = 286.0, 95000.0, 60.0
    return x, a


@pytest.mark.parametrize("dz", [-400.0, -40.0, 40.0, 400.0])
def test_member_lapse_keeps_steps_low_and_reread_aloft(dz):
    x, a = _phys(); T0 = x[:, a["T"]:a["T"] + NH].copy()
    y = ss.apply(x.copy(), dz, "member_lapse"); r = ss.apply(x.copy(), dz, "reindex")
    T, Tr = (z[:, a["T"]:a["T"] + NH] for z in (y, r)); low, up = H <= 300, H >= 1500
    np.testing.assert_allclose(np.diff(T[:, low], axis=1), np.diff(T0[:, low], axis=1), atol=1e-9)      # every member's own steps
    k5, k15 = (int(np.flatnonzero(H == h)[0]) for h in (500, 1500))
    gam = (T0[:, k5] - T0[:, k15]) / 1000.0
    np.testing.assert_allclose(T[:, 0], T0[:, 0] - gam * dz, atol=1e-9)
    np.testing.assert_allclose(T[:, up], Tr[:, up], atol=1e-9)
    assert np.array_equal(y[:, :2 * NH], x[:, :2 * NH])                                                  # winds untouched
    rh = y[:, a["RH"]:a["RH"] + NH]; assert np.isfinite(y).all() and (rh >= 0).all() and (rh <= 100).all()
    np.testing.assert_allclose(y[:, a["RH"]:a["RH"] + NH][:, up], r[:, a["RH"]:a["RH"] + NH][:, up], atol=1e-7)


def test_member_lapse_identity_and_no_shared_low_step():
    x, a = _phys()
    np.testing.assert_allclose(ss.apply(x.copy(), 0.0, "member_lapse"), x, atol=1e-6)
    i = a["T"]; step = lambda z: z[:, i + 1] - z[:, i]
    assert np.ptp(step(ss.apply(x.copy(), -600.0, "reindex"))) < 1e-9        # the fault: every member gets the standard step
    assert np.ptp(step(ss.apply(x.copy(), -600.0, "member_lapse"))) > .1


def test_site_shift_default_is_unchanged():
    assert ss.DEFAULT == "reindex" and ss.METHODS[:3] == ("fade1500", "reindex", "reindex_all")
