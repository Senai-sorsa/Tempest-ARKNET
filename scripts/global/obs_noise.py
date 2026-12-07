"""T8b: obs-error-aware scoring. CRPS against a balloon treats the balloon as exact; adding the balloon's own measurement
error to every member (Gaussian, k=1 GRUAN RMS by |lat| zone and height, models/global/gruan_obs_err.npz) gives the score
of a forecast of what the balloon reports. Apply the same noise to every arm (and to Earth-GRAM) before comparing.

    python scripts/global/obs_noise.py ARM OUT [VARS=u,v,T] [SONDE=RS41] [SCALE=1]   # writes data/kit/rebuild/OUT.npz, never overwrites
"""
import os
import sys

import numpy as np

ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
import earthgram_global as EG  # noqa: E402
from rebuild_bench import OUT  # noqa: E402

ERR = os.path.join(ROOT, "models", "global", "gruan_obs_err.npz")
ZONE_EDGES = (30.0, 60.0)


def sigma_table(err, sonde, var, heights):
    """-> (3 zones, len(heights)) k=1 sigma at the bench heights; a zone without data takes the mean of the others."""
    e = np.load(err)
    s, k = list(e["sondes"]).index(sonde), list(e["vars"]).index(var)
    H = e["heights"]
    j = [int(np.flatnonzero(H == h)[0]) for h in heights]
    sig = e["rms"][s, :, k][:, j].astype(np.float64)
    fill = np.nanmean(sig, 0)
    sig = np.where(np.isfinite(sig), sig, fill)
    return np.nan_to_num(sig, nan=0.0)


def add_noise(x, zone, sig, rng):
    """x (case, member, level) + N(0, sig[zone[case], level])."""
    return x + rng.standard_normal(x.shape) * sig[zone][:, None, :]


def main(arm, out, vars_="u,v,T", sonde="RS41", scale="1"):
    import rebuild_bench as RB
    dst = os.path.join(OUT, out + ".npz")
    if os.path.exists(dst):
        raise SystemExit(f"{dst} exists: never overwritten")
    a = dict(np.load(os.path.join(OUT, arm + ".npz")))
    c = RB.load()[0]
    lat = c.set_index("case").loc[list(a["case"]), "lat"].to_numpy()
    zone = np.digitize(np.abs(lat), ZONE_EDGES)
    rng = np.random.default_rng(8)                     # same seed for every arm: the noise is identical across arms
    for v in vars_.split(","):
        sig = float(scale) * sigma_table(ERR, sonde, v, np.asarray(EG.heights()))
        a[v] = add_noise(a[v].astype(np.float64), zone, sig, rng).astype(np.float32)
        print(f"  {v}: sigma x{scale} ({sonde}) 0-1 km {sig[:, :9].mean():.3f}, 12-18 km {sig[:, -8:].mean():.3f}")
    np.savez_compressed(dst, **a)
    print(f"wrote {dst} from {arm}")


if __name__ == "__main__":
    r = np.random.default_rng(0)
    x = np.zeros((4, 20000, 2)); z = np.array([0, 1, 2, 0]); sg = np.array([[1.0, 2.0], [0.0, 0.5], [3.0, 3.0]])
    y = add_noise(x, z, sg, r)
    assert abs(y[0, :, 1].std() - 2) < 0.05 and y[1, :, 0].std() == 0 and abs(y[2, :, 0].std() - 3) < 0.1
    if len(sys.argv) > 2:
        main(*sys.argv[1:])
    else:
        print("selftest ok")
