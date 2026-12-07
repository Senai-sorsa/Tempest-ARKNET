"""I5 (MASTER_PLAN §4.5, INNOVATIVE_IDEAS F4): sub-grid orography seen in the frame of the local flow.
ERA5 anor (angle of the ridge axis vs east, -pi/2..pi/2), isor (anisotropy, 1 = round hills) and sdor (m) are rotated into
theta = direction of the climatological 1 km wind at the row's place and time (clim_global table fit on <= 2020):
    w = sdor (1 - isor) s / (s + 5 m/s),  of_c = w cos 2(anor - theta),  of_s = w sin 2(anor - theta)
(of_c > 0: wind along the ridges, < 0: across them; the s/(s+5) weight mutes the direction when the mean wind is weak).
--control writes ofx_c / ofx_s instead: the same with theta taken from a random other row (seeded permutation), the
falsification arm: the marginals stay, the alignment between flow and terrain is destroyed.
Overlay file (base_npz + the wider cond), as add_clim_wind_feature.py. Never overwrites.

    python scripts/global/add_oro_flow_feature.py SRC.npz DST.npz models/global/clim_1deg_le2020.npz [--control]
"""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

NAMES, CONTROL_NAMES = ["of_c", "of_s"], ["ofx_c", "ofx_s"]
U, V = "cw_u_mu_1000", "cw_v_mu_1000"


def flow_frame(sdor, isor, anor, u, v, perm=None):
    """-> (n, 2) float32 [of_c, of_s]; perm (index array) takes theta / speed from other rows (the control)."""
    th, s = np.arctan2(v, u), np.hypot(u, v)
    if perm is not None:
        th, s = th[perm], s[perm]
    w = sdor * (1 - np.clip(isor, 0, 1)) * s / (s + 5.0)
    d = 2 * (anor - th)
    return np.stack([w * np.cos(d), w * np.sin(d)], 1).astype(np.float32)


def values(lat, lon, times, tab, control=False, seed=0):
    """Feature values at places and UTC times (bench and overlay share this)."""
    from tempest.geo import clim_global as cg
    from tempest.geo.statics import statics
    st = statics(lat, lon)
    uv = cg.wind_inputs(tab, lat, lon, times, [U, V])
    perm = np.random.default_rng(seed).permutation(len(lat)) if control else None
    return flow_frame(st["sdor"], st["isor"], st["anor"], uv[:, 0], uv[:, 1], perm)


def main(src, dst, clim, control=False):
    from tempest.generator.train import _load
    from tempest.geo import clim_global as cg
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten")
    tab = cg.load(clim)
    if int(tab["last"]) > 2020:
        raise SystemExit(f"{clim} uses years up to {int(tab['last'])}: needs a table fit on <= 2020 (no DEV leak)")
    if "base_npz" in np.load(src).files:
        raise SystemExit("src is itself an overlay: pass the full dataset")
    z = _load(src)
    names = [str(x) for x in z["cond_names"]]
    new = CONTROL_NAMES if control else NAMES
    assert not set(new) & set(names), "flow-frame columns already present"
    cond = np.asarray(z["cond"])
    vals = values(cond[:, names.index("lat")], cond[:, names.index("lon")], np.asarray(z["row_time"]), tab, control)
    assert np.isfinite(vals).all(), f"{(~np.isfinite(vals)).sum()} non-finite values"
    np.savez(dst, base_npz=np.array(os.path.abspath(src)), cond=np.concatenate([cond, vals], 1).astype(cond.dtype),
             cond_names=np.array(names + new))
    print(f"wrote {dst}: {len(vals)} rows + {new}; mean {vals.mean(0)}, sd {vals.std(0)}, |w|>10 m share {np.mean(np.hypot(*vals.T) > 10):.3f}")


def _selftest():
    one = np.ones(4)
    # wind along the ridge axis (both east) -> of_c = +w, of_s = 0; across (wind north) -> of_c = -w
    a = flow_frame(100 * one, 0 * one, 0 * one, np.array([10.0, 0, 10, 0]), np.array([0.0, 10, 0, 10]))
    w = 100 * 10 / 15
    assert np.allclose(a[0], [w, 0], atol=1e-3) and np.allclose(a[1], [-w, 0], atol=1e-3), a
    assert np.allclose(flow_frame(100 * one, one, 0 * one, 10 * one, 0 * one), 0)            # isotropic terrain: no direction
    p = np.array([1, 0, 3, 2])                                                                 # control: row 0 gets row 1's (north) wind
    assert np.allclose(flow_frame(100 * one, 0 * one, 0 * one, np.array([10.0, 0, 10, 0]), np.array([0.0, 10, 0, 10]), p)[0], [-w, 0], atol=1e-3)


if __name__ == "__main__":
    _selftest()
    if len(sys.argv) >= 4:
        main(*sys.argv[1:4], control="--control" in sys.argv)
    else:
        print("selftest ok")
