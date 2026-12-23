"""Build the wave pattern of each MERRA-2 day at 18-34 km, and MERRA-2 training columns. Usage: m1_maps.py <outdir> <y0> <y1>   (D6 days 1/11/21, 00/12 UTC, <= 2023)
wav (time, var T U V lnp, level 18 22 26 30 34, lat 91, wave 0-4) complex64 = zonal Fourier parts;  X (n,5,30) T U V O3 lnp, Y (n,3,21) = random columns (150 per time, even on the sphere; levels above the MERRA-2 top stay nan. The first build dropped such columns = 70 % of all, mostly cold polar ones)."""
import glob, importlib.util, os, sys, time
import numpy as np
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..")); sys.path.insert(0, os.getcwd())
s = importlib.util.spec_from_file_location("d6", "scripts/global/build_d6_clim.py"); D6 = importlib.util.module_from_spec(s); s.loader.exec_module(D6)
from tempest.output import upper_f1a as uf
LVK = tuple(int(q) for q in os.environ.get('MAP_LEVELS', '18,22,26,30,34').split(',')); NC = 150; out, y0, y1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); assert y1 <= 2023
os.makedirs(out, exist_ok=True); LV = [int(np.flatnonzero(uf.Z == z * 1000)[0]) for z in LVK]
for y in range(y0, y1 + 1):
    p = os.path.join(out, f"m_{y}.npz")
    if os.path.exists(p): continue
    t0 = time.time(); W, D, Hh, X, Y, M = [], [], [], [], [], []; rng = np.random.default_rng(y)
    for f in sorted(glob.glob(f"data/raw/merra2_d6/{y}????.nc4")):
        b = os.path.basename(f)[:8]; day = np.datetime64(f"{b[:4]}-{b[4:6]}-{b[6:]}"); assert day.astype(object).year <= 2023
        res, la, lo = D6.read_day(f); res = res[:, [0, 1, 2, 3, 5]]
        for t in range(2):
            g = res[t][[0, 1, 2, 4]][:, LV].reshape(4, len(LV), la.size, lo.size); W.append((np.fft.rfft(g, axis=-1)[..., :5] / lo.size * np.exp(-1j * np.arange(5) * np.radians(lo[0]))).astype(np.complex64)); D.append(day.astype(int)); Hh.append(12 * t)
            i = np.clip(np.round((np.degrees(np.arcsin(rng.uniform(-1, 1, NC))) - la[0]) / (la[1] - la[0])).astype(int), 0, la.size - 1); j = rng.integers(0, lo.size, NC); c = res[t][:, :, i * lo.size + j].transpose(2, 0, 1)
            k = np.isfinite(c[:, :, uf.IN_K]).all((1, 2)); X.append(c[k].astype(np.float32)); M.append(np.stack([la[i], (lo[j] + 180) % 360 - 180, np.full(NC, day.astype(int)), np.full(NC, 12 * t)], 1)[k])
    np.savez(p, wav=np.stack(W), day=np.array(D), hour=np.array(Hh), X=np.concatenate(X), meta=np.concatenate(M), lat=la, lon=lo); print(y, len(D), "times", round(time.time() - t0), "s", flush=True)
