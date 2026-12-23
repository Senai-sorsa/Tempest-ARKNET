"""V3 s1.18 (B3): BL_SCALAR_SPEED (default after the DEV PASS) feeds the ensemble-mean speed to the BL scheme. Off = |mean vector| (old)."""
import numpy as np
import pandas as pd
from test_gram_output import _mc

from tempest_arknet import api
from tempest_arknet import gram_output as go


def _spread_mc():
    """Members split half east, half west near the surface: |mean vector| ~ 0, mean speed ~ 6 m/s."""
    mc = _mc(n=24)
    z = mc.mean["alt_m"].to_numpy(float)
    cols = {c: mc.values(c).astype(float) for c in ("temp", "p", "rho", "u", "v", "w", "sos", "rh")}
    sign = np.where(np.arange(24) % 2 == 0, 1.0, -1.0)[:, None]
    cols["u"] = cols["u"] * sign
    cols["v"] = cols["v"] * sign
    return api.MonteCarlo(mc.site, mc.time_utc, api._mean_table(z, cols), {}, api._runs_table(z, cols))


def test_off_is_default_and_on_deepens_with_directional_spread(monkeypatch):
    mc = _spread_mc()
    monkeypatch.setattr(go, "BL_H_MAX_M", None)          # the cap would hide the change
    assert go.BL_SCALAR_SPEED is True
    on = go.gram_output(mc)
    monkeypatch.setattr(go, "BL_SCALAR_SPEED", False)
    off = go.gram_output(mc)
    assert on.FrictionVelocity_ms.iloc[0] > 2 * off.FrictionVelocity_ms.iloc[0]
    assert on.BoundaryLayerDepth_m.iloc[0] > off.BoundaryLayerDepth_m.iloc[0]
    bl = set(go.boundary_layer(5.0, 30.0, 28.5, np.arange(0, 3000.0, 100), np.full(30, 300.0))[0])
    moved = {c for c in off if not off[c].equals(on[c])}
    assert moved <= bl | {"MetersAboveSurface_m", "SigmaRatio", "SigmaW_ms"}, moved - bl   # only BL columns move
