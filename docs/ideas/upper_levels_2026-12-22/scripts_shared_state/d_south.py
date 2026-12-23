"""Why did the state net harm T south of 50 S? Uses the earlier base / state1 predictions (look only, no choice is scored here).
Questions: (a) is the harm at days with few balloons in the southern box? (b) in the mean or the spread? (c) which blocks, stations, seasons? (d) same table for the north."""
import os, sys
sys.path[:0] = [".", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts_strat_18_34")]
from lib import *
SP = os.environ["S34"]; P = {}
for n in ("base", "state1"):
    r = [np.load(os.path.join(SP, f"p_{n}_{f}.npz")) for f in range(6)]; P[n] = [np.concatenate([a[k] for a in r]) for k in ("i", "mu", "sd")]; P[n].append(np.concatenate([np.full(len(a["i"]), f) for f, a in enumerate(r)]))
i = P["base"][0]; assert (i == P["state1"][0]).all(); f = P["base"][3]; _, Y = xy(i)
C = {n: crps_g(Y, P[n][1], P[n][2]) for n in P}; day = M["time"].astype("datetime64[D]").astype(int); d0 = day.min(); nd = day.max() - d0 + 1
src = np.flatnonzero((M["grp"] <= 1) & (M["yr"] <= 2021))
def count(a, b, win, col):
    q = src[(M["lat"][src] >= a) & (M["lat"][src] <= b)]; ok = np.isfinite(get(col[0], q, [int(np.flatnonzero(H == col[1] * 1000)[0])])[:, 0]); n = np.r_[0, np.cumsum(np.bincount(day[q][ok] - d0, minlength=nd))]; e = np.arange(nd); return n[e] - n[np.clip(e - win, 0, nd)]
def line(m, c, t):
    b, s = C["base"][m][:, c], C["state1"][m][:, c]; ok = np.isfinite(b); rb, rs = [np.sqrt(np.nanmean((Y[m][:, c] - P[n][1][m][:, c]) ** 2)) for n in ("base", "state1")]; sb, ss = [np.sqrt(np.mean(P[n][2][m][:, c] ** 2)) for n in ("base", "state1")]
    q = boot((s - b).ravel(), np.repeat(M["yr"][i][m], len(c)), b.ravel()); print(f"  {t:26s} n {int(m.sum()):6d} CRPS {q[0]:+6.1f} [{q[1]:+.1f}, {q[2]:+.1f}] %   rms miss {rb:.2f} -> {rs:.2f}   spread {sb:.2f} -> {ss:.2f}", flush=True)
lat = M["lat"][i]; dd = day[i] - d0
for nm, z, bx in (("south of 50 S", lat < -50, (-90, -50, 10)), ("north of 50 N", lat > 50, (55, 75, 10))):
    for v, h in (("T", 26), ("u", 26)):
        n = count(*bx, (v, h))[dd]; print(nm, v, "balloons in the 10 day box at 26 km, quartiles", np.percentile(n[z], [10, 25, 50, 75, 90]))
        for b in ("19-22", "27-30"):
            print(nm, v, b); c = cols(v, b)
            for lo, hi in ((0, 0), (1, 2), (3, 5), (6, 12), (13, 10 ** 6)):
                m = z & (n >= lo) & (n <= hi)
                if m.sum() > 60: line(m, c, f"balloons {lo}-{hi if hi < 1e5 else ''}")
z = lat < -50; print("south, T all heights 19-34"); c = np.arange(2 * E, 3 * E)
for k in range(6): line(z & (f == k), c, f"block {k}")
for s in np.unique(M["st"][i][z]): line(z & (M["st"][i] == s), c, f"station {M['lat'][i][M['st'][i] == s][0]:.0f} {M['lon'][i][M['st'][i] == s][0]:.0f}")
for a in ((12, 1, 2), (3, 4, 5), (6, 7, 8), (9, 10, 11)): line(z & np.isin(M["mo"][i], a), c, f"months {a}")
g0 = M["grp"] == 0; print("training rows south of 50 S by block", [int((g0 & (M['lat'] < -50) & (M['yr'] >= 1991 + 5 * k) & (M['yr'] < 1996 + 5 * k)).sum()) for k in range(6)], "stations", len(np.unique(M["st"][g0 & (M["lat"] < -50)])))
