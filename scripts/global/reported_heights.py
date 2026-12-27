"""D-32: at which of the 44 heights did each b5 balloon report a wind and a temperature? For the goal-2 guards on wind steps and low Ri.

Rule v1 (answer 083, ruled 2026-12-26):
  kept   a height with a raw report in its own half step (the borders lie midway between neighbours); the lowest and highest height always stay.
         A report between two heights counts for the nearest one. Report: the raw one nearest in time, at most 1 h from the case
  apply  all other heights are read from a straight line between kept ones, in the same way for the balloon, the members and any reference
         (u and v by the wind mask, T by the temperature mask)
  python scripts/global/reported_heights.py build [--out F]   write the file from the raw reports, a few minutes, one core (refuses to overwrite)
  python scripts/global/reported_heights.py check [--out F]   print the shares of a file
Use: v3_goal2_table.py"""
import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.getcwd(); sys.path[:0] = [ROOT, os.path.join(ROOT, "scripts", "global")]
from reported_wind import digest

VERSION = "reported_heights_2019-21_v1"
PATH = os.path.join("configs", "scoring", VERSION + ".json")


def kept(h, H):
    """report heights (m) -> (len(H),) True where a height has a report in its own half step; both ends True"""
    k = np.histogram(h, np.r_[-1, (H[1:] + H[:-1]) / 2, 1e9])[0] > 0; k[[0, -1]] = True
    return k


def levels(a):
    """one parsed report -> heights (m above the first level) with a wind, heights with a temperature; None without a first level"""
    from tempest.ingest.igra_to_heights import G0, geometric_height, heights_gph, magnus_rh
    lt2, p, gph, tc, rh, dpd, wd, ws = a.T[1:]; tk = tc / 10 + 273.15
    z = heights_gph(lt2, p, gph, tk, np.where(np.isfinite(rh), rh / 10, magnus_rh(tk, tk - dpd / 10))); s = np.flatnonzero(lt2 == 1)
    if not len(s) or not np.isfinite(z[s[0]]):
        return None
    h = geometric_height(z * G0, None) - geometric_height(z[s[0]] * G0, None); ok = np.isfinite(h) & (h >= 0)
    return h[ok & np.isfinite(wd) & np.isfinite(ws)], h[ok & np.isfinite(tk)]


def station(sid, t, H):
    """case hours of one station -> {case number: (wind mask, T mask)}"""
    import balloon_wind_gaps as BG
    from tempest.ingest.igra_to_heights import parse
    want = {str(x) for d in (-1, 0, 1) for x in t + np.timedelta64(d, "h")}; best = {}
    for tx in BG.raw_text(os.path.join(ROOT, BG.RAW, f"{sid}-data.txt.zip"), want):
        for hd, a in parse(tx):
            dt = np.abs((t - np.datetime64(f"{hd[13:17]}-{hd[18:20]}-{hd[21:23]}T{hd[24:26]}", "h")).astype(int)); j = int(dt.argmin())
            q = levels(a) if dt[j] <= 1 and (j not in best or dt[j] < best[j][0]) else None
            if q is not None:
                best[j] = (dt[j], *(kept(h, H) for h in q))
    return {j: b[1:] for j, b in best.items()}


def check_cases(c):
    from tempest.geo import holdout
    if not c.year.between(2019, 2021).all() or np.any(holdout.locked_mask(c.lat.to_numpy(float), c.lon.to_numpy(float))):
        raise SystemExit("b5 cases: a year outside 2019-21 or a holdout place")


def build():
    import rebuild_bench as RB
    import rebuild_exp as RE
    H = np.asarray(RE.H, float)[:44]; c = pd.read_csv(RB.case_files("b5")[0]); check_cases(c)
    t = pd.to_datetime(c.time_utc).to_numpy("M8[h]"); w, T = [""] * len(c), [""] * len(c)
    for sid, i in c.groupby("station").indices.items():
        r = station(sid, t[i], H); print(sid, len(i), "cases", len(r), "with a raw report", flush=True)
        for j, (a, b) in r.items():
            w[i[j]], T[i[j]] = ("".join("01"[int(q)] for q in m) for m in (a, b))
    d = dict(version=VERSION, heights_m=H.tolist(), case=c.case.tolist(), wind=w, temperature=T); d["sha256"] = digest(d)
    return d


def load(path=PATH):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    if d.get("version") != VERSION or digest(d) != d.get("sha256"):
        raise SystemExit(f"{path}: wrong version, or edited after it was built")
    return d


def lines(d, case, H):
    """{u, v, T: (n, 44, 44)}: values at H -> values at H with straight lines over the heights without a report"""
    pos = {k: i for i, k in enumerate(d["case"])}
    if d["heights_m"] != list(H) or any(k not in pos or not d["wind"][pos[k]] or not d["temperature"][pos[k]] for k in case):
        raise SystemExit("the reported-heights file has other heights, or no raw report for a scored case")
    r = {}
    for v in ("wind", "temperature"):
        k = [np.flatnonzero(np.array(list(d[v][pos[q]])) == "1") for q in case]
        r[v] = np.stack([np.stack([np.interp(H, H[i], e[i]) for e in np.eye(len(H))], 1) for i in k])
    return dict(u=r["wind"], v=r["wind"], T=r["temperature"])


def apply(A, q):
    """q {u, v, T: (n, members, 44)} read at the reported heights; a member with a gap stays NaN"""
    return {k: q[k] @ A[k].transpose(0, 2, 1) for k in "uvT"}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("cmd", choices=("build", "check")); ap.add_argument("--out", default=PATH)
    a = ap.parse_args()
    if a.cmd == "build":
        if os.path.exists(a.out):
            raise SystemExit(f"{a.out} exists: never overwritten")
        s = json.dumps(build(), separators=(",", ":")) + "\n"
        with open(a.out, "x", encoding="utf-8", newline="\n") as f:
            f.write(s)
    d = load(a.out); print(d["version"], "sha256", d["sha256"][:16], "cases", len(d["case"]), "without a raw report", sum(not k for k in d["wind"]))
    for v in ("wind", "temperature"):
        print(v, "share of heights with a report", round(float(np.mean([k.count("1") / len(k) for k in d[v] if k])), 3))
