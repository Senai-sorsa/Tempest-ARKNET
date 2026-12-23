"""lid_cols.py again with the Hohenpeissenberg position filled in. Usage: fix_cols.py <out.npz>"""
import os, sys, runpy
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "scripts_wind_referee")); sys.path.insert(0, os.path.join(H, "..", "scripts_upper_34_80"))
import numpy as np
import common
_load = np.load
def load(p, *a, **k):
    z = _load(p, *a, **k)
    if not str(p).endswith("ndacc_lidar_T.npz"): return z
    d = {q: z[q] for q in z.files}; m = (d["site"] == "hohenpeissenberg") & ~(np.isfinite(d["lat"]) & np.isfinite(d["lon"])); d["lat"][m], d["lon"][m] = 47.80, 11.02
    class D(dict): files = property(lambda s: list(s))
    return D(d)
if __name__ == "__main__":
    np.load = load; import lid_cols; sys.argv = ["lid_cols.py", sys.argv[1]]
    src = open(lid_cols.__file__, encoding="utf-8").read().split('if __name__ == "__main__":')[1]; import textwrap
    g = dict(vars(lid_cols)); g["Pool"] = lid_cols.Pool; exec(textwrap.dedent(src), g)
