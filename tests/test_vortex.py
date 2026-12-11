"""T34 vortex driver: hemisphere + month lookup of the polar-cap 50 hPa T anomaly."""
import os

import numpy as np
import pytest

from tempest.ingest import vortex

pytestmark = pytest.mark.skipif(not os.path.exists(vortex.INDEX), reason="vortex index not built (scripts/global/vortex_index.py)")


def test_vx50_hemisphere_and_month():
    tab = vortex.vx_table()
    v = vortex.vx50([70.0, -70.0, 0.0, -0.1], ["2019-10-15 00:00", "2019-10-15 00:00", "2019-10-01 12:00", "2019-10-31 23:00"], tab)
    assert v[0] == pytest.approx(tab[("N", "2019-10")]) and v[1] == pytest.approx(tab[("S", "2019-10")])
    assert v[2] == v[0] and v[3] == v[1]            # equator counts as N, any negative lat as S
    assert v[1] > 5                                  # the 2019 SH sudden warming


def test_vx50_clim_is_zero_mean_and_unknown_month_nan():
    tab = vortex.vx_table()
    base = [tab[("S", f"{y}-09")] for y in range(1991, 2021)]
    assert abs(np.mean(base)) < 1e-6
    assert np.isnan(vortex.vx50([-70.0], ["1980-01-01"], tab)[0])


def test_vx50_lag_is_previous_month():
    tab = vortex.vx_table()
    assert vortex.vx50([-70.0], ["2020-01-10 00:00"], tab, lag=1)[0] == pytest.approx(tab[("S", "2019-12")])


def test_t37_tables_and_names():
    assert vortex.parse("vx50") == ("vx50", 0) and vortex.parse("ux50_l1") == ("ux50", 1) and vortex.parse("am_l1") == ("am", 1)
    with pytest.raises(ValueError):
        vortex.parse("qbo30")
    u = vortex.TABLES["ux50"]()
    assert u[("S", "2019-09")] < -10          # the 2019 SH warming weakened the vortex wind
    if os.path.exists(vortex.AM_DIR):
        am = vortex.am_table()
        assert ("N", "2003-04") in am and all(np.isfinite(v) and abs(v) < 6 for v in am.values())  # the -99 day is dropped
        assert max(k[1] for k in am) <= "2025-12"
        assert vortex.lookup("am_l1", [50.0], ["2010-01-05 00:00"], am)[0] == pytest.approx(am[("N", "2009-12")])


def test_t38_daily_vortex():
    with pytest.raises(ValueError):
        vortex.parse("vd50_l1")
    if not os.path.exists(vortex.INDEX_DAILY):
        pytest.skip("daily index not built")
    d = vortex.vd_table()
    assert d[("N", "2018-03-05")] > 8 and d[("S", "2019-10-05")] > 8   # the Feb 2018 NH and Sep 2019 SH warmings, seen 5+ days later
    assert ("N", "1991-01-03") not in d and max(k[1] for k in d) <= "2026-01-05"  # window needs 8+ days; 5-day shift past 2025-12-31
    assert vortex.lookup("vd50", [-70.0], ["2019-10-05 18:00"], d)[0] == pytest.approx(d[("S", "2019-10-05")])


def test_t42_fast_daily_vortex():
    with pytest.raises(ValueError):
        vortex.parse("vf50_l1")
    if not os.path.exists(vortex.INDEX_DAILY):
        pytest.skip("daily index not built")
    f, d = vortex.TABLES["vf50"](), vortex.vd_table()
    assert f[("N", "2018-02-20")] > d[("N", "2018-02-20")] + 2   # the 12 Feb 2018 warming shows earlier with the 2-day gap
    assert max(k[1] for k in f) <= "2026-01-02"


def test_t43_daily_annular_mode():
    with pytest.raises(ValueError):
        vortex.parse("ad_l1")
    if not os.path.exists(os.path.join(vortex.AM_DIR, "ao_daily_1991_2025.txt")):
        pytest.skip("CPC AO / AAO not on disk")
    t = vortex.TABLES["ad"]()
    assert ("N", "1991-01-07") in t and ("N", "1991-01-02") not in t     # needs 4 of 5 days, 2 days back
    assert t[("N", "2010-02-15")] < -2 and max(k[1] for k in t) <= "2026-01-02"   # the record-negative AO of winter 2009-10
    m = vortex.am_table()   # the monthly mean of the daily values is close to T37's monthly AO (up to the gap shift)
    assert abs(np.mean([t[("N", f"2010-02-{d:02d}")] for d in range(3, 29)]) - m[("N", "2010-02")]) < 0.6


def test_t43b_daily_jet():
    vortex.parse("uj")
    with pytest.raises(ValueError):
        vortex.parse("uj_l1")
    if not os.path.exists(vortex.INDEX_JET):
        pytest.skip("jet index not built (scripts/global/vortex_index.py --jet)")
    t = vortex.TABLES["uj"]()
    assert ("N", "1991-01-07") in t and ("N", "1991-01-02") not in t     # 5-day mean with 4 of 5 days, 2 days back, like vf50
    v = np.array([t[(h, k)] for h, k in t if k[:4] <= "2020"])
    assert abs(v.mean()) < 0.3 and 0.5 < v.std() < 10   # anomaly vs the 1991-2020 day-of-year mean (m/s)


def test_aud_e1_gap5_tables():
    import pandas as pd
    assert vortex.parse("vf50g5") == ("vf50g5", 0) and vortex.parse("ujg5") == ("ujg5", 0)
    with pytest.raises(ValueError):
        vortex.parse("vf50g5_l1")
    if not os.path.exists(vortex.INDEX_DAILY):
        pytest.skip("daily vortex index not built")
    g2, g5 = vortex.TABLES["vf50"](), vortex.TABLES["vf50g5"]()
    d = pd.Timestamp("2010-02-15")
    for h in ("N", "S"):   # gap 5 on day d = gap 2 on day d - 3
        assert g5[(h, d.strftime("%Y-%m-%d"))] == pytest.approx(g2[(h, (d - pd.Timedelta(days=3)).strftime("%Y-%m-%d"))])
    g10 = vortex.TABLES["vf50g10"]()   # AUD-E3: gap 10 on day d = gap 5 on day d - 5
    assert g10[("N", d.strftime("%Y-%m-%d"))] == pytest.approx(g5[("N", (d - pd.Timedelta(days=5)).strftime("%Y-%m-%d"))])


def test_gx_i17c_index_tables():
    with pytest.raises(ValueError):
        vortex.parse("ixnao_l1")
    if not os.path.exists(os.path.join(vortex.IX_DIR, "nao_daily.csv")):
        pytest.skip("I17 index files not on disk")
    for n in ("ixnao", "ixpna", "ixrmm1", "ixrmm2"):
        t = vortex.TABLES[n]()
        assert max(k[1] for k in t) < "2026" and t[("N", "2010-02-15")] == t[("S", "2010-02-15")]
        v = np.array([w for (h, d), w in t.items() if h == "N" and "1991" <= d < "2021"])
        assert abs(v.mean()) < 0.1 and 0.5 < v.std() < 1.1, n   # standardised daily values, smoothed by the 5-day mean
    assert vortex.TABLES["ixnao"]()[("N", "2010-02-15")] < -1   # the strongly negative NAO of winter 2009-10
