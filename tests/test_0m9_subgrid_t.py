"""0m9 opt-in sub-grid T' (tempest_arknet/subgrid.py add_t): self-check (nodes, top, rms, kit parity) and the API guard."""
import pytest

from tempest_arknet import api, subgrid


def test_subgrid_selfcheck_including_tprime():
    subgrid._check()


def test_subgrid_t_needs_raw_wind():
    site = api.LaunchSite("t", 31.95, -102.19, 870.0)
    with pytest.raises(ValueError, match="subgrid_t"):
        api.monte_carlo(site, "2022-06-15T12:00Z", n=2, subgrid_t=True)
