"""Is a straight temperature line at 10-300 m real air or a filled gap? DEV-station balloons, by period and night/day: share of straight T rows; how often the wind is straight in the same row; and the night change T(300)-T(10), T(100)-T(10) in straight T rows and others.
A real mixed layer has a slope near -9.8 K/km by day; a straight night line with a warm slope is suspicious. 2022-23 look only."""
import sys, os; sys.path[:0] = [".", "scripts/global"]
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "f1_landing.py"), encoding="utf8").read().split("arms = sys.argv")[0].split('sys.path[:0] = [".", "scripts/global"]')[1])
P = [(1991, 2000), (2001, 2009), (2010, 2014), (2015, 2021), (2022, 2023)]; Z = np.array([10., 50, 100, 150, 200, 300]); f = (Z - 10) / 290; ln = lambda a: abs(a - (a[:, :1] + (a[:, -1:] - a[:, :1]) * f)).max(1); O = {"day": [], "night": []}
for s in np.unique(st):
    p = f"data/igra_heights/{s}.npz"
    if not os.path.exists(p): continue
    with np.load(p, allow_pickle=True) as q:
        t = pd.DatetimeIndex(q["time"]); y = t.year.values; k = (y <= 2023) & (y >= 1991)
        if not k.any(): continue
        h = q["heights"]; J = [int(np.argmin(abs(h - v))) for v in Z]; u, v, T = (np.where(q[a][k][:, J] < -9000, np.nan, q[a][k][:, J] / 10.) for a in ("u", "v", "T")); lt = (t[k].hour.values + q["lon"][k] / 15) % 24; y = y[k]
    g = np.isfinite(T).all(1); sT = ln(T) < .16; sw = np.maximum(ln(u), ln(v)) < .16; sl = (T[:, 5] - T[:, 0]) / .29; warm = sl > 2
    for nm, w in (("night", (lt < 6) | (lt >= 19)), ("day", (lt >= 9) & (lt < 17))):
        r = []
        for l, b in P:
            e = g & w & (y >= l) & (y <= b); m = lambda a, q: np.nanmean(a[q]) if q.sum() > 30 else np.nan
            r.append([m(sT * 1., e), m(sw * 1., e & sT), m(sw * 1., e & ~sT), m(warm * 1., e & sT), m(warm * 1., e & ~sT), m(sl, e & sT), m(sl, e & ~sT), m((sT & warm) * 1., e), m(T[:, 2] - T[:, 0], e & warm & sT), m(T[:, 2] - T[:, 0], e & warm & ~sT), m(T[:, 5] - T[:, 0], e & warm & sT), m(T[:, 5] - T[:, 0], e & warm & ~sT)])
        O[nm].append(r)
n = ["straight T share", "wind straight too", "wind straight, T not", "warm slope, straight", "warm slope, other", "slope K/km, straight", "slope, other", "straight AND warm, all rows", "warm rows T100-T10, straight", "warm rows T100-T10, other", "warm rows T300-T10, straight", "warm rows T300-T10, other"]; print(P)
for nm in O:
    A = np.array(O[nm]); print(nm, "stations", np.isfinite(A[:, :, 0]).sum(0).tolist())
    for i, m in enumerate(n): print(f"  {m:30s}", np.round(np.nanmean(A[:, :, i], 0), 2).tolist())
