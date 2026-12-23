"""Rocketsonde rows 1969-88 through the same emulated chain. usage: g2_prep.py <rocket.npz> <work dir>
Row building is rockets() of scripts_main/rocket_wind.py (main session) with one repair: its ln p at 34 km is ln(hPa), the net was trained on ln(Pa)
(g2_check.py), so ln 100 is added; ln p is then held within 0.15 of the station-month median and T within 40 K of the F1a climatology (bad cards)."""
import os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); W = os.path.abspath(sys.argv[2])
sys.path[:0] = [os.path.join(H, "..", "scripts_main"), os.path.join(H, "..", "scripts_upper_34_80")]
src = open(os.path.join(H, "g0_prep.py"), encoding="utf-8").read()
from rocket_wind import rockets
from common import *
from common import np, uf, ZO
from w1_wind import layer
import w2_noisy as w2
exec(src[src.index("def members"):src.index("for nm, y0")])
d = rockets(); lp = d["X"][:, 4, 0] + np.log(100.0)
for s in np.unique(d["st"]):
    for m in range(12):
        g = (d["st"] == s) & (d["month"] == m)
        if g.any(): c = np.median(lp[g]); lp[g] = np.clip(lp[g], c - .15, c + .15)
assert 6.0 < np.median(lp) < 7.0
d["X"][:, 4] = lp[:, None]; c = uf._clim_cols(uf.load()["clim"], d["lat"], d["month"])
d["X"][:, 0, :9] = np.clip(d["X"][:, 0, :9], c[:, 0, :9] - 40, c[:, 0, :9] + 40)
o = members(d, 3)
np.savez(os.path.join(W, "rock.npz"), **{k: v.astype("f4") for k, v in o.items()}, Y=d["Y"].astype("f4"), YT=d["X"][:, 0, uf.OUT_K].astype("f4"), **{k: d[k] for k in ("lat", "lon", "month", "year", "doy", "hour", "st", "wsen")})
print("rows", len(d["lat"]), "years", d["year"].min(), d["year"].max(), "finite u at 40 50 60 70 km", np.isfinite(d["Y"][:, 0])[:, [2, 7, 12, 17]].sum(0))
