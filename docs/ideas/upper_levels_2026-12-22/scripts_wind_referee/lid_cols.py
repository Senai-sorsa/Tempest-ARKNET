"""All lidar nights 2000-2018 within 6 h of a MERRA-2 00/12 UTC file on disk -> F1a input columns + lidar T. Usage: lid_cols.py <out.npz>. No fitting."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import ZX, np, uf
from build_cache import D6, J, LJ
from multiprocessing import Pool
def one(a):
    p, date, rows = a; res, la_g, lo_g = D6.read_day(p); out = []
    for s, t, la, lo, z, T in rows:
        k = 0 if t < 12 else 1; k = int(np.argmin([abs(t), abs(t - 12)])); lo = (lo + 180) % 360 - 180
        col = res[k][[0, 1, 2, 3, 5]][:, :, J.nearest(la_g, lo_g, la, lo)]; y = LJ.lidar_on_gph(z, T, ZX)
        if np.isfinite(col[:, uf.IN_K]).all() and np.isfinite(y[:22]).sum() >= 5: out.append((s, col.astype("f4"), la, lo, int(str(date)[5:7]) - 1, float((date - date.astype("M8[Y]").astype("M8[D]")).astype(int)), 12 * k, int(str(date)[:4]), (t + lo / 15) % 24, y.astype("f4"), int(date.astype(int))))
    return out
if __name__ == "__main__":
    d = np.load("data/raw/ndacc_lidar_T.npz"); d = {k: d[k] for k in d.files}; t = d["time"].astype("M8[s]"); st = np.append(d["prof_start"], len(d["z_m"])); G = {}
    for i in np.where(np.isfinite(d["lat"]) & np.isfinite(d["lon"]) & (t < np.datetime64("2019-01-01")))[0]:
        day = (t[i] + np.timedelta64(6, "h")).astype("M8[D]"); h = (t[i] - day.astype("M8[s]")).astype(float) / 3600; p = f"data/raw/merra2_d6/{str(day).replace('-', '')}.nc4"
        if os.path.exists(p): G.setdefault((p, day), []).append((str(d["site"][i]), h, float(d["lat"][i]), float(d["lon"][i]), d["z_m"][st[i]:st[i+1]], d["T_K"][st[i]:st[i+1]]))
    with Pool(5) as q: R = [r for x in q.imap(one, [(p, day, v) for (p, day), v in G.items()], chunksize=4) for r in x]
    K = "site X lat lon month doy hour year lst T day".split(); np.savez(sys.argv[1], **{k: np.array([r[i] for r in R]) for i, k in enumerate(K)}); s = np.array([r[0] for r in R]); y = np.array([r[7] for r in R])
    for u in np.unique(s): print(u, "before Aug 2004", int(((s == u) & (y < 2004)).sum()), "2005-18", int(((s == u) & (y > 2004)).sum()))
