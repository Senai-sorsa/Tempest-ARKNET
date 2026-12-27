"""GX14 (MASTER_PLAN 0dt): analytic solar inputs as generator columns, all computed from columns the data already has
(lat, doy_sin / doy_cos, hour_sin / hour_cos; hour is local solar hour, as tempest.generator.features), so no data is needed:
  sol_cosz   cosine of the solar zenith angle (Spencer declination; solar hour angle from hour_sin / hour_cos)
  sol_dcosz  its change per hour (> 0 morning, < 0 afternoon: boundary-layer growth vs collapse at the same cos SZA)
  sol_night  hours since sunset while the sun is down, 0 by day (nocturnal inversion age)
In polar night (no sunset) the original sol_night counts hours since solar noon, so it jumps 24 -> 0 at noon. V3 s1.15
--night-v2 writes the column as sol_night24 instead, held at 24 h through polar night (old overlays and their name stay
as they are; rebuild_bench picks the formula from the column name). Overlay file (base_npz + the wider cond), as add_eesc_feature.py. Never overwrites.
Train with init_widen = true to fine-tune from a checkpoint without these columns (their weights start at 0).

--solar-clock (B5-01) writes the five columns of tempest.geo.solar instead (fraction of the daylight, cos SZA, its change, polar-night and
midnight-sun flags).

    python scripts/global/add_solar_feature.py SRC.npz DST.npz [--night-v2 | --solar-clock]
"""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
NAMES = ["sol_cosz", "sol_dcosz", "sol_night"]
NAMES_V2 = ["sol_cosz", "sol_dcosz", "sol_night24"]   # V3 s1.15: night held at 24 h in polar night


def values(lat, doy_sin, doy_cos, hour_sin, hour_cos, night_v2=False):
    """-> (N, 3) float32 [cos SZA, d cos SZA / dt per hour, hours since sunset (0 by day)]. night_v2: 24 h in polar night."""
    g = np.arctan2(np.asarray(doy_sin, float), np.asarray(doy_cos, float))
    dec = (0.006918 - 0.399912 * np.cos(g) + 0.070257 * np.sin(g) - 0.006758 * np.cos(2 * g) + 0.000907 * np.sin(2 * g)
           - 0.002697 * np.cos(3 * g) + 0.00148 * np.sin(3 * g))
    phi = np.radians(np.asarray(lat, float))
    H = np.arctan2(-np.asarray(hour_sin, float), -np.asarray(hour_cos, float))   # hour angle, 0 at solar noon (hour 12)
    a, b = np.sin(phi) * np.sin(dec), np.cos(phi) * np.cos(dec)
    cosz = a + b * np.cos(H)
    dcosz = -b * np.sin(H) * 2 * np.pi / 24
    H0 = np.arccos(np.clip(-np.tan(phi) * np.tan(dec), -1, 1))   # sunset hour angle (0 = polar night, pi = polar day)
    night = np.where(cosz < 0, np.mod(H - H0, 2 * np.pi) * 24 / (2 * np.pi), 0.0)
    if night_v2:
        night = np.where((cosz < 0) & (H0 <= 1e-6), 24.0, night)
    return np.stack(np.broadcast_arrays(*map(np.atleast_1d, (cosz, dcosz, night))), 1).astype(np.float32)


def from_cond(cond, names, night_v2=False):
    """The three columns from a raw cond array with the named base columns."""
    i = [list(names).index(k) for k in ("lat", "doy_sin", "doy_cos", "hour_sin", "hour_cos")]
    return values(*(np.asarray(cond)[:, k] for k in i), night_v2=night_v2)


def clock_from_cond(cond, names):
    """B5-01: the five solar-clock columns from a raw cond array."""
    from tempest.geo.solar import solar_clock
    i = [list(names).index(k) for k in ("lat", "doy_sin", "doy_cos", "hour_sin", "hour_cos")]
    return solar_clock(*(np.asarray(cond)[:, k].astype(float) for k in i)).astype(np.float32)


def main(src, dst, night_v2=False, clock=False):
    from tempest.generator.train import _load_one
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten")
    z = _load_one(src)
    base = str(np.asarray(z["base_npz"])) if "base_npz" in z else os.path.abspath(src)   # an overlay src: point at its base, keep its cond
    if "cond" not in z:
        z.update({k: v for k, v in _load_one(base).items() if k in ("cond", "cond_names")})
    names = [str(x) for x in z["cond_names"]]
    from tempest.geo.solar import NAMES as CLOCK
    new = list(CLOCK) if clock else NAMES_V2 if night_v2 else NAMES
    assert not set(CLOCK if clock else NAMES + NAMES_V2) & set(names), "solar columns already present"
    cond = np.asarray(z["cond"])
    f = (lambda c: clock_from_cond(c, names)) if clock else (lambda c: from_cond(c, names, night_v2))
    v = np.concatenate([f(cond[i:i + 1_000_000]) for i in range(0, len(cond), 1_000_000)])
    np.savez(dst, base_npz=np.array(base), cond=np.concatenate([cond, v], 1).astype(cond.dtype), cond_names=np.array(names + new))
    print(f"wrote {dst}: {len(v)} rows + {new}; " + (f"tau {v[:, 0].min():.2f}..{v[:, 0].max():.2f}" if clock else
          f"cosz {v[:, 0].min():.2f}..{v[:, 0].max():.2f}, night share {np.mean(v[:, 2] > 0):.1%}"))


def _selftest():
    rad = lambda d: 2 * np.pi * d / 365.25
    hr = lambda h: 2 * np.pi * h / 24
    # equator, equinox (doy 80), solar noon: sun ~overhead; 06 / 18 h: cos SZA ~0, rising / setting
    for h, cz, sign in ((12, 1.0, 0), (6, 0.0, 1), (18, 0.0, -1)):
        o = values(0.0, np.sin(rad(80)), np.cos(rad(80)), np.sin(hr(h)), np.cos(hr(h)))[0]
        assert abs(o[0] - cz) < 0.02 and (sign == 0 and abs(o[1]) < 1e-6 or np.sign(o[1]) == sign), (h, o)
    o = values(0.0, np.sin(rad(80)), np.cos(rad(80)), np.sin(hr(0)), np.cos(hr(0)))[0]   # midnight: ~6 h after sunset
    assert o[0] < -0.98 and abs(o[2] - 6) < 0.1, o
    o = values(80.0, np.sin(rad(172)), np.cos(rad(172)), np.sin(hr(0)), np.cos(hr(0)))[0]   # polar day at midnight: sun up, no night
    assert o[0] > 0 and o[2] == 0, o
    o = values(40.0, np.sin(rad(172)), np.cos(rad(172)), np.sin(hr(12)), np.cos(hr(12)))[0]   # 40 N solstice noon: SZA = 40 - 23.44
    assert abs(o[0] - np.cos(np.radians(40 - 23.44))) < 0.01, o
    c = np.array([[30.0, 0, np.sin(rad(80)), np.cos(rad(80)), np.sin(hr(9)), np.cos(hr(9))]])
    assert np.allclose(from_cond(c, ["lat", "lon", "doy_sin", "doy_cos", "hour_sin", "hour_cos"]),
                       values(30.0, np.sin(rad(80)), np.cos(rad(80)), np.sin(hr(9)), np.cos(hr(9))))
    # V3 s1.15: 71.3 N in late December, every hour: v2 night is 24 h throughout (v1 jumps at noon); 30 N is bit-for-bit
    hs = np.arange(24.0)
    pn = lambda lat, v2: values(np.full(24, lat), np.sin(rad(355)), np.cos(rad(355)), np.sin(hr(hs)), np.cos(hr(hs)), night_v2=v2)
    assert np.all(pn(71.3, True)[:, 2] == 24.0) and np.ptp(pn(71.3, False)[:, 2]) > 20, pn(71.3, False)[:, 2]
    assert np.array_equal(pn(30.0, True), pn(30.0, False))
    assert np.array_equal(pn(71.3, True)[:, :2], pn(71.3, False)[:, :2])


if __name__ == "__main__":
    _selftest()
    pos = [x for x in sys.argv[1:] if x not in ("--night-v2", "--solar-clock")]
    main(*pos[:2], night_v2="--night-v2" in sys.argv, clock="--solar-clock" in sys.argv) if len(pos) >= 2 else print("selftest ok")
