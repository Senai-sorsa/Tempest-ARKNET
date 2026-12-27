"""iss.54, opt-in (build_balloon_ft.py --wind-gap-fill): where a balloon reported no wind near a height, the stored value is a straight
line between the two reported winds around it. This gives that line the bend ERA5 has at the same place and hour:
    filled(H) = line(H) + Q(H) * (ERA5(H) - line through ERA5 at the two reported heights)
Q was fitted on 2006-18 and judged once on 2020-21 (0x9c). 50 m is never touched (Q = 0); reported values are never touched."""
import numpy as np

Q = {100.0: 0.787, 150.0: 0.9995, 200.0: 1.0, 300.0: 0.995}


def load(path, pairs_point, pairs_time):
    """The file of balloon_wind_gaps.py, checked row by row against the pairs file it belongs to."""
    with np.load(path) as z:
        g = {k: z[k] for k in ("lo", "hi", "gap", "heights", "point", "time")}
    if len(g["point"]) != len(pairs_point) or not (g["point"] == pairs_point).all() or not (g["time"] == pairs_time.astype("datetime64[h]")).all():
        raise SystemExit(f"{path}: rows are not those of the pairs file")
    return g


def fill(obs, era, lo, hi, gap, heights, H_file):
    """obs, era: (n, levels) of u or v at `heights`; lo, hi, gap: (n, len(H_file)) -> (filled copy, number of values changed)."""
    out, n, x = obs.copy(), 0, np.asarray(heights, float)
    for H, q in Q.items():
        j, m = int(np.flatnonzero(x == H)[0]), int(np.flatnonzero(np.asarray(H_file) == H)[0])
        for i in np.flatnonzero((gap[:, m] == 1) & np.isfinite(obs[:, j]) & np.isfinite(era[:, :j + 3]).all(1)):
            a, b = max(float(lo[i, m]), 10.0), float(hi[i, m])
            if not a < H < b:
                continue
            ea, eb = np.interp([a, b], x, era[i])
            d = q * (era[i, j] - (ea + (eb - ea) * (H - a) / (b - a)))
            if np.isfinite(d):
                out[i, j] += d
                n += 1
    return out, n
