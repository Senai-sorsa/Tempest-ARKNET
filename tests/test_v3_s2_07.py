"""V3 s2.07: RASAero II launch-site export (tempest_arknet/rasaero.py)."""
import numpy as np
import pandas as pd
import pytest

from tempest_arknet import rasaero
from tempest_weather_v2.weather_calc import altimeter_setting_hpa

# Same element layout as a RASAero II FileVersion 2 design (LaunchSite tags as RASAero writes them); rocket body elided.
CDX1 = """<RASAeroDocument>
  <FileVersion>2</FileVersion>
  <RocketDesign><Name>test</Name></RocketDesign>
  <LaunchSite>
    <Altitude>0</Altitude>
    <Pressure>29.92</Pressure>
    <RodAngle>8</RodAngle>
    <RodLength>32.8</RodLength>
    <Temperature>59</Temperature>
    <WindSpeed>0</WindSpeed>
  </LaunchSite>
</RASAeroDocument>
"""


def _profile():
    z = np.array([1219.2, 1500.0, 3000.0, 6000.0])
    return pd.DataFrame({"alt_m": z, "temp": [297.0, 295.0, 285.0, 265.0], "p": [87500.0, 84800.0, 70500.0, 47200.0],
                         "u": [3.0, 5.0, 12.0, 20.0], "v": [-4.0, 1.0, 2.0, 5.0], "speed": [5.2, 5.5, 12.4, 20.8]})


def test_values_and_units():
    ls = rasaero.launch_site(_profile())
    assert ls["Altitude"] == pytest.approx(4000.0, abs=1e-9)
    assert ls["Temperature"] == pytest.approx(74.93, abs=1e-9)
    assert ls["WindSpeed"] == pytest.approx(5.2 / 0.44704, abs=1e-12)
    assert ls["Pressure"] * rasaero.INHG_HPA == pytest.approx(float(altimeter_setting_hpa(875.0, 1219.2)), abs=1e-9)
    assert 29.0 < ls["Pressure"] < 31.0                    # a sea-level altimeter setting, not station pressure (~25.8 inHg)


def test_roundtrip_cdx1(tmp_path):
    src = tmp_path / "design.CDX1"
    src.write_text(CDX1, encoding="utf-8")
    before = src.read_bytes()
    ls = rasaero.launch_site(_profile())
    out = rasaero.write_cdx1(ls, src, tmp_path / "out.CDX1")
    assert src.read_bytes() == before                      # template untouched
    got = rasaero.read(out)
    assert all(abs(got[k] - ls[k]) <= 1e-9 for k in rasaero.ATMOS)
    elev, p, t, w = rasaero.to_si(got)
    assert (elev, p, t, w) == pytest.approx((1219.2, 87500.0, 297.0, 5.2), abs=1e-9)
    import xml.etree.ElementTree as ET
    el = ET.parse(out).getroot().find("LaunchSite")
    assert [c.tag for c in el] == ["Altitude", "Pressure", "RodAngle", "RodLength", "Temperature", "WindSpeed"]
    assert el.findtext("RodAngle") == "8" and el.findtext("RodLength") == "32.8"
    assert ET.parse(out).getroot().findtext("RocketDesign/Name") == "test"


def test_fragment_and_drift(tmp_path):
    ls = rasaero.launch_site(_profile(), wind="drift", apogee_m=3000.0, main_m=300.0)
    assert ls["WindSpeed"] > 5.2 / 0.44704                 # winds grow with height here
    got = rasaero.read(rasaero.write_fragment(ls, tmp_path / "ls.xml"))
    assert all(abs(got[k] - ls[k]) <= 1e-9 for k in rasaero.ATMOS)


def test_guards(tmp_path):
    src = tmp_path / "d.CDX1"
    src.write_text(CDX1, encoding="utf-8")
    with pytest.raises(ValueError):
        rasaero.write_cdx1(rasaero.launch_site(_profile()), src, src)
    with pytest.raises(ValueError):
        rasaero.launch_site(_profile(), wind="mean")
    (tmp_path / "bad.CDX1").write_text("<RASAeroDocument/>", encoding="utf-8")
    with pytest.raises(ValueError):
        rasaero.write_cdx1(rasaero.launch_site(_profile()), tmp_path / "bad.CDX1", tmp_path / "o.CDX1")
