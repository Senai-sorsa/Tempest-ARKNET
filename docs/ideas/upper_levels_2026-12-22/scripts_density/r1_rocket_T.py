"""Can old rocketsonde temperatures (1969-88) referee SABER + lidar against MLS on the mean T height curve above 34 km?
D(z) = instrument mean - MLS mean, same station belt (+-7.5 deg) and month (+-1), MLS and SABER 2016-21. The long-term cooling is smooth in height, so only bends are judged:
  bend A = D(48) - (D(40) + D(56)) / 2 ; bend B (60 km top) = D(46) - (D(38) + D(54)) / 2.
RULE (before the run): rockets back SABER if, for BOTH main sensors (010 and 060), the station-bootstrap CI of rocket bend A lies entirely nearer SABER's bend than 0 (MLS); back MLS if entirely nearer 0;
anything else = no verdict. A correction-code split (00 raw / 01 corrected) that moves bend A by more than half of SABER's bend also = no verdict.
Day check: SABER by local time 9-15 h only (rockets fly near noon)."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_upper_34_80"))
from common import ZO, load, uf  # noqa: E402

A, B = (48, 40, 56), (46, 38, 54)
KM = np.round(ZO / 1000).astype(int)
S, M = load("saber", 2016, 2021), load("mls", 2016, 2021)
r = np.load("data/kit/v3/upper/laneE/rocket.npz")
zk = r["Z"] * 1000.
x = uf.geometric(ZO)
i = np.searchsorted(zk, x) - 1
w = (x - zk[i]) / (zk[i + 1] - zk[i])
Y = r["T"][:, i] * (1 - w) + r["T"][:, i + 1] * w
t = r["t"]
mo = t.astype("M8[M]").astype(int) % 12
yr = t.astype("M8[Y]").astype(int) + 1970
lst = ((t.astype("M8[m]") - t.astype("M8[D]")).astype(int) / 60. + r["lon"] / 15) % 24
sen, cor, st = r["tsen"].astype(str), r["tcor"].astype(str), r["station"].astype(str)


def sat(d, la, m, day=False):
    g = (abs(d["lat"] - la) < 7.5) & np.isin(d["month"], [(m - 1) % 12, m, (m + 1) % 12])
    if day:
        g &= (d["lst"] >= 9) & (d["lst"] < 15)
    return np.nanmean(d["y"][g], 0) if g.sum() >= 20 else np.full(21, np.nan)


def bend(D, b):
    j = [int(np.where(KM == k)[0][0]) for k in b]
    return D[..., j[0]] - (D[..., j[1]] + D[..., j[2]]) / 2


def cells(g):
    """station x month rows: rocket - MLS, SABER - MLS, SABER day - MLS, count, station."""
    out = []
    for s in np.unique(st[g]):
        for m in range(12):
            q = g & (st == s) & (mo == m)
            if q.sum() < 5:
                continue
            la = float(np.median(r["lat"][q]))
            n = np.isfinite(Y[q]).sum(0)
            with np.errstate(all="ignore"):
                R = np.where(n >= 5, np.nanmedian(np.where(n >= 5, Y[q], 0.), 0), np.nan)
            b = sat(M, la, m)
            out.append((R - b, sat(S, la, m) - b, sat(S, la, m, True) - b, q.sum(), s))
    return [np.array([o[k] for o in out]) for k in range(5)]


def ci(v, s, seed=0):
    ok = np.isfinite(v)
    v, s = v[ok], s[ok]
    if v.size == 0:
        return np.nan, np.nan, np.nan, 0
    u, i = np.unique(s, return_inverse=True)
    a, c = np.bincount(i, v), np.bincount(i)
    k = np.random.default_rng(seed).integers(0, len(u), (2000, len(u)))
    q = a[k].sum(1) / c[k].sum(1)
    return v.mean(), *np.percentile(q, [2.5, 97.5]), len(u)


if __name__ == "__main__":
    print("km        ", " ".join(f"{k:6d}" for k in KM[:14]))
    sets = [(f"sensor {a}", sen == a) for a in ("010", "060", "051", "400")]
    sets += [(f"sensor {a} corr {c}", (sen == a) & (cor == c)) for a in ("010", "060") for c in ("00", "01", "02", "10")]
    sets += [(f"sensor {a} day 9-15 h", (sen == a) & (lst >= 9) & (lst < 15)) for a in ("010", "060")]
    sets += [(f"sensor {a} night 19-5 h", (sen == a) & ((lst >= 19) | (lst < 5))) for a in ("010", "060")]
    sets += [(f"sensor 010 {a}-{b}", (sen == "010") & (yr >= a) & (yr <= b)) for a, b in ((1969, 1974), (1975, 1980), (1981, 1988))]
    sets += [(f"lat {a}..{b} (010, 060)", np.isin(sen, ["010", "060"]) & (r["lat"] >= a) & (r["lat"] < b)) for a, b in ((-40, 20), (20, 45), (45, 80))]
    for name, g in sets:
        if g.sum() < 100:
            continue
        R, SB, SD, n, s = cells(g)
        if len(n) == 0:
            continue
        print(f"\n{name}: rockets {n.sum()}, station-months {len(n)}, stations {len(np.unique(s))}")
        for lab, D in (("rocket-MLS", R), ("SABER-MLS", SB), ("SABERday-M", SD)):
            print(f"{lab:10s}", " ".join(f"{v:6.1f}" for v in np.nanmean(D, 0)[:14]))
            for nb, b in (("A", A), ("B", B)):
                print("    bend %s %+.2f [%+.2f, %+.2f] stations %d" % (nb, *ci(bend(D, b), s)), end="")
            print()
