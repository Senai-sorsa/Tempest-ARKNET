"""tempest_arknet.gram_output: Earth-GRAM OUTPUT.csv mirror (row 0p8). Synthetic MonteCarlo, no data needed."""
import numpy as np
import pandas as pd
import pytest

from tempest_arknet import api, rocketry
from tempest_arknet import gram_output as go


def _mc(n=24, top=30000.0, step=250.0, seed=0, elev=0.0, lat=28.5, lon=-80.6, when="2023-06-15 15:00", calm=False):
    r = np.random.default_rng(seed)
    z = np.arange(elev, top + 1, step)
    t0, p0, _ = go.us76(z)
    k = len(z)
    smooth = lambda s: np.cumsum(r.normal(0, s, (n, k)), 1) / np.sqrt(np.arange(1, k + 1))  # noqa: E731
    temp = t0 + smooth(1.0)
    p = p0 * (1 + 0.003 * r.normal(size=(n, 1)))
    u = (0.2 if calm else 5.0) + 10 * z / top + smooth(1.5)
    v = (0.1 if calm else 2.0) + smooth(1.5)
    if calm:
        u[:, 0], v[:, 0] = 0.2 + 0.01 * r.normal(size=n), 0.1 + 0.01 * r.normal(size=n)
    cols = dict(temp=temp, p=p, rho=p / (287.05 * temp), u=u, v=v, w=0.05 * r.normal(size=(n, k)),
                sos=np.sqrt(1.4 * 287.05 * temp), rh=np.clip(60 - 50 * z / top + r.normal(0, 3, (n, k)), 1, 100))
    site = api.LaunchSite("synthetic", lat, lon, elev)
    t = pd.Timestamp(when, tz="UTC")
    return api.MonteCarlo(site, t, api._mean_table(z, cols), {}, api._runs_table(z, cols))


@pytest.fixture(scope="module")
def frame():
    return go.gram_output(_mc())


def test_columns_and_shape(frame):
    assert tuple(frame.columns) == go.GRAM_COLUMNS and len(go.GRAM_COLUMNS) == 180
    assert len(frame) == len(_mc().mean)
    assert frame["SeverityLevel"].eq(0).all()


def test_us76_reference():
    t, p, rho = go.us76([0.0, 11019.0, 86500.0])
    assert t[0] == pytest.approx(288.15) and p[0] == pytest.approx(101325.0) and rho[0] == pytest.approx(1.225, abs=1e-3)
    assert t[1] == pytest.approx(216.65, abs=0.05) and np.isnan(t[2])
    z = np.array([0.0, 5000.0, 20000.0, 50000.0])
    assert np.allclose(go.pressure_altitude(go.us76(z)[1]), z, atol=15.0)
    assert np.isnan(go.pressure_altitude(1e-6))


def test_density_band_and_perturbed(frame):
    f = frame
    assert (f.LowDensity_kgm3 < f.Density_kgm3).all() and (f.Density_kgm3 < f.HighDensity_kgm3).all()
    assert np.allclose(f.PerturbedEWWind_ms, f.EWWind_ms + f.EWWindPerturbation_ms)
    assert np.allclose(f.PerturbedDensity_kgm3, f.Density_kgm3 * (1 + f.DensityPerturbation_pct / 100))
    mc = _mc()
    assert np.allclose(f.PerturbedTemperature_K, mc.values("temp")[0])
    assert np.allclose(go.gram_output(mc, run=3).PerturbedTemperature_K, mc.values("temp")[3])


def test_split_adds_up(frame):
    f = frame
    assert np.allclose(f.EWWindPertSmall_ms + f.EWWindPertLarge_ms, f.EWWindPerturbation_ms)
    assert np.allclose(f.TempPertSmall_pct + f.TempPertLarge_pct, f.TemperaturePerturbation_pct)
    assert (f.EWWindSDLarge_ms >= 0).all() and (f.EWWindSDSmall_ms >= 0).all()


def test_surface_and_sigma(frame):
    f = frame
    assert f.SigmaLevel.iloc[0] == pytest.approx(1.0) and (np.diff(f.SigmaLevel) < 0).all()
    assert f.PressureAtSurface_Pa.nunique() == 1 and f.TemperatureAtSurface_K.iloc[0] == f.Temperature_K.iloc[0]
    assert f.ReferenceTemperature_K.iloc[0] == pytest.approx(288.15)
    assert np.allclose(f.Latitude_deg, 28.5 - 0.168, atol=0.01) and f.GeodeticLatitude_deg.iloc[0] == 28.5
    assert f.LongitudeE_deg.iloc[0] == pytest.approx(279.4)
    assert (f.WindCorrelation.abs() <= 1 + 1e-9).all()


def test_composition(frame):
    f = frame
    lo = f.Height_km < 85
    mole = f[[f"{s}mole_pct" for s in go.SPECIES]].sum(1, min_count=1)
    assert np.allclose(mole[lo], 100.0, atol=1e-6)
    dry = 100.0 - f.H2Omole_pct[lo]                                          # dry-air fractions (US76: N2 78.08, O2 20.95)
    assert np.allclose(100 * f.N2mole_pct[lo] / dry, 78.08, atol=0.05) and np.allclose(100 * f.O2mole_pct[lo] / dry, 20.95, atol=0.05)
    assert f.O3nd_m3.isna().all() and f.COnd_m3.isna().all()
    assert ((f.AverageMolecularWeight > 28.5) & (f.AverageMolecularWeight < 29.0)).all()
    assert ((f.CompressibilityFactor > 0.99) & (f.CompressibilityFactor <= 1.0)).all()
    assert np.allclose(f.TotalNumberDensity_m3, f.Pressure_Pa / (1.380649e-23 * f.Temperature_K))


def test_humidity(frame):
    f = frame
    assert (f.DewPoint_K <= f.Temperature_K + 1e-6).all() and (f.VaporPressure_Pa > 0).all()
    assert (f.DewPointSD_pct >= 0).all() and (f.RelativeHumiditySD_pct >= 0).all()


def test_cold_trap():
    mc = _mc(top=60000.0)
    f = go.gram_output(mc)
    x = f.H2Omole_pct.to_numpy() / 100
    icp = int(np.argmin(f.Temperature_K[f.Height_km <= 25]))
    assert (np.diff(x[icp:]) <= 1e-15).all() and x[icp:].max() <= x[icp]     # running minimum from the cold point up
    hi = f.Height_km > 40
    assert np.allclose(100 * f.N2mole_pct[hi] / (100 - f.H2Omole_pct[hi]), 78.08, atol=0.05)
    assert (f.RelativeHumidity_pct <= 100).all()
    assert np.allclose(f.RelativeHumidity_pct[:icp], mc.mean.rh[:icp], rtol=1e-6)  # unchanged below the cold point


def test_solar():
    s = go.solar(pd.Timestamp("2023-06-21 12:00", tz="UTC"), 0.0, 0.0)
    assert s["SubsolarLatitude_deg"] == pytest.approx(23.44, abs=0.1)
    assert s["SubsolarLongitudeE_deg"] == pytest.approx(0.4, abs=1.5) or s["SubsolarLongitudeE_deg"] > 358.5
    assert s["LongitudeOfTheSun_deg"] == pytest.approx(90.0, abs=0.5)
    assert s["ElevationAtNoon_deg"] == pytest.approx(66.56, abs=0.1)
    assert 1.0155 < s["OrbitalRadius_AU"] < 1.0170
    assert s["SolarElevation_deg"] == pytest.approx(90 - s["SolarZenithAngle_deg"])


def test_boundary_layer(frame, monkeypatch):
    f = frame
    assert 1 <= f.Stability.iloc[0] <= 7 and f.NetRadiationIndex.iloc[0] == 3   # 15 UTC at the Cape: ~09:40 LST, sun 35-60 deg
    h = f.BoundaryLayerDepth_m.iloc[0]
    assert 10 <= h <= 5000
    assert (f.MetersAboveSurface_m <= h + 1e-9).all() and (f.SigmaW_ms >= 0).all()
    assert f.SigmaW_ms.iloc[0] == pytest.approx(1.25 * f.FrictionVelocity_ms.iloc[0], rel=0.5)
    assert (f.SigmaW_ms[f.Height_km * 1e3 >= h] == 0).all()
    monkeypatch.setattr(go, "BL_SEA_NEUTRAL", False)   # the Cape grid cell is sea in the mask (0r6 default: neutral)
    night = go.gram_output(_mc(calm=True, when="2023-06-15 06:00"))
    assert night.NetRadiationIndex.iloc[0] == -2 and night.Stability.iloc[0] == 7 and night.InverseLength_m.iloc[0] > 0
    assert go.gram_output(_mc(), zi=800.0).BoundaryLayerDepth_m.iloc[0] == 800.0


def test_errors_and_write(tmp_path, frame):
    mc = _mc(n=2)
    with pytest.raises(IndexError):
        go.gram_output(mc, run=5)
    p = tmp_path / "OUTPUT.csv"
    go.write_csv(frame, p)
    assert tuple(pd.read_csv(p, nrows=1).columns) == go.GRAM_COLUMNS
    with pytest.raises(ValueError):
        go.write_csv(frame.iloc[:, :10], p)


def test_agrees_with_gram_table(frame):
    """The 18-column rocketry.gram_table subset is unchanged and agrees with the full mirror on every shared column."""
    mc = _mc()
    g = rocketry.gram_table(mc.mean, mc.site.lat, mc.site.lon)
    assert len(g.columns) == 18
    for c in g.columns:
        assert c in go.GRAM_COLUMNS, c
        if c == "Latitude_deg":   # gram_table keeps geodetic (unchanged); the mirror is geocentric, as GRAM writes it
            assert np.allclose(frame[c], np.degrees(np.arctan(0.99330562 * np.tan(np.radians(mc.site.lat)))), atol=1e-4)
            continue
        assert np.allclose(g[c].to_numpy(float), frame[c].to_numpy(float), rtol=1e-6, equal_nan=True), c
