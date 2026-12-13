"""AUD-105: on the 13-level store no level lies within 2 km above 150 hPa, so v1 can never pick 150/100 hPa; next_level=True (opt-in) can.
Both implementations agree, and the default stays the v1 answer."""
import numpy as np

from tempest.calibrate import tropo
from tempest.geo import tropo_clim

# rough subtropical winter column on pressure levels 1000..50 hPa (13 levels): tropopause near 150 hPa (~13.6 km)
Z = np.array([110, 760, 1460, 3010, 5570, 7180, 9160, 10360, 11790, 13600, 16100, 18500, 20600], float)
T = np.array([295, 291, 287, 279, 262, 249, 232, 222, 214, 208, 207, 209, 213], float)


def test_next_level_lets_150_hpa_qualify():
    v1 = tropo_clim.tropopause_rows(T[None], Z[None])[0]
    v2 = tropo_clim.tropopause_rows(T[None], Z[None], next_level=True)[0]
    assert v2 == 13600.0 and v1 != 13600.0
    assert tropo.tropopause(T, Z)[0] == v1 and tropo.tropopause(T, Z, next_level=True)[0] == v2


def test_vector_and_loop_versions_agree_on_noisy_columns():
    rng = np.random.default_rng(0)
    Tn = T + rng.normal(0, 3, (300, len(T)))
    zn = np.broadcast_to(Z, Tn.shape)
    for nl in (False, True):
        a = tropo_clim.tropopause_rows(Tn, zn, next_level=nl)
        b = np.array([tropo.tropopause(t, Z, next_level=nl)[0] for t in Tn])
        assert np.array_equal(a, b, equal_nan=True)
