"""Columns of other years (2005-2021) at judge places, same season: 3 D6 dates (t-1, t, t+1) x 17 years = 51 per place. Usage: a1_columns.py <outdir> <rocket_served2.npz> <y0> <y1>"""
import glob, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import *
from build_d6_clim import read_day
OUT, RK, y0, y1 = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); assert 2005 <= y0 <= y1 <= 2021
def places():
    P = []
    if os.environ.get("FIT"):              # fit sample: SABER 2016-2021, every 16th row (own year is left out by the user of the file)
        s = load("saber", 2016, 2021); k = np.arange(0, len(s["lat"]), 16)
        return np.c_[np.full(k.size, 3.), k, s["lat"][k], s["lon"][k], np.clip(np.floor(s["doy"][k].astype(float) / 365.25 * 36).astype(int), 0, 35), s["hour"][k] >= 6]
    s = load("saber", 2022, 2023); k = np.arange(0, len(s["lat"]), 4); slot = lambda doy: np.clip(np.floor(np.asarray(doy, float) / 365.25 * 36).astype(int), 0, 35)
    P.append(np.c_[np.zeros(k.size), k, s["lat"][k], s["lon"][k], slot(s["doy"][k]), s["hour"][k] >= 6])
    l = load("lidar", 2022, 2023); k = np.where(np.isfinite(l["lat"] + l["lon"]))[0]; P.append(np.c_[np.ones(k.size), k, l["lat"][k], l["lon"][k], slot(l["doy"][k]), (l["hour"][k] >= 6) & (l["hour"][k] < 18)])
    r = np.load(RK); q = np.unique(np.c_[r["lat"].round(1), r["lon"].round(1), slot(r["doy"]), (r["hour"] >= 6) & (r["hour"] < 18)], axis=0)
    P.append(np.c_[np.full(len(q), 2.), np.arange(len(q)), q]); return np.concatenate(P)
if __name__ == "__main__":
    P = places(); t0 = time.time(); fs = sorted(glob.glob("data/raw/merra2_d6/????????.nc4")); acc = []; ID = []
    print("places", len(P), np.bincount(P[:, 0].astype(int)), flush=True)
    for f in fs:
        b = os.path.basename(f); y, m, dd = int(b[:4]), int(b[4:6]), int(b[6:8])
        if not y0 <= y <= y1: continue
        s = (m - 1) * 3 + (dd - 1) // 10; w = np.where(np.isin((P[:, 4].astype(int) - s) % 36, [0, 1, 35]))[0]
        res, la, lo = read_day(f); i = np.rint((P[w, 2] - la[0]) / (la[1] - la[0])).astype(int).clip(0, la.size - 1); j = np.rint((P[w, 3] - lo[0]) / (lo[1] - lo[0])).astype(int) % lo.size
        acc.append(res[P[w, 5].astype(int)[:, None], np.array([0, 1, 2, 3, 5])[None], :, (i * lo.size + j)[:, None]].astype(np.float32)); ID.append(np.c_[w, np.full(len(w), y), np.full(len(w), s)])
    np.savez(os.path.join(OUT, f"c_{y0}.npz"), X=np.concatenate(acc), id=np.concatenate(ID), P=P); print(y0, y1, round(time.time() - t0), "s")
