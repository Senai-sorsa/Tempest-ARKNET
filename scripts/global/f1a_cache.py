"""V3 stage 2 S2-3 / F1a: column cache for the 18-76 km upper network, from the D6 MERRA-2 model-level days
(data/raw/merra2_d6/YYYYMMDD.nc4, 2 times a day, 2 x 2.5 deg). Per day and time, PER_TIME columns are drawn with
probability ~ cos(lat) (equal area), interpolated to Z 18-76 km every 2 km (build_d6_clim.read_day), and kept as
float32 T, U, V (+ O3, lnp for later) per year: data/kit/v3/f1a/cache/<year>.npz.

Only years the D6 pull logged as done ("<year> done" in data/raw/fetch_d6_merra2.log) are cached; years > 2023 are refused
(locked). A year file that exists is skipped, so rerun as the pull goes on. Seeded per day, so reruns are bit-for-bit.

    PYTHONPATH=. python scripts/global/f1a_cache.py --test
    PYTHONPATH=. python scripts/global/f1a_cache.py [--years 1991 2001]

Opt-in (V3 s1.31, U-B6): --fp16-from <f32 cache dir> --out <new dir> rewrites each year as compressed npz with T-250 K,
U, V, O3 in float16 ("X16") and lnp in float32 ("lnp"); f1a_train.load decodes either layout to the same float32 X.
"""
import argparse
import glob
import importlib.util
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PER_TIME = 600
KEEP = ("T", "U", "V", "O3", "lnp")


def _d6():
    spec = importlib.util.spec_from_file_location("build_d6_clim", os.path.join(HERE, "build_d6_clim.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


D6 = _d6()
Z = D6.Z
IDX = [D6.VARS.index(v) for v in KEEP]


def done_years(log):
    if not os.path.exists(log):
        return set()
    with open(log, errors="replace") as f:
        return {int(y) for y in re.findall(r"^(\d{4}) done", f.read(), re.M)}


def pick(lat2d, n, rng):
    w = np.cos(np.deg2rad(lat2d.ravel()))
    w = np.clip(w, 1e-3, None)
    return np.sort(rng.choice(w.size, n, replace=False, p=w / w.sum()))


def day(path, rng, per_time=PER_TIME):
    import xarray as xr
    with xr.open_dataset(path) as ds:
        hours = (ds["time"].values.astype("datetime64[h]").astype(int) % 24).astype(np.int8)
    res, lat, lon = D6.read_day(path)                              # (nt, 6, Z, N)
    LA, LO = np.meshgrid(lat, lon, indexing="ij")
    out = {k: [] for k in ("X", "lat", "lon", "hour")}
    for t in range(res.shape[0]):
        j = pick(LA, per_time, rng)
        x = res[t][IDX][:, :, j].transpose(2, 0, 1)                 # (n, 5, Z)
        ok = np.isfinite(x[:, :3, Z <= 72_000]).all((1, 2))          # T, U, V complete to 72 km; 74-76 km may be NaN (cold polar winter top), masked in training
        out["X"].append(x[ok].astype(np.float32))
        out["lat"].append(LA.ravel()[j][ok].astype(np.float32))
        out["lon"].append(LO.ravel()[j][ok].astype(np.float32))
        out["hour"].append(np.full(ok.sum(), hours[t] if t < len(hours) else -1, np.int8))
    return {k: np.concatenate(v) for k, v in out.items()}


def build_year(src, y, out):
    files = sorted(glob.glob(os.path.join(src, f"{y}[01][0-9][0-3][0-9].nc4")))
    parts, md, nbad = [], [], 0
    for p in files:
        b = os.path.basename(p)
        rng = np.random.default_rng(int(b[:8]))
        try:
            d = day(p, rng)
        except Exception as e:                                      # unreadable day: logged, skipped
            print(f"  {b}: unreadable ({type(e).__name__}: {e})", flush=True)
            nbad += 1
            continue
        parts.append(d)
        md.append(np.full(len(d["lat"]), int(b[4:6]) * 100 + int(b[6:8]), np.int16))
    if not parts:
        return 0, nbad
    c = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
    tmp = out + ".tmp.npz"
    np.savez(tmp, X=c["X"], lat=c["lat"], lon=c["lon"], hour=c["hour"], mmdd=np.concatenate(md),
             year=np.int16(y), z_m=Z, vars=np.array(KEEP), n_days=np.int16(len(parts)))
    os.replace(tmp, out)
    return len(parts), nbad


F16_OFF = np.array([250.0, 0.0, 0.0, 0.0], np.float32)          # T offset keeps fp16 spacing <= 0.0625 K over 163-320 K


def to_f16(X):
    return (X[:, :4] - F16_OFF[None, :, None]).astype(np.float16), X[:, 4].astype(np.float32)


def from_f16(X16, lnp):
    return np.concatenate([X16.astype(np.float32) + F16_OFF[None, :, None], lnp[:, None]], 1)


def fp16_year(src, out):
    with np.load(src) as z:
        d = {k: z[k] for k in z.files}
    if int(d["year"]) > 2023:
        sys.exit(f"{src}: year > 2023 is locked")
    X16, lnp = to_f16(d.pop("X"))
    tmp = out + ".tmp.npz"
    np.savez_compressed(tmp, X16=X16, lnp=lnp, **d)
    os.replace(tmp, out)
    X = from_f16(X16, lnp)
    with np.load(src) as z:
        e = np.abs(X - z["X"])
    return {v: float(np.nanmax(e[:, i])) for i, v in enumerate(KEEP)}


def selftest():
    rng = np.random.default_rng(0)
    lat = np.linspace(-90, 90, 91)
    LA = np.repeat(lat[:, None], 144, 1)
    js = [pick(LA, PER_TIME, rng) for _ in range(20)]
    la = np.concatenate([LA.ravel()[j] for j in js])
    assert all(np.all(np.diff(j) > 0) for j in js)
    f = np.mean(np.abs(la) < 29.5)                                  # equal area: ~half the sphere within 30 deg of the equator
    assert abs(f - 0.5) < 0.03, f
    assert IDX == [0, 1, 2, 3, 5] and Z[0] == 18000 and Z[-1] == 76000
    X = np.stack([rng.uniform(163, 320, (50, 30)), rng.uniform(-130, 190, (50, 30)), rng.uniform(-130, 120, (50, 30)),
                  rng.uniform(0, 100, (50, 30)), rng.uniform(0.4, 9.1, (50, 30))], 1).astype(np.float32)
    X[3, :, 29] = np.nan
    e = np.abs(from_f16(*to_f16(X)) - X)
    assert np.isnan(e[3, :, 29]).all() and np.nanmax(e[:, 0]) <= 0.0315 and np.nanmax(e[:, 4]) == 0, np.nanmax(e, (0, 2))
    print("f1a_cache selftest ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", default="data/raw/merra2_d6")
    ap.add_argument("--log", default="data/raw/fetch_d6_merra2.log")
    ap.add_argument("--out", default="data/kit/v3/f1a/cache")
    ap.add_argument("--years", nargs=2, type=int, default=[1991, 2023])
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--fp16-from", default=None, help="opt-in: rewrite this f32 cache dir as fp16 into --out")
    a = ap.parse_args()
    selftest()
    if a.test:
        return
    if a.fp16_from:
        if os.path.abspath(a.fp16_from) == os.path.abspath(a.out):
            sys.exit("--out must differ from --fp16-from")
        os.makedirs(a.out, exist_ok=True)
        for y in range(a.years[0], min(a.years[1], 2023) + 1):
            s, o = os.path.join(a.fp16_from, f"{y}.npz"), os.path.join(a.out, f"{y}.npz")
            if os.path.exists(s) and not os.path.exists(o):
                e = fp16_year(s, o)
                print(f"{y}: {os.path.getsize(s) / 2**20:.1f} -> {os.path.getsize(o) / 2**20:.1f} MB, max abs err "
                      + " ".join(f"{k} {v:.4g}" for k, v in e.items()), flush=True)
        return
    if a.years[1] > 2023:
        sys.exit("years > 2023 are locked")
    os.makedirs(a.out, exist_ok=True)
    done = done_years(a.log)
    for y in range(a.years[0], a.years[1] + 1):
        o = os.path.join(a.out, f"{y}.npz")
        if os.path.exists(o):
            continue
        if y not in done:
            print(f"{y}: pull not done, skipped", flush=True)
            continue
        n, bad = build_year(a.src, y, o)
        print(f"{y}: {n} days cached, {bad} unreadable", flush=True)


if __name__ == "__main__":
    main()
